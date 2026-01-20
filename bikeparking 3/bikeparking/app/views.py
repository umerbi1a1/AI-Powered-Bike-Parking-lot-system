from django.shortcuts import render, redirect, get_object_or_404, HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone
from django.urls import reverse 
from datetime import timedelta, datetime
from .models import ParkingSlot, Booking, Ticket, ParkingHistory
from .forms import *
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import StreamingHttpResponse, JsonResponse
from django.contrib.auth.forms import AuthenticationForm
import uuid
from django.views.decorators.http import require_GET
from django.db import transaction, IntegrityError
from django.contrib.auth import authenticate, login, logout
from .models import GuestUser
from django.core.paginator import Paginator
from django.db.models import Q
import csv
import qrcode
from reportlab.pdfgen import canvas
from io import BytesIO
from django.core.files import File
from django.views.decorators.csrf import csrf_exempt
try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None
try:
    import cv2
except ImportError:
    cv2 = None
import os
import tempfile
from channels.generic.websocket import WebsocketConsumer

@login_required
def profile(request):
    now = timezone.now()
    
    # Get user's bookings with status handling
    bookings = Booking.objects.filter(user=request.user).order_by('-booked_at')
    
    # Process expired bookings
    for booking in bookings:
        if (
            booking.status == 'confirmed' and 
            booking.start_time + timedelta(seconds=30) < now and
            not booking.vehicle_arrived
        ):
            booking.status = 'expired'
            booking.slot.is_reserved = False
            booking.slot.save()
            booking.save()
    
    context = {
        'bookings': bookings,
        'now': now,
    }
    return render(request, 'user/profile.html', context)

def staff_required(view_func):
    return user_passes_test(lambda u: u.is_staff)(view_func)

def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)  # Don't save just yet
            user.set_password(form.cleaned_data['password'])  # Hash the password
            user.save()  # Now save the user
            login(request, user)  # Log the user in
            return redirect('home')
        else:
            print(form.errors)  # <-- Add this temporarily to debug
    else:
        form = SignUpForm()
    return render(request, 'user/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'user/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('home')

def guest_login_view(request):
    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key
    GuestUser.objects.get_or_create(session_key=session_key)
    request.session['guest_user'] = True
    return redirect('home')


def generate_guest_id(request):
    """Generate or retrieve a unique guest ID from cookies."""
    guest_id = request.COOKIES.get('guest_id')
    if not guest_id:
        guest_id = str(uuid.uuid4())
    return guest_id

def home(request):
    """Home view for guest and logged-in users, showing available slots."""
    guest_id = generate_guest_id(request)
    available_slots = ParkingSlot.objects.filter(is_occupied=False, is_reserved=False)

    for booking in Booking.objects.filter(status='active'):
        booking.check_status()
    
    # Get all parking slots
    parking_slots = ParkingSlot.objects.all().order_by('slot_number')
    
    

    response = render(request, 'user/home.html', {
        'available_slots': available_slots,
        'guest_id': guest_id,
    })

    # Set guest_id cookie if not already set
    if 'guest_id' not in request.COOKIES:
        response.set_cookie('guest_id', guest_id, max_age=30*24*60*60)  # 30 days

    return response

@csrf_exempt
def book_slot(request):
    if request.method == 'POST':
        response_data = {}
        
        try:
            # Get form data
            vehicle_number = request.POST.get('vehicle_number')
            start_time = request.POST.get('start_time')
            end_time = request.POST.get('end_time')
            duration = request.POST.get('duration')
            guest_email = request.POST.get('guest_email')
            guest_phone = request.POST.get('guest_phone')
            user_id = request.POST.get('user_id')
            
            # Validate data
            errors = {}
            if not vehicle_number:
                errors['vehicle_number'] = ['Vehicle number is required']
                
            # inside book_slot
            if not start_time:
                errors['start_time'] = ['Start time is required']
            else:
                try:
                    # use datetime.strptime (you already imported datetime)
                    start_time = timezone.make_aware(datetime.strptime(start_time, '%Y-%m-%dT%H:%M'))
                    if start_time < timezone.now():
                        errors['start_time'] = ['Start time cannot be in the past']
                except ValueError:
                    errors['start_time'] = ['Invalid start time format']

            if not end_time:
                errors['end_time'] = ['End time is required']
            else:
                try:
                    end_time = timezone.make_aware(datetime.strptime(end_time, '%Y-%m-%dT%H:%M'))
                    if start_time and end_time <= start_time:
                        errors['end_time'] = ['End time must be after start time']
                except ValueError:
                    errors['end_time'] = ['Invalid end time format']

            
            if not request.user.is_authenticated:
                if not guest_email:
                    errors['guest_email'] = ['Email is required for guest bookings']
                if not guest_phone:
                    errors['guest_phone'] = ['Phone number is required for guest bookings']
            
            if errors:
                response_data['success'] = False
                response_data['errors'] = errors
                return JsonResponse(response_data)
            
            # Find available slot
            slot = ParkingSlot.objects.filter(
                is_occupied=False,
                is_reserved=False
            ).first()
            
            if not slot:
                response_data['success'] = False
                response_data['errors'] = {'__all__': ['No available parking slots']}
                return JsonResponse(response_data)
            
            # Create booking
            booking = Booking.objects.create(
                user=request.user if request.user.is_authenticated else None,
                slot=slot,
                vehicle_number=vehicle_number,
                start_time=start_time,
                end_time=end_time,
                guest_email=guest_email,
                guest_phone=guest_phone,
                status='confirmed' if request.user.is_authenticated else 'pending'
            )
            
            # Update slot status
            slot.is_reserved = True
            slot.save()
            
            response_data['success'] = True
            response_data['redirect_url'] = reverse('booking_confirmation', args=[booking.id])
            return JsonResponse(response_data)
            
        except Exception as e:
            response_data['success'] = False
            response_data['errors'] = {'__all__': [str(e)]}
            return JsonResponse(response_data, status=500)
    
    return JsonResponse({'success': False, 'errors': {'__all__': ['Invalid request method']}}, status=400)

@login_required
def booking_confirmation(request, booking_id):
    booking = Booking.objects.get(id=booking_id)
    return render(request, 'user/userconfirmation.html', {'booking': booking})

@login_required
def my_bookings(request):
    now = timezone.now()

    bookings = Booking.objects.filter(user=request.user).order_by('-booked_at')

    for booking in bookings:
        # Check for expired bookings
        if (
            booking.status == 'confirmed' and 
            booking.start_time + timedelta(seconds=30) < now and
            not booking.vehicle_arrived
        ):
            booking.status = 'expired'
            if booking.slot:
                booking.slot.status = 'available'
                booking.slot.save()
            booking.save()

    context = {
        'bookings': bookings,
        'now': now,
    }
    return render(request, 'user/list.html', context)


@login_required
@csrf_exempt
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)

    if request.method == 'POST':
        if booking.status == 'active':
            try:
                # Start transaction to ensure data consistency
                with transaction.atomic():
                    booking.status = 'cancelled'
                    booking.cancelled_at = timezone.now()
                    
                    if booking.slot:
                        booking.slot.status = 'available'
                        booking.slot.save()
                    
                    booking.save()
                    
                    messages.success(request, 'Booking successfully cancelled!')
            except Exception as e:
                messages.error(request, f'Error cancelling booking: {str(e)}')
        else:
            messages.error(request, 'Cannot cancel a booking that is not active')
    
    return redirect('my_bookings')


# ==============================
# Initialize Roboflow Model
# ==============================
# --- Initialize Roboflow model ---
# ---------------- YOLO LOCAL MODEL CONFIGURATION ----------------


from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, StreamingHttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None
try:
    import cv2
except ImportError:
    cv2 = None
import json
from .models import ParkingSlot, Booking, ParkingHistory

# Try loading model
try:
    if YOLO:
        model = YOLO("../runs/detect/train/weights/best.pt")
        print("✅ YOLOv8 model loaded successfully.")
    else:
        print("⚠️ Ultralytics not installed. Object detection disabled.")
        model = None
except Exception as e:
    print(f"❌ Error loading YOLOv8 model: {e}")
    model = None

# Global variable to store latest detection info
detected_slot_number = None
latest_detection_data = {
    'detected_slot': None,
    'bike_count': 0,
    'available_slots': 0,
    'occupied_slots': 0,
    'total_slots': 0
}


def generate_frames():
    """Capture frames from webcam and run YOLO detection"""
    global detected_slot_number, latest_detection_data

    if not cv2:
        print("⚠️ OpenCV not installed. Camera feed disabled.")
        return

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("⚠️ Webcam not found.")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        try:
            if model:
                results = model.predict(source=frame, conf=0.5, verbose=False)

                detected_slot_number = None  # Reset previous slot number
                bike_count = 0
                slot_count = 0

                for box in results[0].boxes:
                    cls = int(box.cls[0])
                    label = model.names[cls]
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    conf = float(box.conf[0])

                    # 🎨 Color mapping for clarity
                    color_map = {
                        "bike": (0, 255, 0),       # green
                        "slot": (255, 255, 0),     # yellow
                        "occupied": (255, 0, 0),   # blue
                        "others": (255, 0, 255),   # pink
                    }
                    color = color_map.get(label.lower(), (255, 255, 255))

                    # Draw bounding box and label
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
                    cv2.rectangle(frame, (x1, y1 - 25), (x1 + 150, y1), color, -1)
                    cv2.putText(frame, f"{label} {conf:.2f}", (x1 + 5, y1 - 5),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

                    # Count detections
                    if "bike" in label.lower():
                        bike_count += 1
                    elif "slot" in label.lower():
                        slot_count += 1
                        detected_slot_number = label

                # Update detection data
                latest_detection_data = {
                    'detected_slot': detected_slot_number,
                    'bike_count': bike_count,
                    'slot_count': slot_count,
                    'timestamp': timezone.now().isoformat()
                }

        except Exception as e:
            print(f"Detection error: {e}")

        # Add detection info overlay
        cv2.putText(frame, f"Bikes: {bike_count} | Slots: {slot_count}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        # Encode frame for browser streaming
        _, jpeg = cv2.imencode(".jpg", frame)
        frame = jpeg.tobytes()
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n\r\n")

    cap.release()


def camera_feed(request):
    """Stream live video feed to browser"""
    print("🎥 Camera feed requested.")
    return StreamingHttpResponse(generate_frames(),
                                 content_type="multipart/x-mixed-replace; boundary=frame")


def get_detected_slot(request):
    """Return current detected slot label"""
    global detected_slot_number, latest_detection_data
    print(f"📦 Returning detected slot: {detected_slot_number}")
    
    # Combine detection data with database metrics
    response_data = {
        'detected_slot': detected_slot_number,
        'bike_count': latest_detection_data.get('bike_count', 0),
        'slot_count': latest_detection_data.get('slot_count', 0),
        'timestamp': latest_detection_data.get('timestamp')
    }
    
    return JsonResponse(response_data)


@login_required
def mark_vehicle_arrived(request, booking_id):
    """Mark vehicle as arrived"""
    booking = get_object_or_404(Booking, id=booking_id)
    booking.vehicle_arrived = True
    booking.save()
    messages.success(request, "Vehicle marked as arrived.")
    return redirect('my_bookings')


def get_parking_metrics(request):
    """API endpoint to get real-time parking metrics"""
    try:
        total_slots = ParkingSlot.objects.count()
        available_slots = ParkingSlot.objects.filter(is_occupied=False, is_reserved=False).count()
        occupied_slots = ParkingSlot.objects.filter(is_occupied=True).count()
        
        # Calculate occupancy rate
        occupancy_rate = 0
        if total_slots > 0:
            occupancy_rate = round((occupied_slots / total_slots) * 100)
        
        # Get individual slot status for updating the grid - FIXED: using slot_number instead of number
        slots_data = list(ParkingSlot.objects.values('slot_number', 'is_occupied', 'is_reserved').order_by('slot_number'))
        
        # Convert to the format expected by the frontend
        formatted_slots = []
        for slot in slots_data:
            if slot['is_occupied']:
                status = "Occupied"
            elif slot['is_reserved']:
                status = "Reserved"
            else:
                status = "Available"
            formatted_slots.append({
                'number': slot['slot_number'],  # This maps to slot_number but uses 'number' key for frontend
                'status': status
            })
        
        # Get recent activity
        recent_entries = ParkingHistory.objects.filter(
            timestamp__date=timezone.now().date()
        ).order_by('-timestamp')[:5]
        
        # Get active bookings
        active_bookings = Booking.objects.filter(status='active')
        
        # Calculate trend (simple implementation)
        trend = 'stable'  # You can implement more sophisticated trend logic
        
        response_data = {
            'total_slots': total_slots,
            'available_slots': available_slots,
            'occupied_slots': occupied_slots,
            'occupancy_rate': occupancy_rate,
            'trend': trend,
            'slots': formatted_slots,
            'recent_activity_count': recent_entries.count(),
            'active_bookings_count': active_bookings.count(),
            'timestamp': timezone.now().isoformat(),
            'status': 'success'
        }
        
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e),
            'total_slots': 0,
            'available_slots': 0,
            'occupied_slots': 0,
            'occupancy_rate': 0,
            'slots': [],
            'trend': 'stable'
        }, status=500)


@login_required
def admin_dashboard(request):
    """Main admin dashboard view"""
    # Get parking slots
    parking_slots = ParkingSlot.objects.all().order_by('slot_number')
    
    # Calculate metrics
    total_slots = parking_slots.count()
    occupied_slots = parking_slots.filter(is_occupied=True).count()
    available_slots = parking_slots.filter(is_occupied=False, is_reserved=False).count()
    reserved_slots = parking_slots.filter(is_reserved=True).count()
    
    # Calculate occupancy rate
    occupancy_rate = 0
    if total_slots > 0:
        occupancy_rate = round((occupied_slots / total_slots) * 100)
    
    # Format slots for template
    formatted_slots = []
    for slot in parking_slots:
        if slot.is_occupied:
            status = "Occupied"
        elif slot.is_reserved:
            status = "Reserved"
        else:
            status = "Available"
        formatted_slots.append({
            'slot_number': slot.slot_number,
            'status': status,
            'is_occupied': slot.is_occupied,
            'is_reserved': slot.is_reserved
        })
    
    # Get recent activity
    recent_entries = ParkingHistory.objects.filter(
        timestamp__date=timezone.now().date()
    ).order_by('-timestamp')[:10]
    
    # Get active bookings
    active_bookings = Booking.objects.filter(status='active').select_related('user', 'slot')
    
    # Get today's vehicle count
    vehicles_today = ParkingHistory.objects.filter(
        timestamp__date=timezone.now().date()
    ).count()
    
    context = {
        'slots': formatted_slots,
        'total_slots': total_slots,
        'occupied_slots': occupied_slots,
        'available_slots': available_slots,
        'reserved_slots': reserved_slots,
        'occupancy_rate': occupancy_rate,
        'active_bookings': active_bookings,
        'total_bookings': Booking.objects.count(),
        'vehicles_today': vehicles_today,
        'recent_entries': recent_entries,
    }
    
    return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
def admin_manual_entry(request):
    """Handle manual entry/exit for admin"""
    if request.method == 'POST':
        try:
            vehicle_number = request.POST.get('vehicle_number')
            action = request.POST.get('action')  # 'entry' or 'exit'
            slot_number = request.POST.get('slot_number')
            timestamp = request.POST.get('timestamp')
            booking_id = request.POST.get('booking_id')
            
            # Validate required fields
            if not vehicle_number or not action or not slot_number:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Vehicle number, action, and slot number are required.'
                })
            
            # Get or create slot
            try:
                slot = ParkingSlot.objects.get(slot_number=slot_number)
            except ParkingSlot.DoesNotExist:
                # Create a new slot if it doesn't exist
                slot = ParkingSlot.objects.create(
                    slot_number=slot_number,
                    is_occupied=False,
                    is_reserved=False
                )
            
            # Create parking history record
            parking_history = ParkingHistory.objects.create(
                vehicle_number=vehicle_number,
                action=action,
                slot=slot,
                timestamp=timestamp or timezone.now(),
                is_manual=True,
                admin_user=request.user
            )
            
            # Update slot status
            if action == 'entry':
                slot.is_occupied = True
                slot.is_reserved = False
            elif action == 'exit':
                slot.is_occupied = False
                slot.is_reserved = False
            slot.save()
            
            # Update booking if provided
            if booking_id:
                try:
                    booking = Booking.objects.get(id=booking_id)
                    if action == 'entry':
                        booking.vehicle_arrived = True
                    elif action == 'exit':
                        booking.status = 'completed'
                    booking.save()
                except Booking.DoesNotExist:
                    pass
            
            return JsonResponse({
                'status': 'success',
                'message': f'Vehicle {vehicle_number} {action} recorded successfully for slot {slot_number}.'
            })
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': f'Error recording entry: {str(e)}'
            })
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})


@login_required
def update_slot_status(request, slot_number):
    """Update slot status manually"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            is_occupied = data.get('is_occupied', False)
            is_reserved = data.get('is_reserved', False)
            
            slot = get_object_or_404(ParkingSlot, slot_number=slot_number)
            slot.is_occupied = is_occupied
            slot.is_reserved = is_reserved
            slot.save()
            
            status = "Occupied" if is_occupied else "Reserved" if is_reserved else "Available"
            
            return JsonResponse({
                'status': 'success',
                'message': f'Slot {slot_number} updated to {status}'
            })
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})


@login_required
def get_slot_details(request, slot_number):
    """Get detailed information about a specific slot"""
    try:
        slot = get_object_or_404(ParkingSlot, slot_number=slot_number)
        
        # Get current booking if exists
        current_booking = None
        try:
            current_booking = Booking.objects.get(slot=slot, status='active')
        except Booking.DoesNotExist:
            pass
        
        # Get parking history for this slot
        slot_history = ParkingHistory.objects.filter(slot=slot).order_by('-timestamp')[:5]
        
        data = {
            'slot_number': slot.slot_number,
            'is_occupied': slot.is_occupied,
            'is_reserved': slot.is_reserved,
            'status': "Occupied" if slot.is_occupied else "Reserved" if slot.is_reserved else "Available",
            'current_booking': {
                'id': current_booking.id if current_booking else None,
                'vehicle_number': current_booking.vehicle_number if current_booking else None,
                'user': current_booking.user.username if current_booking else None,
                'start_time': current_booking.start_time.isoformat() if current_booking else None,
            } if current_booking else None,
            'recent_history': [
                {
                    'vehicle_number': history.vehicle_number,
                    'action': history.action,
                    'timestamp': history.timestamp.isoformat(),
                    'is_manual': history.is_manual
                } for history in slot_history
            ]
        }
        
        return JsonResponse(data)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# Utility Functions
def process_entry(vehicle_number, user=None):
    try:
        # Ensure atomic database changes to avoid race conditions
        with transaction.atomic():
            # Check for active booking
            booking = Booking.objects.filter(
                vehicle_number=vehicle_number,
                status='active',
                slot__is_reserved=True
            ).first()
            
            if booking:
                # Check if the booking is still within the reserved time
                if timezone.now() <= booking.slot.reserved_until:
                    booking.slot.is_reserved = False
                    booking.slot.is_occupied = True
                    booking.slot.save()
                else:
                    # Expired booking, mark inactive and free the slot
                    booking.is_active = False
                    booking.slot.is_reserved = False
                    booking.slot.save()
                    booking.save()
                    booking = None  # Reset booking if expired
            
            # Create ticket for the entry
            ticket = Ticket(vehicle_number=vehicle_number, booking=booking)
            ticket.save()
            
            # Log the entry action
            ParkingHistory.objects.create(
                vehicle_number=vehicle_number,
                action='entered',
                user=user,
                ticket=ticket,
                is_prebooked=booking is not None
            )
            return ticket, booking
            
    except IntegrityError as e:
        # Handle database integrity errors (e.g., unique constraints)
        raise ValueError("Database error occurred during vehicle entry.")
    except Exception as e:
        # General error handling
        raise ValueError(f"An error occurred: {str(e)}")

@login_required
@staff_required
def ticket_history(request):
    # Get search parameters
    search_query = request.GET.get('search', '')
    date_filter = request.GET.get('date', '')
    action_filter = request.GET.get('action', '')
    
    # Start with all tickets
    tickets = Ticket.objects.select_related('slot', 'booking').order_by('-entry_time')
    
    # Apply filters
    if search_query:
        tickets = tickets.filter(
            Q(vehicle_number__icontains=search_query) |
            Q(slot__slot_number__icontains=search_query)
        )
    if date_filter:
        tickets = tickets.filter(entry_time__date=date_filter)
    
    if action_filter:
        if action_filter == 'active':
            tickets = tickets.filter(exit_time__isnull=True)
        elif action_filter == 'exited':
            tickets = tickets.filter(exit_time__isnull=False)
    
    # Pagination
    paginator = Paginator(tickets, 25)  # Show 25 tickets per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'date_filter': date_filter,
        'action_filter': action_filter,
    }
    return render(request, 'dashboard/ticket_history.html', context)


def dashboard_login(request):
    """Admin dashboard login view"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None and (user.is_staff or user.is_superuser):
            login(request, user)
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid admin credentials')
            return redirect('dashboard_login')
    
    # GET request - show login form
    return render(request, 'dashboard/login.html')

def export_tickets(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="tickets.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Vehicle', 'Slot', 'Entry Time', 'Exit Time', 'Duration', 'Status'])
    
    tickets = Ticket.objects.all().order_by('-entry_time')
    for ticket in tickets:
        duration = (ticket.exit_time - ticket.entry_time) if ticket.exit_time else (timezone.now() - ticket.entry_time)
        writer.writerow([
            ticket.id,
            ticket.vehicle_number,
            ticket.slot.slot_number if ticket.slot else '-',
            ticket.entry_time.strftime("%Y-%m-%d %H:%M"),
            ticket.exit_time.strftime("%Y-%m-%d %H:%M") if ticket.exit_time else '-',
            str(duration),
            'Completed' if ticket.exit_time else 'Active'
        ])
    
    return response

def custom_logout(request):
    logout(request)
    return redirect('dashboard_login')


@login_required
@staff_required
def parking_logs(request):
    # Get all logs ordered by most recent
    logs = ParkingHistory.objects.all().order_by('-timestamp')
    
    # Add pagination (25 items per page)
    paginator = Paginator(logs, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'dashboard/parking_logs.html', {
        'page_obj': page_obj
    })
  # Redirect to your login page

@login_required
@staff_required
def booking_history(request):
    bookings = Booking.objects.select_related('slot', 'user').order_by('-start_time')
    print(f"Total bookings: {bookings.count()}")
    # Filters
    status = request.GET.get('status')
    search_query = request.GET.get('search')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')

    if status:
        bookings = bookings.filter(status=status)

    if search_query:
        bookings = bookings.filter(
            Q(vehicle_number__icontains=search_query) |
            Q(guest_email__icontains=search_query) |
            Q(guest_phone__icontains=search_query) |
            Q(user__username__icontains=search_query)
        )

    if date_from:
        try:
            date_from_parsed = datetime.strptime(date_from, '%Y-%m-%d')
            bookings = bookings.filter(start_time__date__gte=date_from_parsed)
        except ValueError:
            pass

    if date_to:
        try:
            date_to_parsed = datetime.strptime(date_to, '%Y-%m-%d')
            bookings = bookings.filter(end_time__date__lte=date_to_parsed)
        except ValueError:
            pass

    # Export CSV
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="booking_history.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Vehicle Number', 'Slot', 'User', 'Start Time', 'End Time', 'Status'])

        for booking in bookings:
            writer.writerow([
                booking.id,
                booking.vehicle_number,
                booking.slot.slot_number if booking.slot else 'Not Assigned',
                booking.user.username if booking.user else 'Guest',
                booking.start_time.strftime('%Y-%m-%d %H:%M'),
                booking.end_time.strftime('%Y-%m-%d %H:%M'),
                booking.get_status_display()
            ])

        return response

    # Pagination
    paginator = Paginator(bookings, 25)   # 10 bookings per page
    page_number = request.GET.get('page')
    bookings = paginator.get_page(page_number)

    context = {
        'bookings': bookings,
        'status_choices': Booking.STATUS_CHOICES,
        'current_status': status or '',
        'search_query': search_query or '',
        'date_from': date_from or '',
        'date_to': date_to or '',
    }

    return render(request, 'dashboard/booking_history.html', context)

@login_required
@staff_required
def create_booking(request):
    if request.method == 'POST':
        vehicle_number = request.POST.get('vehicle_number')

        start_time = timezone.now()
        end_time = start_time + timezone.timedelta(minutes=30)

        # Step 1: Create booking first (without QR/slip yet)
        booking = Booking.objects.create(
            vehicle_number=vehicle_number,
            start_time=start_time,
            end_time=end_time,
            status='active'
        )

        # Step 2: Set a booking ID like BOOK-2025-0003
        booking.booking_id = f"BOOK-{start_time.year}-{booking.id:04d}"

        # Step 3: Generate QR Code
        qr = qrcode.make(f"Booking:{booking.booking_id}|Vehicle:{vehicle_number}")
        qr_buffer = BytesIO()
        qr.save(qr_buffer, format='PNG')
        booking.qr_code.save(f"booking_{booking.id}_qr.png", File(qr_buffer), save=False)
        qr_buffer.close()

        # Step 4: Generate Booking Slip PDF
        slip_buffer = BytesIO()
        p = canvas.Canvas(slip_buffer)
        p.drawString(100, 800, f"Booking ID: {booking.booking_id}")
        p.drawString(100, 780, f"Vehicle: {vehicle_number}")
        p.drawString(100, 760, f"Start Time: {start_time}")
        p.drawString(100, 740, f"End Time: {end_time}")
        p.save()
        slip_buffer.seek(0)
        booking.booking_slip.save(f"booking_{booking.id}_slip.pdf", File(slip_buffer), save=False)
        slip_buffer.close()

        booking.save()

        # Step 5: Create a Ticket with reversed 30 mins
        Ticket.objects.create(
            booking=booking,
            vehicle_number=vehicle_number,
            entry_time=start_time,
            exit_time=end_time,  # simulate reverse 30 mins
            duration=timezone.timedelta(minutes=30),
            fee_paid=False,
            fee_amount=0.00
        )

        # Step 6: Redirect to success page with context
        return render(request, 'dashboard/booking_success.html', {
            'booking': booking
        })

    return render(request, 'dashboard/create_booking.html')



def check_slots(request):
    slots = list(ParkingSlot.objects.all().values('slot_number', 'is_occupied', 'is_reserved'))
    return JsonResponse({'slots': slots})

@login_required
@staff_required
def settings_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your settings have been updated!')
            return redirect('settings')
    else:
        form = UserProfileForm(instance=request.user)

    context = {
        'form': form,
    }
    return render(request, 'dashboard/settings.html', context)

def feature(request):
    return render(request, 'user/features.html')

def how_it_works(request):
    return render(request, 'user/how_it_works.html')

def about(request):
    return render(request, 'user/about.html')

def contact(request):
    return render(request, 'user/contact.html')


@require_GET
def check_availability(request):
    start_time = request.GET.get('start')
    end_time = request.GET.get('end')
    
    try:
        start_time = timezone.make_aware(datetime.strptime(start_time, '%Y-%m-%dT%H:%M'))
        end_time = timezone.make_aware(datetime.strptime(end_time, '%Y-%m-%dT%H:%M'))
        
        # Get available slots (not occupied and not reserved during this time)
        available_slots = ParkingSlot.objects.filter(
            is_occupied=False,
            booking__start_time__gte=end_time,
            booking__end_time__lte=start_time
        ).distinct()
        
        # If no bookings exist for these slots, they're available
        available_slots = available_slots or ParkingSlot.objects.filter(
            is_occupied=False,
            is_reserved=False
        )
        
        return JsonResponse({
            'available_slots': [
                {'slot_number': slot.slot_number} 
                for slot in available_slots
            ]
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
    


