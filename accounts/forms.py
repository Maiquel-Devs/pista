from django import forms
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm

from .models import DEMO_USERNAMES, User


class BootstrapFormMixin:
    """Adds the Bootstrap classes to the widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            is_select = isinstance(field.widget, forms.Select)
            field.widget.attrs["class"] = "form-select" if is_select else "form-control"


class UserCreateForm(BootstrapFormMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "role")

    def __init__(self, *args, organization, **kwargs):
        super().__init__(*args, **kwargs)
        # Set from the logged-in administrator, never from the submitted data.
        self.instance.organization = organization
        self.instance.must_change_password = True

    def clean_username(self):
        username = super().clean_username()
        if username and username.lower() in DEMO_USERNAMES:
            raise forms.ValidationError("Este nome de usuário é reservado para demonstração.")
        return username


class FirstPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password1")
        if new_password and new_password == cleaned_data.get("old_password"):
            self.add_error("new_password1", "A nova senha deve ser diferente da atual.")
        return cleaned_data
