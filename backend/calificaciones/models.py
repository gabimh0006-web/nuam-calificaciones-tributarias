"""
Modelos del dominio: Mantenedor de Calificaciones Tributarias (nuam).

Reglas de negocio clave (definidas en el Informe de Diseño, Unidad 2):
- Cada instrumento tiene montos en las columnas 8 a 19.
- El factor de cada columna = monto_columna / suma(montos columnas 8-19),
  con 8 decimales exactos.
- La suma de todos los factores de un instrumento NO puede superar 1.
"""
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings

COLUMNAS_DJ1948 = list(range(8, 20))  # columnas 8..19


class Rol(models.TextChoices):
    ANALISTA = "analista", "Analista tributario"
    JEFE = "jefe", "Jefe de operaciones"
    AUDITOR = "auditor", "Auditor de cumplimiento"
    ADMIN = "admin", "Administrador nuam"


class Usuario(AbstractUser):
    """Usuario del sistema, con un rol fijo que determina sus permisos (RBAC)."""
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.ANALISTA)
    intentos_fallidos = models.PositiveSmallIntegerField(default=0)
    bloqueado = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.username} ({self.get_rol_display()})"

    @property
    def puede_editar(self) -> bool:
        return self.rol in (Rol.ANALISTA, Rol.JEFE)

    @property
    def puede_cargar_masivo(self) -> bool:
        return self.rol == Rol.JEFE

    @property
    def puede_gestionar_usuarios(self) -> bool:
        return self.rol == Rol.ADMIN


class Instrumento(models.Model):
    """Instrumento financiero sujeto a calificación tributaria DJ1948."""
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=150)
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.codigo


class Calificacion(models.Model):
    """
    Una calificación tributaria para un instrumento, en una fecha dada.
    Guarda los factores ya calculados (8 decimales) para no recalcularlos
    en cada lectura; se recalculan solo al crear/editar los montos.
    """
    instrumento = models.ForeignKey(Instrumento, on_delete=models.CASCADE, related_name="calificaciones")
    fecha = models.DateField()
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name="calificaciones_creadas")
    actualizado_en = models.DateTimeField(auto_now=True)
    suma_factores = models.DecimalField(max_digits=10, decimal_places=8, default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["instrumento", "fecha"], name="uniq_instrumento_fecha"),
        ]
        ordering = ["-fecha", "instrumento__codigo"]

    def __str__(self):
        return f"{self.instrumento.codigo} - {self.fecha}"


class ValorColumna(models.Model):
    """
    Tabla pivote: un registro por (calificación, columna 8-19).
    Evita tener 12 columnas fijas en Calificacion; si nuam agrega una
    columna nueva, no se modifica el esquema.
    """
    calificacion = models.ForeignKey(Calificacion, on_delete=models.CASCADE, related_name="valores")
    columna = models.PositiveSmallIntegerField(validators=[MinValueValidator(8), MaxValueValidator(19)])
    monto = models.BigIntegerField(validators=[MinValueValidator(0)])
    factor = models.DecimalField(max_digits=10, decimal_places=8, default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["calificacion", "columna"], name="uniq_calificacion_columna"),
        ]
        ordering = ["columna"]

    def __str__(self):
        return f"col {self.columna}: {self.monto}"


class RegistroAuditoria(models.Model):
    """
    Bitácora de auditoría. Se guarda en JSON porque cada acción puede
    tener una forma distinta (no todas tocan los mismos campos).
    """
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="acciones")
    accion = models.CharField(max_length=50)  # crear, editar, eliminar, carga_csv, login, login_fallido
    entidad = models.CharField(max_length=50, blank=True)  # ej. "Calificacion"
    entidad_id = models.PositiveIntegerField(null=True, blank=True)
    detalle = models.JSONField(default=dict, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en"]

    def __str__(self):
        return f"[{self.creado_en:%Y-%m-%d %H:%M}] {self.usuario}: {self.accion}"
