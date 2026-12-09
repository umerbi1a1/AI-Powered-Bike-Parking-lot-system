# AI-Powered Bike Parking Lot System

A Django-based smart parking management system for motorcycle and bike parking. The application combines parking-slot management, online booking, ticketing, administrative tools, and a computer-vision component for detecting bikes and parking slots from a camera feed.

**Repository:** [AI-Powered-Bike-Parking-lot-system](https://github.com/umerbi1a1/AI-Powered-Bike-Parking-lot-system)

> This project is an academic/prototype implementation. Review and test booking, payment, authentication, and camera workflows before using it in a live parking facility.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Database Setup](#database-setup)
- [AI Camera and Object Detection](#ai-camera-and-object-detection)
- [Running the Application](#running-the-application)
- [Using the System](#using-the-system)
- [Application Routes](#application-routes)
- [Data Models](#data-models)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Limitations and Notes](#limitations-and-notes)
- [Future Improvements](#future-improvements)
- [Contributing](#contributing)
- [License](#license)

## Overview

Finding an available parking space and managing vehicle entry and exit can be time-consuming when handled manually. This project provides a web-based interface to manage parking slots and bookings, monitor parking activity, and assist staff with vehicle operations.

Users can view parking availability, reserve a slot, and access booking information. Staff can use the dashboard to monitor parking metrics, manage bookings, record vehicle entry and exit, and review parking history. The computer-vision component can process a webcam feed using a trained YOLO model and display detected objects.

## Features

### User and guest access

- User registration, login, and logout.
- Guest access using a session and guest identifier.
- User profile and booking history.
- Guest booking with contact information.

### Parking and booking management

- Display parking slots and their current state.
- Slot states: **Available**, **Reserved**, and **Occupied**.
- Book a parking slot with vehicle number and booking time.
- Booking confirmation and cancellation workflows.
- Booking status tracking.
- Booking reference generation.
- QR code generation for bookings.
- PDF booking-slip generation.

### Ticket and vehicle management

- Create parking tickets for vehicles.
- QR code generation for tickets.
- Record vehicle entry and exit.
- Calculate parking duration and fee when a ticket is closed.
- Maintain parking history and activity logs.

### Administrative dashboard

- View total, available, reserved, and occupied slots.
- View occupancy metrics and recent parking activity.
- Review booking and ticket history.
- Search and filter records.
- Export booking or ticket records as CSV where the relevant view is enabled.
- Perform staff-assisted/manual vehicle operations.
- Update parking-slot status.

### Computer vision

- Stream camera frames to the browser.
- Run object detection using a local YOLO model.
- Draw detection boxes and class labels on frames.
- Display detected bike and slot counts.
- Expose the latest detection information through a JSON endpoint.

## Technology Stack

| Component | Technology |
| --- | --- |
| Backend | Python, Django |
| Web/API functionality | Django views, Django REST Framework |
| Real-time/camera support | Django Channels components, streaming HTTP |
| Computer vision | OpenCV |
| Object detection | Ultralytics YOLO (model weights required) |
| Database | Django-configured database; SQLite is suitable for local development |
| QR codes | `qrcode`, Pillow |
| PDF generation | ReportLab |
| Data processing / utilities | NumPy, SciPy, Matplotlib and supporting Python packages |
| Frontend | Django templates, HTML, CSS, JavaScript |

The repository's dependency file includes Django, Channels, Django REST Framework, QR/PDF utilities, and computer-vision/ML dependencies. Some packages are commented out in the supplied requirements list; install the optional packages required by the features you intend to run.

## System Architecture

At a high level, the application is organized as follows:

1. **Browser interface** — user pages, booking forms, parking-slot views, and staff dashboard.
2. **Django application** — authentication, booking workflows, ticket management, dashboard views, and JSON endpoints.
3. **Database** — stores users/profiles, parking slots, bookings, tickets, and parking history.
4. **Camera processing** — OpenCV reads a camera frame and passes it to the loaded YOLO model.
5. **Detection output** — annotated frames are streamed to the browser; latest detection information is returned as JSON.

The camera-based detection is a separate component from the database booking logic. Detection results should be validated and synchronized with slot records before being relied on for operational decisions.

## Requirements

- Python 3.10 or newer is recommended. Use a Python version compatible with the installed Django and ML packages.
- Git
- pip and `venv`
- A webcam or camera accessible by OpenCV, if using camera detection
- Trained YOLO weights (`.pt`) compatible with the installed Ultralytics version, if using AI detection

For local development, a standard laptop/desktop is sufficient for the Django application. Object-detection performance depends on the model, camera resolution, and available CPU/GPU.

## Installation

### 1. Clone the repository

```
git clone https://github.com/umerbi1a1/AI-Powered-Bike-Parking-lot-system.git
cd AI-Powered-Bike-Parking-lot-system
```

### 2. Locate the Django project

The repository contains a project directory named `bikeparking 3`. Open that directory and locate `manage.py`:

```
cd "bikeparking 3"
```

If `manage.py` is in a different directory in your checkout, change to the directory containing it before running Django commands.

### 3. Create and activate a virtual environment

**Windows (PowerShell):**

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**

```
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**

```
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install dependencies

If the project has a `requirements.txt` file in the current directory:

```
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If the requirements file is located elsewhere, provide its path.

Install or uncomment the packages needed for AI camera detection if they are not included in the installed requirements:

```
pip install opencv-python ultralytics
```

For a headless server, `opencv-python-headless` may be appropriate instead of `opencv-python`. Do not install both OpenCV variants in the same environment.

## Configuration

Configure Django settings before deployment. Do not commit production secrets, database passwords, or API keys to Git.

Typical Django settings include:

```
SECRET_KEY = "replace-with-a-secure-secret"
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
```

For production:

- Set `DEBUG = False`.
- Use a strong secret key supplied through environment variables.
- Set `ALLOWED_HOSTS` to the actual domain or host names.
- Configure HTTPS and secure cookies.
- Configure a production database and persistent media storage.
- Review Django's deployment checklist.

### Environment variables

If your settings module reads environment variables, create a local `.env` file in the project directory. Example values:

```
DJANGO_SECRET_KEY=replace-me
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

The `.env` format above is a suggested configuration; use the variable names expected by your actual `settings.py`. Ensure `.env` is excluded from version control.

## Database Setup

Run migrations from the directory containing `manage.py`:

```
python manage.py makemigrations
python manage.py migrate
```

Create an administrator account:

```
python manage.py createsuperuser
```

Start the development server:

```
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser.

### Add parking slots

The application uses a `ParkingSlot` model. Create initial parking slots through the Django admin or your project's existing slot-management interface.

Example using Django shell:

```
python manage.py shell
from your_app.models import ParkingSlot

for number in range(1, 26):
    ParkingSlot.objects.get_or_create(slot_number=f"A{number:02d}")
```

Replace `your_app` with the actual Django app package name. This example creates 25 slots named `A01` through `A25`; use the slot naming scheme appropriate for your parking layout.

## AI Camera and Object Detection

The camera component uses OpenCV to read frames and Ultralytics YOLO to detect objects. The view attempts to load a local model file and uses a confidence threshold of `0.5` in the supplied code.

### Model weights

The code references a local model path similar to:

```
model = YOLO("../runs/detect/train/weights/best.pt")
```

Make sure:

- The trained `.pt` file exists.
- The path is correct relative to the process's working directory.
- The model was trained with the classes expected by the application.
- The class names match the labels used in the detection logic (for example, bike and slot-related classes).

The model weights are not guaranteed to be included in the repository. Obtain or train the model separately and update the path in the camera view if necessary.

### Camera access

The camera implementation opens device index `0`:

```
cv2.VideoCapture(0)
```

If your camera uses a different device index, change it accordingly. On Windows, another application may already be using the webcam. On a remote server, the server generally cannot access your local computer's webcam unless the camera is connected or exposed to the server.

### Camera endpoints

- `/camera_feed/` — streams camera frames to the browser.
- `/get_detected_slot/` — returns the latest detection information as JSON.

These endpoints require a working OpenCV installation and a valid model to produce meaningful detection results. If the model or camera cannot be loaded, the camera feature may be unavailable while other application features continue to work.

## Running the Application

From the directory containing `manage.py`:

```
python manage.py runserver
```

Then visit:

- User application: `http://127.0.0.1:8000/`
- Django admin: `http://127.0.0.1:8000/admin/`

The exact dashboard URLs are listed in [Application Routes](#application-routes).

## Using the System

### For users

1. Open the home page.
2. Register or continue as a guest, if guest access is enabled.
3. Review the parking-slot availability.
4. Enter the vehicle number and booking start/end times.
5. Submit the booking.
6. View the confirmation and generated booking information.
7. Manage bookings from the profile or booking-history page.

Guest bookings require contact information in the supplied booking view.

### For staff / administrators

1. Sign in using a staff or superuser account.
2. Open the dashboard.
3. Review parking-slot status and occupancy metrics.
4. Search bookings or ticket history.
5. Record vehicle entry or exit using the manual-entry workflow.
6. Review parking logs and export records where supported.

Staff-only access is enforced on several dashboard views using Django authentication and staff checks. Ensure staff accounts are configured correctly.

## Application Routes

The following routes are defined in the supplied URL configuration. Some views may require authentication or staff permissions.

| Route | Purpose |
| --- | --- |
| `/` | Home page and parking-slot overview |
| `/signup/` | User registration |
| `/login/` | User login |
| `/logout/` | User logout |
| `/guest-login/` | Guest access |
| `/book/` | Submit a parking booking |
| `/booking/confirmation/<id>/` | Booking confirmation |
| `/profile/` | User profile and bookings |
| `/my-bookings/` | User booking list |
| `/booking/cancel/<id>/` | Cancel a booking |
| `/check-slots/` | Slot data |
| `/api/check-availability/` | Availability query |
| `/api/parking-metrics/` | Parking metrics JSON |
| `/camera_feed/` | Camera video stream |
| `/get_detected_slot/` | Latest detection JSON |
| `/dashboard/login/` | Staff dashboard login |
| `/dashboard/` | Administrative dashboard |
| `/dashboard/manual-entry/` | Manual vehicle entry/exit |
| `/dashboard/parking-logs/` | Parking activity logs |
| `/dashboard/ticket-history/` | Ticket history |
| `/dashboard/bookings/` | Booking management |
| `/dashboard/settings/` | Dashboard settings |
| `/dashboard/create/` | Staff-created booking |

## Data Models

The supplied Django model code includes the following entities:

| Model | Purpose |
| --- | --- |
| `GuestUser` | Stores a guest session identifier |
| `ParkingSlot` | Stores slot number, occupied state, and reserved state |
| `Booking` | Stores booking, vehicle, time, status, and generated booking files |
| `UserProfile` | Stores additional user profile information |
| `Ticket` | Stores vehicle entry/exit, duration, fee, and ticket QR code |
| `ParkingHistory` | Records parking actions and related vehicle/booking information |

The `Booking` model includes statuses such as active, expired, cancelled, and completed. The implementation also uses a confirmed/pending state in booking workflows; review and standardize status choices before extending or deploying the application.

## Project Structure

The repository's Django code is located in the `bikeparking 3` directory. A typical Django layout is shown below; exact subdirectories and filenames may differ in the checked-out version.

```
AI-Powered-Bike-Parking-lot-system/
├── bikeparking 3/
│   ├── manage.py
│   ├── requirements.txt
│   ├── <django-project-package>/
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── ...
│   ├── <parking-app>/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   ├── forms.py
│   │   ├── templates/
│   │   └── ...
│   ├── media/
│   │   ├── qr_codes/
│   │   └── booking_slips/
│   └── ...
└── README.md
```

Replace the placeholder package names with the actual names in your project. Generated QR codes, booking slips, and uploaded media should be stored in a persistent media directory and should not be committed if they contain user or booking data.

## Troubleshooting

### `ModuleNotFoundError`

Activate the virtual environment and install the project requirements. Confirm that the terminal is using the correct Python interpreter.

### `manage.py` not found

Change into the directory containing `manage.py` before running Django management commands.

### Database or migration errors

Run `python manage.py migrate`. If you have changed models, run `python manage.py makemigrations` first. Back up your database before making schema changes.

### YOLO model not found

Check the model file path and ensure the `.pt` weights exist. Relative paths depend on the working directory used to start Django.

### Camera not opening

Check camera permissions, device index, and whether another program is using the webcam. Confirm that OpenCV is installed in the active environment.

### Detection labels are incorrect

The class names in the trained model must correspond to the labels expected by the detection code. Inspect the model's class-name mapping and adjust the application logic if required.

### Static or media files are missing

Check `STATIC_URL`, `STATIC_ROOT`, `MEDIA_URL`, and `MEDIA_ROOT` in Django settings. In production, configure a web server or storage service to serve static and media files.

## Limitations and Notes

- The camera detector depends on external model weights and a camera source.
- Detection output is not a substitute for a reliable parking sensor or verified physical occupancy.
- The supplied code contains booking-status and slot-status logic that should be reviewed for consistency before production use.
- Payment providers such as JazzCash or Easypaisa should not be considered integrated unless their payment APIs and verification callbacks are implemented and configured.
- Configure a production database, secure authentication settings, logging, backups, and persistent file storage before deployment.
- Test concurrent booking requests to prevent two users from reserving the same slot.
- Review authorization and CSRF protections for all state-changing endpoints.

## Future Improvements

Possible next steps for the project include:

- Improve consistency of booking status transitions.
- Add transaction-safe slot reservation and conflict prevention.
- Integrate a verified online payment workflow.
- Connect AI detections to slot records with a defined confidence and validation strategy.
- Add automated tests for booking, cancellation, entry, and exit.
- Add role-based permissions for different staff responsibilities.
- Improve camera handling for multiple cameras and low-light conditions.
- Add deployment configuration using environment variables and a production-ready ASGI/WSGI setup.
- Add screenshots and a short demo video to the repository.

## Contributing

Contributions, bug reports, and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Test the affected workflows.
5. Submit a pull request with a clear description.

## License

No license for this README. 
