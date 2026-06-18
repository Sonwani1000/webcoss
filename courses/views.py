import io

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.views import LoginView
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.utils import timezone
from django.http import FileResponse, Http404, HttpResponse, HttpResponseForbidden
from django.views.generic import TemplateView, ListView, DetailView, View, CreateView
from django.urls import reverse, reverse_lazy
from django.core.files.base import ContentFile
from django.db.models import Prefetch

import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import RadialGradiantColorMask

from .models import (
    CustomUser, StudentProfile, InstructorProfile, HRProfile, HRRole,
    TeamProfile, Course, Enrollment, Workshop, WorkshopRegistration,
    Certificate, InternshipLetter, Notification, InternshipVerification,
    VerificationDocument, VerificationDocumentType, VerificationHistory,
    StudentVerification, StudentVerificationDocument, StudentVerificationHistory,
    StudentVerificationAttempt,
    secure_verification_token
)
from .forms import (
    StudentRegistrationForm, HRStudentRegistrationForm, WorkshopUserRegistrationForm, StudentEditForm,
    InstructorForm, CourseForm, WorkshopForm, HRUserForm, UploadDocsForm,
    InternshipVerificationForm, VerificationDocumentForm, WorkshopCertificateUploadForm,
    StudentVerificationForm, StudentVerificationDocumentForm
)
from .emails import (
    send_student_registered_email, send_certificate_uploaded_email,
    send_internship_letter_uploaded_email, send_workshop_certificate_email,
    send_workshop_registered_email
)
from .utils import generate_qr_for_url


def generate_qr_code(request, verification_id):
    """Generate a styled QR code image for a verification URL and return as ContentFile."""
    verify_url = request.build_absolute_uri(f'/verify/{verification_id}/')
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=4)
    qr.add_data(verify_url)
    qr.make(fit=True)
    try:
        img = qr.make_image(image_factory=StyledPilImage, color_mask=RadialGradiantColorMask(
            center_color=(13, 110, 253), edge_color=(15, 23, 42)
        ))
    except Exception:
        img = qr.make_image(fill_color='#0d6efd', back_color='white')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return ContentFile(buffer.getvalue(), name=f'qr_{verification_id}.png')


def generate_verification_qr(request, verification):
    verify_url = request.build_absolute_uri(f'/verify-token/{verification.verification_token}/')
    return generate_qr_for_url(verify_url, f'qr_{verification.verification_id}.png')


def generate_student_verification_qr(request, verification):
    verify_url = request.build_absolute_uri(reverse('verify_student_token', args=[verification.verification_token]))
    return generate_qr_for_url(verify_url, f'qr_{verification.verification_id}.png')


def seed_default_document_types():
    defaults = [
        ('language-certificate', 'Language Certificate', 10),
        ('internship-completion-certificate', 'Internship Completion Certificate', 20),
        ('internship-completion-letter', 'Internship Completion Letter', 30),
        ('offer-letter', 'Offer Letter', 40),
        ('recommendation-letter', 'Recommendation Letter', 50),
        ('experience-certificate', 'Experience Certificate', 60),
        ('project-completion-certificate', 'Project Completion Certificate', 70),
        ('performance-evaluation-report', 'Performance Evaluation Report', 80),
    ]
    for code, name, sort_order in defaults:
        VerificationDocumentType.objects.get_or_create(
            code=code,
            defaults={'name': name, 'sort_order': sort_order},
        )


def log_verification_action(verification, actor, action, note=''):
    VerificationHistory.objects.create(
        verification=verification,
        actor=actor if actor.is_authenticated else None,
        action=action,
        note=note,
    )


def log_student_verification_action(verification, actor, action, note=''):
    StudentVerificationHistory.objects.create(
        verification=verification,
        actor=actor if actor.is_authenticated else None,
        action=action,
        note=note,
    )


def request_ip(request):
    forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def apply_student_verification_defaults(verification):
    enrollment = verification.student.enrollments.select_related('course').order_by('-progress', '-id').first()
    if enrollment:
        verification.internship_course_name = verification.internship_course_name or enrollment.course.title
        verification.department_domain = verification.department_domain or enrollment.course.get_category_display()
        completed_at = getattr(enrollment, 'completed_at', None)
        if not verification.completion_date and completed_at:
            verification.completion_date = completed_at.date()
        elif not verification.completion_date:
            verification.completion_date = timezone.localdate()


def can_manage_people_and_workshops(user):
    return user.is_superuser or getattr(user, 'role', None) in ('HR', 'ADMIN')


def issue_verifiable_document(request, user, form):
    doc_type = form.cleaned_data['document_type']
    title = form.cleaned_data['title']
    file = form.cleaned_data['file']
    issue_date = form.cleaned_data.get('issue_date')

    if doc_type == 'CERTIFICATE':
        document = Certificate(
            student=user,
            name=title,
            file=file,
            issue_date=issue_date,
        )
        document.save()
        send_certificate_uploaded_email(user, document)
        Notification.objects.create(
            user=user,
            message=f"A new certificate '{title}' has been uploaded. Public verification is available through your student QR code.",
        )
        return document

    document = InternshipLetter(
        student=user,
        title=title,
        document_type=doc_type,
        file=file,
        issue_date=issue_date,
    )
    document.save()
    send_internship_letter_uploaded_email(user, document)
    Notification.objects.create(
        user=user,
        message=f"Document '{title}' ({document.get_document_type_display()}) is ready. Public verification is available through your student QR code.",
    )
    return document


def get_all_students_queryset():
    return CustomUser.objects.filter(role='STUDENT').select_related(
        'student_profile',
        'student_verification',
    ).prefetch_related(
        Prefetch('enrollments', queryset=Enrollment.objects.select_related('course').order_by('course__title')),
        'certificates',
        'internship_letters',
        'student_verification__documents__document_type',
        'student_verification__history',
    ).order_by('first_name', 'last_name', 'username')


def get_all_workshop_candidates_queryset():
    return WorkshopRegistration.objects.select_related('user', 'user__profile', 'workshop').order_by(
        'workshop__starts_at',
        'user__first_name',
        'user__last_name',
        'user__username',
    )


def get_all_workshop_candidate_users_queryset():
    registrations = WorkshopRegistration.objects.select_related('workshop').order_by('workshop__starts_at')
    return CustomUser.objects.filter(role='WORKSHOP').select_related('profile').prefetch_related(
        Prefetch('workshop_regs', queryset=registrations),
        'certificates',
        'internship_letters',
    ).order_by('first_name', 'last_name', 'username')


def get_all_workshops_queryset():
    registrations = WorkshopRegistration.objects.select_related('user', 'user__profile').order_by(
        'user__first_name',
        'user__last_name',
        'user__username',
    )
    return Workshop.objects.prefetch_related(
        Prefetch('registrations', queryset=registrations)
    ).order_by('starts_at')


class HomeView(TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['courses'] = Course.objects.all()[:3]
        context['instructors'] = InstructorProfile.objects.all()[:3]
        context['workshops'] = Workshop.objects.filter(starts_at__gte=timezone.now())[:3]
        return context


class CourseListView(ListView):
    model = Course
    template_name = 'explore.html'
    context_object_name = 'courses'


class CourseDetailView(DetailView):
    model = Course
    template_name = 'course_detail_view.html'
    context_object_name = 'course'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        is_enrolled = False
        if self.request.user.is_authenticated and self.request.user.role == 'STUDENT':
            is_enrolled = Enrollment.objects.filter(user=self.request.user, course=self.object).exists()
        context['is_enrolled'] = is_enrolled
        return context


class EnrollCourseView(LoginRequiredMixin, View):
    def post(self, request, pk, *args, **kwargs):
        if request.user.role != 'STUDENT':
            return HttpResponseForbidden("Only students can enroll in courses.")
        course = get_object_or_404(Course, pk=pk)
        enrollment, created = Enrollment.objects.get_or_create(user=request.user, course=course)
        if created:
            messages.success(request, f"Successfully enrolled in {course.title}!")
        else:
            messages.info(request, f"You are already enrolled in {course.title}.")
        return redirect('student_dashboard')
    
    def get(self, request, pk, *args, **kwargs):
        return self.post(request, pk, *args, **kwargs)


class InstructorListView(ListView):
    model = InstructorProfile
    template_name = 'instructors.html'
    context_object_name = 'instructors'


class WorkshopListView(ListView):
    model = Workshop
    template_name = 'live_streams.html'
    context_object_name = 'upcoming_workshops'

    def get_queryset(self):
        return Workshop.objects.filter(starts_at__gte=timezone.now())
        
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['past_workshops'] = Workshop.objects.filter(starts_at__lt=timezone.now())
        return context


class WorkshopDetailView(DetailView):
    model = Workshop
    template_name = 'live_output.html'
    context_object_name = 'workshop'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        is_registered = False
        if user.is_authenticated:
            is_registered = WorkshopRegistration.objects.filter(user=user, workshop=self.object).exists()
        
        registrations = []
        if user.is_authenticated and can_manage_people_and_workshops(user):
            registrations = self.object.registrations.all()

        context['is_registered'] = is_registered
        context['registrations'] = registrations
        return context


class RegisterWorkshopView(LoginRequiredMixin, View):
    def post(self, request, pk, *args, **kwargs):
        workshop = get_object_or_404(Workshop, pk=pk)
        if not workshop.is_open or workshop.seats <= 0:
            messages.error(request, "This workshop is closed or fully booked.")
            return redirect('workshop_detail', pk=pk)
        
        registration, created = WorkshopRegistration.objects.get_or_create(user=request.user, workshop=workshop)
        if created:
            workshop.seats -= 1
            workshop.save()
            send_workshop_registered_email(registration)
            messages.success(request, f"Successfully registered for {workshop.title}!")
        else:
            messages.info(request, f"You are already registered for {workshop.title}.")
            
        if request.user.role == 'WORKSHOP':
            return redirect('workshop_dashboard')
        return redirect('student_dashboard')

    def get(self, request, pk, *args, **kwargs):
        return self.post(request, pk, *args, **kwargs)


# ---------------- Auth Views ----------------

class StudentLoginView(LoginView):
    template_name = 'student_login.html'

    def form_valid(self, form):
        user = form.get_user()
        if user.role != 'STUDENT':
            messages.error(self.request, "Invalid login credentials for Student Portal.")
            return redirect('student_login')
        messages.success(self.request, "Logged in successfully to Student Portal!")
        return super().form_valid(form)


class StudentRegisterView(CreateView):
    form_class = StudentRegistrationForm
    template_name = 'student_register.html'
    success_url = reverse_lazy('student_dashboard')

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, "Welcome! Your student profile was successfully created.")
        return redirect(self.success_url)


class WorkshopLoginView(LoginView):
    template_name = 'workshop_login.html'

    def form_valid(self, form):
        user = form.get_user()
        if user.role != 'WORKSHOP' and not user.is_superuser:
            messages.error(self.request, "Invalid login credentials for Workshop Participant Portal.")
            return redirect('workshop_login')
        messages.success(self.request, "Logged in successfully to Workshop Portal!")
        return super().form_valid(form)


class WorkshopRegisterView(CreateView):
    form_class = WorkshopUserRegistrationForm
    template_name = 'workshop_register.html'
    success_url = reverse_lazy('workshop_dashboard')

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, "Participant account created successfully!")
        return redirect(self.success_url)


class StaffLoginView(LoginView):
    """Unified login for Instructor, HR, and Team roles."""
    template_name = 'staff_login.html'

    def form_valid(self, form):
        user = form.get_user()
        allowed_roles = ('INSTRUCTOR', 'HR', 'ADMIN', 'TEAM')
        if user.role not in allowed_roles and not user.is_superuser:
            messages.error(self.request, "Access denied. This portal is for staff members only.")
            return redirect('staff_login')
        messages.success(self.request, f"Welcome back, {user.first_name or user.username}!")
        return super().form_valid(form)

    def get_success_url(self):
        user = self.request.user
        if user.is_superuser:
            return reverse_lazy('admin_dashboard')
        if user.role == 'ADMIN':
            return reverse_lazy('hr_dashboard')
        if user.role == 'INSTRUCTOR':
            return reverse_lazy('instructor_dashboard')
        elif user.role == 'HR':
            return reverse_lazy('hr_dashboard')
        elif user.role == 'TEAM':
            return reverse_lazy('team_dashboard')
        return reverse_lazy('home')


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('home')


# ---------------- Dashboard Views ----------------

@login_required
def student_dashboard(request):
    if request.user.role != 'STUDENT':
        return redirect('home')
    profile, _ = StudentProfile.objects.get_or_create(user=request.user)
    enrollments = Enrollment.objects.filter(user=request.user)
    certificates = Certificate.objects.filter(student=request.user)
    internship_docs = InternshipLetter.objects.filter(student=request.user)
    notifications = Notification.objects.filter(user=request.user)
    
    # Mark read
    unread = notifications.filter(is_read=False)
    if unread.exists():
        unread.update(is_read=True)

    return render(request, 'student_dashboard.html', {
        'profile': profile,
        'enrollments': enrollments,
        'certificates': certificates,
        'internship_docs': internship_docs,
        'notifications': notifications
    })


@login_required
def instructor_dashboard(request):
    if request.user.role != 'INSTRUCTOR':
        return redirect('home')
    profile, _ = InstructorProfile.objects.get_or_create(user=request.user)
    courses = Course.objects.filter(instructor=profile)
    student_enrollments = Enrollment.objects.filter(course__instructor=profile)
    return render(request, 'instructor_dashboard.html', {
        'profile': profile,
        'courses': courses,
        'student_enrollments': student_enrollments
    })


@login_required
def workshop_dashboard(request):
    if request.user.role != 'WORKSHOP':
        return redirect('home')
    registrations = WorkshopRegistration.objects.filter(user=request.user)
    return render(request, 'workshop_dashboard.html', {
        'registrations': registrations
    })


@login_required
def team_dashboard(request):
    """Dashboard for Team Members."""
    if request.user.role != 'TEAM' and not request.user.is_superuser:
        return redirect('home')
    profile, _ = TeamProfile.objects.get_or_create(user=request.user)
    students_count = CustomUser.objects.filter(role='STUDENT').count()
    instructors = InstructorProfile.objects.select_related('user').all()
    courses = Course.objects.select_related('instructor').all()
    workshops = get_all_workshops_queryset()
    recent_certs = Certificate.objects.select_related('student').order_by('-uploaded_at')[:10]
    recent_letters = InternshipLetter.objects.select_related('student').order_by('-uploaded_at')[:10]
    return render(request, 'team_dashboard.html', {
        'profile': profile,
        'students_count': students_count,
        'instructors': instructors,
        'courses': courses,
        'workshops': workshops,
        'recent_certs': recent_certs,
        'recent_letters': recent_letters,
    })


@login_required
def all_students_dashboard(request):
    if not can_manage_people_and_workshops(request.user):
        return redirect('home')
    return render(request, 'all_students_dashboard.html', {
        'students': get_all_students_queryset(),
    })


@login_required
def workshops_dashboard(request):
    if not can_manage_people_and_workshops(request.user):
        return redirect('home')
    return render(request, 'workshops_dashboard.html', {
        'workshops': get_all_workshops_queryset(),
        'workshop_registrations': get_all_workshop_candidates_queryset(),
    })


@login_required
def workshop_candidates_dashboard(request):
    if not can_manage_people_and_workshops(request.user):
        return redirect('home')
    return render(request, 'workshop_candidates_dashboard.html', {
        'workshop_candidates': get_all_workshop_candidate_users_queryset(),
        'workshop_registrations': get_all_workshop_candidates_queryset(),
    })


@login_required
def hr_dashboard(request):
    if not can_manage_people_and_workshops(request.user):
        return redirect('home')
    seed_default_document_types()
    
    active_tab = request.GET.get('tab', 'students')
    action = request.GET.get('action', None)
    obj_id = request.GET.get('id', None)
    
    form = None
    form_title = ""
    
    # Pre-fetch list data
    students = get_all_students_queryset()
    instructors = InstructorProfile.objects.select_related('user')
    courses = Course.objects.select_related('instructor')
    workshops = Workshop.objects.all()
    workshop_registrations = get_all_workshop_candidates_queryset()
    enrollments = Enrollment.objects.select_related('user', 'course').filter(
        user__role='STUDENT'
    ).order_by('user__username', 'course__title')
    verifications = InternshipVerification.objects.select_related(
        'student', 'enrollment', 'enrollment__course', 'approved_by'
    ).prefetch_related('documents', 'history')

    # CRUD workflows
    if action == 'add_student':
        form_title = "Add New Student"
        if request.method == 'POST':
            form = HRStudentRegistrationForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Student added successfully!")
                return redirect('hr_dashboard')
        else:
            form = HRStudentRegistrationForm()
            
    elif action == 'edit_student' and obj_id:
        student_obj = get_object_or_404(CustomUser, pk=obj_id, role='STUDENT')
        form_title = f"Edit Student Profile: {student_obj.username}"
        if request.method == 'POST':
            form = StudentEditForm(request.POST, instance=student_obj)
            if form.is_valid():
                form.save()
                messages.success(request, "Student profile updated successfully!")
                return redirect('hr_dashboard')
        else:
            form = StudentEditForm(instance=student_obj)
            
    elif action == 'delete_student' and obj_id:
        student_obj = get_object_or_404(CustomUser, pk=obj_id, role='STUDENT')
        student_obj.delete()
        messages.success(request, "Student deleted successfully!")
        return redirect('hr_dashboard')
        
    elif action == 'add_instructor':
        form_title = "Add New Instructor"
        if request.method == 'POST':
            form = InstructorForm(request.POST, request.FILES)
            if form.is_valid():
                username = form.cleaned_data['username']
                email = form.cleaned_data['email']
                password = form.cleaned_data['password'] or 'instructor123'
                
                # Create user
                user = CustomUser.objects.create_user(
                    username=username, email=email, password=password, role='INSTRUCTOR'
                )
                
                instr_profile = form.save(commit=False)
                instr_profile.user = user
                instr_profile.save()
                
                messages.success(request, "Instructor added successfully!")
                return redirect('hr_dashboard')
        else:
            form = InstructorForm()
            
    elif action == 'edit_instructor' and obj_id:
        instr_obj = get_object_or_404(InstructorProfile, pk=obj_id)
        form_title = f"Edit Instructor: {instr_obj.name}"
        if request.method == 'POST':
            form = InstructorForm(request.POST, request.FILES, instance=instr_obj)
            if form.is_valid():
                form.save()
                messages.success(request, "Instructor updated successfully!")
                return redirect('hr_dashboard')
        else:
            form = InstructorForm(instance=instr_obj)
            
    elif action == 'delete_instructor' and obj_id:
        instr_obj = get_object_or_404(InstructorProfile, pk=obj_id)
        if instr_obj.user:
            instr_obj.user.delete()
        instr_obj.delete()
        messages.success(request, "Instructor deleted successfully!")
        return redirect('hr_dashboard')
        
    elif action == 'add_course':
        form_title = "Create New Course"
        if request.method == 'POST':
            form = CourseForm(request.POST, request.FILES)
            if form.is_valid():
                form.save()
                messages.success(request, "Course created successfully!")
                return redirect('hr_dashboard')
        else:
            form = CourseForm()
            
    elif action == 'edit_course' and obj_id:
        course_obj = get_object_or_404(Course, pk=obj_id)
        form_title = f"Edit Course: {course_obj.title}"
        if request.method == 'POST':
            form = CourseForm(request.POST, request.FILES, instance=course_obj)
            if form.is_valid():
                form.save()
                messages.success(request, "Course updated successfully!")
                return redirect('hr_dashboard')
        else:
            form = CourseForm(instance=course_obj)
            
    elif action == 'delete_course' and obj_id:
        course_obj = get_object_or_404(Course, pk=obj_id)
        course_obj.delete()
        messages.success(request, "Course deleted successfully!")
        return redirect('hr_dashboard')
        
    elif action == 'add_workshop':
        form_title = "Schedule Workshop"
        if request.method == 'POST':
            form = WorkshopForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Workshop scheduled successfully!")
                return redirect('hr_dashboard')
        else:
            form = WorkshopForm()
            
    elif action == 'edit_workshop' and obj_id:
        ws_obj = get_object_or_404(Workshop, pk=obj_id)
        form_title = f"Edit Workshop: {ws_obj.title}"
        if request.method == 'POST':
            form = WorkshopForm(request.POST, instance=ws_obj)
            if form.is_valid():
                form.save()
                messages.success(request, "Workshop updated successfully!")
                return redirect('hr_dashboard')
        else:
            form = WorkshopForm(instance=ws_obj)
            
    elif action == 'delete_workshop' and obj_id:
        ws_obj = get_object_or_404(Workshop, pk=obj_id)
        ws_obj.delete()
        messages.success(request, "Workshop deleted successfully!")
        return redirect('hr_dashboard')

    elif action == 'upload_docs' and obj_id:
        student_obj = get_object_or_404(CustomUser, pk=obj_id, role='STUDENT')
        form_title = f"Upload Verified File for: {student_obj.first_name} {student_obj.last_name or ''}"
        if request.method == 'POST':
            form = UploadDocsForm(request.POST, request.FILES)
            if form.is_valid():
                issue_verifiable_document(request, student_obj, form)
                messages.success(request, "File uploaded with QR code generated and email sent successfully!")
                return redirect('hr_dashboard')
        else:
            form = UploadDocsForm()

    elif action == 'generate_student_qr' and obj_id:
        student_obj = get_object_or_404(CustomUser, pk=obj_id, role='STUDENT')
        verification, _ = StudentVerification.objects.get_or_create(student=student_obj)
        apply_student_verification_defaults(verification)
        form_title = f"Generate Student QR: {student_obj.get_full_name() or student_obj.username}"
        if request.method == 'POST':
            form = StudentVerificationForm(request.POST, instance=verification)
            if form.is_valid():
                verification = form.save(commit=False)
                verification.verification_token = secure_verification_token()
                verification.status = 'active'
                verification.generated_by = request.user
                verification.generated_at = timezone.now()
                qr_file = generate_student_verification_qr(request, verification)
                verification.qr_code.save(qr_file.name, qr_file, save=False)
                verification.save()
                log_student_verification_action(verification, request.user, 'Generated student QR code')
                messages.success(request, "Student QR code generated. Previous QR links for this student are invalid.")
                return redirect('all_students_dashboard')
        else:
            form = StudentVerificationForm(instance=verification)

    elif action == 'regenerate_student_qr' and obj_id:
        verification = get_object_or_404(StudentVerification, pk=obj_id)
        verification.verification_token = secure_verification_token()
        verification.status = 'active'
        verification.generated_by = request.user
        verification.generated_at = timezone.now()
        apply_student_verification_defaults(verification)
        qr_file = generate_student_verification_qr(request, verification)
        verification.qr_code.save(qr_file.name, qr_file, save=False)
        verification.save()
        log_student_verification_action(verification, request.user, 'Regenerated student QR code')
        messages.success(request, "Student QR regenerated and the previous QR token was invalidated.")
        return redirect('all_students_dashboard')

    elif action == 'toggle_student_qr' and obj_id:
        verification = get_object_or_404(StudentVerification, pk=obj_id)
        if verification.status == 'active':
            verification.status = 'disabled'
            action_label = 'Disabled student QR code'
            message = "Student QR code disabled."
        else:
            verification.status = 'active'
            action_label = 'Enabled student QR code'
            message = "Student QR code enabled."
        verification.save(update_fields=['status', 'updated_at'])
        log_student_verification_action(verification, request.user, action_label)
        messages.success(request, message)
        return redirect('all_students_dashboard')

    elif action == 'revoke_student_qr' and obj_id:
        verification = get_object_or_404(StudentVerification, pk=obj_id)
        verification.status = 'revoked'
        verification.save(update_fields=['status', 'updated_at'])
        log_student_verification_action(verification, request.user, 'Revoked student QR code')
        messages.warning(request, "Student QR code revoked.")
        return redirect('all_students_dashboard')

    elif action == 'upload_student_verification_doc' and obj_id:
        verification = get_object_or_404(StudentVerification, pk=obj_id)
        form_title = f"Upload Certificate: {verification.student.get_full_name() or verification.student.username}"
        if request.method == 'POST':
            form = StudentVerificationDocumentForm(request.POST, request.FILES)
            if form.is_valid():
                document_type = form.cleaned_data['document_type']
                doc, created = StudentVerificationDocument.objects.get_or_create(
                    verification=verification,
                    document_type=document_type,
                    defaults={'uploaded_by': request.user},
                )
                doc.title = form.cleaned_data['title']
                doc.file = form.cleaned_data['file']
                doc.is_approved = form.cleaned_data['is_approved']
                doc.uploaded_by = request.user
                doc.save()
                log_student_verification_action(
                    verification,
                    request.user,
                    'Uploaded certificate' if created else 'Replaced certificate',
                    doc.document_type.name,
                )
                messages.success(request, "Certificate uploaded for the student verification page.")
                return redirect('all_students_dashboard')
        else:
            form = StudentVerificationDocumentForm()

    elif action == 'toggle_student_verification_doc' and obj_id:
        doc = get_object_or_404(StudentVerificationDocument, pk=obj_id)
        doc.is_approved = not doc.is_approved
        doc.save(update_fields=['is_approved', 'updated_at'])
        state = 'approved' if doc.is_approved else 'unapproved'
        log_student_verification_action(doc.verification, request.user, f'Certificate {state}', doc.title)
        messages.success(request, f"Certificate {state}.")
        return redirect('all_students_dashboard')

    elif action == 'delete_student_verification_doc' and obj_id:
        doc = get_object_or_404(StudentVerificationDocument, pk=obj_id)
        verification = doc.verification
        note = doc.title
        doc.delete()
        log_student_verification_action(verification, request.user, 'Deleted certificate', note)
        messages.warning(request, "Certificate deleted from the verification page.")
        return redirect('all_students_dashboard')

    elif action == 'upload_candidate_docs' and obj_id:
        candidate_obj = get_object_or_404(CustomUser, pk=obj_id, role='WORKSHOP')
        form_title = f"Send Document to Workshop Candidate: {candidate_obj.get_full_name() or candidate_obj.username}"
        if request.method == 'POST':
            form = UploadDocsForm(request.POST, request.FILES)
            if form.is_valid():
                issue_verifiable_document(request, candidate_obj, form)
                messages.success(request, "Candidate document uploaded with QR code and emailed successfully.")
                return redirect('workshop_candidates_dashboard')
        else:
            form = UploadDocsForm()

    elif action == 'upload_workshop_certificate' and obj_id:
        registration = get_object_or_404(WorkshopRegistration.objects.select_related('user', 'workshop'), pk=obj_id)
        form_title = f"Upload Workshop Certificate: {registration.user.get_full_name() or registration.user.username}"
        if request.method == 'POST':
            form = WorkshopCertificateUploadForm(request.POST, request.FILES)
            if form.is_valid():
                registration.certificate_file = form.cleaned_data['certificate_file']
                registration.attended = form.cleaned_data.get('attended', False)
                registration.save()
                Notification.objects.create(
                    user=registration.user,
                    message=f"Attendance certificate for '{registration.workshop.title}' is ready."
                )
                send_workshop_certificate_email(registration)
                messages.success(request, "Workshop certificate uploaded and emailed successfully.")
                return redirect(f"{reverse_lazy('hr_dashboard')}?tab=workshop_candidates")
        else:
            form = WorkshopCertificateUploadForm(initial={'attended': True})

    elif action == 'approve_verification' and obj_id:
        enrollment = get_object_or_404(Enrollment, pk=obj_id, user__role='STUDENT')
        form_title = f"Approve Verification: {enrollment.user.get_full_name() or enrollment.user.username}"
        verification, created = InternshipVerification.objects.get_or_create(
            enrollment=enrollment,
            defaults={
                'student': enrollment.user,
                'internship_domain': enrollment.course.get_category_display(),
                'completion_date': timezone.localdate(),
            },
        )
        if request.method == 'POST':
            form = InternshipVerificationForm(request.POST, instance=verification)
            if form.is_valid():
                verification = form.save(commit=False)
                verification.student = enrollment.user
                verification.status = 'approved'
                verification.approved_by = request.user
                verification.approved_at = timezone.now()
                verification.revoked_at = None
                enrollment.status = 'completed'
                enrollment.progress = 100
                if not enrollment.internship_id:
                    enrollment.internship_id = f"INT-{enrollment.id:05d}"
                enrollment.save()
                qr_file = generate_verification_qr(request, verification)
                verification.qr_code.save(qr_file.name, qr_file, save=False)
                verification.save()
                log_verification_action(
                    verification,
                    request.user,
                    'Approved verification and generated QR',
                    'Initial approval' if created else 'Approval updated',
                )
                messages.success(request, "Internship verification approved and QR code generated.")
                return redirect(f"{reverse_lazy('hr_dashboard')}?tab=verifications")
        else:
            if not verification.internship_domain:
                verification.internship_domain = enrollment.course.get_category_display()
            form = InternshipVerificationForm(instance=verification)

    elif action == 'regenerate_qr' and obj_id:
        verification = get_object_or_404(InternshipVerification, pk=obj_id)
        verification.verification_token = secure_verification_token()
        qr_file = generate_verification_qr(request, verification)
        verification.qr_code.save(qr_file.name, qr_file, save=False)
        verification.save()
        log_verification_action(verification, request.user, 'Regenerated QR code')
        messages.success(request, "QR code regenerated with a new secure token.")
        return redirect(f"{reverse_lazy('hr_dashboard')}?tab=verifications")

    elif action == 'revoke_verification' and obj_id:
        verification = get_object_or_404(InternshipVerification, pk=obj_id)
        verification.status = 'revoked'
        verification.revoked_at = timezone.now()
        verification.save(update_fields=['status', 'revoked_at', 'updated_at'])
        log_verification_action(verification, request.user, 'Revoked verification')
        messages.warning(request, "Verification revoked. The public QR page will no longer validate.")
        return redirect(f"{reverse_lazy('hr_dashboard')}?tab=verifications")

    elif action == 'toggle_downloads' and obj_id:
        verification = get_object_or_404(InternshipVerification, pk=obj_id)
        verification.downloads_enabled = not verification.downloads_enabled
        verification.save(update_fields=['downloads_enabled', 'updated_at'])
        state = 'enabled' if verification.downloads_enabled else 'disabled'
        log_verification_action(verification, request.user, f'Downloads {state}')
        messages.success(request, f"Certificate downloads {state}.")
        return redirect(f"{reverse_lazy('hr_dashboard')}?tab=verifications")

    elif action == 'upload_verification_doc' and obj_id:
        verification = get_object_or_404(InternshipVerification, pk=obj_id)
        form_title = f"Upload Verification Document: {verification.student.get_full_name() or verification.student.username}"
        if request.method == 'POST':
            form = VerificationDocumentForm(request.POST, request.FILES)
            if form.is_valid():
                document_type = form.cleaned_data['document_type']
                doc, created = VerificationDocument.objects.get_or_create(
                    verification=verification,
                    document_type=document_type,
                    defaults={'uploaded_by': request.user},
                )
                doc.title = form.cleaned_data['title']
                doc.file = form.cleaned_data['file']
                doc.is_published = form.cleaned_data['is_published']
                doc.uploaded_by = request.user
                doc.save()
                log_verification_action(
                    verification,
                    request.user,
                    'Uploaded verification document' if created else 'Replaced verification document',
                    doc.document_type.name,
                )
                messages.success(request, "Verification document uploaded.")
                return redirect(f"{reverse_lazy('hr_dashboard')}?tab=verifications")
        else:
            form = VerificationDocumentForm()

    elif action == 'toggle_doc_publish' and obj_id:
        doc = get_object_or_404(VerificationDocument, pk=obj_id)
        doc.is_published = not doc.is_published
        doc.save(update_fields=['is_published', 'updated_at'])
        state = 'published' if doc.is_published else 'unpublished'
        log_verification_action(doc.verification, request.user, f'Document {state}', doc.title)
        messages.success(request, f"Document {state}.")
        return redirect(f"{reverse_lazy('hr_dashboard')}?tab=verifications")

    return render(request, 'hr_dashboard.html', {
        'active_tab': active_tab,
        'students': students,
        'instructors': instructors,
        'courses': courses,
        'workshops': workshops,
        'workshop_registrations': workshop_registrations,
        'enrollments': enrollments,
        'verifications': verifications,
        'form': form,
        'form_title': form_title
    })


@login_required
def admin_dashboard(request):
    if not request.user.is_superuser:
        return redirect('home')
    
    action = request.GET.get('action', None)
    obj_id = request.GET.get('id', None)
    
    form = None
    if action == 'add_hr':
        if request.method == 'POST':
            form = HRUserForm(request.POST)
            if form.is_valid():
                username = form.cleaned_data['username']
                email = form.cleaned_data['email']
                password = form.cleaned_data['password'] or 'hradmin123'
                
                user = CustomUser.objects.create_user(
                    username=username, email=email, password=password, role='HR'
                )
                
                hr_prof = form.save(commit=False)
                hr_prof.user = user
                hr_prof.email = email
                hr_prof.save()
                
                messages.success(request, "HR Staff Account created successfully!")
                return redirect('admin_dashboard')
        else:
            form = HRUserForm()
            
    elif action == 'delete_hr' and obj_id:
        hr_prof = get_object_or_404(HRProfile, pk=obj_id)
        if hr_prof.user:
            hr_prof.user.delete()
        hr_prof.delete()
        messages.success(request, "HR account deleted successfully!")
        return redirect('admin_dashboard')

    hr_profiles = HRProfile.objects.select_related('user').all()
    instructors_count = InstructorProfile.objects.count()
    students_count = CustomUser.objects.filter(role='STUDENT').count()
    enrollments_count = Enrollment.objects.count()

    return render(request, 'admin_dashboard.html', {
        'hr_profiles': hr_profiles,
        'instructors_count': instructors_count,
        'students_count': students_count,
        'enrollments_count': enrollments_count,
        'form': form
    })


@login_required
def hr_workshop_certificate(request, pk):
    """Mark attendance and send workshop certificate."""
    if not can_manage_people_and_workshops(request.user):
        return HttpResponseForbidden("Access Denied")
        
    registration = get_object_or_404(WorkshopRegistration, pk=pk)
    action = request.POST.get('action')
    
    if action == 'mark_present':
        registration.attended = True
        
        # Generate dummy file for certificate to allow attachment testing
        from django.core.files.base import ContentFile
        dummy_file = ContentFile(b"Workshop Attendance Certificate Content")
        registration.certificate_file.save(f"cert_workshop_{registration.id}.pdf", dummy_file)
        registration.save()
        
        Notification.objects.create(
            user=registration.user,
            message=f"Attendance certificate for '{registration.workshop.title}' is ready."
        )
        send_workshop_certificate_email(registration)
        messages.success(request, "Student marked as present and certificate sent successfully.")
    
    elif action == 'mark_absent':
        registration.attended = False
        registration.certificate_file.delete()
        registration.save()
        messages.info(request, "Student marked as absent.")
        
    return redirect('workshop_detail', pk=registration.workshop.id)


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        messages.success(request, f"Thank you {name}, your message was received successfully!")
    return redirect('home')


def verify_document(request, verification_id):
    """Public page to verify a certificate or internship letter via QR code / UUID."""
    # Try to find as certificate first
    cert = Certificate.objects.filter(verification_id=verification_id).select_related('student').first()
    if cert:
        return render(request, 'verify_document.html', {
            'found': True,
            'doc_type': 'Certificate',
            'title': cert.name,
            'student_name': f"{cert.student.first_name} {cert.student.last_name}".strip() or cert.student.username,
            'student_email': cert.student.email,
            'issued_date': cert.issue_date or cert.uploaded_at,
            'verification_id': cert.verification_id,
            'qr_code_url': cert.qr_code.url if cert.qr_code else None,
        })

    # Try as internship letter
    letter = InternshipLetter.objects.filter(verification_id=verification_id).select_related('student').first()
    if letter:
        return render(request, 'verify_document.html', {
            'found': True,
            'doc_type': letter.get_document_type_display(),
            'title': letter.title,
            'student_name': f"{letter.student.first_name} {letter.student.last_name}".strip() or letter.student.username,
            'student_email': letter.student.email,
            'issued_date': letter.issue_date or letter.uploaded_at,
            'verification_id': letter.verification_id,
            'qr_code_url': letter.qr_code.url if letter.qr_code else None,
        })

    # Not found
    return render(request, 'verify_document.html', {'found': False})


def verify_token(request, token):
    verification = InternshipVerification.objects.filter(
        verification_token=token
    ).select_related('student', 'enrollment', 'enrollment__course').prefetch_related(
        'documents__document_type'
    ).first()

    if not verification or not verification.is_valid:
        return render(request, 'verify_document.html', {
            'found': False,
            'message': 'Certificate could not be verified.',
            'verification_timestamp': timezone.now(),
        })

    documents = verification.documents.filter(is_published=True).select_related('document_type')
    return render(request, 'verify_document.html', {
        'found': True,
        'is_verification_record': True,
        'verification': verification,
        'documents': documents,
        'student_name': verification.student.get_full_name() or verification.student.username,
        'internship_id': verification.enrollment.internship_id or f"INT-{verification.enrollment.id:05d}",
        'internship_domain': verification.internship_domain or verification.enrollment.course.get_category_display(),
        'organization_name': verification.organization_name,
        'internship_duration': verification.internship_duration or '-',
        'completion_date': verification.completion_date,
        'verification_status': 'Verified',
        'verification_timestamp': timezone.now(),
        'downloads_enabled': verification.downloads_enabled,
        'qr_code_url': verification.qr_code.url if verification.qr_code else None,
    })


def verify_student_token(request, token):
    verification = StudentVerification.objects.filter(
        verification_token=token
    ).select_related('student').prefetch_related('documents__document_type').first()
    is_success = bool(verification and verification.is_valid)
    StudentVerificationAttempt.objects.create(
        verification=verification,
        token=token[:120],
        was_successful=is_success,
        ip_address=request_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')[:1000],
    )

    if not is_success:
        return render(request, 'verify_document.html', {
            'found': False,
            'message': 'This QR Code is invalid or has been revoked. Please contact the organization for assistance.',
            'verification_timestamp': timezone.now(),
        })

    documents = verification.documents.filter(is_approved=True).select_related('document_type')
    enrollment = verification.student.enrollments.select_related('course').order_by('-progress', '-id').first()
    return render(request, 'verify_document.html', {
        'found': True,
        'is_student_verification': True,
        'verification': verification,
        'documents': documents,
        'student_name': verification.student.get_full_name() or verification.student.username,
        'student_id': verification.student.username,
        'internship_id': enrollment.internship_id if enrollment and enrollment.internship_id else verification.student.username,
        'course_name': verification.internship_course_name or (enrollment.course.title if enrollment else '-'),
        'department_domain': verification.department_domain or (enrollment.course.get_category_display() if enrollment else '-'),
        'organization_name': verification.organization_name,
        'internship_duration': verification.internship_duration or '-',
        'completion_date': verification.completion_date,
        'verification_timestamp': timezone.now(),
        'qr_code_url': verification.qr_code.url if verification.qr_code else None,
    })


def download_student_verification_document(request, token, document_id):
    verification = get_object_or_404(StudentVerification, verification_token=token)
    if not verification.is_valid:
        raise Http404("Certificate could not be verified.")

    document = get_object_or_404(
        StudentVerificationDocument,
        pk=document_id,
        verification=verification,
        is_approved=True,
    )
    if not document.file:
        raise Http404("Certificate could not be verified.")

    log_student_verification_action(verification, request.user, 'Public certificate downloaded', document.title)
    return FileResponse(document.file.open('rb'), as_attachment=True, filename=document.file.name.split('/')[-1])


@login_required
def download_student_qr(request, pk, file_format='png'):
    if not can_manage_people_and_workshops(request.user):
        return HttpResponseForbidden("Access Denied")
    verification = get_object_or_404(StudentVerification, pk=pk)
    if not verification.qr_code:
        raise Http404("QR code is not available.")

    log_student_verification_action(verification, request.user, f'Downloaded QR as {file_format.upper()}')
    if file_format == 'pdf':
        from PIL import Image
        buffer = io.BytesIO()
        with verification.qr_code.open('rb') as image_file:
            Image.open(image_file).convert('RGB').save(buffer, format='PDF')
        buffer.seek(0)
        filename = f"student_qr_{verification.verification_id}.pdf"
        return FileResponse(buffer, as_attachment=True, filename=filename, content_type='application/pdf')

    return FileResponse(
        verification.qr_code.open('rb'),
        as_attachment=True,
        filename=f"student_qr_{verification.verification_id}.png",
        content_type='image/png',
    )


def download_verification_document(request, token, document_id):
    verification = get_object_or_404(InternshipVerification, verification_token=token)
    if not verification.is_valid or not verification.downloads_enabled:
        raise Http404("Certificate could not be verified.")

    document = get_object_or_404(
        VerificationDocument,
        pk=document_id,
        verification=verification,
        is_published=True,
    )
    if not document.file:
        raise Http404("Certificate could not be verified.")

    log_verification_action(
        verification,
        request.user,
        'Public document downloaded',
        document.title,
    )
    return FileResponse(document.file.open('rb'), as_attachment=True, filename=document.file.name.split('/')[-1])


def hr_update_enrollment(request, pk=None):
    return redirect('hr_dashboard')


def hr_workshop_create(request):
    return redirect('hr_dashboard')


def serve_static_template(request, page_name):
    return redirect('home')
