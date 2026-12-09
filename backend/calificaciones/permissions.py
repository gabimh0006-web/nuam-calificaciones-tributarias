"""Permisos basados en rol (RBAC), reflejando la matriz definida en el diseño."""
from rest_framework.permissions import BasePermission, SAFE_METHODS


class PuedeEditarCalificaciones(BasePermission):
    """Lectura: cualquier usuario autenticado. Escritura: analista o jefe."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.puede_editar


class PuedeCargarMasivo(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.puede_cargar_masivo)


class PuedeGestionarUsuarios(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.puede_gestionar_usuarios)


class EsAuditorOSuperior(BasePermission):
    """Para ver la bitácora de auditoría: auditor, jefe o admin (no el analista raso)."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.rol in ("auditor", "jefe", "admin")
