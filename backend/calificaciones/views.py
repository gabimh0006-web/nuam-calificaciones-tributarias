from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Instrumento, Calificacion, RegistroAuditoria
from .serializers import (
    InstrumentoSerializer, CalificacionSerializer, UsuarioSerializer, RegistroAuditoriaSerializer,
)
from .permissions import PuedeEditarCalificaciones, PuedeCargarMasivo, PuedeGestionarUsuarios, EsAuditorOSuperior
from .csv_import import parsear_csv, ErrorFilaCSV
from .services import calcular_factores

Usuario = get_user_model()

LIMITE_INTENTOS_FALLIDOS = 5


def _auditar(usuario, accion, entidad="", entidad_id=None, detalle=None):
    RegistroAuditoria.objects.create(
        usuario=usuario if usuario and usuario.is_authenticated else None,
        accion=accion, entidad=entidad, entidad_id=entidad_id, detalle=detalle or {},
    )


class LoginConBloqueoSerializer(TokenObtainPairSerializer):
    """
    Extiende el login JWT estándar para aplicar la política de seguridad
    del diseño: bloqueo tras 5 intentos fallidos (NIST SP 800-63B).
    """
    def validate(self, attrs):
        username = attrs.get("username")
        try:
            usuario = Usuario.objects.get(username=username)
        except Usuario.DoesNotExist:
            usuario = None

        if usuario and usuario.bloqueado:
            raise AuthenticationFailed("Usuario bloqueado por intentos fallidos. Contacte a un administrador.")

        try:
            data = super().validate(attrs)
        except Exception:
            if usuario:
                usuario.intentos_fallidos += 1
                if usuario.intentos_fallidos >= LIMITE_INTENTOS_FALLIDOS:
                    usuario.bloqueado = True
                usuario.save(update_fields=["intentos_fallidos", "bloqueado"])
                _auditar(None, "login_fallido", "Usuario", usuario.id, {"username": username})
            # Mensaje genérico: no revela si el usuario existe o no (evita enumeración de cuentas).
            raise AuthenticationFailed("Credenciales inválidas.")

        usuario.intentos_fallidos = 0
        usuario.save(update_fields=["intentos_fallidos"])
        data["rol"] = usuario.rol
        data["username"] = usuario.username
        _auditar(usuario, "login", "Usuario", usuario.id)
        return data


class LoginView(TokenObtainPairView):
    serializer_class = LoginConBloqueoSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class InstrumentoViewSet(viewsets.ModelViewSet):
    queryset = Instrumento.objects.all()
    serializer_class = InstrumentoSerializer
    permission_classes = [PuedeEditarCalificaciones]


class CalificacionViewSet(viewsets.ModelViewSet):
    queryset = Calificacion.objects.select_related("instrumento", "creado_por").prefetch_related("valores")
    serializer_class = CalificacionSerializer
    permission_classes = [PuedeEditarCalificaciones]

    def perform_create(self, serializer):
        instancia = serializer.save()
        _auditar(self.request.user, "crear", "Calificacion", instancia.id,
                 {"instrumento": instancia.instrumento.codigo, "fecha": str(instancia.fecha)})

    def perform_update(self, serializer):
        instancia = serializer.save()
        _auditar(self.request.user, "editar", "Calificacion", instancia.id,
                  {"instrumento": instancia.instrumento.codigo, "fecha": str(instancia.fecha)})

    def perform_destroy(self, instance):
        _auditar(self.request.user, "eliminar", "Calificacion", instance.id,
                  {"instrumento": instance.instrumento.codigo, "fecha": str(instance.fecha)})
        instance.delete()


@api_view(["POST"])
@permission_classes([PuedeCargarMasivo])
def cargar_csv(request):
    """Carga masiva de calificaciones vía CSV (solo Jefe de operaciones)."""
    archivo = request.FILES.get("archivo")
    if not archivo:
        return Response({"error": "Debe adjuntar un archivo CSV."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        contenido = archivo.read().decode("utf-8-sig")  # soporta BOM
        filas = parsear_csv(contenido)
    except ErrorFilaCSV as e:
        return Response({"error": str(e), "fila": e.numero_fila}, status=status.HTTP_400_BAD_REQUEST)
    except UnicodeDecodeError:
        return Response({"error": "El archivo debe estar codificado en UTF-8."}, status=status.HTTP_400_BAD_REQUEST)

    # Agrupar filas por (instrumento, fecha) para calcular factores por instrumento.
    agrupado: dict[tuple, dict[int, int]] = {}
    for fila in filas:
        clave = (fila["codigo"], fila["fecha"])
        agrupado.setdefault(clave, {})[fila["columna"]] = fila["monto"]

    creadas, errores = 0, []
    for (codigo, fecha), montos in agrupado.items():
        try:
            calcular_factores(montos)  # valida antes de tocar la base de datos
            instrumento, _ = Instrumento.objects.get_or_create(codigo=codigo, defaults={"nombre": codigo})
            calificacion, _ = Calificacion.objects.update_or_create(
                instrumento=instrumento, fecha=fecha, defaults={"creado_por": request.user},
            )
            serializer = CalificacionSerializer(
                calificacion,
                data={"instrumento": instrumento.id, "fecha": fecha,
                      "valores": [{"columna": c, "monto": m} for c, m in montos.items()]},
                context={"request": request},
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            creadas += 1
        except Exception as e:
            errores.append(f"{codigo} ({fecha}): {e}")

    _auditar(request.user, "carga_csv", "Calificacion", None,
              {"filas_procesadas": len(filas), "instrumentos_creados": creadas, "errores": len(errores)})
    return Response({"filas_procesadas": len(filas), "instrumentos_actualizados": creadas, "errores": errores})


class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer
    permission_classes = [PuedeGestionarUsuarios]

    def perform_destroy(self, instance):
        # Nunca se elimina a un usuario; solo se desactiva (trazabilidad de auditoría).
        instance.is_active = False
        instance.save(update_fields=["is_active"])
        _auditar(self.request.user, "desactivar_usuario", "Usuario", instance.id)


@api_view(["POST"])
@permission_classes([PuedeGestionarUsuarios])
def desbloquear_usuario(request, pk):
    try:
        usuario = Usuario.objects.get(pk=pk)
    except Usuario.DoesNotExist:
        return Response({"error": "Usuario no encontrado."}, status=404)
    usuario.bloqueado = False
    usuario.intentos_fallidos = 0
    usuario.save(update_fields=["bloqueado", "intentos_fallidos"])
    _auditar(request.user, "desbloquear_usuario", "Usuario", usuario.id)
    return Response({"ok": True})


class RegistroAuditoriaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RegistroAuditoria.objects.select_related("usuario")
    serializer_class = RegistroAuditoriaSerializer
    permission_classes = [EsAuditorOSuperior]
