from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from courses.models import Category, Course, Enrollment, Lesson, UserProfile, Workshop


class Command(BaseCommand):
    help = 'Seed Webcos LMS with demo users, instructors, MERN courses, lessons, and workshops.'

    def handle(self, *args, **options):
        User = get_user_model()

        active_instructor_usernames = ['ayush_jaiswal', 'danish_ali', 'adarsh_kumar_gaud']
        old_instructor_usernames = [
            'webcos_instructor',
            'mern_instructor',
            'cyber_instructor',
            'internship_instructor',
            'django_ai_instructor',
        ]
        User.objects.filter(username__in=old_instructor_usernames).delete()
        UserProfile.objects.filter(role='instructor').exclude(user__username__in=active_instructor_usernames).delete()
        Course.objects.exclude(slug__in=['mern-full-stack-90-days', 'mern-full-stack-50-days']).delete()
        Workshop.objects.exclude(slug__in=['mern-90-days-orientation', 'mern-50-days-orientation']).delete()

        instructor_specs = {
            'ayush_jaiswal': {
                'first_name': 'Ayush',
                'last_name': 'Jaiswal',
                'skills': (
                    'Experience: 5+ years in the IT industry. Current Role: Founder, Webcos. '
                    'Ayush Jaiswal is a dynamic IT professional with experience in software development, '
                    'project management, Django Rest Framework, Django, FastAPI, HTML, CSS, JavaScript, '
                    'SaaS, automation testing, and web scraping. He has led multiple projects including '
                    'Asha Raj Foundation, Kashyap.com, Rarible.com, DB Invest, Webblisto ERP, YVGA, '
                    'and Water Budget.'
                ),
            },
            'danish_ali': {
                'first_name': 'Danish',
                'last_name': 'Ali',
                'skills': (
                    'Experience: 8+ years in the IT industry. Current Role: Senior Software Engineer, '
                    'IndiaNIC Infotech Limited. Danish Ali is a Software Engineer, Ethical Hacker, and '
                    'Technology Entrepreneur with experience in AI, cybersecurity, mobile applications, '
                    'cloud solutions, enterprise platforms, Python, Django, React, React Native, and '
                    'advanced AI frameworks.'
                ),
            },
            'adarsh_kumar_gaud': {
                'first_name': 'Adarsh Kumar',
                'last_name': 'Gaud',
                'skills': (
                    'Experience: 2+ years as a MERN Full Stack Developer. Current Role: Software Developer '
                    '(Team Leader). Adarsh works with React.js, Redux, JavaScript, MongoDB, frontend '
                    'technologies, API integrations, payment features, image uploads, profile APIs, '
                    'LMS modules, QR integration, discount logic, and scalable user-friendly applications.'
                ),
            },
        }

        instructors = {}
        for username, spec in instructor_specs.items():
            instructor, _ = User.objects.get_or_create(username=username)
            instructor.email = 'extraaj10@gmail.com'
            instructor.first_name = spec['first_name']
            instructor.last_name = spec['last_name']
            instructor.is_staff = True
            instructor.is_active = True
            instructor.set_password('webcos123')
            instructor.save()

            profile, _ = UserProfile.objects.get_or_create(user=instructor)
            profile.role = 'instructor'
            profile.skills = spec['skills']
            profile.save()
            instructors[username] = instructor

        student, _ = User.objects.get_or_create(
            username='webcos_student',
            defaults={
                'email': 'student@webcos.in',
                'first_name': 'Webcos',
                'last_name': 'Student',
            },
        )
        student.set_password('webcos123')
        student.save()

        hr, _ = User.objects.get_or_create(
            username='webcos_hr',
            defaults={
                'email': 'hr@webcos.in',
                'first_name': 'Webcos',
                'last_name': 'HR',
            },
        )
        hr.set_password('webcos123')
        hr.is_staff = True
        hr.save()
        hr_profile, _ = UserProfile.objects.get_or_create(user=hr)
        hr_profile.role = 'hr'
        hr_profile.save()

        category, _ = Category.objects.update_or_create(
            slug='mern-stack-development',
            defaults={
                'name': 'MERN Stack Development',
                'description': 'MERN programs delivered by Webcos Software Solutions.',
            },
        )

        catalog = [
            {
                'title': 'MERN Full Stack 90 Days',
                'level': 'beginner',
                'duration': 90,
                'price': 0,
                'image': 'js/images/left-imgs/img-1.jpg',
                'summary': (
                    'A 90-day MERN full stack program covering MongoDB, Express.js, React, Node.js, '
                    'REST APIs, deployment, and a capstone project.'
                ),
                'instructor': instructors['adarsh_kumar_gaud'],
            },
            {
                'title': 'MERN Full Stack 50 Days',
                'level': 'intermediate',
                'duration': 50,
                'price': 2499,
                'image': 'js/images/left-imgs/img-2.jpg',
                'summary': (
                    'A focused 50-day MERN program for frontend, backend, database, REST API, '
                    'authentication, and project delivery skills.'
                ),
                'instructor': instructors['ayush_jaiswal'],
            },
        ]

        for item in catalog:
            course, _ = Course.objects.update_or_create(
                slug=slugify(item['title']),
                defaults={
                    'title': item['title'],
                    'category': category,
                    'instructor': item['instructor'],
                    'short_description': item['summary'],
                    'description': (
                        f'{item["title"]} focuses on practical MERN stack learning, mentor review, '
                        'project delivery, portfolio readiness, and measurable student progress.'
                    ),
                    'level': item['level'],
                    'duration_hours': item['duration'],
                    'price': item['price'],
                    'image': item['image'],
                    'is_published': True,
                },
            )
            lessons = [
                ('Orientation and setup', 'Prepare tools, accounts, Git workflow, and project workspace.'),
                ('Frontend with React', 'Build reusable React components, routing, state, and UI flows.'),
                ('Backend APIs', 'Create Express and Node.js APIs with validation and authentication.'),
                ('MongoDB integration', 'Design schemas, connect APIs to MongoDB, and handle data flows.'),
                ('Project delivery', 'Deploy, document, and present the final MERN project.'),
            ]
            for order, (title, summary) in enumerate(lessons, start=1):
                Lesson.objects.update_or_create(
                    course=course,
                    order=order,
                    defaults={
                        'title': title,
                        'summary': summary,
                        'duration_minutes': 45,
                    },
                )

        first_course = Course.objects.order_by('title').first()
        if first_course:
            Enrollment.objects.update_or_create(
                student=student,
                course=first_course,
                defaults={'progress': 42, 'status': 'active'},
            )

        Workshop.objects.update_or_create(
            slug='mern-90-days-orientation',
            defaults={
                'title': 'MERN 90 Days Orientation',
                'description': 'A Webcos orientation for the 90-day MERN full stack development program.',
                'starts_at': timezone.now() + timezone.timedelta(days=7),
                'duration_hours': 3,
                'seats': 80,
                'created_by': instructors['adarsh_kumar_gaud'],
                'is_open': True,
            },
        )
        Workshop.objects.update_or_create(
            slug='mern-50-days-orientation',
            defaults={
                'title': 'MERN 50 Days Orientation',
                'description': 'A Webcos orientation for the 50-day MERN practical development program.',
                'starts_at': timezone.now() + timezone.timedelta(days=14),
                'duration_hours': 3,
                'seats': 80,
                'created_by': instructors['ayush_jaiswal'],
                'is_open': True,
            },
        )

        self.stdout.write(self.style.SUCCESS('Seeded Webcos LMS demo data.'))
