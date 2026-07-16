import csv, json, time
from decimal import Decimal, InvalidOperation
from io import StringIO
from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db.models import Q, Sum, Count
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from .models import AdminActivityLog, AdminNote, AdminNotification, BookingStatusHistory, Customer, DeletedBookingAudit, EmailLog, Payment, TourBooking, TransferBooking, WebsiteSetting
from .serializers import serialize_activity, serialize_booking, serialize_customer, serialize_email_log, serialize_history, serialize_note, serialize_notification, serialize_payment, serialize_setting

RATE_LIMIT = {}
STATUSES = {c[0] for c in TourBooking.BOOKING_STATUSES}
PAYMENTS = {c[0] for c in TourBooking.PAYMENT_STATUSES}

def body(request):
    try: return json.loads(request.body.decode('utf-8') or '{}')
    except json.JSONDecodeError: return None

def clean(value, limit=500):
    return str(value or '').strip().replace('\x00', '')[:limit]

def required(data, fields):
    missing = [field for field in fields if not clean(data.get(field))]
    return f'Missing required field(s): {", ".join(missing)}.' if missing else ''

def as_int(value, default=0, minimum=0):
    try: parsed = int(value)
    except (TypeError, ValueError): parsed = default
    return max(parsed, minimum)

def as_decimal(value):
    try: return Decimal(str(value or '0').replace(',', '').replace('$', ''))
    except (InvalidOperation, ValueError): return Decimal('0.00')

def as_date(value):
    value = clean(value, 32)
    if not value: return None
    try: return timezone.datetime.strptime(value, '%Y-%m-%d').date()
    except ValueError: return None

def ip(request):
    return (request.META.get('HTTP_X_FORWARDED_FOR') or request.META.get('REMOTE_ADDR') or 'unknown').split(',')[0]

def limited(request, key, limit=8, window=300):
    now = time.time(); bucket = f'{key}:{ip(request)}'
    hits = [hit for hit in RATE_LIMIT.get(bucket, []) if now - hit < window]
    if len(hits) >= limit:
        RATE_LIMIT[bucket] = hits; return True
    RATE_LIMIT[bucket] = hits + [now]; return False

def admin_required(view):
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_superuser:
            return JsonResponse({'error': 'Authentication required.'}, status=401)
        return view(request, *args, **kwargs)
    return wrapped

def mail(subject, message, recipients, booking_type='', booking_reference=''):
    if not recipients: return ''
    try:
        send_mail(subject, message, getattr(settings, 'DEFAULT_FROM_EMAIL', '') or getattr(settings, 'EMAIL_HOST_USER', ''), recipients, fail_silently=False)
        for recipient in recipients:
            EmailLog.objects.create(booking_type=booking_type, booking_reference=booking_reference, recipient=recipient, subject=subject, status='sent')
        return ''
    except Exception as exc:
        error = str(exc)
        for recipient in recipients:
            EmailLog.objects.create(booking_type=booking_type, booking_reference=booking_reference, recipient=recipient, subject=subject, status='failed', error_message=error)
        return error

def admin_url(kind, ref):
    base = getattr(settings, 'FRONTEND_URL', '') or ''
    return f'{base.rstrip("/")}/admin/bookings/{kind}/{ref}' if base else f'/admin/bookings/{kind}/{ref}'

def message(booking, kind, title):
    c = booking.customer
    if kind == 'tour':
        item = booking.tour_name; date = booking.tour_date or 'Not provided'
        guests = f'{booking.adults} adult(s), {booking.children} child(ren), {booking.infants} infant(s)'
        pickup = f'{booking.hotel_or_pickup} {booking.preferred_pickup_time}'.strip() or 'Not provided'
    else:
        item = booking.transfer_type or 'Transfer booking'; date = booking.travel_date or 'Not provided'
        guests = f'{booking.passengers} passenger(s), {booking.bags} bag(s)'; pickup = f'{booking.pickup_location} to {booking.destination}'
    return f'''{title}

Booking reference: {booking.reference}
Customer: {c.full_name}
Email: {c.email}
Phone: {c.phone}
Booking item: {item}
Travel date: {date}
Guests: {guests}
Pickup: {pickup}
Total price: ${booking.total_price}
Special requests: {booking.special_requests or 'None'}
Admin link: {admin_url(kind, booking.reference)}
'''

def notify(booking, kind):
    AdminNotification.objects.create(booking_type=kind, booking_reference=booking.reference, title=f'New {kind} booking {booking.reference}', message=f'{booking.customer.full_name} submitted a new {kind} booking.')
    admin_email = getattr(settings, 'ADMIN_NOTIFICATION_EMAIL', 'aliyusufabass@gmail.com')
    admin_error = mail(f'New {kind.title()} Booking - {booking.reference}', message(booking, kind, 'A new booking has been received.'), [admin_email] if admin_email else [], kind, booking.reference)
    customer_error = mail(f'Booking Received - {booking.reference}', message(booking, kind, 'Thank you. We received your booking and will contact you shortly.'), [booking.customer.email], kind, booking.reference)
    errors = '; '.join([e for e in [admin_error, customer_error] if e])
    if errors:
        booking.email_error = errors; booking.save(update_fields=['email_error', 'updated_at'])

def customer(data):
    email = clean(data.get('email'), 254).lower(); validate_email(email)
    phone = clean(data.get('phone'), 40)
    c = Customer.objects.filter(email=email, phone=phone).first() or Customer(email=email, phone=phone)
    c.full_name = clean(data.get('fullName') or data.get('name'), 160); c.whatsapp = clean(data.get('whatsapp'), 40); c.country = clean(data.get('country'), 80); c.save()
    return c


def duplicate_booking(kind, c, data):
    recent = timezone.now() - timezone.timedelta(minutes=10)
    if kind == 'tour':
        return TourBooking.objects.filter(customer=c, tour_name=clean(data.get('tourName'), 255), tour_date=as_date(data.get('tourDate')), created_at__gte=recent).first()
    return TransferBooking.objects.filter(customer=c, pickup_location=clean(data.get('pickupLocation'), 255), destination=clean(data.get('destination'), 255), travel_date=as_date(data.get('travelDate')), created_at__gte=recent).first()


def log_activity(request, action, booking_type='', booking_reference='', previous_value='', new_value=''):
    AdminActivityLog.objects.create(action=action, booking_type=booking_type, booking_reference=booking_reference, previous_value=str(previous_value or ''), new_value=str(new_value or ''), admin_username=getattr(request.user, 'username', ''), ip_address=ip(request))

@csrf_exempt
def create_tour_booking(request):
    if request.method != 'POST': return JsonResponse({'error': 'Method not allowed.'}, status=405)
    if limited(request, 'tour-booking'): return JsonResponse({'error': 'Too many booking attempts. Please try again later.'}, status=429)
    data = body(request)
    if data is None or clean(data.get('website')): return JsonResponse({'error': 'Invalid submission.'}, status=400)
    error = required(data, ['fullName', 'email', 'phone', 'tourName'])
    if error: return JsonResponse({'error': error}, status=400)
    try: c = customer(data)
    except ValidationError: return JsonResponse({'error': 'Please enter a valid email address.'}, status=400)
    duplicate = duplicate_booking('tour', c, data)
    if duplicate: return JsonResponse({'message': 'Booking already submitted.', 'reference': duplicate.reference, 'booking': serialize_booking(duplicate, 'tour')}, status=200)
    booking = TourBooking.objects.create(customer=c, tour_name=clean(data.get('tourName'), 255), tour_date=as_date(data.get('tourDate')), adults=as_int(data.get('adults'), 1, 1), children=as_int(data.get('children'), 0, 0), infants=as_int(data.get('infants'), 0, 0), hotel_or_pickup=clean(data.get('hotelOrPickup') or data.get('pickup'), 255), preferred_pickup_time=clean(data.get('preferredPickupTime'), 40), total_price=as_decimal(data.get('totalPrice')), payment_method=clean(data.get('paymentMethod'), 80), special_requests=clean(data.get('specialRequests'), 2000), idempotency_key=clean(data.get('idempotencyKey'), 96))
    BookingStatusHistory.objects.create(booking_type='tour', booking_reference=booking.reference, new_status=booking.booking_status)
    notify(booking, 'tour')
    return JsonResponse({'message': 'Booking submitted successfully.', 'reference': booking.reference, 'booking': serialize_booking(booking, 'tour')}, status=201)

@csrf_exempt
def create_transfer_booking(request):
    if request.method != 'POST': return JsonResponse({'error': 'Method not allowed.'}, status=405)
    if limited(request, 'transfer-booking'): return JsonResponse({'error': 'Too many booking attempts. Please try again later.'}, status=429)
    data = body(request)
    if data is None or clean(data.get('website')): return JsonResponse({'error': 'Invalid submission.'}, status=400)
    error = required(data, ['fullName', 'email', 'phone', 'pickupLocation', 'destination'])
    if error: return JsonResponse({'error': error}, status=400)
    try: c = customer(data)
    except ValidationError: return JsonResponse({'error': 'Please enter a valid email address.'}, status=400)
    duplicate = duplicate_booking('transfer', c, data)
    if duplicate: return JsonResponse({'message': 'Booking already submitted.', 'reference': duplicate.reference, 'booking': serialize_booking(duplicate, 'transfer')}, status=200)
    booking = TransferBooking.objects.create(customer=c, transfer_type=clean(data.get('transferType'), 120), pickup_location=clean(data.get('pickupLocation'), 255), destination=clean(data.get('destination'), 255), travel_date=as_date(data.get('travelDate')), travel_time=clean(data.get('travelTime'), 40), flight_number=clean(data.get('flightNumber'), 80), passengers=as_int(data.get('passengers'), 1, 1), bags=as_int(data.get('bags'), 0, 0), vehicle_type=clean(data.get('vehicleType'), 120), total_price=as_decimal(data.get('totalPrice')), special_requests=clean(data.get('specialRequests'), 2000), idempotency_key=clean(data.get('idempotencyKey'), 96))
    BookingStatusHistory.objects.create(booking_type='transfer', booking_reference=booking.reference, new_status=booking.booking_status)
    notify(booking, 'transfer')
    return JsonResponse({'message': 'Booking submitted successfully.', 'reference': booking.reference, 'booking': serialize_booking(booking, 'transfer')}, status=201)

def csrf_token(request):
    return JsonResponse({'csrfToken': get_token(request)})

@csrf_protect
def admin_login(request):
    if request.method != 'POST': return JsonResponse({'error': 'Method not allowed.'}, status=405)
    if limited(request, 'admin-login', 6, 600): return JsonResponse({'error': 'Too many login attempts. Please wait and try again.'}, status=429)
    data = body(request) or {}
    identifier = clean(data.get('username'), 150)
    password = str(data.get('password') or '')
    username = identifier
    if '@' in identifier:
        from django.contrib.auth import get_user_model
        match = get_user_model().objects.filter(email__iexact=identifier, is_superuser=True).first()
        if match:
            username = match.username
    user = authenticate(request, username=username, password=password)
    if not user or not user.is_superuser: return JsonResponse({'error': 'Invalid admin credentials.'}, status=400)
    login(request, user); return JsonResponse({'message': 'Logged in.', 'user': {'username': user.username, 'email': user.email}})

@admin_required
def admin_logout(request):
    if request.method != 'POST': return JsonResponse({'error': 'Method not allowed.'}, status=405)
    logout(request); return JsonResponse({'message': 'Logged out.'})

@admin_required
def admin_profile(request):
    return JsonResponse({'username': request.user.username, 'email': request.user.email, 'isAdmin': request.user.is_superuser})

def qs(kind):
    if kind == 'tour': return TourBooking.objects.select_related('customer').all()
    if kind == 'transfer': return TransferBooking.objects.select_related('customer').all()
    return None

def filters(queryset, kind, request):
    q = clean(request.GET.get('q'), 120)
    status = clean(request.GET.get('status'), 24)
    payment = clean(request.GET.get('paymentStatus'), 24)
    sort = clean(request.GET.get('sort'), 24)
    date_filter = clean(request.GET.get('dateFilter'), 24)
    date_from = as_date(request.GET.get('dateFrom'))
    date_to = as_date(request.GET.get('dateTo'))
    today = timezone.localdate()
    travel_field = 'tour_date' if kind == 'tour' else 'travel_date'

    if q:
        common = (
            Q(reference__icontains=q) |
            Q(customer__full_name__icontains=q) |
            Q(customer__email__icontains=q) |
            Q(customer__phone__icontains=q) |
            Q(customer__whatsapp__icontains=q)
        )
        if kind == 'tour':
            common |= Q(tour_name__icontains=q) | Q(hotel_or_pickup__icontains=q)
        else:
            common |= Q(transfer_type__icontains=q) | Q(pickup_location__icontains=q) | Q(destination__icontains=q) | Q(flight_number__icontains=q)
        queryset = queryset.filter(common)
    if status in STATUSES:
        queryset = queryset.filter(booking_status=status)
    if payment in PAYMENTS:
        queryset = queryset.filter(payment_status=payment)
    if date_filter == 'today':
        queryset = queryset.filter(created_at__date=today)
    elif date_filter == 'week':
        queryset = queryset.filter(created_at__date__gte=today - timezone.timedelta(days=today.weekday()))
    elif date_filter == 'month':
        queryset = queryset.filter(created_at__date__gte=today.replace(day=1))
    if date_from:
        queryset = queryset.filter(**{f'{travel_field}__gte': date_from})
    if date_to:
        queryset = queryset.filter(**{f'{travel_field}__lte': date_to})

    sort_map = {
        'oldest': 'created_at',
        'price': '-total_price',
        'lowestPrice': 'total_price',
        'travelDate': travel_field,
        'customer': 'customer__full_name',
        'newest': '-created_at',
    }
    return queryset.order_by(sort_map.get(sort, '-created_at'))

@admin_required
def admin_bookings(request, type=None):
    kind = clean(type or request.GET.get('type'), 16); payload = []
    for item_type in ([kind] if kind in {'tour', 'transfer'} else ['tour', 'transfer']):
        payload.extend(serialize_booking(item, item_type) for item in filters(qs(item_type), item_type, request)[:500])
    payload.sort(key=lambda item: item['createdAt'], reverse=True)
    return JsonResponse({'results': payload})

@admin_required
def admin_booking_detail(request, booking_type, reference):
    booking = qs(booking_type).filter(reference=reference).first() if qs(booking_type) is not None else None
    if not booking: return JsonResponse({'error': 'Booking not found.'}, status=404)
    if request.method == 'GET':
        notes = AdminNote.objects.filter(booking_type=booking_type, booking_reference=reference)
        history = BookingStatusHistory.objects.filter(booking_type=booking_type, booking_reference=reference)
        payments = Payment.objects.filter(booking_type=booking_type, booking_reference=reference)
        emails = EmailLog.objects.filter(booking_type=booking_type, booking_reference=reference)
        activities = AdminActivityLog.objects.filter(booking_type=booking_type, booking_reference=reference)
        return JsonResponse({
            'booking': serialize_booking(booking, booking_type),
            'notes': [serialize_note(n) for n in notes],
            'history': [serialize_history(h) for h in history],
            'payments': [serialize_payment(p) for p in payments],
            'emails': [serialize_email_log(e) for e in emails],
            'activities': [serialize_activity(a) for a in activities],
        })
    if request.method == 'DELETE':
        DeletedBookingAudit.objects.create(booking_type=booking_type, booking_reference=reference, snapshot=serialize_booking(booking, booking_type), deleted_by=request.user.username)
        log_activity(request, 'booking_deleted', booking_type, reference, previous_value=serialize_booking(booking, booking_type))
        booking.delete()
        return JsonResponse({'message': 'Booking deleted.'})
    if request.method not in {'PATCH', 'PUT'}: return JsonResponse({'error': 'Method not allowed.'}, status=405)
    data = body(request) or {}; old = booking.booking_status; c = booking.customer
    for attr, key, limit in [('full_name', 'fullName', 160), ('email', 'email', 254), ('phone', 'phone', 40), ('whatsapp', 'whatsapp', 40), ('country', 'country', 80)]:
        if key in data: setattr(c, attr, clean(data.get(key), limit))
    c.save()
    if data.get('bookingStatus') in STATUSES: booking.booking_status = data['bookingStatus']
    old_payment = booking.payment_status
    if data.get('paymentStatus') in PAYMENTS: booking.payment_status = data['paymentStatus']
    if 'adminNotes' in data:
        booking.admin_notes = clean(data.get('adminNotes'), 4000); AdminNote.objects.create(booking_type=booking_type, booking_reference=reference, note=booking.admin_notes, created_by=request.user.username)
    if 'specialRequests' in data: booking.special_requests = clean(data.get('specialRequests'), 2000)
    booking.save()
    if booking.booking_status != old:
        BookingStatusHistory.objects.create(booking_type=booking_type, booking_reference=reference, old_status=old, new_status=booking.booking_status, changed_by=request.user.username)
        log_activity(request, 'booking_status_changed', booking_type, reference, old, booking.booking_status)
        if booking.booking_status in {'approved', 'confirmed', 'cancelled', 'completed'}: mail(f'Booking {booking.booking_status.title()} - {booking.reference}', message(booking, booking_type, f'Your booking has been {booking.booking_status}.'), [booking.customer.email], booking_type, booking.reference)
    payment_fields = {'amountPaid', 'balanceDue', 'paymentMethod', 'transactionReference', 'paymentDate', 'paymentNotes'}
    if booking.payment_status != old_payment or payment_fields.intersection(data.keys()):
        Payment.objects.create(
            booking_type=booking_type,
            booking_reference=reference,
            amount_paid=as_decimal(data.get('amountPaid')),
            balance_due=as_decimal(data.get('balanceDue')),
            payment_method=clean(data.get('paymentMethod'), 80),
            transaction_reference=clean(data.get('transactionReference'), 120),
            payment_date=as_date(data.get('paymentDate')),
            notes=clean(data.get('paymentNotes'), 2000),
        )
        log_activity(request, 'payment_updated', booking_type, reference, old_payment, booking.payment_status)
    return JsonResponse({'booking': serialize_booking(booking, booking_type)})
@admin_required
def resend_booking_email(request, booking_type, reference):
    if request.method != 'POST': return JsonResponse({'error': 'Method not allowed.'}, status=405)
    booking = qs(booking_type).filter(reference=reference).first() if qs(booking_type) is not None else None
    if not booking: return JsonResponse({'error': 'Booking not found.'}, status=404)
    error = mail(f'Booking Confirmation - {booking.reference}', message(booking, booking_type, 'Your booking confirmation details are below.'), [booking.customer.email], booking_type, booking.reference)
    if error:
        booking.email_error = error; booking.save(update_fields=['email_error', 'updated_at'])
        return JsonResponse({'error': 'Email could not be sent, but the booking remains saved.', 'detail': error}, status=502)
    return JsonResponse({'message': 'Confirmation email resent.'})

@admin_required
def admin_notifications(request):
    if request.method == 'GET':
        items = AdminNotification.objects.all()[:100]
        return JsonResponse({'unreadCount': AdminNotification.objects.filter(is_read=False).count(), 'results': [serialize_notification(item) for item in items]})
    if request.method == 'POST':
        data = body(request) or {}
        if data.get('all'): AdminNotification.objects.update(is_read=True)
        elif data.get('id'): AdminNotification.objects.filter(id=data.get('id')).update(is_read=True)
        return JsonResponse({'message': 'Notifications updated.', 'unreadCount': AdminNotification.objects.filter(is_read=False).count()})
    return JsonResponse({'error': 'Method not allowed.'}, status=405)

@admin_required
def dashboard_stats(request):
    today = timezone.localdate(); month = today.replace(day=1)
    tours = TourBooking.objects.select_related('customer').all(); transfers = TransferBooking.objects.select_related('customer').all(); bookings = list(tours) + list(transfers)
    counts = {status: 0 for status in STATUSES}
    for booking in bookings: counts[booking.booking_status] = counts.get(booking.booking_status, 0) + 1
    recent = sorted([serialize_booking(i, 'tour') for i in tours[:10]] + [serialize_booking(i, 'transfer') for i in transfers[:10]], key=lambda i: i['createdAt'], reverse=True)[:10]
    week_start = today - timezone.timedelta(days=today.weekday())
    upcoming_tours = tours.filter(tour_date__gte=today).count()
    upcoming_transfers = transfers.filter(travel_date__gte=today).count()
    return JsonResponse({'totalBookings': len(bookings), 'newBookings': counts.get('new', 0), 'pendingBookings': counts.get('pending', 0), 'approvedBookings': counts.get('approved', 0), 'confirmedBookings': counts.get('confirmed', 0), 'completedBookings': counts.get('completed', 0), 'cancelledBookings': counts.get('cancelled', 0), 'paidBookings': tours.filter(payment_status='paid').count() + transfers.filter(payment_status='paid').count(), 'unpaidBookings': tours.filter(payment_status='unpaid').count() + transfers.filter(payment_status='unpaid').count(), 'todayBookings': tours.filter(created_at__date=today).count() + transfers.filter(created_at__date=today).count(), 'weekBookings': tours.filter(created_at__date__gte=week_start).count() + transfers.filter(created_at__date__gte=week_start).count(), 'monthBookings': tours.filter(created_at__date__gte=month).count() + transfers.filter(created_at__date__gte=month).count(), 'upcomingBookings': upcoming_tours + upcoming_transfers, 'tourBookings': tours.count(), 'transferBookings': transfers.count(), 'unreadNotifications': AdminNotification.objects.filter(is_read=False).count(), 'recentActivity': recent, 'recentAdminActivity': [serialize_activity(item) for item in AdminActivityLog.objects.all()[:10]], 'upcomingTours': [serialize_booking(item, 'tour') for item in tours.filter(tour_date__gte=today)[:10]], 'upcomingTransfers': [serialize_booking(item, 'transfer') for item in transfers.filter(travel_date__gte=today)[:10]], 'chart': [{'label': k.title().replace('_', ' '), 'value': v} for k, v in counts.items()], 'typeChart': [{'label': 'Tours', 'value': tours.count()}, {'label': 'Transfers', 'value': transfers.count()}]})

@admin_required
def export_bookings(request):
    kind = clean(request.GET.get('type'), 16); rows = []
    for item_type in ([kind] if kind in {'tour', 'transfer'} else ['tour', 'transfer']): rows.extend(serialize_booking(item, item_type) for item in filters(qs(item_type), item_type, request))
    output = StringIO(); writer = csv.writer(output)
    writer.writerow(['reference', 'type', 'customer', 'email', 'phone', 'status', 'payment_status', 'total_price', 'created_at'])
    for row in rows: writer.writerow([row['reference'], row['type'], row['customer']['fullName'], row['customer']['email'], row['customer']['phone'], row['bookingStatus'], row['paymentStatus'], row['totalPrice'], row['createdAt']])
    response = HttpResponse(output.getvalue(), content_type='text/csv'); response['Content-Disposition'] = 'attachment; filename="bookings.csv"'
    return response
@admin_required
def admin_customers(request, customer_id=None):
    if customer_id:
        customer_obj = Customer.objects.filter(id=customer_id).first()
        if not customer_obj: return JsonResponse({'error': 'Customer not found.'}, status=404)
        tour_bookings = [serialize_booking(item, 'tour') for item in customer_obj.tour_bookings.all()]
        transfer_bookings = [serialize_booking(item, 'transfer') for item in customer_obj.transfer_bookings.all()]
        total_spent = sum(Decimal(str(item['totalPrice'] or 0)) for item in tour_bookings + transfer_bookings)
        return JsonResponse({'customer': serialize_customer(customer_obj), 'bookings': sorted(tour_bookings + transfer_bookings, key=lambda item: item['createdAt'], reverse=True), 'totalSpent': float(total_spent)})
    rows = []
    for customer_obj in Customer.objects.all():
        tour_count = customer_obj.tour_bookings.count()
        transfer_count = customer_obj.transfer_bookings.count()
        tour_total = customer_obj.tour_bookings.aggregate(total=Sum('total_price'))['total'] or Decimal('0')
        transfer_total = customer_obj.transfer_bookings.aggregate(total=Sum('total_price'))['total'] or Decimal('0')
        last_tour = customer_obj.tour_bookings.order_by('-created_at').first()
        last_transfer = customer_obj.transfer_bookings.order_by('-created_at').first()
        last_dates = [item.created_at for item in [last_tour, last_transfer] if item]
        data = serialize_customer(customer_obj)
        data.update({'totalBookings': tour_count + transfer_count, 'totalSpent': float(tour_total + transfer_total), 'lastBookingDate': max(last_dates).isoformat() if last_dates else ''})
        rows.append(data)
    return JsonResponse({'results': rows})

@admin_required
def reports(request):
    tours = TourBooking.objects.select_related('customer').all()
    transfers = TransferBooking.objects.select_related('customer').all()
    paid_total = (tours.filter(payment_status='paid').aggregate(total=Sum('total_price'))['total'] or Decimal('0')) + (transfers.filter(payment_status='paid').aggregate(total=Sum('total_price'))['total'] or Decimal('0'))
    unpaid_total = (tours.exclude(payment_status='paid').aggregate(total=Sum('total_price'))['total'] or Decimal('0')) + (transfers.exclude(payment_status='paid').aggregate(total=Sum('total_price'))['total'] or Decimal('0'))
    most_booked = list(tours.values('tour_name').annotate(count=Count('id')).order_by('-count')[:10])
    pickup_locations = list(tours.values('hotel_or_pickup').annotate(count=Count('id')).order_by('-count')[:10]) + list(transfers.values('pickup_location').annotate(count=Count('id')).order_by('-count')[:10])
    active_customers = []
    for c in Customer.objects.all():
        total = c.tour_bookings.count() + c.transfer_bookings.count()
        if total: active_customers.append({'name': c.full_name, 'email': c.email, 'totalBookings': total})
    active_customers.sort(key=lambda item: item['totalBookings'], reverse=True)
    return JsonResponse({'totalBookings': tours.count() + transfers.count(), 'tourBookings': tours.count(), 'transferBookings': transfers.count(), 'approvedBookings': tours.filter(booking_status='approved').count() + transfers.filter(booking_status='approved').count(), 'pendingBookings': tours.filter(booking_status='pending').count() + transfers.filter(booking_status='pending').count(), 'cancelledBookings': tours.filter(booking_status='cancelled').count() + transfers.filter(booking_status='cancelled').count(), 'completedBookings': tours.filter(booking_status='completed').count() + transfers.filter(booking_status='completed').count(), 'totalPaidAmount': float(paid_total), 'totalUnpaidAmount': float(unpaid_total), 'mostBookedTours': most_booked, 'pickupLocations': pickup_locations, 'mostActiveCustomers': active_customers[:10]})

@admin_required
def admin_settings(request):
    setting = WebsiteSetting.objects.first() or WebsiteSetting.objects.create()
    if request.method == 'GET': return JsonResponse({'settings': serialize_setting(setting)})
    if request.method not in {'PATCH', 'PUT'}: return JsonResponse({'error': 'Method not allowed.'}, status=405)
    data = body(request) or {}
    mapping = {'companyName': 'company_name', 'companyEmail': 'company_email', 'companyPhone': 'company_phone', 'whatsapp': 'whatsapp', 'adminNotificationEmail': 'admin_notification_email', 'currency': 'currency', 'timeZone': 'time_zone', 'bookingReferencePrefix': 'booking_reference_prefix'}
    for key, attr in mapping.items():
        if key in data: setattr(setting, attr, clean(data.get(key), 160))
    for key, attr in {'enableAdminEmailNotifications': 'enable_admin_email_notifications', 'enableCustomerConfirmationEmails': 'enable_customer_confirmation_emails'}.items():
        if key in data: setattr(setting, attr, bool(data.get(key)))
    setting.save()
    log_activity(request, 'settings_updated', new_value=serialize_setting(setting))
    return JsonResponse({'settings': serialize_setting(setting)})

@admin_required
def change_password(request):
    if request.method != 'POST': return JsonResponse({'error': 'Method not allowed.'}, status=405)
    data = body(request) or {}
    current = str(data.get('currentPassword') or '')
    new_password = str(data.get('newPassword') or '')
    if not request.user.check_password(current): return JsonResponse({'error': 'Current password is incorrect.'}, status=400)
    if len(new_password) < 8: return JsonResponse({'error': 'New password must be at least 8 characters.'}, status=400)
    request.user.set_password(new_password)
    request.user.save()
    update_session_auth_hash(request, request.user)
    log_activity(request, 'password_changed')
    return JsonResponse({'message': 'Password changed.'})

@admin_required
def notification_detail(request, notification_id):
    notification = AdminNotification.objects.filter(id=notification_id).first()
    if not notification: return JsonResponse({'error': 'Notification not found.'}, status=404)
    if request.method == 'PATCH':
        notification.is_read = True
        notification.save(update_fields=['is_read'])
        return JsonResponse({'notification': serialize_notification(notification)})
    if request.method == 'DELETE':
        notification.delete()
        return JsonResponse({'message': 'Notification deleted.'})
    return JsonResponse({'notification': serialize_notification(notification)})
