from django.urls import path

from . import views

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('courses/', views.CourseListView.as_view(), name='course_list'),
    path('courses/<int:pk>/', views.CourseDetailView.as_view(), name='course_detail'),
    path('courses/<int:pk>/enroll/', views.EnrollCourseView.as_view(), name='enroll'),
    path('instructors/', views.InstructorListView.as_view(), name='instructor_list'),
    path('workshops/', views.WorkshopListView.as_view(), name='workshop_list'),
    path('workshops/<int:pk>/', views.WorkshopDetailView.as_view(), name='workshop_detail'),
    path('workshops/<int:pk>/register/', views.RegisterWorkshopView.as_view(), name='register_workshop'),
    
    # Dashboards
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('dashboard/instructor/', views.instructor_dashboard, name='instructor_dashboard'),
    path('dashboard/hr/', views.hr_dashboard, name='hr_dashboard'),
    path('dashboard/hr/students/', views.all_students_dashboard, name='all_students_dashboard'),
    path('dashboard/hr/workshops/', views.workshops_dashboard, name='workshops_dashboard'),
    path('dashboard/hr/workshop-candidates/', views.workshop_candidates_dashboard, name='workshop_candidates_dashboard'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/workshop/', views.workshop_dashboard, name='workshop_dashboard'),
    path('dashboard/team/', views.team_dashboard, name='team_dashboard'),
    
    # HR specific operations
    path('dashboard/hr/enrollments/<int:pk>/', views.hr_update_enrollment, name='hr_update_enrollment'),
    path('dashboard/hr/workshops/create/', views.hr_workshop_create, name='hr_workshop_create'),
    path('dashboard/hr/workshops/registrations/<int:pk>/', views.hr_workshop_certificate, name='hr_workshop_certificate'),
    
    # Contact
    path('contact/', views.contact, name='contact'),
    
    # Document Verification (public)
    path('verify/<str:token>/', views.verify_student_token, name='verify_student_token'),
    path('verify-token/<str:token>/', views.verify_token, name='verify_token'),
    path('verify-token/<str:token>/documents/<int:document_id>/download/', views.download_verification_document, name='download_verification_document'),
    path('verify/<str:token>/documents/<int:document_id>/download/', views.download_student_verification_document, name='download_student_verification_document'),
    path('dashboard/hr/student-verifications/<int:pk>/qr.<str:file_format>', views.download_student_qr, name='download_student_qr'),
    
    # Auth: Student
    path('student/login/', views.StudentLoginView.as_view(), name='student_login'),
    path('student/register/', views.StudentRegisterView.as_view(), name='student_register'),
    
    # Auth: Workshop Participant
    path('workshop/login/', views.WorkshopLoginView.as_view(), name='workshop_login'),
    path('workshop/register/', views.WorkshopRegisterView.as_view(), name='workshop_register'),
    
    # Auth: Staff (Instructor, HR, Team)
    path('staff/login/', views.StaffLoginView.as_view(), name='staff_login'),
    
    # Logout
    path('logout/', views.logout_view, name='logout'),
]
from django.conf import settings
from django.conf.urls.static import static

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
