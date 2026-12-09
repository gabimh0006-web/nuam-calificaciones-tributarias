from decimal import Decimal
from rest_framework import serializers
from .models import Instrumento, Calificacion, ValorColumna, Usuario, RegistroAuditoria
from .services import calcular_factores, ErrorValidacion


class ValorColumnaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ValorColumna
        fields = ["columna", "monto", "factor"]
        read_only_fields = ["factor"]


class InstrumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Instrumento
        fields = ["id", "codigo", "nombre"]


class CalificacionSerializer(serializers.ModelSerializer):
    valores = ValorColumnaSerializer(many=True)
    instrumento_codigo = serializers.CharField(source="instrumento.codigo", read_only=True)

    class Meta:
        model = Calificacion
        fields = ["id", "instrumento", "instrumento_codigo", "fecha", "suma_factores", "valores", "actualizado_en"]
        read_only_fields = ["suma_factores", "actualizado_en"]

    def validate_valores(self, valores):
        montos = {v["columna"]: v["monto"] for v in valores}
        if len(montos) != len(valores):
            raise serializers.ValidationError("No puede repetirse la misma columna.")
        try:
            calcular_factores(montos)
        except ErrorValidacion as e:
            raise serializers.ValidationError(str(e))
        return valores

    def _guardar_valores(self, calificacion, valores):
        montos = {v["columna"]: v["monto"] for v in valores}
        factores = calcular_factores(montos)
        calificacion.valores.all().delete()
        for columna, monto in montos.items():
            ValorColumna.objects.create(
                calificacion=calificacion, columna=columna, monto=monto, factor=factores[columna]
            )
        calificacion.suma_factores = sum(factores.values())
        calificacion.save(update_fields=["suma_factores"])

    def create(self, validated_data):
        valores = validated_data.pop("valores")
        usuario = self.context["request"].user
        calificacion = Calificacion.objects.create(creado_por=usuario, **validated_data)
        self._guardar_valores(calificacion, valores)
        return calificacion

    def update(self, instance, validated_data):
        valores = validated_data.pop("valores", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if valores is not None:
            self._guardar_valores(instance, valores)
        return instance


class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = ["id", "username", "email", "rol", "bloqueado", "is_active"]


class RegistroAuditoriaSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(source="usuario.username", read_only=True, default=None)

    class Meta:
        model = RegistroAuditoria
        fields = ["id", "usuario_nombre", "accion", "entidad", "entidad_id", "detalle", "creado_en"]
