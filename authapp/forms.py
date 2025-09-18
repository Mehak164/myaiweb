from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

class SignupForm(forms.ModelForm):
    password = forms.CharField(label="Password", widget=forms.PasswordInput, min_length=8)
    confirm_password = forms.CharField(label="Confirm password", widget=forms.PasswordInput, min_length=8)

    class Meta:
        model = User
        fields = ["username", "email"]

    def clean_username(self):
        username = self.cleaned_data.get("username")
        if not username:
            raise ValidationError("Enter your name")
        if User.objects.filter(username=username).exists():
            raise ValidationError("Username already exists")
        return username

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if not email:
            raise ValidationError("Enter your email")
        if User.objects.filter(email=email).exists():
            raise ValidationError("Email already used")
        return email

    def clean(self):
        cleaned = super().clean()
        pwd = cleaned.get("password")
        cpwd = cleaned.get("confirm_password")
        if pwd and cpwd and pwd != cpwd:
            raise ValidationError("Passwords do not match")


class LoginForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput, min_length=8)
