from django.contrib import admin

from .models import AdminActivityLog, AdminNote, AdminNotification, BookingStatusHistory, Customer, DeletedBookingAudit, EmailLog, Payment, Tour, TourBooking, TransferBooking, WebsiteSetting


@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
    list_display = ('reference', 'title', 'category', 'tour_type', 'is_active')
    search_fields = ('reference', 'title', 'tags')
    list_filter = ('category', 'tour_type', 'is_active')


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone', 'country', 'created_at')
    search_fields = ('full_name', 'email', 'phone')


@admin.register(TourBooking)
class TourBookingAdmin(admin.ModelAdmin):
    list_display = ('reference', 'tour_name', 'customer', 'booking_status', 'payment_status', 'tour_date', 'created_at')
    search_fields = ('reference', 'tour_name', 'customer__full_name', 'customer__email', 'customer__phone', 'hotel_or_pickup')
    list_filter = ('booking_status', 'payment_status', 'tour_date', 'created_at')


@admin.register(TransferBooking)
class TransferBookingAdmin(admin.ModelAdmin):
    list_display = ('reference', 'customer', 'pickup_location', 'destination', 'booking_status', 'payment_status', 'travel_date', 'created_at')
    search_fields = ('reference', 'customer__full_name', 'customer__email', 'customer__phone', 'pickup_location', 'destination')
    list_filter = ('booking_status', 'payment_status', 'travel_date', 'created_at')


admin.site.register(AdminNotification)
admin.site.register(AdminNote)
admin.site.register(BookingStatusHistory)
admin.site.register(Payment)
admin.site.register(EmailLog)
admin.site.register(AdminActivityLog)
admin.site.register(DeletedBookingAudit)
admin.site.register(WebsiteSetting)