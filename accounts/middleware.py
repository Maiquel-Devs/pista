from django.shortcuts import redirect
from django.urls import reverse


class ForcePasswordChangeMiddleware:
    """Keeps users with a pending password change on the password change screen."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated and user.must_change_password:
            allowed = {reverse("login"), reverse("logout"), reverse("password_change")}
            if request.path not in allowed:
                return redirect("password_change")
        return self.get_response(request)
