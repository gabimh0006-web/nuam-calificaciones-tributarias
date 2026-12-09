from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Instrumento, Calificacion, ValorColumna, RegistroAuditoria


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "email", "rol", "bloqueado", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Rol y seguridad", {"fields": ("rol", "bloqueado", "intentos_fallidos")}),)


@admin.register(Instrumento)
class InstrumentoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre")
    search_fields = ("codigo", "nombre")


class ValorColumnaInline(admin.TabularInline):
    model = ValorColumna
    extra = 0
    readonly_fields = ("factor",)


@admin.register(Calificacion)
class CalificacionAdmin(admin.ModelAdmin):
    list_display = ("instrumento", "fecha", "suma_factores", "creado_por")
    inlines = [ValorColumnaInline]


@admin.register(RegistroAuditoria)
class RegistroAuditoriaAdmin(admin.ModelAdmin):
    list_display = ("creado_en", "usuario", "accion", "entidad", "entidad_id")
    readonly_fields = [f.name for f in RegistroAuditoria._meta.fields]
    list_filter = ("accion",)

    def has_add_permission(self, request):
        return False  # la auditoría solo se genera por el sistema, nunca a mano

    def has_change_permission(self, request, obj=None):
        return False
