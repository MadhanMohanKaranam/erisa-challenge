from __future__ import annotations

from django import forms
from django.contrib.auth import get_user_model, authenticate
from django.db.models import Q
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError


class UploadCSVForm(forms.Form):
    list_csv = forms.FileField(label="Claim List CSV (| delimited)")
    detail_csv = forms.FileField(label="Claim Detail CSV (| delimited)")
    mode = forms.ChoiceField(
        label="Ingestion Mode",
        choices=(
            ("append", "Append to existing data"),
            ("overwrite", "Overwrite (truncate) existing data"),
        ),
        initial="append",
        widget=forms.RadioSelect,
    )


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data.get("email").lower()
        User = get_user_model()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with that email already exists.")
        return email

    def save(self, commit=True):
        """Create the user using create_user to guarantee hashing and required fields.

        Assumes form.is_valid() has already run password and username validations.
        """
        from django.contrib.auth import get_user_model
        User = get_user_model()
        username = self.cleaned_data["username"].strip()
        email = self.cleaned_data["email"].lower().strip()
        password = self.cleaned_data["password1"]
        if commit:
            # create_user handles hashing and default flags
            return User.objects.create_user(username=username, email=email, password=password)
        # Fallback: create instance without saving (rarely used)
        user = User(username=username, email=email)
        user.set_password(password)
        return user


class LoginForm(forms.Form):
    login = forms.CharField(label="Username or Email")
    password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        login_ident = (cleaned.get("login") or "").strip()
        password = (cleaned.get("password") or "")
        user = None

        # 1) Direct username
        user = authenticate(self.request, username=login_ident, password=password)
        # 2) Case-insensitive username/email fallback
        if user is None:
            User = get_user_model()
            u = User.objects.filter(Q(username__iexact=login_ident) | Q(email__iexact=login_ident)).first()
            if u:
                user = authenticate(self.request, username=u.username, password=password)

        if user is None:
            raise ValidationError("Invalid credentials")

        self.user_cache = user
        return cleaned

    def get_user(self):
        return self.user_cache
