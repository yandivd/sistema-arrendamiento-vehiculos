import re

from django.core.exceptions import ValidationError

PATRON_PATENTE = re.compile(r'^[A-Z]{3}-\d{3}$')


def validar_patente(valor):
    if not PATRON_PATENTE.match(valor.upper()):
        raise ValidationError(
            'La patente debe tener el formato ABC-123 '
            '(tres letras, un guion y tres números).'
        )