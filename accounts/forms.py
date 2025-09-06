from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser,UserProfile


class CustomUserRegistrationForm(UserCreationForm):
    ROLE_CHOICES = [
        ('seeker', 'Job Seeker'),
        ('employer', 'Employer'),
    ]

    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.HiddenInput()  # hide real input, we’ll set it with JS
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'password1', 'password2', 'role']
        widgets = {
            'username': forms.TextInput(attrs={
                'id': 'username',
                'placeholder': 'Username',
            }),
            'email': forms.EmailInput(attrs={
                'id': 'email',
                'placeholder': 'Email',
            }),
            'password1': forms.PasswordInput(attrs={
                'id': 'password',
                'placeholder': 'Password',
            }),
            'password2': forms.PasswordInput(attrs={
                'id': 'confirmPassword',
                'placeholder': 'Confirm Password',
            }),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        role = self.cleaned_data['role']
        if role == 'seeker':
            user.is_seeker = True
        elif role == 'employer':
            user.is_employer = True
        if commit:
            user.save()
        return user
'''
class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = [
            "image", "resume", "bio", "phone", "location",
            "years_experience", "projects_count", "languages",
            "linkedin", "dribbble", "behance", "twitter", "skills"
        ]
        widgets = {
            "bio": forms.Textarea(attrs={
                "class": "form-input",
                "placeholder": "Tell us about yourself...",
                "rows": 4
            }),
            "phone": forms.TextInput(attrs={"class": "form-input", "placeholder": "Phone number"}),
            "location": forms.TextInput(attrs={"class": "form-input", "placeholder": "Location"}),
            "languages": forms.TextInput(attrs={"class": "form-input", "placeholder": "e.g. English, Spanish"}),
            "skills": forms.Textarea(attrs={"class": "form-input", "placeholder": "e.g. UI/UX, Figma, HTML/CSS", "rows": 3}),
        }
'''
class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = [
            "image", "resume", "bio", "phone", "location", "first_name", "last_name",
            "years_experience", "projects_count", "languages",
            "linkedin", "dribbble", "behance", "twitter", "skills",
        ]
        widgets = {
            "bio": forms.Textarea(attrs={"class": "form-input", "rows": 3}),
            "skills": forms.Textarea(attrs={"class": "form-input", "rows": 2}),
            "phone": forms.TextInput(attrs={"class": "form-input"}),
            "location": forms.TextInput(attrs={"class": "form-input"}),
            "languages": forms.TextInput(attrs={"class": "form-input"}),
            "resume": forms.ClearableFileInput(attrs={"class": "form-input"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-input"}),
        }