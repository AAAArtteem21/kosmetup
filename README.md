# GlowBook

**GlowBook** is a web-based appointment booking and management system for cosmetologists.

The platform allows clients to book beauty treatments online, manage their appointments, and view their visit history, while cosmetologists can manage services, schedules, bookings, clients, and business statistics.

The project aims to simplify appointment management, reduce scheduling conflicts, and provide a convenient booking experience for both clients and cosmetologists.

## Features

### Authentication and administration
- Register users through `POST /api/auth/register/`; successful registration returns access and refresh JWTs.
- Obtain tokens through `POST /api/auth/token/` with `username` and `password`, and refresh them through `POST /api/auth/token/refresh/`.
- Access the authenticated user's profile through `GET /api/auth/me/` with `Authorization: Bearer <access-token>`.
- Manage users in the Django admin at `/admin/`; create an administrator with `python manage.py createsuperuser`.

### Client
- Browse available beauty treatments.
- View prices and treatment durations.
- Check available appointment slots.
- Book appointments online.
- Reschedule or cancel appointments.
- View upcoming appointments.
- Access appointment history.

### Cosmetologist
- Manage beauty treatments and pricing.
- Configure working hours and breaks.
- Manage schedule exceptions and days off.
- View and manage appointments.
- Track client visit history.
- Mark appointments as completed or no-show.
- View business statistics.

### Booking System
- Automatic availability calculation.
- Appointment conflict prevention.
- Booking status management.
- Rescheduling and cancellation rules.
- Protection against concurrent booking conflicts.

### Notifications
- Appointment confirmation notifications.
- Cancellation and rescheduling notifications.
- Automated appointment reminders.

### Analytics
- Appointment statistics.
- Revenue reports.
- Cancellation and no-show statistics.
- Popular treatments.
- Client activity statistics.

## Tech Stack

- Python
- Django
- Django REST Framework
- djangorestframework-simplejwt
- PostgreSQL
- Redis
- Celery
- Docker
- pytest

## Project Status

<sub>Currently under development.</sub>

GlowBook is being developed as a backend-focused project with an emphasis on business logic, database design, API development, concurrency handling, and reliable background processing.

## Docker

Docker Compose runs the Django API, PostgreSQL, Redis, a Celery worker, and Celery Beat. The one-shot `migrate` service applies database migrations and collects static files before the application services start.

1. Copy `.env.example` to `.env` if you do not already have a local environment file. Set a unique `SECRET_KEY` and database password.
2. Start the stack with `docker compose up --build -d`.
3. Open the API at `http://localhost:8000` and the Django admin at `http://localhost:8000/admin/`.
4. Create an admin account with `docker compose exec web python manage.py createsuperuser`.

The OpenAPI schema is available at `/api/schema/`, Swagger UI at `/api/docs/`, and ReDoc at `/api/redoc/`.

View application and background task logs with `docker compose logs -f web worker beat`. `docker compose down` stops the services and preserves database data in named volumes. The Compose defaults are for local development; production must provide a strong secret, a unique database password, the public host name, and SMTP settings.

## CI/CD

The GitHub Actions workflow runs Django system checks, verifies migrations, and runs the test suite against PostgreSQL and Redis on pull requests and pushes to `main` or version tags. After checks pass, it builds the Docker image. Pushes to `main` and tags beginning with `v` publish the image to GitHub Container Registry (`ghcr.io`).

The workflow delivers a versioned image; rolling it out to a server requires deployment credentials and a hosting target, which are not configured in this repository.

## Planned Improvements

- Performance optimization.
- Production deployment.
