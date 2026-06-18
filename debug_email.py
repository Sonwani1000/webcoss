"""Debug script to test the certificate email flow end-to-end."""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'webcos_lms.settings')

import django
django.setup()

from courses.models import Certificate, CustomUser, InternshipLetter
from courses.emails import send_certificate_uploaded_email, send_internship_letter_uploaded_email

# 1. Check students
students = CustomUser.objects.filter(role='STUDENT')
print(f"=== Total students: {students.count()} ===")
for s in students[:10]:
    print(f"  ID={s.id} username={s.username} email='{s.email}' first_name='{s.first_name}'")

# 2. Check recent certificates
certs = Certificate.objects.all().order_by('-uploaded_at')[:5]
print(f"\n=== Recent certificates: {certs.count()} ===")
for c in certs:
    print(f"  ID={c.id} name={c.name} student={c.student.username} student_email='{c.student.email}'")
    print(f"    file='{c.file}' file_exists={bool(c.file)}")
    print(f"    qr_code='{c.qr_code}' qr_exists={bool(c.qr_code)}")
    print(f"    verification_id={c.verification_id}")
    print(f"    uploaded_at={c.uploaded_at}")
    
    # Check if file paths resolve
    if c.file:
        try:
            path = c.file.path
            file_exists = os.path.exists(path)
            print(f"    file_path='{path}' on_disk={file_exists}")
        except Exception as e:
            print(f"    file_path ERROR: {e}")
    
    if c.qr_code:
        try:
            path = c.qr_code.path
            file_exists = os.path.exists(path)
            print(f"    qr_path='{path}' on_disk={file_exists}")
        except Exception as e:
            print(f"    qr_path ERROR: {e}")

# 3. Actually try sending a certificate email for the most recent cert
if certs.exists():
    cert = certs.first()
    student = cert.student
    print(f"\n=== ATTEMPTING to send certificate email ===")
    print(f"  To: {student.email}")
    print(f"  Cert: {cert.name}")
    
    if not student.email:
        print("  PROBLEM: Student has NO EMAIL ADDRESS - email will silently skip!")
    elif not cert.file:
        print("  PROBLEM: Certificate has NO FILE - email will silently skip!")
    else:
        print("  All preconditions OK, calling send_certificate_uploaded_email()...")
        send_certificate_uploaded_email(student, cert)
        print("  Function returned - check the DEBUG lines above for result.")
else:
    print("\n  No certificates in DB to test with.")
