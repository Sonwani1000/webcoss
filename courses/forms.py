from django import forms
from .models import (
    Course,
    Enrollment,
    UserProfile,
    Workshop,
    WorkshopRegistration,
    InstructorProfile,
    StudentProfile,
    HRProfile,
    HRRole,
    Certificate,
    InternshipLetter,
    InternshipVerification,
    VerificationDocument,
    StudentVerification,
    StudentVerificationDocument,
)
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

class StudentRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=False)
    phone = forms.CharField(max_length=20, required=False)
    college = forms.CharField(max_length=160, required=False)
    graduation_year = forms.IntegerField(required=False, min_value=2020, max_value=2040)
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2}))

    class Meta:
        model = get_user_model()
        fields = ['username', 'first_name', 'last_name', 'email']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data.get('last_name', '')
        user.role = 'STUDENT'
        if commit:
            user.save()
            # Update UserProfile
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.phone = self.cleaned_data.get('phone', '')
            profile.college = self.cleaned_data.get('college', '')
            profile.graduation_year = self.cleaned_data.get('graduation_year')
            profile.save()
            # Update StudentProfile
            sp, _ = StudentProfile.objects.get_or_create(user=user)
            sp.phone = self.cleaned_data.get('phone', '')
            sp.address = self.cleaned_data.get('address', '')
            sp.college = self.cleaned_data.get('college', '')
            sp.graduation_year = self.cleaned_data.get('graduation_year')
            sp.save()
        return user


class HRStudentRegistrationForm(StudentRegistrationForm):
    skills = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}))
    course = forms.ModelChoiceField(
        queryset=Course.objects.all(),
        required=False,
        empty_label="Select a course (optional)",
        widget=forms.Select(attrs={'class': 'form-control'}),
    )

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.skills = self.cleaned_data.get('skills', '')
            profile.save()

            sp, _ = StudentProfile.objects.get_or_create(user=user)
            sp.skills = self.cleaned_data.get('skills', '')
            sp.save()

            selected_course = self.cleaned_data.get('course')
            if selected_course:
                Enrollment.objects.get_or_create(user=user, course=selected_course)
        return user


class WorkshopUserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=False)
    phone = forms.CharField(max_length=20, required=False)
    workshop = forms.ModelChoiceField(
        queryset=Workshop.objects.filter(is_open=True, seats__gt=0),
        required=True,
        empty_label="Select a workshop",
        widget=forms.Select(attrs={'class': 'form-control'}))

    class Meta:
        model = get_user_model()
        fields = ['username', 'first_name', 'last_name', 'email']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data.get('last_name', '')
        user.role = 'WORKSHOP'
        if commit:
            user.save()
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.phone = self.cleaned_data.get('phone', '')
            profile.save()
            selected_workshop = self.cleaned_data.get('workshop')
            if selected_workshop:
                registration, created = WorkshopRegistration.objects.get_or_create(user=user, workshop=selected_workshop)
                if created and selected_workshop.seats > 0:
                    selected_workshop.seats -= 1
                    selected_workshop.save()
        return user

class InstructorForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=True, help_text="Desired account username")
    email = forms.EmailField(required=True)
    password = forms.CharField(widget=forms.PasswordInput(), required=False, help_text="Leave blank if editing and keeping same password")

    class Meta:
        model = InstructorProfile
        fields = ['name', 'photo', 'bio', 'designation', 'skills', 'experience', 'linkedin', 'github', 'twitter']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
            'skills': forms.Textarea(attrs={'rows': 2}),
            'experience': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
        if self.instance and self.instance.user:
            self.fields['username'].initial = self.instance.user.username
            self.fields['email'].initial = self.instance.user.email
            self.fields['username'].disabled = True

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title', 'category', 'description', 'instructor', 'thumbnail']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

class WorkshopForm(forms.ModelForm):
    class Meta:
        model = Workshop
        fields = ['title', 'slug', 'description', 'starts_at', 'duration_hours', 'seats', 'is_open']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'starts_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

class HRUserForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    password = forms.CharField(widget=forms.PasswordInput(), required=False)
    role = forms.ModelChoiceField(queryset=HRRole.objects.all(), required=False)

    class Meta:
        model = HRProfile
        fields = ['full_name', 'role']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
        self.fields['username'].widget.attrs.update({'class': 'form-control'})
        self.fields['email'].widget.attrs.update({'class': 'form-control'})
        self.fields['password'].widget.attrs.update({'class': 'form-control'})

class UploadDocsForm(forms.Form):
    DOC_TYPES = [
        ('CERTIFICATE', 'Course Certificate'),
        ('OFFER', 'Offer Letter'),
        ('INTERNSHIP', 'Internship Letter'),
        ('COMPLETION', 'Completion Letter'),
        ('EXPERIENCE', 'Experience Certificate'),
    ]
    document_type = forms.ChoiceField(choices=DOC_TYPES, widget=forms.Select(attrs={'class': 'form-control'}))
    title = forms.CharField(max_length=200, help_text="e.g. Django Course Certificate, Python Internship Offer Letter", widget=forms.TextInput(attrs={'class': 'form-control'}))
    file = forms.FileField(widget=forms.FileInput(attrs={'class': 'form-control'}))
    issue_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        help_text="Custom issue date (optional)."
    )


class WorkshopCertificateUploadForm(forms.Form):
    certificate_file = forms.FileField(widget=forms.FileInput(attrs={'class': 'form-control'}))
    attended = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        help_text="Mark the candidate as attended when uploading the certificate.",
    )


class InternshipVerificationForm(forms.ModelForm):
    class Meta:
        model = InternshipVerification
        fields = [
            'organization_name',
            'internship_domain',
            'internship_duration',
            'completion_date',
            'downloads_enabled',
            'expires_at',
        ]
        widgets = {
            'organization_name': forms.TextInput(attrs={'class': 'form-control'}),
            'internship_domain': forms.TextInput(attrs={'class': 'form-control'}),
            'internship_duration': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 8 weeks'}),
            'completion_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'downloads_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'expires_at': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
        }


class VerificationDocumentForm(forms.ModelForm):
    class Meta:
        model = VerificationDocument
        fields = ['document_type', 'title', 'file', 'is_published']
        widgets = {
            'document_type': forms.Select(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class StudentVerificationForm(forms.ModelForm):
    class Meta:
        model = StudentVerification
        fields = [
            'organization_name',
            'internship_course_name',
            'department_domain',
            'internship_duration',
            'completion_date',
        ]
        widgets = {
            'organization_name': forms.TextInput(attrs={'class': 'form-control'}),
            'internship_course_name': forms.TextInput(attrs={'class': 'form-control'}),
            'department_domain': forms.TextInput(attrs={'class': 'form-control'}),
            'internship_duration': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 8 weeks'}),
            'completion_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }


class StudentVerificationDocumentForm(forms.ModelForm):
    class Meta:
        model = StudentVerificationDocument
        fields = ['document_type', 'title', 'file', 'is_approved']
        widgets = {
            'document_type': forms.Select(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'is_approved': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class StudentEditForm(forms.ModelForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=False)
    phone = forms.CharField(max_length=20, required=False)
    college = forms.CharField(max_length=160, required=False)
    graduation_year = forms.IntegerField(required=False, min_value=2020, max_value=2040)
    skills = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}))
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2}))

    class Meta:
        model = get_user_model()
        fields = ['first_name', 'last_name', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
        if self.instance:
            sp, _ = StudentProfile.objects.get_or_create(user=self.instance)
            self.fields['phone'].initial = sp.phone
            self.fields['college'].initial = sp.college
            self.fields['graduation_year'].initial = sp.graduation_year
            self.fields['skills'].initial = sp.skills
            self.fields['address'].initial = sp.address

    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
            sp, _ = StudentProfile.objects.get_or_create(user=user)
            sp.phone = self.cleaned_data.get('phone', '')
            sp.college = self.cleaned_data.get('college', '')
            sp.graduation_year = self.cleaned_data.get('graduation_year')
            sp.skills = self.cleaned_data.get('skills', '')
            sp.address = self.cleaned_data.get('address', '')
            sp.save()
        return user
