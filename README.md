# WebCos LMS & Internship Portal

WebCos LMS is a comprehensive learning management and internship portal built with Django. It provides a platform for students to enroll in courses, attend live workshops, and receive verified certificates and internship letters managed directly by HR and Administrators.

## Features

- **Multi-Role Authentication**: Seamlessly handles roles like Students, Instructors, HR, Admin, and Workshop Participants.
- **Student Dashboard**: Students can track enrollments, view progress, and access verified certificates and internship documents.
- **HR Dashboard**: Complete CRUD management for Students, Instructors, Courses, and Workshops. Direct document upload system for verified credentials.
- **Instructor Dashboard**: Instructors can view assigned courses and manage student enrollments.
- **Live Workshops**: RSVP system with capacity management and attendance tracking.
- **Security First**: Environment variable based secrets management, Class-Based Views with strictly enforced mixins for Role-Based Access Control (RBAC).

## Tech Stack

- **Backend**: Python 3.x, Django 5.2
- **Database**: SQLite (Development), Configurable for PostgreSQL
- **Frontend**: HTML5, Bootstrap 5, FontAwesome, Vanilla CSS
- **Environment Management**: `python-dotenv`

## Local Development Setup

### 1. Clone and Environment Setup

Clone the repository and create a virtual environment:

```bash
git clone <repo-url>
cd webcos_lms
python -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`
```

### 2. Install Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### 3. Environment Variables

Create a `.env` file in the root directory and configure it (an example is provided in `.env.example` if available). Alternatively, use these defaults for local development:

```env
SECRET_KEY=your_secret_key_here
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
```

### 4. Database Setup

Run migrations to set up the SQLite database:

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create Superuser

Create an admin account to access the Django admin panel and the Admin Dashboard:

```bash
python manage.py createsuperuser
```

### 6. Run the Server

Start the development server:

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` in your browser.

## Deployment Notes

- For production, ensure `DEBUG=False` in your `.env`.
- Use a production WSGI server like `gunicorn`.
- WhiteNoise is configured to serve static files automatically in production.
