import uuid
import secrets
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.utils import timezone

class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('HR', 'HR'),
        ('INSTRUCTOR', 'Instructor'),
        ('STUDENT', 'Student'),
        ('WORKSHOP', 'Workshop Participant'),
        ('TEAM', 'Team Member'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='STUDENT')

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

def upload_to_enrollment(instance, filename):
    """Return the path for enrollment related files."""
    return f'enrollments/{filename}'

def upload_to_workshop(instance, filename):
    """Return the path for workshop related files."""
    return f'workshops/{filename}'

# Existing core models
class InstructorProfile(models.Model):
    """Instructor profile linked to CustomUser."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='instructor_profile', null=True, blank=True)
    name = models.CharField(max_length=120)
    photo = models.ImageField(upload_to='instructors/', blank=True, null=True)
    designation = models.CharField(max_length=150, blank=True)
    bio = models.TextField(blank=True)
    short_description = models.CharField(max_length=150, blank=True, help_text="Brief description for listings.")
    skills = models.TextField(blank=True)
    experience = models.TextField(blank=True)
    linkedin = models.URLField(blank=True, null=True)
    github = models.URLField(blank=True, null=True)
    twitter = models.URLField(blank=True, null=True)

    class Meta:
        verbose_name = 'Instructor Profile'
        verbose_name_plural = 'Instructor Profiles'
        ordering = ['name']

    def __str__(self):
        return self.name or (self.user.username if self.user else "Instructor")

class Course(models.Model):
    """Course offering."""
    CATEGORY_CHOICES = [
        ('PYDJ', 'Python + Django'),
        ('MERN', 'MERN'),
        ('CSPY', 'Cyber Security + Python'),
        ('PYGEN', 'Python + GenAI'),
        ('DSDA', 'Data Science And Data Analysis'),
    ]
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=5, choices=CATEGORY_CHOICES, default='PYDJ')
    description = models.TextField(blank=True)
    instructor = models.ForeignKey(InstructorProfile, on_delete=models.CASCADE, related_name='courses', null=True, blank=True)
    thumbnail = models.ImageField(upload_to='courses/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.get_category_display()})"

class HRRole(models.Model):
    """Dynamic HR role (Senior HR, Junior HR, etc.)."""
    name = models.CharField(max_length=80, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = 'HR Role'
        verbose_name_plural = 'HR Roles'
        ordering = ['name']

    def __str__(self):
        return self.name

class HRProfile(models.Model):
    """Extended profile for HR staff linked to a Django User."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='hr_profile')
    role = models.ForeignKey(HRRole, on_delete=models.SET_NULL, null=True, blank=True, related_name='hr_users')
    full_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    photo = models.ImageField(upload_to='hr_photos/', blank=True, null=True)
    class Meta:
        verbose_name = 'HR Profile'
        verbose_name_plural = 'HR Profiles'

    def __str__(self):
        return f"HR: {self.full_name or self.user.username}"

class TeamProfile(models.Model):
    """Profile for Team Members."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='team_profile')
    department = models.CharField(max_length=100, blank=True)
    role_title = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name = 'Team Profile'
        verbose_name_plural = 'Team Profiles'

    def __str__(self):
        return f"Team Member: {self.user.username}"

# ---------------------------------------------------------------------------
# Additional placeholder models required by existing forms & signals (minimal)
# ---------------------------------------------------------------------------
class UserProfile(models.Model):
    """Profile extending the default User with additional fields used in forms."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True)
    college = models.CharField(max_length=160, blank=True)
    graduation_year = models.IntegerField(null=True, blank=True)
    skills = models.TextField(blank=True)

    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def __str__(self):
        return f"Profile of {self.user.username}"

class Enrollment(models.Model):
    """Simplified enrollment model linking a user to a course."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('completed', 'Completed'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    internship_id = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    progress = models.PositiveIntegerField(default=0)
    mentor_notes = models.TextField(blank=True)
    certificate_file = models.FileField(upload_to='certificates/', blank=True, null=True)
    internship_letter = models.FileField(upload_to='internship_letters/', blank=True, null=True)
    completion_email_sent = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Enrollment'
        verbose_name_plural = 'Enrollments'
        unique_together = ('user', 'course')

    def __str__(self):
        return f"{self.user.username} → {self.course.title} ({self.status})"

def secure_verification_token():
    return secrets.token_urlsafe(32)


class VerificationDocumentType(models.Model):
    """Configurable document type for public internship verification."""
    name = models.CharField(max_length=120, unique=True)
    code = models.SlugField(max_length=80, unique=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Verification Document Type'
        verbose_name_plural = 'Verification Document Types'
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


class InternshipVerification(models.Model):
    """Student-level approval and QR verification record."""
    STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('revoked', 'Revoked'),
        ('expired', 'Expired'),
    ]
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='internship_verifications')
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE, related_name='verification_record')
    verification_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    verification_token = models.CharField(max_length=96, default=secure_verification_token, unique=True, db_index=True)
    qr_code = models.ImageField(upload_to='qrcodes/internship_verifications/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    downloads_enabled = models.BooleanField(default=True)
    organization_name = models.CharField(max_length=160, default='WebCos Software Solutions')
    internship_domain = models.CharField(max_length=160, blank=True)
    internship_duration = models.CharField(max_length=120, blank=True)
    completion_date = models.DateField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='approved_internship_verifications',
        null=True,
        blank=True,
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Internship Verification'
        verbose_name_plural = 'Internship Verifications'
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.student.username} - {self.enrollment.course.title}"

    @property
    def is_valid(self):
        if self.status != 'approved':
            return False
        if self.expires_at and self.expires_at <= timezone.now():
            return False
        return True


class VerificationDocument(models.Model):
    """Published file available from a valid internship verification page."""
    verification = models.ForeignKey(InternshipVerification, on_delete=models.CASCADE, related_name='documents')
    document_type = models.ForeignKey(VerificationDocumentType, on_delete=models.PROTECT, related_name='documents')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='verification_documents/')
    is_published = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Verification Document'
        verbose_name_plural = 'Verification Documents'
        unique_together = ('verification', 'document_type')
        ordering = ['document_type__sort_order', 'document_type__name']

    def __str__(self):
        return f"{self.document_type.name} - {self.verification.student.username}"


class VerificationHistory(models.Model):
    verification = models.ForeignKey(InternshipVerification, on_delete=models.CASCADE, related_name='history')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=120)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Verification History'
        verbose_name_plural = 'Verification History'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action} at {self.created_at:%Y-%m-%d %H:%M}"


class StudentVerification(models.Model):
    """Student-level public QR verification record with one active token per student."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('disabled', 'Disabled'),
        ('revoked', 'Revoked'),
    ]
    student = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_verification')
    verification_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    verification_token = models.CharField(max_length=96, default=secure_verification_token, unique=True, db_index=True)
    qr_code = models.ImageField(upload_to='qrcodes/student_verifications/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    organization_name = models.CharField(max_length=160, default='WebCos Software Solutions')
    internship_course_name = models.CharField(max_length=200, blank=True)
    department_domain = models.CharField(max_length=160, blank=True)
    internship_duration = models.CharField(max_length=120, blank=True)
    completion_date = models.DateField(null=True, blank=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='generated_student_verifications',
        null=True,
        blank=True,
    )
    generated_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Student Verification'
        verbose_name_plural = 'Student Verifications'
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.student.username} - {self.status}"

    @property
    def is_valid(self):
        return self.status == 'active' and bool(self.qr_code)


class StudentVerificationDocument(models.Model):
    """Approved document published on a student's active QR verification page."""
    verification = models.ForeignKey(StudentVerification, on_delete=models.CASCADE, related_name='documents')
    document_type = models.ForeignKey(VerificationDocumentType, on_delete=models.PROTECT, related_name='student_documents')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='student_verification_documents/')
    is_approved = models.BooleanField(default=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Student Verification Document'
        verbose_name_plural = 'Student Verification Documents'
        unique_together = ('verification', 'document_type')
        ordering = ['document_type__sort_order', 'document_type__name']

    def __str__(self):
        return f"{self.document_type.name} - {self.verification.student.username}"


class StudentVerificationHistory(models.Model):
    verification = models.ForeignKey(StudentVerification, on_delete=models.CASCADE, related_name='history')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=120)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Student Verification History'
        verbose_name_plural = 'Student Verification History'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action} at {self.created_at:%Y-%m-%d %H:%M}"


class StudentVerificationAttempt(models.Model):
    verification = models.ForeignKey(
        StudentVerification,
        on_delete=models.SET_NULL,
        related_name='attempts',
        null=True,
        blank=True,
    )
    token = models.CharField(max_length=120, db_index=True)
    was_successful = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Student Verification Attempt'
        verbose_name_plural = 'Student Verification Attempts'
        ordering = ['-attempted_at']

    def __str__(self):
        return f"{'Valid' if self.was_successful else 'Invalid'} attempt at {self.attempted_at:%Y-%m-%d %H:%M}"

class Workshop(models.Model):
    """Basic workshop definition used by the workshop form."""
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    starts_at = models.DateTimeField()
    duration_hours = models.PositiveIntegerField()
    seats = models.PositiveIntegerField()
    is_open = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Workshop'
        verbose_name_plural = 'Workshops'
        ordering = ['starts_at']

    def __str__(self):
        return self.title

class WorkshopRegistration(models.Model):
    """Registration of a user for a workshop."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='workshop_regs')
    workshop = models.ForeignKey(Workshop, on_delete=models.CASCADE, related_name='registrations')
    attended = models.BooleanField(default=False)
    certificate_file = models.FileField(upload_to='workshop_certs/', blank=True, null=True)
    certificate_email_sent = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Workshop Registration'
        verbose_name_plural = 'Workshop Registrations'
        unique_together = ('user', 'workshop')

    def __str__(self):
        return f"{self.user.username} – {self.workshop.title}"

# ---- Additional Profile and Document Models ----

class StudentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_profile')
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    profile_image = models.ImageField(upload_to='students/', blank=True, null=True)
    college = models.CharField(max_length=160, blank=True)
    graduation_year = models.IntegerField(null=True, blank=True)
    skills = models.TextField(blank=True)

    class Meta:
        # Issue Date display handled elsewhere
        verbose_name_plural = 'Student Profiles'

    def __str__(self):
        return f"Student: {self.user.username}"

class Certificate(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='certificates')
    name = models.CharField(max_length=200)
    file = models.FileField(upload_to='certificates/')
    verification_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    qr_code = models.ImageField(upload_to='qrcodes/certificates/', blank=True, null=True)
    issue_date = models.DateField(null=True, blank=True, help_text='Custom issue date, defaults to uploaded_at if not set.')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=False)
    email_sent = models.BooleanField(default=False)

    class Meta:
        # Issue Date display handled elsewhere
        verbose_name_plural = 'Certificates'
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.name} for {self.student.username}"

class InternshipLetter(models.Model):
    DOCUMENT_TYPE_CHOICES = [
        ('OFFER', 'Offer Letter'),
        ('INTERNSHIP', 'Internship Letter'),
        ('COMPLETION', 'Completion Letter'),
        ('EXPERIENCE', 'Experience Certificate'),
    ]
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='internship_letters')
    title = models.CharField(max_length=200)
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPE_CHOICES, default='INTERNSHIP')
    file = models.FileField(upload_to='internship_letters/')
    verification_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    qr_code = models.ImageField(upload_to='qrcodes/internships/', blank=True, null=True)
    issue_date = models.DateField(null=True, blank=True, help_text='Custom issue date, defaults to uploaded_at if not set.')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Internship Letter'
        verbose_name_plural = 'Internship Letters'
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.title} ({self.get_document_type_display()}) for {self.student.username}"

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.username}: {self.message[:30]}"
