"""
Validación de carga masiva CSV. Reutiliza las correcciones encontradas
por las pruebas exploratorias de la Unidad 2:
  1. Fechas inexistentes (ej. 31-02-2025) se rechazan de verdad.
  2. Un archivo solo con encabezado da un error explícito, no silencioso.
  3. Mensaje claro cuando el monto no es un entero válido.
  4. Mensaje claro cuando el factor/monto está fuera de rango.
Formato esperado por fila: codigo_instrumento,fecha(dd-mm-aaaa),columna,monto
"""
import csv
import io
from datetime import date, datetime


class ErrorFilaCSV(Exception):
    def __init__(self, numero_fila: int, mensaje: str):
        self.numero_fila = numero_fila
        self.mensaje = mensaje
        super().__init__(f"Fila {numero_fila}: {mensaje}")


def _validar_fecha(texto: str, numero_fila: int) -> date:
    try:
        d, m, y = (int(x) for x in texto.strip().split("-"))
    except (ValueError, AttributeError):
        raise ErrorFilaCSV(numero_fila, "la fecha debe tener el formato dd-mm-aaaa.")
    if not (1 <= y <= 9999):
        raise ErrorFilaCSV(numero_fila, "el año de la fecha está fuera de rango.")
    try:
        # round-trip real: rechaza 31-02-2025, 30-02-2024, etc.
        return datetime(y, m, d).date()
    except ValueError:
        raise ErrorFilaCSV(numero_fila, "la fecha no existe (día/mes inválido para ese año).")


def _validar_monto(texto: str, numero_fila: int) -> int:
    texto = (texto or "").strip()
    if not texto.isdigit() or len(texto) > 15:
        raise ErrorFilaCSV(numero_fila, "el monto debe ser un número entero de hasta 15 dígitos.")
    return int(texto)


def _validar_columna(texto: str, numero_fila: int) -> int:
    try:
        col = int(texto)
    except (ValueError, TypeError):
        raise ErrorFilaCSV(numero_fila, "la columna debe ser un número entero.")
    if not (8 <= col <= 19):
        raise ErrorFilaCSV(numero_fila, "la columna debe estar entre 8 y 19.")
    return col


def parsear_csv(contenido: str) -> list[dict]:
    """
    Devuelve una lista de filas validadas: [{codigo, fecha, columna, monto}, ...]
    Lanza ErrorFilaCSV en la primera fila inválida (se reporta al usuario).
    """
    lector = csv.reader(io.StringIO(contenido))
    filas = list(lector)
    if not filas:
        raise ErrorFilaCSV(0, "el archivo está vacío.")

    encabezado, *datos = filas
    if not datos:
        raise ErrorFilaCSV(0, "el archivo solo tiene el encabezado; agrega al menos una fila de datos.")

    resultado = []
    for i, fila in enumerate(datos, start=2):  # fila 1 = encabezado
        if len(fila) != 4:
            raise ErrorFilaCSV(i, "se esperan 4 columnas: codigo_instrumento, fecha, columna, monto.")
        codigo, fecha_txt, columna_txt, monto_txt = (c.strip() for c in fila)
        if not codigo:
            raise ErrorFilaCSV(i, "el código de instrumento no puede estar vacío.")
        resultado.append({
            "codigo": codigo,
            "fecha": _validar_fecha(fecha_txt, i),
            "columna": _validar_columna(columna_txt, i),
            "monto": _validar_monto(monto_txt, i),
        })
    return resultado
