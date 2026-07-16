from django.urls import path

from .views import TourDetailView, TourListView
from . import booking_views

urlpatterns = [
    path('tours/', TourListView.as_view(), name='tour-list'),
    path('tours/<str:identifier>/', TourDetailView.as_view(), name='tour-detail'),
    path('csrf/', booking_views.csrf_token, name='csrf-token'),
    path('bookings/tours/', booking_views.create_tour_booking, name='create-tour-booking'),
    path('bookings/transfers/', booking_views.create_transfer_booking, name='create-transfer-booking'),
    path('admin/login/', booking_views.admin_login, name='admin-login'),
    path('admin/logout/', booking_views.admin_logout, name='admin-logout'),
    path('admin/profile/', booking_views.admin_profile, name='admin-profile'),
    path('admin/dashboard/', booking_views.dashboard_stats, name='admin-dashboard'),
    path('admin/dashboard/stats/', booking_views.dashboard_stats, name='admin-dashboard-stats'),
    path('admin/bookings/', booking_views.admin_bookings, name='admin-bookings'),
    path('admin/bookings/export/', booking_views.export_bookings, name='admin-bookings-export'),
    path('admin/tour-bookings/', booking_views.admin_bookings, {'type': 'tour'}, name='admin-tour-bookings'),
    path('admin/transfer-bookings/', booking_views.admin_bookings, {'type': 'transfer'}, name='admin-transfer-bookings'),
    path('admin/customers/', booking_views.admin_customers, name='admin-customers'),
    path('admin/customers/<int:customer_id>/', booking_views.admin_customers, name='admin-customer-detail'),
    path('admin/notifications/', booking_views.admin_notifications, name='admin-notifications'),
    path('admin/notifications/<int:notification_id>/', booking_views.notification_detail, name='admin-notification-detail'),
    path('admin/reports/', booking_views.reports, name='admin-reports'),
    path('admin/settings/', booking_views.admin_settings, name='admin-settings'),
    path('admin/change-password/', booking_views.change_password, name='admin-change-password'),
    path('admin/bookings/<str:booking_type>/<str:reference>/resend/', booking_views.resend_booking_email, name='admin-booking-resend'),
    path('admin/bookings/<str:booking_type>/<str:reference>/', booking_views.admin_booking_detail, name='admin-booking-detail'),
]