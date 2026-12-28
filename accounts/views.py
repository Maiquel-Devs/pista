from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from .decorators import admin_required
from .forms import BootstrapFormMixin, FirstPasswordChangeForm, UserCreateForm
from .models import DEMO_ADMIN_USERNAME, DEMO_TECHNICIAN_USERNAME, User


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    pass


class LoginView(auth_views.LoginView):
    authentication_form = LoginForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if settings.PISTA_DEMO_ENABLED:
            context["demo_enabled"] = True
            context["demo_password"] = settings.PISTA_DEMO_PASSWORD
            context["demo_accounts"] = [
                (DEMO_TECHNICIAN_USERNAME, User.Role.TECHNICIAN.label),
                (DEMO_ADMIN_USERNAME, User.Role.ADMIN.label),
            ]
        return context


class PasswordChangeView(auth_views.PasswordChangeView):
    form_class = FirstPasswordChangeForm
    success_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        # The demo password is shared and shown on the login screen.
        if request.user.is_authenticated and request.user.is_demo_account:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.user.must_change_password = False
        messages.success(self.request, "Senha alterada.")
        return super().form_valid(form)


@login_required
def home(request):
    return render(request, "accounts/home.html")


def organization_users(request):
    """Every user query of the administration screens must start here."""
    return User.objects.filter(organization=request.user.organization)


@admin_required
def user_list(request):
    users = organization_users(request).order_by("username")
    return render(request, "accounts/user_list.html", {"users": users})


@admin_required
def user_create(request):
    form = UserCreateForm(request.POST or None, organization=request.user.organization)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(request, f"Usuário {user.username} criado.")
        return redirect("user_list")
    return render(request, "accounts/user_form.html", {"form": form})


@admin_required
def user_deactivate(request, pk):
    user = get_object_or_404(organization_users(request), pk=pk)
    if user == request.user:
        messages.error(request, "Você não pode desativar a própria conta.")
        return redirect("user_list")
    if request.method == "POST":
        user.is_active = False
        user.save(update_fields=["is_active"])
        messages.success(request, f"Usuário {user.username} desativado.")
        return redirect("user_list")
    return render(request, "accounts/user_confirm_deactivate.html", {"target": user})
