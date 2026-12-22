from rest_framework import permissions


class IsActive(permissions.BasePermission):

    def has_permission(self, request, view):
        if not request.user.is_anonymous:
            return request.user.status == "active"
        
        return True

class IsAdminOrModerator(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user.role == "moderator" or request.user.role == "admin"


class IsAdmin(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user.role == "admin"


