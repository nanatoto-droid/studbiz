# accounts/forms.py
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from business.models import Business


class RegisterForm(forms.Form):

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    username = forms.CharField(max_length=150, required=True)
    password = forms.CharField(
        widget=forms.PasswordInput, 
        required=True,
        help_text="Your password must be at least 8 characters long, cannot be entirely numeric, and cannot be a commonly used password."
    )
    password_confirm = forms.CharField(widget=forms.PasswordInput, required=True)
    
    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is already taken.")
        return username

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password")
        p2 = cleaned.get("password_confirm")
        if p1 and p2 and p1 != p2:
            self.add_error("password_confirm", "Passwords do not match.")
        return cleaned


class SetupBusinessForm(forms.ModelForm):
    """Collects business details during the initial setup step."""

    class Meta:
        model = Business
        fields = ["name", "category", "university", "phone", "description", "image", "registration_number"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not phone:
            raise forms.ValidationError("Phone number is required.")
        return phone


class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Username", max_length=150)
    password = forms.CharField(label="Password", widget=forms.PasswordInput)


class ProfileForm(forms.ModelForm):
    """Edit the owner's business profile, including the shop image."""

    class Meta:
        model = Business
        fields = ["name", "category", "university", "phone", "description", "image", "registration_number"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }

class FeedbackForm(forms.Form):
    name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    message = forms.CharField(widget=forms.Textarea(attrs={"rows": 5}), required=True)       