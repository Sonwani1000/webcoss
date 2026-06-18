"""
Management command: seed_instructors
Creates InstructorProfile entries for the 5 real WebCos instructors
and also copies their photos to the media directory if originals exist.
Usage:
    python manage.py seed_instructors
"""
import os
import shutil
from django.core.management.base import BaseCommand
from django.conf import settings
from courses.models import CustomUser, InstructorProfile


INSTRUCTORS = [
    {
        "username": "ayush_jaiswal",
        "first_name": "Ayush",
        "last_name": "Jaiswal",
        "email": "ayush.jaiswal@webcos.in",
        "password": "Webcos@2024",
        "name": "Ayush Jaiswal",
        "designation": "Python & Django Instructor",
        "skills": "Python Django REST API PostgreSQL Docker",
        "experience": "4+ years of industry experience in Python web development and backend engineering.",
        "bio": (
            "Full-stack Python developer and passionate mentor specialising in Django web development, "
            "REST APIs, and backend architecture. Ayush brings real-world project experience to every "
            "class, ensuring students learn production-ready skills from day one."
        ),
        "photo_src": "instructor 1.png",
        "photo_dest": "instructors/ayush_jaiswal.png",
        "linkedin": "",
        "github": "",
    },
    {
        "username": "ayush_sonwani",
        "first_name": "Ayush",
        "last_name": "Sonwani",
        "email": "ayush.sonwani@webcos.in",
        "password": "Webcos@2024",
        "name": "Ayush Sonwani",
        "designation": "Python & Generative AI Trainer",
        "skills": "Python GenAI LLMs Langchain OpenAI HuggingFace",
        "experience": "3+ years in AI/ML engineering and GenAI application development.",
        "bio": (
            "AI practitioner and educator with deep expertise in Generative AI, large language models, "
            "and Python-based AI toolchains. Ayush makes cutting-edge AI concepts accessible to students "
            "through hands-on projects and real-world use cases."
        ),
        "photo_src": "instructor 2.png",
        "photo_dest": "instructors/ayush_sonwani.png",
        "linkedin": "",
        "github": "",
    },
    {
        "username": "adarsh_gaud",
        "first_name": "Adarsh",
        "last_name": "Gaud",
        "email": "adarsh.gaud@webcos.in",
        "password": "Webcos@2024",
        "name": "Adarsh Gaud",
        "designation": "MERN Stack Developer & Trainer",
        "skills": "MongoDB Express React Node.js JavaScript TypeScript",
        "experience": "5+ years building scalable full-stack web applications with the MERN stack.",
        "bio": (
            "Expert MERN stack developer who transforms beginner coders into confident full-stack engineers. "
            "Adarsh brings industry insights, modern DevOps practices, and portfolio-worthy project guidance "
            "to every training cohort."
        ),
        "photo_src": "instructor 3.png",
        "photo_dest": "instructors/adarsh_gaud.png",
        "linkedin": "",
        "github": "",
    },
    {
        "username": "siddharth_gond",
        "first_name": "Siddharth",
        "last_name": "Gond",
        "email": "siddharth.gond@webcos.in",
        "password": "Webcos@2024",
        "name": "Siddharth Gond",
        "designation": "Data Science Specialist",
        "skills": "Data Science Machine Learning Pandas Scikit-Learn TensorFlow Power BI",
        "experience": "4+ years in data analytics, machine learning, and business intelligence.",
        "bio": (
            "Seasoned data scientist with expertise in machine learning, predictive modelling, and data "
            "visualisation. Siddharth helps students turn raw data into actionable business insights using "
            "industry-standard tools and methodologies."
        ),
        "photo_src": None,
        "photo_dest": None,
        "linkedin": "",
        "github": "",
    },
    {
        "username": "danish_ali",
        "first_name": "Danish",
        "last_name": "Ali",
        "email": "danish.ali@webcos.in",
        "password": "Webcos@2024",
        "name": "Danish Ali",
        "designation": "Data Science & Cyber Security Expert",
        "skills": "Data Science Cyber Security Ethical Hacking Network Security Python Kali Linux",
        "experience": "5+ years across data science and information security domains.",
        "bio": (
            "Dual-domain expert who combines the power of Data Science with Cyber Security. Danish trains "
            "students in both analytical thinking and real-world security practices—from penetration testing "
            "to threat intelligence—making him a uniquely versatile mentor."
        ),
        "photo_src": None,
        "photo_dest": None,
        "linkedin": "",
        "github": "",
    },
]


class Command(BaseCommand):
    help = "Seed the database with the 5 real WebCos instructor profiles."

    def handle(self, *args, **options):
        base_dir = settings.BASE_DIR
        media_root = settings.MEDIA_ROOT

        # Ensure media/instructors directory exists
        os.makedirs(os.path.join(media_root, "instructors"), exist_ok=True)

        created_count = 0
        skipped_count = 0

        for data in INSTRUCTORS:
            # Create or get the user account
            user, user_created = CustomUser.objects.get_or_create(
                username=data["username"],
                defaults={
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "email": data["email"],
                    "role": "INSTRUCTOR",
                },
            )
            if user_created:
                user.set_password(data["password"])
                user.save()
                self.stdout.write(f"  [+] Created user: {user.username}")
            else:
                self.stdout.write(f"  [-] User already exists: {user.username}")

            # Create or update instructor profile
            profile, profile_created = InstructorProfile.objects.get_or_create(
                user=user,
                defaults={"name": data["name"]},
            )

            profile.name = data["name"]
            profile.designation = data["designation"]
            profile.skills = data["skills"]
            profile.experience = data["experience"]
            profile.bio = data["bio"]
            if data.get("linkedin"):
                profile.linkedin = data["linkedin"]
            if data.get("github"):
                profile.github = data["github"]

            # Copy photo if source exists
            if data.get("photo_src") and data.get("photo_dest"):
                src = os.path.join(base_dir, data["photo_src"])
                dest = os.path.join(media_root, data["photo_dest"])
                if os.path.exists(src):
                    shutil.copy2(src, dest)
                    profile.photo = data["photo_dest"]
                    self.stdout.write(f"  [+] Copied photo: {data['photo_src']} -> media/{data['photo_dest']}")
                else:
                    self.stdout.write(
                        self.style.WARNING(f"  [!] Photo not found: {src} (skipping)")
                    )

            profile.save()

            if profile_created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"  [+] Created profile: {profile.name}"))
            else:
                skipped_count += 1
                self.stdout.write(f"  [*] Updated profile: {profile.name}")

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(
            f"Done! {created_count} new profiles created, {skipped_count} profiles updated."
        ))
        self.stdout.write(
            "Visit http://127.0.0.1:8000/instructors/ to see the instructor panel."
        )
