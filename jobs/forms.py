from django import forms
from django.core.validators import FileExtensionValidator

from .models import Job, Application


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            'title', 'description', 'location', 'salary', 'contract_type',
            'requirements', 'website', 'contact_email', 'image'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Software Engineer'}),
            'description': forms.Textarea(attrs={'placeholder': 'type job description here...'}),
            'contract_type': forms.Select(choices=[
                ('full-time', 'Full-time'),
                ('part-time', 'Part-time'),
                ('contract', 'Contract'),
            ]),
            'location': forms.TextInput(attrs={'placeholder': 'e.g. Remote, New York NY'}),
            'salary': forms.TextInput(attrs={'placeholder': 'Minimum - Maximum'}),
            'requirements': forms.TextInput(attrs={'placeholder': 'e.g. Java, Python, SQL'}),
            'website': forms.URLInput(attrs={'placeholder': 'company website'}),
            'contact_email': forms.EmailInput(attrs={'placeholder': 'company email'}),
        }

class ApplicationForm(forms.ModelForm):

    class Meta:
        model = Application
        fields = ['resume', 'cover_letter']
        widgets = {
            'resume': forms.ClearableFileInput(attrs={'class': 'hidden-input'}),
            'cover_letter': forms.Textarea(attrs={
                'class': 'form-input',
                'placeholder': "Tell us why you're interested...",
                'rows': 5
            }),
        }

class ApplicationStatusForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["status"]