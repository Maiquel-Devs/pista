from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def admin_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_organization_admin:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return login_required(wrapper)
