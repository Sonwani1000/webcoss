from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    Certificate,
    Course,
    Enrollment,
    InternshipVerification,
    InstructorProfile,
    StudentVerification,
    StudentVerificationAttempt,
    StudentVerificationDocument,
    VerificationDocument,
    VerificationDocumentType,
    Workshop,
    WorkshopRegistration,
)


class TemplateSmokeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.student = User.objects.create_user(
            username='student',
            password='pass12345',
            first_name='Webcos',
            last_name='Student',
            email='student@example.com',
            role='STUDENT',
        )
        cls.instructor = User.objects.create_user(
            username='instructor',
            password='pass12345',
            first_name='Webcos',
            last_name='Faculty',
            role='INSTRUCTOR',
        )
        cls.hr = User.objects.create_user(
            username='hr',
            password='pass12345',
            is_staff=True,
            role='HR',
        )
        cls.portal_admin = User.objects.create_user(
            username='portal-admin',
            password='pass12345',
            role='ADMIN',
        )
        cls.workshop_candidate = User.objects.create_user(
            username='workshop-candidate',
            password='pass12345',
            first_name='Workshop',
            last_name='Candidate',
            email='candidate@example.com',
            role='WORKSHOP',
        )

        cls.instructor_profile = cls.instructor.instructor_profile
        cls.instructor_profile.name = 'Webcos Faculty'
        cls.instructor_profile.designation = 'Django Trainer'
        cls.instructor_profile.short_description = 'Build Django applications.'
        cls.instructor_profile.save()
        cls.course = Course.objects.create(
            title='Django Full Stack Foundations',
            category='PYDJ',
            instructor=cls.instructor_profile,
            description='A practical course for building Django LMS features.',
        )
        cls.enrollment = Enrollment.objects.create(user=cls.student, course=cls.course, progress=40)
        cls.workshop = Workshop.objects.create(
            title='Career Ready Django Workshop',
            slug='career-ready-django-workshop',
            description='A live workshop for students and interns.',
            starts_at=timezone.now() + timezone.timedelta(days=7),
            duration_hours=2,
            seats=20,
        )
        cls.registration = WorkshopRegistration.objects.create(user=cls.student, workshop=cls.workshop)

    def assert_renders(self, url_name, *args, user=None):
        if user:
            self.client.force_login(user)
        response = self.client.get(reverse(url_name, args=args))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'bootstrap.bundle.min.html')
        return response

    def assert_redirects_to_dashboard(self, url_name, *args, user=None):
        if user:
            self.client.force_login(user)
        response = self.client.get(reverse(url_name, args=args))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], reverse('hr_dashboard'))
        return response

    def test_public_templates_render(self):
        pages = [
            ('home',),
            ('course_list',),
            ('course_detail', self.course.pk),
            ('workshop_list',),
            ('workshop_detail', self.workshop.pk),
            ('student_login',),
            ('student_register',),
        ]

        for page in pages:
            with self.subTest(page=page[0]):
                self.assert_renders(*page)

    def test_student_templates_render(self):
        self.assert_renders('student_dashboard', user=self.student)

    def test_student_portal_rejects_non_student_users(self):
        self.client.force_login(self.hr)
        response = self.client.get(reverse('student_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], reverse('home'))

    def test_instructor_templates_render(self):
        self.assert_renders('instructor_dashboard', user=self.instructor)

    def test_hr_templates_render(self):
        self.assert_renders('hr_dashboard', user=self.hr)

    def test_separate_hr_list_dashboards_render_all_records(self):
        students_response = self.assert_renders('all_students_dashboard', user=self.hr)
        self.assertContains(students_response, 'Webcos Student')
        self.assertContains(students_response, 'Django Full Stack Foundations')

        workshops_response = self.assert_renders('workshops_dashboard', user=self.hr)
        self.assertContains(workshops_response, 'Career Ready Django Workshop')
        self.assertContains(workshops_response, 'Webcos Student')

        candidates_response = self.assert_renders('workshop_candidates_dashboard', user=self.hr)
        self.assertContains(candidates_response, 'Workshop Candidate')
        self.assertContains(candidates_response, 'No workshop registration found')

    def test_admin_role_can_control_workshop_dashboards(self):
        self.assert_renders('workshops_dashboard', user=self.portal_admin)
        self.assert_renders('workshop_candidates_dashboard', user=self.portal_admin)

    def test_hr_can_send_verifiable_document_to_workshop_candidate(self):
        mail.outbox = []
        self.client.force_login(self.hr)
        response = self.client.post(
            f"{reverse('hr_dashboard')}?tab=workshop_candidates&action=upload_candidate_docs&id={self.workshop_candidate.id}",
            {
                'document_type': 'OFFER',
                'title': 'Workshop Offer Letter',
                'file': SimpleUploadedFile('offer.pdf', b'offer letter', content_type='application/pdf'),
            },
        )

        self.assertRedirects(response, reverse('workshop_candidates_dashboard'))
        letter = self.workshop_candidate.internship_letters.get(title='Workshop Offer Letter')
        self.assertEqual(letter.document_type, 'OFFER')
        self.assertTrue(letter.qr_code)
        self.assertGreaterEqual(len(mail.outbox), 1)

    def test_hr_helper_routes_redirect_to_dashboard(self):
        pages = [
            ('hr_update_enrollment', self.enrollment.pk),
            ('hr_workshop_create',),
        ]

        for page in pages:
            with self.subTest(page=page[0]):
                self.assert_redirects_to_dashboard(*page, user=self.hr)

    def test_required_static_files_exist(self):
        required_assets = [
            'css/style.css',
            'js/webcos-lms.js',
            'vendor/bootstrap/css/bootstrap.min.css',
            'vendor/fontawesome-free/css/all.min.css',
            'vendor/unicons-2.0.1/css/unicons.css',
            'images/fav.png',
            'logo.webp',
            'MERN Workshop Praposal.pdf',
            'Cyber security webcos proposal (1).pdf',
            'Industrial Internship program for students.pdf',
            'Django with Gen AI proposal  .pdf',
            'instructor1.png',
            'instructor2.png',
            'instructor3.png',
        ]

        for asset in required_assets:
            with self.subTest(asset=asset):
                self.assertIsNotNone(finders.find(asset), asset)


class InternshipVerificationWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.student = User.objects.create_user(
            username='verification-student',
            password='pass12345',
            email='verification@example.com',
            first_name='Verify',
            last_name='Student',
            role='STUDENT',
        )
        cls.hr = User.objects.create_user(username='verification-hr', password='pass12345', role='HR')
        cls.course = Course.objects.create(title='Python Internship', category='PYDJ')
        cls.enrollment = Enrollment.objects.create(
            user=cls.student,
            course=cls.course,
            status='completed',
            progress=100,
            internship_id='INT-TEST-001',
        )
        cls.doc_type = VerificationDocumentType.objects.get(code='language-certificate')

    def test_certificate_creation_does_not_auto_email_student(self):
        mail.outbox = []
        Certificate.objects.create(
            student=self.student,
            name='Auto Email Blocked',
            file=SimpleUploadedFile('certificate.pdf', b'certificate', content_type='application/pdf'),
        )
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_verification_token_is_not_verified(self):
        response = self.client.get(reverse('verify_token', args=['invalid-token']))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Certificate could not be verified.')
        self.assertContains(response, 'Not Verified')

    def test_published_document_download_requires_valid_approved_token(self):
        verification = InternshipVerification.objects.create(
            student=self.student,
            enrollment=self.enrollment,
            status='approved',
            approved_by=self.hr,
            approved_at=timezone.now(),
            internship_domain='Python + Django',
            internship_duration='8 weeks',
            completion_date=timezone.localdate(),
        )
        document = VerificationDocument.objects.create(
            verification=verification,
            document_type=self.doc_type,
            title='Language Certificate',
            file=SimpleUploadedFile('language.pdf', b'language certificate', content_type='application/pdf'),
            is_published=True,
            uploaded_by=self.hr,
        )

        verify_response = self.client.get(reverse('verify_token', args=[verification.verification_token]))
        self.assertEqual(verify_response.status_code, 200)
        self.assertContains(verify_response, 'Verify Student')
        self.assertContains(verify_response, 'Language Certificate')

        download_response = self.client.get(
            reverse('download_verification_document', args=[verification.verification_token, document.id])
        )
        self.assertEqual(download_response.status_code, 200)

        verification.status = 'revoked'
        verification.save(update_fields=['status'])
        revoked_response = self.client.get(reverse('verify_token', args=[verification.verification_token]))
        self.assertContains(revoked_response, 'Certificate could not be verified.')


class StudentQRVerificationWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.student = User.objects.create_user(
            username='student-qr',
            password='pass12345',
            email='studentqr@example.com',
            first_name='QR',
            last_name='Student',
            role='STUDENT',
        )
        cls.hr = User.objects.create_user(username='student-qr-hr', password='pass12345', role='HR')
        cls.course = Course.objects.create(title='Secure QR Internship', category='PYDJ')
        cls.enrollment = Enrollment.objects.create(
            user=cls.student,
            course=cls.course,
            status='completed',
            progress=100,
            internship_id='INT-QR-001',
        )
        cls.doc_type = VerificationDocumentType.objects.get(code='internship-completion-certificate')

    def generate_student_qr(self):
        self.client.force_login(self.hr)
        response = self.client.post(
            f"{reverse('hr_dashboard')}?tab=students&action=generate_student_qr&id={self.student.id}",
            {
                'organization_name': 'WebCos Software Solutions',
                'internship_course_name': 'Secure QR Internship',
                'department_domain': 'Python + Django',
                'internship_duration': '8 weeks',
                'completion_date': timezone.localdate().isoformat(),
            },
        )
        self.assertRedirects(response, reverse('all_students_dashboard'))
        return StudentVerification.objects.get(student=self.student)

    def test_hr_manually_generates_one_active_student_qr(self):
        verification = self.generate_student_qr()
        self.assertEqual(verification.status, 'active')
        self.assertTrue(verification.qr_code)
        self.assertTrue(verification.verification_token)

        response = self.client.get(reverse('verify_student_token', args=[verification.verification_token]))
        self.assertContains(response, 'Verified Certificate')
        self.assertContains(response, 'QR Student')
        self.assertContains(response, 'Secure QR Internship')
        self.assertEqual(StudentVerificationAttempt.objects.filter(was_successful=True).count(), 1)

    def test_regenerating_student_qr_invalidates_previous_token(self):
        verification = self.generate_student_qr()
        old_token = verification.verification_token

        self.client.force_login(self.hr)
        response = self.client.get(
            f"{reverse('hr_dashboard')}?tab=students&action=regenerate_student_qr&id={verification.id}"
        )
        self.assertRedirects(response, reverse('all_students_dashboard'))
        verification.refresh_from_db()
        self.assertNotEqual(old_token, verification.verification_token)

        invalid_response = self.client.get(reverse('verify_student_token', args=[old_token]))
        self.assertContains(invalid_response, 'Verification Failed')
        self.assertNotContains(invalid_response, 'QR Student')

    def test_student_qr_documents_and_downloads_require_active_qr(self):
        verification = self.generate_student_qr()
        document = StudentVerificationDocument.objects.create(
            verification=verification,
            document_type=self.doc_type,
            title='Internship Completion Certificate',
            file=SimpleUploadedFile('completion.pdf', b'completion certificate', content_type='application/pdf'),
            is_approved=True,
            uploaded_by=self.hr,
        )

        response = self.client.get(reverse('verify_student_token', args=[verification.verification_token]))
        self.assertContains(response, 'Internship Completion Certificate')

        download_response = self.client.get(
            reverse('download_student_verification_document', args=[verification.verification_token, document.id])
        )
        self.assertEqual(download_response.status_code, 200)

        self.client.force_login(self.hr)
        png_response = self.client.get(reverse('download_student_qr', args=[verification.id, 'png']))
        self.assertEqual(png_response.status_code, 200)
        pdf_response = self.client.get(reverse('download_student_qr', args=[verification.id, 'pdf']))
        self.assertEqual(pdf_response.status_code, 200)

        verification.status = 'disabled'
        verification.save(update_fields=['status'])
        disabled_response = self.client.get(reverse('verify_student_token', args=[verification.verification_token]))
        self.assertContains(disabled_response, 'Verification Failed')
