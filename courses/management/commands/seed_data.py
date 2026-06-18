import os
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from courses.models import InstructorProfile, Course, HRRole, HRProfile

class Command(BaseCommand):
    help = 'Seed initial data for instructors, courses, HR roles and HR profile, removing any demo data.'

    def handle(self, *args, **options):
        # Clear existing data
        Course.objects.all().delete()
        InstructorProfile.objects.all().delete()
        HRProfile.objects.all().delete()
        HRRole.objects.all().delete()

        self.stdout.write(self.style.SUCCESS('Deleted existing Course, InstructorProfile, HRProfile, HRRole data'))

        # Create Instructors with images
        User = get_user_model()
        instructor_data = [
            ('instructor1', 'Instructor 1', 'instructors/instructor 1.png', 'Expert Python & Django developer.'),
            ('instructor2', 'Instructor 2', 'instructors/instructor 2.png', 'Experienced MERN stack developer.'),
            ('instructor3', 'Instructor 3', 'instructors/instructor 3.png', 'Cyber security specialist.'),
        ]
        instructors = []
        for username, name, photo_path, bio in instructor_data:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'email': f'{username}@webcos.in', 'role': 'INSTRUCTOR'}
            )
            if created:
                user.set_password('instructor123')
                user.save()
            
            instr, _ = InstructorProfile.objects.get_or_create(user=user)
            instr.name = name
            instr.photo = photo_path
            instr.bio = bio
            instr.save()
            
            instructors.append(instr)
            self.stdout.write(self.style.SUCCESS(f'Created instructor profile: {name}'))

        # Create Courses
        courses_data = [
            {'title': 'Python + Django', 'category': 'PYDJ', 'instructor': instructors[0]},
            {'title': 'MERN', 'category': 'MERN', 'instructor': instructors[1]},
            {'title': 'Cyber Security + Python', 'category': 'CSPY', 'instructor': instructors[2]},
            {'title': 'Python + GenAI', 'category': 'PYGEN', 'instructor': instructors[0]},
            {'title': 'Data Science And Data Analysis', 'category': 'DSDA', 'instructor': instructors[1]},
        ]
        for cd in courses_data:
            Course.objects.create(**cd)
            self.stdout.write(self.style.SUCCESS(f"Created course: {cd['title']}"))


        # HR Roles
        senior_hr = HRRole.objects.create(name='Senior HR')
        junior_hr = HRRole.objects.create(name='Junior HR')
        self.stdout.write(self.style.SUCCESS('Created HR roles'))

        # Create HR user (Preeti Joshi)
        User = get_user_model()
        user, created = User.objects.get_or_create(username='preeti_joshi', defaults={'email': '2197preetijoshi@gmail.com', 'is_staff': True, 'is_superuser': True})
        if created:
            user.set_password('admin123')  # default password, user should change later
            user.save()
            self.stdout.write(self.style.SUCCESS('Created HR user Preeti Joshi'))
        else:
            self.stdout.write(self.style.WARNING('HR user already exists'))

        # HR Profile linking to user and role
        HRProfile.objects.update_or_create(user=user, defaults={'role': senior_hr, 'full_name': 'Preeti Joshi', 'email': '2197preetijoshi@gmail.com'})
        self.stdout.write(self.style.SUCCESS('Created/updated HR profile'))
