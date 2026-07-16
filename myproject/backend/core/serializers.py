from decimal import Decimal
from django.forms.models import model_to_dict

from .models import Customer, TourBooking, TransferBooking, AdminNotification, AdminNote, BookingStatusHistory, Payment, EmailLog, AdminActivityLog, WebsiteSetting

DEFAULT_FIELDS = [
    'id', 'reference', 'title', 'summary', 'description', 'duration', 'category', 'tour_type',
    'origin', 'max_guests', 'reviews', 'rating', 'price_display', 'price_currency', 'price_amount',
    'child_price', 'detail_url', 'image_url', 'tags', 'is_active', 'created_at', 'updated_at',
]


def _normalize_decimal(value):
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    return value


def serialize_tour(tour):
    data = model_to_dict(tour, fields=DEFAULT_FIELDS)
    data['price_amount'] = _normalize_decimal(data['price_amount'])
    data['child_price'] = _normalize_decimal(data['child_price'])
    data['tags'] = data.get('tags') or []
    return data


def serialize_tours(queryset):
    return [serialize_tour(tour) for tour in queryset]


def serialize_customer(customer):
    return {
        'id': customer.id,
        'fullName': customer.full_name,
        'email': customer.email,
        'phone': customer.phone,
        'whatsapp': customer.whatsapp,
        'country': customer.country,
        'createdAt': customer.created_at.isoformat(),
    }


def _base_booking_data(booking, booking_type):
    return {
        'id': booking.id,
        'type': booking_type,
        'reference': booking.reference,
        'customer': serialize_customer(booking.customer),
        'totalPrice': _normalize_decimal(booking.total_price),
        'paymentStatus': booking.payment_status,
        'bookingStatus': booking.booking_status,
        'specialRequests': booking.special_requests,
        'adminNotes': booking.admin_notes,
        'emailError': booking.email_error,
        'createdAt': booking.created_at.isoformat(),
        'updatedAt': booking.updated_at.isoformat(),
    }


def serialize_tour_booking(booking):
    data = _base_booking_data(booking, 'tour')
    data.update({
        'tourName': booking.tour_name,
        'tourDate': booking.tour_date.isoformat() if booking.tour_date else '',
        'adults': booking.adults,
        'children': booking.children,
        'infants': booking.infants,
        'hotelOrPickup': booking.hotel_or_pickup,
        'preferredPickupTime': booking.preferred_pickup_time,
        'paymentMethod': booking.payment_method,
    })
    return data


def serialize_transfer_booking(booking):
    data = _base_booking_data(booking, 'transfer')
    data.update({
        'transferType': booking.transfer_type,
        'pickupLocation': booking.pickup_location,
        'destination': booking.destination,
        'travelDate': booking.travel_date.isoformat() if booking.travel_date else '',
        'travelTime': booking.travel_time,
        'flightNumber': booking.flight_number,
        'passengers': booking.passengers,
        'bags': booking.bags,
        'vehicleType': booking.vehicle_type,
    })
    return data


def serialize_booking(booking, booking_type):
    if booking_type == 'tour':
        return serialize_tour_booking(booking)
    return serialize_transfer_booking(booking)


def serialize_notification(notification):
    return {
        'id': notification.id,
        'bookingType': notification.booking_type,
        'bookingReference': notification.booking_reference,
        'title': notification.title,
        'message': notification.message,
        'isRead': notification.is_read,
        'createdAt': notification.created_at.isoformat(),
    }


def serialize_note(note):
    return {
        'id': note.id,
        'bookingType': note.booking_type,
        'bookingReference': note.booking_reference,
        'note': note.note,
        'createdBy': note.created_by,
        'createdAt': note.created_at.isoformat(),
    }


def serialize_history(item):
    return {
        'id': item.id,
        'bookingType': item.booking_type,
        'bookingReference': item.booking_reference,
        'oldStatus': item.old_status,
        'newStatus': item.new_status,
        'changedBy': item.changed_by,
        'createdAt': item.created_at.isoformat(),
    }

def serialize_payment(payment):
    return {
        'id': payment.id,
        'bookingType': payment.booking_type,
        'bookingReference': payment.booking_reference,
        'amountPaid': _normalize_decimal(payment.amount_paid),
        'balanceDue': _normalize_decimal(payment.balance_due),
        'paymentMethod': payment.payment_method,
        'transactionReference': payment.transaction_reference,
        'paymentDate': payment.payment_date.isoformat() if payment.payment_date else '',
        'notes': payment.notes,
        'createdAt': payment.created_at.isoformat(),
    }


def serialize_email_log(item):
    return {
        'id': item.id,
        'bookingType': item.booking_type,
        'bookingReference': item.booking_reference,
        'recipient': item.recipient,
        'subject': item.subject,
        'status': item.status,
        'errorMessage': item.error_message,
        'createdAt': item.created_at.isoformat(),
    }


def serialize_activity(item):
    return {
        'id': item.id,
        'action': item.action,
        'bookingType': item.booking_type,
        'bookingReference': item.booking_reference,
        'previousValue': item.previous_value,
        'newValue': item.new_value,
        'adminUsername': item.admin_username,
        'createdAt': item.created_at.isoformat(),
    }


def serialize_setting(setting):
    return {
        'companyName': setting.company_name,
        'companyEmail': setting.company_email,
        'companyPhone': setting.company_phone,
        'whatsapp': setting.whatsapp,
        'adminNotificationEmail': setting.admin_notification_email,
        'currency': setting.currency,
        'timeZone': setting.time_zone,
        'bookingReferencePrefix': setting.booking_reference_prefix,
        'enableAdminEmailNotifications': setting.enable_admin_email_notifications,
        'enableCustomerConfirmationEmails': setting.enable_customer_confirmation_emails,
    }