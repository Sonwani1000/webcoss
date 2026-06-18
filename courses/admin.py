from django.contrib import admin
from django.utils.html import format_html
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth import get_user_model
from .models import (
    CustomUser, Course, HRProfile, UserProfile, Enrollment,
    Workshop, WorkshopRegistration, StudentProfile, InstructorProfile,
    Certificate, InternshipLetter, Notification, InternshipVerification,
    VerificationDocument, VerificationDocumentType, VerificationHistory,
    StudentVerification, StudentVerificationDocument, StudentVerificationHistory,
    StudentVerificationAttempt
)


# Unregister the default User admin if it exists (for safety)
try:
    admin.site.unregister(get_user_model())
except admin.sites.NotRegistered:
    pass

@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff')
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Role Info", {'fields': ('role',)}),
    )


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'instructor')
    list_filter = ('category',)
    search_fields = ('title',)

@admin.register(HRProfile)
class HRProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'photo')
    readonly_fields = ('photo_preview',)
    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="height:50px;"/>', obj.photo.url)
        return "No Image"
    photo_preview.short_description = 'Photo'

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone')
    search_fields = ('user__username', 'user__email')

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone')
    search_fields = ('user__username', 'user__email')

@admin.register(InstructorProfile)
class InstructorProfileAdmin(admin.ModelAdmin):
    list_display = ('name', 'short_description', 'designation', 'user')
    search_fields = ('name', 'user__username', 'user__email')
    list_filter = ('short_description', 'designation')

@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('student', 'name', 'issue_date', 'uploaded_at')
    search_fields = ('student__username', 'name')
    list_filter = ('issue_date', 'uploaded_at')
    readonly_fields = ('qr_code_preview',)
    def qr_code_preview(self, obj):
        if obj.qr_code:
            return format_html('<img src="{}" style="height:80px;"/>', obj.qr_code.url)
        return "No QR"
    qr_code_preview.short_description = 'QR Code'
    actions = ['generate_qr_code_action']
    def generate_qr_code_action(self, request, queryset):
        from .utils import create_qr
        from django.core.files.base import ContentFile
        from django.contrib import messages
        for cert in queryset:
            # Force regeneration
            verification_id = cert.verification_id
            qr_image = create_qr(str(verification_id))
            cert.qr_code.save(f'qr_{verification_id}.png', ContentFile(qr_image.read()), save=True)
        self.message_user(request, "QR codes regenerated for selected certificates.")
    generate_qr_code_action.short_description = "Generate/Re‑generate QR Code"

@admin.register(InternshipLetter)
class InternshipLetterAdmin(admin.ModelAdmin):
    list_display = ('student', 'title', 'document_type', 'issue_date', 'uploaded_at')
    search_fields = ('student__username', 'title')
    list_filter = ('document_type', 'issue_date', 'uploaded_at')
    readonly_fields = ('qr_code_preview',)
    def qr_code_preview(self, obj):
        if obj.qr_code:
            return format_html('<img src="{}" style="height:80px;"/>', obj.qr_code.url)
        return "No QR"
    qr_code_preview.short_description = 'QR Code'
    actions = ['generate_qr_code_action']
    def generate_qr_code_action(self, request, queryset):
        from .utils import create_qr
        from django.core.files.base import ContentFile
        from django.contrib import messages
        for letter in queryset:
            verification_id = letter.verification_id
            qr_image = create_qr(str(verification_id))
            letter.qr_code.save(f'qr_{verification_id}.png', ContentFile(qr_image.read()), save=True)
        self.message_user(request, "QR codes regenerated for selected internship letters.")
    generate_qr_code_action.short_description = "Generate/Re‑generate QR Code"

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message', 'is_read', 'created_at')
    list_filter = ('is_read',)

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'course', 'internship_id', 'status')


@admin.register(VerificationDocumentType)
class VerificationDocumentTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active', 'sort_order')
    list_filter = ('is_active',)
    search_fields = ('name', 'code')
    prepopulated_fields = {'code': ('name',)}


class VerificationDocumentInline(admin.TabularInline):
    model = VerificationDocument
    extra = 0


class VerificationHistoryInline(admin.TabularInline):
    model = VerificationHistory
    extra = 0
    readonly_fields = ('actor', 'action', 'note', 'created_at')
    can_delete = False


@admin.register(InternshipVerification)
class InternshipVerificationAdmin(admin.ModelAdmin):
    list_display = ('student', 'enrollment', 'status', 'downloads_enabled', 'approved_by', 'approved_at')
    list_filter = ('status', 'downloads_enabled', 'approved_at')
    search_fields = ('student__username', 'student__email', 'verification_id', 'verification_token')
    readonly_fields = ('verification_id', 'verification_token', 'qr_code_preview', 'created_at', 'updated_at')
    inlines = [VerificationDocumentInline, VerificationHistoryInline]

    def qr_code_preview(self, obj):
        if obj.qr_code:
            return format_html('<img src="{}" style="height:100px;"/>', obj.qr_code.url)
        return "No QR"
    qr_code_preview.short_description = 'QR Code'


@admin.register(VerificationDocument)
class VerificationDocumentAdmin(admin.ModelAdmin):
    list_display = ('verification', 'document_type', 'title', 'is_published', 'uploaded_by', 'uploaded_at')
    list_filter = ('document_type', 'is_published', 'uploaded_at')
    search_fields = ('title', 'verification__student__username')


@admin.register(VerificationHistory)
class VerificationHistoryAdmin(admin.ModelAdmin):
    list_display = ('verification', 'actor', 'action', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('verification__student__username', 'action', 'note')


class StudentVerificationDocumentInline(admin.TabularInline):
    model = StudentVerificationDocument
    extra = 0


class StudentVerificationHistoryInline(admin.TabularInline):
    model = StudentVerificationHistory
    extra = 0
    readonly_fields = ('actor', 'action', 'note', 'created_at')
    can_delete = False


@admin.register(StudentVerification)
class StudentVerificationAdmin(admin.ModelAdmin):
    list_display = ('student', 'status', 'organization_name', 'generated_by', 'generated_at')
    list_filter = ('status', 'generated_at')
    search_fields = ('student__username', 'student__email', 'verification_id', 'verification_token')
    readonly_fields = ('verification_id', 'verification_token', 'qr_code_preview', 'generated_at', 'updated_at')
    inlines = [StudentVerificationDocumentInline, StudentVerificationHistoryInline]

    def qr_code_preview(self, obj):
        if obj.qr_code:
            return format_html('<img src="{}" style="height:100px;"/>', obj.qr_code.url)
        return "No QR"
    qr_code_preview.short_description = 'QR Code'


@admin.register(StudentVerificationDocument)
class StudentVerificationDocumentAdmin(admin.ModelAdmin):
    list_display = ('verification', 'document_type', 'title', 'is_approved', 'uploaded_by', 'uploaded_at')
    list_filter = ('document_type', 'is_approved', 'uploaded_at')
    search_fields = ('title', 'verification__student__username')


@admin.register(StudentVerificationHistory)
class StudentVerificationHistoryAdmin(admin.ModelAdmin):
    list_display = ('verification', 'actor', 'action', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('verification__student__username', 'action', 'note')


@admin.register(StudentVerificationAttempt)
class StudentVerificationAttemptAdmin(admin.ModelAdmin):
    list_display = ('token', 'verification', 'was_successful', 'ip_address', 'attempted_at')
    list_filter = ('was_successful', 'attempted_at')
    search_fields = ('token', 'verification__student__username', 'ip_address', 'user_agent')
    readonly_fields = ('verification', 'token', 'was_successful', 'ip_address', 'user_agent', 'attempted_at')

@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ('title', 'starts_at', 'is_open')

@admin.register(WorkshopRegistration)
class WorkshopRegistrationAdmin(admin.ModelAdmin):
    list_display = ('user', 'workshop', 'attended')
