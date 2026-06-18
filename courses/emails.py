"""
WebCos LMS - Email Gateway
Sends professional HTML emails for all automated notifications.
Uses synchronous SMTP sends for maximum reliability.
"""
import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

logger = logging.getLogger(__name__)


def _safe_send(msg, label="email"):
    """Send an EmailMultiAlternatives message with full error reporting."""
    try:
        result = msg.send(fail_silently=False)
        print(f"[EMAIL OK] {label} => {msg.to} (result={result})")
        logger.info(f"[EMAIL OK] {label} => {msg.to}")
        return result
    except Exception as e:
        print(f"[EMAIL FAIL] {label} => {msg.to}: {type(e).__name__}: {e}")
        logger.error(f"[EMAIL FAIL] {label} => {msg.to}: {e}", exc_info=True)
        return 0


def send_welcome_email(user):
    """Send a professional HTML welcome email to the user when their account is created."""
    if not user.email:
        print(f"[EMAIL SKIP] Welcome: user {user.username} has no email")
        return
        
    domain = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')
    
    if user.role == 'STUDENT':
        login_url = f"{domain}/student/login/"
        portal_name = "Student Portal"
    elif user.role == 'WORKSHOP':
        login_url = f"{domain}/workshop/login/"
        portal_name = "Workshop Participant Portal"
    else:
        login_url = f"{domain}/staff/login/"
        portal_name = "Staff Portal"
        
    subject = 'Welcome to WebCos - Account Created Successfully!'
    
    text_content = (
        f'Hi {user.first_name or user.username},\n\n'
        f'Your WebCos account has been successfully created.\n'
        f'Username: {user.username}\n'
        f'Role: {user.get_role_display()}\n'
        f'You can access your portal here: {login_url}\n\n'
        'Regards,\nWebCos Team'
    )
    
    html_content = f"""
    <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;">
        <div style="text-align: center; border-bottom: 2px solid #f1f5f9; padding-bottom: 16px; margin-bottom: 24px;">
            <h2 style="color: #0d6efd; margin: 0; font-weight: 700;">WebCos Software Solutions</h2>
            <p style="color: #64748b; margin: 4px 0 0; font-size: 0.9rem;">LMS &amp; Career Portal</p>
        </div>
        <h3 style="color: #0f172a; margin-top: 0;">Welcome, {user.first_name or user.username}!</h3>
        <p style="color: #334155; line-height: 1.6; font-size: 0.95rem;">
            Your account on WebCos has been successfully created. You can now access your customized dashboard.
        </p>
        
        <div style="background-color: #f8fafc; padding: 16px; border-radius: 12px; margin: 20px 0; border: 1px solid #e2e8f0;">
            <h4 style="margin: 0 0 12px; color: #64748b; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;">Account Information</h4>
            <table style="width: 100%; font-size: 0.9rem; border-collapse: collapse;">
                <tr>
                    <td style="padding: 4px 0; color: #64748b; width: 120px;">Username:</td>
                    <td style="padding: 4px 0; color: #0f172a; font-weight: 600;">{user.username}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0; color: #64748b;">Account Type:</td>
                    <td style="padding: 4px 0; color: #0f172a; font-weight: 600;">{user.get_role_display()}</td>
                </tr>
            </table>
        </div>
        
        <div style="text-align: center; margin: 28px 0;">
            <a href="{login_url}" style="background-color: #0d6efd; color: #ffffff; padding: 12px 28px; border-radius: 30px; text-decoration: none; font-weight: 600; font-size: 0.9rem; display: inline-block;">
                Login to {portal_name}
            </a>
        </div>
        
        <div style="border-top: 1px solid #f1f5f9; padding-top: 16px; margin-top: 28px; font-size: 0.8rem; color: #94a3b8; text-align: center;">
            This is an automated notification from WebCos LMS.
        </div>
    </div>
    """
    
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    _safe_send(msg, f"Welcome to {user.username}")


def send_student_registered_email(user):
    """Fallback legacy support, now calls unified send_welcome_email."""
    send_welcome_email(user)


def send_certificate_uploaded_email(user, certificate):
    """Send an email with the PDF Certificate. Public verification uses the student QR."""
    print(f"[EMAIL] send_certificate_uploaded_email called for user={user.username}, email={user.email}, cert={certificate.name}")
    
    if not user.email:
        print(f"[EMAIL SKIP] Certificate: user {user.username} has no email")
        return
    if not certificate.file:
        print(f"[EMAIL SKIP] Certificate: cert {certificate.id} has no file")
        return
    subject = f'Certificate Uploaded: {certificate.name}'
    
    text_content = (
        f'Hi {user.first_name or user.username},\n\n'
        f'Your certificate for "{certificate.name}" has been uploaded to your dashboard.\n'
        f'Verification ID: {certificate.verification_id}\n'
        'Public verification is available through your student QR code issued by HR/Admin.\n\n'
        'Regards,\nWebCos HR Team'
    )
    
    html_content = f"""
    <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;">
        <div style="text-align: center; border-bottom: 2px solid #f1f5f9; padding-bottom: 16px; margin-bottom: 24px;">
            <h2 style="color: #0d6efd; margin: 0; font-weight: 700;">WebCos Software Solutions</h2>
            <p style="color: #64748b; margin: 4px 0 0; font-size: 0.9rem;">LMS &amp; Career Portal</p>
        </div>
        <h3 style="color: #0f172a; margin-top: 0;">Congratulations, {user.first_name or user.username}!</h3>
        <p style="color: #334155; line-height: 1.6; font-size: 0.95rem;">
            Your official course certificate for <strong>"{certificate.name}"</strong> has been successfully uploaded and registered on our public directory.
        </p>
        
        <div style="background-color: #f8fafc; padding: 16px; border-radius: 12px; margin: 20px 0; border: 1px solid #e2e8f0;">
            <h4 style="margin: 0 0 12px; color: #64748b; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;">Credential Details</h4>
            <table style="width: 100%; font-size: 0.9rem; border-collapse: collapse;">
                <tr>
                    <td style="padding: 4px 0; color: #64748b; width: 120px;">Recipient:</td>
                    <td style="padding: 4px 0; color: #0f172a; font-weight: 600;">{user.first_name} {user.last_name or ''}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0; color: #64748b;">Verification ID:</td>
                    <td style="padding: 4px 0; color: #3b82f6; font-family: monospace; font-size: 0.8rem;">{certificate.verification_id}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0; color: #64748b;">Issue Date:</td>
                    <td style="padding: 4px 0; color: #0f172a;">{(certificate.issue_date or certificate.uploaded_at).strftime('%d %B %Y')}</td>
                </tr>
            </table>
        </div>
        
        <p style="color: #334155; line-height: 1.6; font-size: 0.95rem; margin-bottom: 24px;">
            Your PDF certificate file has been attached to this email. Public credential verification is available through your student QR code issued by HR/Admin.
        </p>
        
        <div style="border-top: 1px solid #f1f5f9; padding-top: 16px; margin-top: 28px; font-size: 0.8rem; color: #94a3b8; text-align: center;">
            This is an automated notification from WebCos LMS.
        </div>
    </div>
    """
    
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    
    # Attach certificate file
    try:
        msg.attach_file(certificate.file.path)
        print(f"[EMAIL] Attached cert file: {certificate.file.path}")
    except Exception as e:
        print(f"[EMAIL WARN] Failed to attach cert file: {e}")
    _safe_send(msg, f"Certificate '{certificate.name}' to {user.username}")


def send_internship_letter_uploaded_email(user, letter):
    """Send an email with the PDF Internship Document. Public verification uses the student QR."""
    print(f"[EMAIL] send_internship_letter_uploaded_email called for user={user.username}, email={user.email}, letter={letter.title}")
    
    if not user.email:
        print(f"[EMAIL SKIP] Internship: user {user.username} has no email")
        return
    if not letter.file:
        print(f"[EMAIL SKIP] Internship: letter {letter.id} has no file")
        return
    subject = f'Internship Document Issued: {letter.title}'
    
    text_content = (
        f'Hi {user.first_name or user.username},\n\n'
        f'Your internship document "{letter.title}" ({letter.get_document_type_display()}) has been uploaded to your dashboard.\n'
        f'Verification ID: {letter.verification_id}\n'
        'Public verification is available through your student QR code issued by HR/Admin.\n\n'
        'Regards,\nWebCos HR Team'
    )
    
    html_content = f"""
    <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;">
        <div style="text-align: center; border-bottom: 2px solid #f1f5f9; padding-bottom: 16px; margin-bottom: 24px;">
            <h2 style="color: #10b981; margin: 0; font-weight: 700;">WebCos Software Solutions</h2>
            <p style="color: #64748b; margin: 4px 0 0; font-size: 0.9rem;">Internship &amp; LMS Portal</p>
        </div>
        <h3 style="color: #0f172a; margin-top: 0;">Dear {user.first_name or user.username},</h3>
        <p style="color: #334155; line-height: 1.6; font-size: 0.95rem;">
            We are pleased to inform you that your official internship document <strong>"{letter.title}"</strong> ({letter.get_document_type_display()}) has been successfully issued by the HR department.
        </p>
        
        <div style="background-color: #f8fafc; padding: 16px; border-radius: 12px; margin: 20px 0; border: 1px solid #e2e8f0;">
            <h4 style="margin: 0 0 12px; color: #64748b; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;">Document Details</h4>
            <table style="width: 100%; font-size: 0.9rem; border-collapse: collapse;">
                <tr>
                    <td style="padding: 4px 0; color: #64748b; width: 120px;">Recipient:</td>
                    <td style="padding: 4px 0; color: #0f172a; font-weight: 600;">{user.first_name} {user.last_name or ''}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0; color: #64748b;">Document Type:</td>
                    <td style="padding: 4px 0; color: #0f172a;">{letter.get_document_type_display()}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0; color: #64748b;">Verification ID:</td>
                    <td style="padding: 4px 0; color: #10b981; font-family: monospace; font-size: 0.8rem;">{letter.verification_id}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0; color: #64748b;">Issue Date:</td>
                    <td style="padding: 4px 0; color: #0f172a;">{(letter.issue_date or letter.uploaded_at).strftime('%d %B %Y')}</td>
                </tr>
            </table>
        </div>
        
        <p style="color: #334155; line-height: 1.6; font-size: 0.95rem; margin-bottom: 24px;">
            Your official PDF document is attached to this email. Public verification is available through your student QR code issued by HR/Admin.
        </p>
        
        <div style="border-top: 1px solid #f1f5f9; padding-top: 16px; margin-top: 28px; font-size: 0.8rem; color: #94a3b8; text-align: center;">
            This is an automated notification from WebCos HR Department.
        </div>
    </div>
    """
    
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    
    # Attach letter file
    try:
        msg.attach_file(letter.file.path)
        print(f"[EMAIL] Attached letter file: {letter.file.path}")
    except Exception as e:
        print(f"[EMAIL WARN] Failed to attach letter file: {e}")
    _safe_send(msg, f"Internship '{letter.title}' to {user.username}")

def send_account_updated_email(user):
    """Send an email notifying the user that their account information was updated."""
    if not user.email:
        print(f"[EMAIL SKIP] Account update: user {user.username} has no email")
        return
    domain = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')
    login_url = f"{domain}/login/"
    subject = 'Your WebCos Account Has Been Updated'
    text_content = (
        f"Hi {user.first_name or user.username},\n\n"
        "Your account details have been updated. If you did not request this change, please contact support.\n\n"
        f"Login here: {login_url}\n\n"
        "Regards,\nWebCos Team"
    )
    html_content = f"""
    <div style=\"font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;\">
        <h3 style=\"color: #0f172a;\">Your account information has been updated</h3>
        <p style=\"color: #334155;\">If you did not make this change, please contact our support team immediately.</p>
        <div style=\"text-align: center; margin: 28px 0;\">
            <a href=\"{login_url}\" style=\"background-color: #0d6efd; color: #ffffff; padding: 12px 28px; border-radius: 30px; text-decoration: none;\">Login to WebCos</a>
        </div>
        <p style=\"font-size: 0.8rem; color: #94a3b8;\">This is an automated notification from WebCos LMS.</p>
    </div>
    """
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    _safe_send(msg, f"Account updated for {user.username}")

def send_account_deleted_email(user):
    """Send an email notifying the user that their account has been deleted."""
    if not user.email:
        print(f"[EMAIL SKIP] Account deletion: user {user.username} has no email")
        return
    subject = 'Your WebCos Account Has Been Deleted'
    text_content = (
        f"Hi {user.first_name or user.username},\n\n"
        "Your account on WebCos LMS has been permanently deleted. If this was unexpected, please contact support.\n\n"
        "Regards,\nWebCos Team"
    )
    html_content = f"""
    <div style=\"font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;\">
        <h3 style=\"color: #dc2626;\">Account Deleted</h3>
        <p style=\"color: #334155;\">Your account has been removed from our system.</p>
        <p style=\"font-size: 0.8rem; color: #94a3b8;\">This is an automated notification from WebCos LMS.</p>
    </div>
    """
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    _safe_send(msg, f"Account deleted for {user.username}")

def send_certificate_updated_email(user, certificate):
    """Send an email when a certificate is updated (e.g., re‑issued)."""
    if not user.email:
        print(f"[EMAIL SKIP] Certificate update: user {user.username} has no email")
        return
    if not certificate.file:
        print(f"[EMAIL SKIP] Certificate update: cert {certificate.id} has no file")
        return
    subject = f'Certificate Updated: {certificate.name}'
    text_content = f"""Hi {user.first_name or user.username},\n\nYour certificate "{certificate.name}" has been updated.\nVerification ID: {certificate.verification_id}\nIssue Date: {certificate.issue_date.strftime('%d %B %Y') if certificate.issue_date else certificate.uploaded_at.strftime('%d %B %Y')}\nPublic verification is available through your student QR code issued by HR/Admin.\n\nRegards,\nWebCos HR Team"""
    html_content = f"""
    <div style=\"font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;\">
        <h3 style=\"color: #0d6efd;\">Your certificate has been updated</h3>
        <p style=\"color: #334155;\">Please find the updated certificate attached.</p>
        <p style=\"color: #64748b;\">Public verification is available through your student QR code issued by HR/Admin.</p>
    </div>
    """
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    try:
        msg.attach_file(certificate.file.path)
    except Exception as e:
        print(f"[EMAIL WARN] Failed to attach updated cert file: {e}")
    _safe_send(msg, f"Certificate updated '{certificate.name}' to {user.username}")

def send_internship_letter_updated_email(user, letter):
    """Send an email when an internship letter is updated or re‑issued."""
    if not user.email:
        print(f"[EMAIL SKIP] Internship update: user {user.username} has no email")
        return
    if not letter.file:
        print(f"[EMAIL SKIP] Internship update: letter {letter.id} has no file")
        return
    subject = f'Internship Document Updated: {letter.title}'
    issue_date_val = letter.issue_date or letter.uploaded_at
    issue_date_str = issue_date_val.strftime('%d %B %Y')
    text_content = f"""Hi {user.first_name or user.username},\n\nYour internship document "{letter.title}" has been updated.\nVerification ID: {letter.verification_id}\nIssue Date: {issue_date_str}\nPublic verification is available through your student QR code issued by HR/Admin.\n\nRegards,\nWebCos HR Team"""
    html_content = f"""
    <div style=\"font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;\">
        <h3 style=\"color: #10b981;\">Internship Document Updated</h3>
        <p style=\"color: #334155;\">Please find the updated document attached.</p>
        <p style=\"color: #64748b; font-size: 0.9rem; margin-bottom: 20px;\">Issue Date: {issue_date_str}</p>
        <p style=\"color: #64748b;\">Public verification is available through your student QR code issued by HR/Admin.</p>
    </div>
    """
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    try:
        msg.attach_file(letter.file.path)
    except Exception as e:
        print(f"[EMAIL WARN] Failed to attach updated letter file: {e}")
    _safe_send(msg, f"Internship updated '{letter.title}' to {user.username}")




def send_workshop_registered_email(registration):
    """Send email confirmation to the student when they register for a workshop."""
    user = registration.user
    workshop = registration.workshop
    if not user.email:
        print(f"[EMAIL SKIP] Workshop reg: user {user.username} has no email")
        return
        
    domain = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')
    workshop_url = f"{domain}/workshops/{workshop.id}/"
    
    subject = f'Registered Successfully: {workshop.title}'
    
    text_content = (
        f'Hi {user.first_name or user.username},\n\n'
        f'You have registered successfully for the workshop "{workshop.title}".\n'
        f'Starts At: {workshop.starts_at.strftime("%d %B %Y %I:%M %p")}\n'
        f'You can join/view the live details here: {workshop_url}\n\n'
        'Regards,\nWebCos Team'
    )
    
    html_content = f"""
    <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;">
        <div style="text-align: center; border-bottom: 2px solid #f1f5f9; padding-bottom: 16px; margin-bottom: 24px;">
            <h2 style="color: #ea580c; margin: 0; font-weight: 700;">WebCos Software Solutions</h2>
            <p style="color: #64748b; margin: 4px 0 0; font-size: 0.9rem;">Live Workshops &amp; Training</p>
        </div>
        <h3 style="color: #0f172a; margin-top: 0;">Hi {user.first_name or user.username},</h3>
        <p style="color: #334155; line-height: 1.6; font-size: 0.95rem;">
            You have successfully registered for our upcoming live workshop: <strong>"{workshop.title}"</strong>.
        </p>
        
        <div style="background-color: #f8fafc; padding: 16px; border-radius: 12px; margin: 20px 0; border: 1px solid #e2e8f0;">
            <h4 style="margin: 0 0 12px; color: #64748b; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;">Workshop Schedule</h4>
            <table style="width: 100%; font-size: 0.9rem; border-collapse: collapse;">
                <tr>
                    <td style="padding: 4px 0; color: #64748b; width: 120px;">Title:</td>
                    <td style="padding: 4px 0; color: #0f172a; font-weight: 600;">{workshop.title}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0; color: #64748b;">Starts At:</td>
                    <td style="padding: 4px 0; color: #0f172a; font-weight: 600;">{workshop.starts_at.strftime('%d %B %Y %I:%M %p')}</td>
                </tr>
            </table>
        </div>
        
        <p style="color: #334155; line-height: 1.6; font-size: 0.95rem; margin-bottom: 24px;">
            Please mark your calendar. You can view the workshop instructions and access the live link directly through your portal.
        </p>
        
        <div style="text-align: center; margin: 28px 0;">
            <a href="{workshop_url}" style="background-color: #ea580c; color: #ffffff; padding: 12px 28px; border-radius: 30px; text-decoration: none; font-weight: 600; font-size: 0.9rem; display: inline-block;">
                View Workshop Details
            </a>
        </div>
        
        <div style="border-top: 1px solid #f1f5f9; padding-top: 16px; margin-top: 28px; font-size: 0.8rem; color: #94a3b8; text-align: center;">
            This is an automated notification from WebCos Workshops.
        </div>
    </div>
    """
    
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    _safe_send(msg, f"Workshop reg '{workshop.title}' to {user.username}")


def send_workshop_certificate_email(registration):
    """Send workshop attendance certificate via email."""
    user = registration.user
    if not user.email:
        print(f"[EMAIL SKIP] Workshop cert: user {user.username} has no email")
        return
    if not registration.certificate_file:
        print(f"[EMAIL SKIP] Workshop cert: registration {registration.id} has no file")
        return
        
    msg = EmailMultiAlternatives(
        subject=f'Workshop Attendance Certificate: {registration.workshop.title}',
        body=(
            f'Hi {user.first_name or user.username},\n\n'
            f'Congratulations! Your certificate of attendance for the workshop "{registration.workshop.title}" is attached. '
            'You can also download it anytime from your Workshop Participant dashboard.\n\n'
            'Regards,\nWebCos HR Team'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    try:
        msg.attach_file(registration.certificate_file.path)
        print(f"[EMAIL] Attached workshop cert file: {registration.certificate_file.path}")
    except Exception as e:
        print(f"[EMAIL WARN] Failed to attach workshop cert file: {e}")

    _safe_send(msg, f"Workshop cert '{registration.workshop.title}' to {user.username}")


def send_certificate_deleted_email(user, certificate_name):
    """Send an email notifying the user that a certificate was deleted/removed."""
    if not user.email:
        print(f"[EMAIL SKIP] Certificate delete: user {user.username} has no email")
        return
    subject = 'Your Certificate Has Been Removed'
    text_content = (
        f"Hi {user.first_name or user.username},\n\n"
        f"The certificate '{certificate_name}' has been deleted from your profile. If you believe this is an error, please contact support.\n\n"
        "Regards,\nWebCos Team"
    )
    html_content = f"""
    <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;">
        <h3 style="color: #dc2626;">Certificate Removal Notice</h3>
        <p style="color: #334155;">The certificate "{certificate_name}" has been removed from your WebCos profile.</p>
        <p style="font-size: 0.8rem; color: #94a3b8;">If this was unexpected, please contact the administrator.</p>
    </div>
    """
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    _safe_send(msg, f"Certificate deleted '{certificate_name}' for {user.username}")


def send_internship_letter_deleted_email(user, letter_title):
    """Send an email notifying the user that an internship letter was deleted/removed."""
    if not user.email:
        print(f"[EMAIL SKIP] Letter delete: user {user.username} has no email")
        return
    subject = 'Your Internship Letter Has Been Removed'
    text_content = (
        f"Hi {user.first_name or user.username},\n\n"
        f"The internship document '{letter_title}' has been deleted from your account. If this was unexpected, please contact support.\n\n"
        "Regards,\nWebCos Team"
    )
    html_content = f"""
    <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 16px; background-color: #ffffff;">
        <h3 style="color: #dc2626;">Internship Document Removal Notice</h3>
        <p style="color: #334155;">Your internship document "{letter_title}" has been removed from WebCos.</p>
        <p style="font-size: 0.8rem; color: #94a3b8;">If this was unexpected, please contact support.</p>
    </div>
    """
    msg = EmailMultiAlternatives(subject, text_content, settings.DEFAULT_FROM_EMAIL, [user.email])
    msg.attach_alternative(html_content, "text/html")
    _safe_send(msg, f"Internship letter deleted '{letter_title}' for {user.username}")
