"""
Lógica de negocio pura (sin dependencias de Django), reutilizada
del PoC validado en la Unidad 2 (tests/calculadora.py), incluyendo
la corrección del defecto de redondeo encontrado en esa etapa:
al redondear cada factor por separado a 8 decimales, la suma de
varios montos iguales puede superar 1 (ej. 1.00000002). Se corrige
ajustando la diferencia de redondeo sobre el factor más grande.
"""
from decimal import Decimal, ROUND_HALF_UP

COLUMNAS = range(8, 20)
OCHO = Decimal("0.00000001")


class ErrorValidacion(ValueError):
    """Se lanza cuando los montos o factores no cumplen las reglas de negocio."""


def calcular_factores(montos: dict[int, int]) -> dict[int, Decimal]:
    """
    montos: {columna: monto_entero_no_negativo} para columnas 8..19.
    Devuelve {columna: factor} con exactamente 8 decimales, sum(factores) == 1.
    """
    if not montos or set(montos.keys()) - set(COLUMNAS):
        raise ErrorValidacion("Las columnas deben estar entre 8 y 19.")
    for c, m in montos.items():
        if not isinstance(m, int) or m < 0:
            raise ErrorValidacion(f"El monto de la columna {c} debe ser un entero no negativo.")

    total = sum(montos.values())
    if total == 0:
        raise ErrorValidacion("La suma de los montos no puede ser 0.")

    factores: dict[int, Decimal] = {}
    for c in COLUMNAS:
        m = montos.get(c, 0)
        factores[c] = (Decimal(m) / Decimal(total)).quantize(OCHO, rounding=ROUND_HALF_UP)

    # Ajuste de redondeo: la diferencia se aplica al factor mayor
    # para que la suma final sea exactamente 1 (defecto encontrado
    # en pruebas de la Unidad 2 con 6 montos iguales).
    suma = sum(factores.values())
    diferencia = Decimal(1) - suma
    if diferencia != 0:
        col_mayor = max(factores, key=lambda c: factores[c])
        factores[col_mayor] += diferencia

    validar_factores(factores)
    return factores


def validar_factores(factores: dict[int, Decimal]) -> None:
    suma = Decimal(0)
    for c, f in factores.items():
        if f < 0 or f > 1:
            raise ErrorValidacion(f"El factor de la columna {c} debe estar entre 0 y 1.")
        if f.as_tuple().exponent < -8:
            raise ErrorValidacion(f"El factor de la columna {c} no puede tener más de 8 decimales.")
        suma += f
    if suma > 1:
        raise ErrorValidacion("La suma de los factores no puede superar 1.")
