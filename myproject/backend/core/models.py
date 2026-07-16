from decimal import Decimal
import uuid

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Tour(models.Model):
    reference = models.CharField(max_length=64, unique=True)
    title = models.CharField(max_length=255)
    summary = models.TextField(blank=True)
    description = models.TextField(blank=True)
    duration = models.CharField(max_length=64, blank=True)
    category = models.CharField(max_length=64, blank=True)
    tour_type = models.CharField(max_length=32, blank=True)
    origin = models.CharField(max_length=64, blank=True)
    max_guests = models.CharField(max_length=32, blank=True)
    reviews = models.CharField(max_length=64, blank=True)
    rating = models.CharField(max_length=8, blank=True)
    price_display = models.CharField(max_length=64, blank=True)
    price_currency = models.CharField(max_length=4, blank=True, default='USD')
    price_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    child_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    detail_url = models.URLField(blank=True)
    image_url = models.URLField(blank=True)
    tags = models.JSONField(blank=True, default=list)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


class Customer(models.Model):
    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=40)
    whatsapp = models.CharField(max_length=40, blank=True)
    country = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['full_name']
        indexes = [models.Index(fields=['email']), models.Index(fields=['phone'])]

    def __str__(self):
        return f'{self.full_name} ({self.email})'


class BookingBase(models.Model):
    STATUS_NEW = 'new'
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_COMPLETED = 'completed'
    BOOKING_STATUSES = [
        (STATUS_NEW, 'New'),
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_COMPLETED, 'Completed'),
    ]
    PAYMENT_UNPAID = 'unpaid'
    PAYMENT_PARTIAL = 'partially_paid'
    PAYMENT_PAID = 'paid'
    PAYMENT_REFUNDED = 'refunded'
    PAYMENT_STATUSES = [(PAYMENT_UNPAID, 'Unpaid'), (PAYMENT_PARTIAL, 'Partially Paid'), (PAYMENT_PAID, 'Paid'), (PAYMENT_REFUNDED, 'Refunded')]

    reference = models.CharField(max_length=32, unique=True, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='%(class)ss')
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00'))])
    payment_status = models.CharField(max_length=16, choices=PAYMENT_STATUSES, default=PAYMENT_UNPAID)
    booking_status = models.CharField(max_length=16, choices=BOOKING_STATUSES, default=STATUS_NEW)
    special_requests = models.TextField(blank=True)
    admin_notes = models.TextField(blank=True)
    email_error = models.TextField(blank=True)
    idempotency_key = models.CharField(max_length=96, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = self.generate_reference()
        super().save(*args, **kwargs)

    @classmethod
    def generate_reference(cls):
        prefix = getattr(cls, 'REFERENCE_PREFIX', 'ZAN-BOOKING')
        year = timezone.now().year
        count = cls.objects.filter(created_at__year=year).count() + 1
        while True:
            reference = f'{prefix}-{year}-{count:04d}'
            if not cls.objects.filter(reference=reference).exists():
                return reference
            count += 1


class TourBooking(BookingBase):
    REFERENCE_PREFIX = 'ZAN-TOUR'
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='tour_bookings')
    tour_name = models.CharField(max_length=255)
    tour_date = models.DateField(null=True, blank=True)
    adults = models.PositiveIntegerField(default=1)
    children = models.PositiveIntegerField(default=0)
    infants = models.PositiveIntegerField(default=0)
    hotel_or_pickup = models.CharField(max_length=255, blank=True)
    preferred_pickup_time = models.CharField(max_length=40, blank=True)
    payment_method = models.CharField(max_length=80, blank=True)

    class Meta(BookingBase.Meta):
        indexes = [models.Index(fields=['reference']), models.Index(fields=['tour_name']), models.Index(fields=['tour_date']), models.Index(fields=['booking_status'])]

    def __str__(self):
        return f'{self.reference} - {self.tour_name}'


class TransferBooking(BookingBase):
    REFERENCE_PREFIX = 'ZAN-TRANSFER'
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='transfer_bookings')
    transfer_type = models.CharField(max_length=120, blank=True)
    pickup_location = models.CharField(max_length=255)
    destination = models.CharField(max_length=255)
    travel_date = models.DateField(null=True, blank=True)
    travel_time = models.CharField(max_length=40, blank=True)
    flight_number = models.CharField(max_length=80, blank=True)
    passengers = models.PositiveIntegerField(default=1)
    bags = models.PositiveIntegerField(default=0)
    vehicle_type = models.CharField(max_length=120, blank=True)

    class Meta(BookingBase.Meta):
        indexes = [models.Index(fields=['reference']), models.Index(fields=['travel_date']), models.Index(fields=['booking_status'])]

    def __str__(self):
        return f'{self.reference} - {self.pickup_location} to {self.destination}'


class AdminNotification(models.Model):
    BOOKING_TOUR = 'tour'
    BOOKING_TRANSFER = 'transfer'
    booking_type = models.CharField(max_length=16, choices=[(BOOKING_TOUR, 'Tour'), (BOOKING_TRANSFER, 'Transfer')])
    booking_reference = models.CharField(max_length=24)
    title = models.CharField(max_length=160)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['is_read']), models.Index(fields=['booking_reference'])]

    def __str__(self):
        return self.title


class AdminNote(models.Model):
    booking_type = models.CharField(max_length=16, choices=[('tour', 'Tour'), ('transfer', 'Transfer')])
    booking_reference = models.CharField(max_length=24)
    note = models.TextField()
    created_by = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class BookingStatusHistory(models.Model):
    booking_type = models.CharField(max_length=16, choices=[('tour', 'Tour'), ('transfer', 'Transfer')])
    booking_reference = models.CharField(max_length=24)
    old_status = models.CharField(max_length=24, blank=True)
    new_status = models.CharField(max_length=24)
    changed_by = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

class Payment(models.Model):
    booking_type = models.CharField(max_length=16, choices=[('tour', 'Tour'), ('transfer', 'Transfer')])
    booking_reference = models.CharField(max_length=32, db_index=True)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00'))])
    balance_due = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00'))])
    payment_method = models.CharField(max_length=80, blank=True)
    transaction_reference = models.CharField(max_length=120, blank=True)
    payment_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class EmailLog(models.Model):
    booking_type = models.CharField(max_length=16, choices=[('tour', 'Tour'), ('transfer', 'Transfer')], blank=True)
    booking_reference = models.CharField(max_length=32, blank=True, db_index=True)
    recipient = models.EmailField()
    subject = models.CharField(max_length=255)
    status = models.CharField(max_length=24, default='sent')
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class AdminActivityLog(models.Model):
    action = models.CharField(max_length=120)
    booking_type = models.CharField(max_length=16, blank=True)
    booking_reference = models.CharField(max_length=32, blank=True, db_index=True)
    previous_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    admin_username = models.CharField(max_length=150, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class DeletedBookingAudit(models.Model):
    booking_type = models.CharField(max_length=16)
    booking_reference = models.CharField(max_length=32, db_index=True)
    snapshot = models.JSONField(default=dict)
    deleted_by = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class WebsiteSetting(models.Model):
    company_name = models.CharField(max_length=160, default='Zanzibar Utalii')
    company_email = models.EmailField(default='info@zanzibarutalii.com')
    company_phone = models.CharField(max_length=40, blank=True)
    whatsapp = models.CharField(max_length=40, blank=True)
    admin_notification_email = models.EmailField(default='aliyusufabass@gmail.com')
    currency = models.CharField(max_length=8, default='USD')
    time_zone = models.CharField(max_length=80, default='Africa/Nairobi')
    booking_reference_prefix = models.CharField(max_length=32, default='ZAN')
    enable_admin_email_notifications = models.BooleanField(default=True)
    enable_customer_confirmation_emails = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.company_name