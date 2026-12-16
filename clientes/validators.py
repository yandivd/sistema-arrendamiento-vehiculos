"""Validación de RUT chileno (módulo 11)."""
import re

from django.core.exceptions import ValidationError


def limpiar_rut(valor):
    """'12.345.678-5' -> '123456785'"""
    return re.sub(r'[^0-9kK]', '', str(valor)).upper()


def calcular_dv(cuerpo):
    """Dígito verificador para el cuerpo numérico del RUT."""
    suma = 0
    factor = 2
    for digito in reversed(str(cuerpo)):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - (suma % 11)
    if resto == 11:
        return '0'
    if resto == 10:
        return 'K'
    return str(resto)


def rut_es_valido(valor):
    limpio = limpiar_rut(valor)
    if len(limpio) < 2 or not limpio[:-1].isdigit():
        return False
    return calcular_dv(limpio[:-1]) == limpio[-1]


def formatear_rut(valor):
    """'123456785' -> '12.345.678-5'"""
    limpio = limpiar_rut(valor)
    cuerpo, dv = limpio[:-1], limpio[-1]
    con_puntos = f'{int(cuerpo):,}'.replace(',', '.')
    return f'{con_puntos}-{dv}'


def validar_rut(valor):
    if not rut_es_valido(valor):
        raise ValidationError('El RUT ingresado no es válido (dígito verificador incorrecto).',
                              code='rut_invalido')