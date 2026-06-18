"""
Comprehensive email diagnostics for WebCos LMS.

Run manually with:
    python test_email_flow.py

The module is import-safe so Django test discovery does not open SMTP
connections or send emails.
"""
import os
import sys
import time


def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'webcos_lms.settings')

    import django
    django.setup()

    from django.conf import settings
    from django.core.mail import EmailMultiAlternatives, get_connection

    print("=" * 60)
    print("STEP 1: Django Email Settings")
    print("=" * 60)
    print(f"  EMAIL_BACKEND     = {settings.EMAIL_BACKEND}")
    print(f"  EMAIL_HOST        = {settings.EMAIL_HOST}")
    print(f"  EMAIL_PORT        = {settings.EMAIL_PORT}")
    print(f"  EMAIL_USE_SSL     = {settings.EMAIL_USE_SSL}")
    print(f"  EMAIL_USE_TLS     = {settings.EMAIL_USE_TLS}")
    print(f"  EMAIL_HOST_USER   = {settings.EMAIL_HOST_USER}")
    print(f"  EMAIL_HOST_PASSWORD = {'*' * len(settings.EMAIL_HOST_PASSWORD)} (len={len(settings.EMAIL_HOST_PASSWORD)})")
    print(f"  DEFAULT_FROM_EMAIL = {settings.DEFAULT_FROM_EMAIL}")

    expected_pw = "hrWebcos@10"
    actual_pw = settings.EMAIL_HOST_PASSWORD
    if actual_pw != expected_pw:
        print("\n  *** WARNING: Password mismatch! ***")
        print(f"  Expected length: {len(expected_pw)}, Got: {len(actual_pw)}")
        print(f"  Expected: {expected_pw}")
        print(f"  Actual  : {actual_pw}")
    else:
        print("\n  Password matches expected value [OK]")

    print("\n" + "=" * 60)
    print("STEP 2: Test SMTP Connection directly")
    print("=" * 60)
    try:
        conn = get_connection(
            backend=settings.EMAIL_BACKEND,
            host=settings.EMAIL_HOST,
            port=settings.EMAIL_PORT,
            username=settings.EMAIL_HOST_USER,
            password=settings.EMAIL_HOST_PASSWORD,
            use_tls=settings.EMAIL_USE_TLS,
            use_ssl=settings.EMAIL_USE_SSL,
        )
        conn.open()
        print("  SMTP Connection opened successfully [OK]")
        conn.close()
        print("  SMTP Connection closed [OK]")
    except Exception as exc:
        print(f"  SMTP Connection FAILED: {exc}")
        return 1

    print("\n" + "=" * 60)
    print("STEP 3: Send a plain test email via Django")
    print("=" * 60)
    try:
        msg = EmailMultiAlternatives(
            subject="WebCos Email Test - Plain",
            body="This is a plain text test email from WebCos LMS.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.EMAIL_HOST_USER],
        )
        result = msg.send(fail_silently=False)
        print(f"  Plain email send returned: {result} [OK]")
    except Exception as exc:
        print(f"  Plain email FAILED: {type(exc).__name__}: {exc}")

    print("\n" + "=" * 60)
    print("STEP 4: Send HTML email with attachment (like certificate)")
    print("=" * 60)
    try:
        html = """
        <div style="padding:20px; font-family:Arial;">
            <h2 style="color:#0d6efd;">Certificate Email Test</h2>
            <p>This is an HTML test email simulating the certificate upload flow.</p>
        </div>
        """
        msg = EmailMultiAlternatives(
            subject="WebCos Email Test - HTML with attachment",
            body="HTML test email.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.EMAIL_HOST_USER],
        )
        msg.attach_alternative(html, "text/html")
        msg.attach("test_file.txt", b"This is a test attachment", "text/plain")

        result = msg.send(fail_silently=False)
        print(f"  HTML+attachment email send returned: {result} [OK]")
    except Exception as exc:
        print(f"  HTML+attachment email FAILED: {type(exc).__name__}: {exc}")

    print("\n" + "=" * 60)
    print("STEP 5: Test certificate email function")
    print("=" * 60)
    from courses.emails import send_certificate_uploaded_email
    from courses.models import Certificate

    certs = Certificate.objects.select_related('student').order_by('-uploaded_at')[:1]
    if certs.exists():
        cert = certs[0]
        student = cert.student
        print(f"  Using cert: '{cert.name}' for student: {student.username} <{student.email}>")

        if not student.email:
            print("  PROBLEM: Student has no email! Email will be silently skipped.")
        else:
            print("  Calling send_certificate_uploaded_email()...")
            send_certificate_uploaded_email(student, cert)
            print("  Function completed.")
            print("  Waiting 15s for background thread...")
            time.sleep(15)
            print("  Done. Check output above for success/error.")
    else:
        print("  No certificates found in database. Skipping.")

    print("\n" + "=" * 60)
    print("ALL TESTS COMPLETE")
    print("=" * 60)
    return 0


if __name__ == '__main__':
    sys.exit(main())
