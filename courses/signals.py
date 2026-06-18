from django.contrib.auth import get_user_model
from django.db.models.signals import post_save, post_delete, pre_save

from django.dispatch import receiver

from .models import (
    HRProfile,
    StudentProfile,
    InstructorProfile,
    TeamProfile,
    Certificate,
    InternshipLetter,
)
from .emails import (
    send_welcome_email,
    send_account_updated_email,
    send_account_deleted_email,
    send_certificate_uploaded_email,
    send_certificate_updated_email,
    send_certificate_deleted_email,
    send_internship_letter_uploaded_email,
    send_internship_letter_updated_email,
    send_internship_letter_deleted_email,
)

# ---------------------------------------------------------------------------
# User lifecycle signals
# ---------------------------------------------------------------------------
@receiver(post_save, sender=get_user_model())
def create_user_profiles(sender, instance, created, **kwargs):
    """Create corresponding profiles automatically when a new user is created based on role.
    Also send welcome email on creation and account update email on modification.
    """
    if created:
        if instance.role == 'STUDENT':
            StudentProfile.objects.get_or_create(user=instance)
        elif instance.role == 'INSTRUCTOR':
            InstructorProfile.objects.get_or_create(user=instance)
        elif instance.role == 'HR':
            HRProfile.objects.get_or_create(user=instance)
        elif instance.role == 'TEAM':
            TeamProfile.objects.get_or_create(user=instance)
        # Welcome email on account creation
        send_welcome_email(instance)
    else:
        # Account update email (e.g., role change, email change)
        send_account_updated_email(instance)

@receiver(post_delete, sender=get_user_model())
def delete_user_profile(sender, instance, **kwargs):
    """Send a goodbye email when a user account is deleted."""
    send_account_deleted_email(instance)

# ---------------------------------------------------------------------------
# Certificate lifecycle signals
# ---------------------------------------------------------------------------


@receiver(pre_save, sender=Certificate)
def certificate_pre_save(sender, instance, **kwargs):
    """Store previous issue_date before save to detect changes."""
    if not instance.pk:
        # New object, nothing to store
        instance._old_issue_date = None
        return
    try:
        old = Certificate.objects.get(pk=instance.pk)
        instance._old_issue_date = old.issue_date
    except Certificate.DoesNotExist:
        instance._old_issue_date = None

@receiver(post_save, sender=Certificate)
def certificate_post_save(sender, instance, created, **kwargs):
    """Certificate emails are intentionally disabled.

    HR/Admin approval now controls certificate publication through the
    InternshipVerification workflow. Creating or updating document records must
    not automatically email certificates to interns.
    """
    return




@receiver(post_delete, sender=Certificate)
def certificate_deleted(sender, instance, **kwargs):
    """Notify the student that their certificate has been removed."""
    return

# ---------------------------------------------------------------------------
# Internship Letter lifecycle signals
# ---------------------------------------------------------------------------
@receiver(post_save, sender=InternshipLetter)
def internship_letter_created_or_updated(sender, instance, created, **kwargs):
    """Internship document emails are intentionally disabled."""
    return

@receiver(post_delete, sender=InternshipLetter)
def internship_letter_deleted(sender, instance, **kwargs):
    """Notify the student when an internship letter is removed."""
    return

# ---------------------------------------------------------------------------
# Workshop Registration email on certificate upload (already handled elsewhere)
# ---------------------------------------------------------------------------
# Existing logic for workshop registration emails lives in courses/views.py and uses the
# function send_workshop_certificate_email. No additional signals are required here.

# End of signals file
