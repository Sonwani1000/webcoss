# Knowledge Transfer (KT) Document

## Project Overview
WebCos LMS is a monolithic Django application designed to handle learning management, workshop registrations, and document verification (internship letters, certificates) for students. The core philosophy of the application is strict Role-Based Access Control (RBAC) where different users see entirely different dashboards and functionalities.

## Application Architecture

### 1. Core Apps
The project relies primarily on a single mega-app named `courses`.
- **`webcos_lms/`**: Contains core Django settings, URL routing, and WSGI/ASGI configurations.
- **`courses/`**: Contains the entirety of the business logic, models, forms, signals, and views.

### 2. Role-Based Access Control (RBAC)
User roles are managed through a custom user model `CustomUser` which inherits from Django's `AbstractUser`.
The `role` field dictates the portal the user can access:
- `ADMIN`: Full access, including adding/removing HR accounts.
- `HR`: Operational access to manage Students, Instructors, Courses, Workshops, and upload verification documents.
- `INSTRUCTOR`: View-only access to assigned courses and enrolled students.
- `STUDENT`: End-user access to enroll in courses, workshops, and download documents.
- `WORKSHOP`: Limited access for users who only want to attend live events without full student privileges.

### 3. Data Models Flow
- **Authentication**: `CustomUser` is the core.
- **Profiles**: When a `CustomUser` is created, `courses/signals.py` automatically generates a linked profile based on their role (`StudentProfile`, `InstructorProfile`, `HRProfile`).
- **Enrollment Flow**: 
  - `Course` represents a syllabus.
  - `Enrollment` is the associative table linking `CustomUser (STUDENT)` to a `Course`. It tracks progress and status.
- **Document Management**:
  - `Certificate` and `InternshipLetter` are linked directly to `CustomUser`. These are uploaded by HR via the HR Dashboard and displayed on the Student Dashboard.
  - Uploading triggers a `Notification` object which alerts the student.

## Recent Refactoring (Professional Standards)
The codebase has been refactored to align with professional Django standards:
1. **Class-Based Views (CBVs)**: The public-facing views (`CourseListView`, `CourseDetailView`, etc.) were refactored from Function-Based Views (FBVs) to CBVs to ensure DRY principles.
2. **Environment Variables**: Sensitive data (Database URLs, Secret Keys) have been extracted to a `.env` file using `python-dotenv`.
3. **Optimized Queries**: Views utilizing relations now employ `select_related` and `prefetch_related` to prevent N+1 query problems (e.g., HR Dashboard querying all students and their profiles).
4. **Signals Separation**: Profile creation logic was moved cleanly into `signals.py` rather than hardcoding it into `forms.py`.

## Adding New Features
### Example: Adding a new role
1. Update `ROLE_CHOICES` in `CustomUser`.
2. Create a Profile model in `models.py` (e.g., `FinanceProfile`).
3. Update `signals.py` to create the profile upon user registration.
4. Create a dedicated Dashboard View (`finance_dashboard`) protected by a mixin checking for the new role.

## Future Considerations for Scalability
- **App Splitting**: If the project grows, `courses` should be split into `accounts` (auth logic), `lms` (courses/enrollment), and `events` (workshops).
- **Task Queue**: Email sending (`send_certificate_uploaded_email`, etc.) currently runs synchronously. This should be offloaded to Celery/Redis for a snappier user experience.
- **Storage**: Move `media/` uploads to AWS S3 or Google Cloud Storage using `django-storages` before moving to a clustered production environment.
