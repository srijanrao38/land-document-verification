from rest_framework.permissions import SAFE_METHODS, BasePermission


class CanAccessVerification(BasePermission):
    """Authenticated submissions are private; anonymous submissions use an unguessable UUID."""

    def has_object_permission(self, request, view, obj):
        if obj.submitted_by_id is None:
            return True
        return bool(request.user.is_authenticated and (request.user.is_staff or request.user.pk == obj.submitted_by_id))

