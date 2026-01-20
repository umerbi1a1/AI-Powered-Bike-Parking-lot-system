from django.urls import path
from .views import *
from django.contrib.auth.views import LogoutView
from django.contrib.auth import views as auth_views
urlpatterns = [
    # User URLs

    path('signup/', signup_view, name='signup'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('guest-login/', guest_login_view, name='guest_login'),

    path('', home, name='home'),
    path('book/', book_slot, name='book_slot'),
    path('booking/confirmation/<int:booking_id>/', booking_confirmation, name='booking_confirmation'),
    path('profile/', profile, name='profile'),
    path('my-bookings/', my_bookings, name='my_bookings'),
    path('booking/cancel/<int:booking_id>/', cancel_booking, name='cancel_booking'),

    path('check-slots/', check_slots, name='check_slots'),
    path('api/check-availability/', check_availability, name='check_availability'),
    path('dashboard/parking-logs/', parking_logs, name='parking_logs'),
    path('dashboard/login/', dashboard_login, name='dashboard_login'),
    path('dashboard/manual-entry/', admin_manual_entry, name='admin_manual_entry'),    # Admin/Staff URLs
    path('dashboard/', admin_dashboard, name='admin_dashboard'),
    path('dashboard/ticket-history/', ticket_history, name='ticket_history'),    
    path('dashboard/logout/', custom_logout, name='dashboard_logout'),
    path('dashboard/bookings/', booking_history, name='booking_history'),
    path('dashboard/settings/', settings_view, name='settings'),
    path('admin/password_change/', auth_views.PasswordChangeView.as_view(), name='password_change'),
    path('admin/password_change/done/', auth_views.PasswordChangeDoneView.as_view(), name='password_change_done'),
    path("camera_feed/", camera_feed, name="camera_feed"),
    path("get_detected_slot/", get_detected_slot, name="get_detected_slot"),
    path('api/parking-metrics/', get_parking_metrics, name='get_parking_metrics'),
    # path('dashboard/bookings/<int:pk>/cancel/', cancel_booking, name='cancel_booking'),
    path('dashboard/create/', create_booking, name='create_booking'),


]