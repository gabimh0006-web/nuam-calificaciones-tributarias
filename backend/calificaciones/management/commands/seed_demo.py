"""
Crea los 4 usuarios de demostración (mismos roles y correos usados en el
prototipo de la Unidad 2, para continuidad) y un par de instrumentos de
ejemplo con sus calificaciones.

Uso: python manage.py seed_demo
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from calificaciones.models import Instrumento, Calificacion
from calificaciones.serializers import CalificacionSerializer

Usuario = get_user_model()

# No es un secreto real: es la contraseña pública de los usuarios de
# DEMOSTRACIÓN para desarrollo/evaluación local, documentada también en el
# README. Nunca debe usarse este comando contra una base de datos de
# producción con datos reales.
DEMO_PASSWORD = "Demo.2026!"  # nosec B105

USUARIOS = [
    ("analista@andes.cl", "analista"),
    ("jefe@andes.cl", "jefe"),
    ("auditor@andes.cl", "auditor"),
    ("admin@andes.cl", "admin"),
]


class _RequestFalso:
    """Para reutilizar CalificacionSerializer fuera de una request HTTP real."""
    def __init__(self, user):
        self.user = user


class Command(BaseCommand):
    help = "Crea usuarios y datos de demostración para desarrollo local."

    def handle(self, *args, **options):
        for correo, rol in USUARIOS:
            usuario, creado = Usuario.objects.get_or_create(
                username=correo, defaults={"email": correo, "rol": rol}
            )
            if creado:
                usuario.set_password(DEMO_PASSWORD)
                usuario.save()
                self.stdout.write(self.style.SUCCESS(f"Usuario creado: {correo} ({rol})"))
            else:
                self.stdout.write(f"Usuario ya existía: {correo}")

        jefe = Usuario.objects.get(username="jefe@andes.cl")
        instrumento, _ = Instrumento.objects.get_or_create(
            codigo="CL0000001234", defaults={"nombre": "Instrumento de ejemplo S.A."}
        )
        if not Calificacion.objects.filter(instrumento=instrumento).exists():
            serializer = CalificacionSerializer(
                data={
                    "instrumento": instrumento.id,
                    "fecha": "2026-12-01",
                    "valores": [
                        {"columna": 8, "monto": 52_277_431},
                        {"columna": 9, "monto": 17_400_052},
                        {"columna": 11, "monto": 30_322_517},
                    ],
                },
                context={"request": _RequestFalso(jefe)},
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            self.stdout.write(self.style.SUCCESS("Calificación de ejemplo creada (caso real del cliente)."))

        self.stdout.write(self.style.SUCCESS("Listo. Contraseña para todos los usuarios demo: " + DEMO_PASSWORD))
