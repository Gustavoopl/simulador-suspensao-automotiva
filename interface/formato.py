"""Formatação de números no padrão brasileiro."""

from __future__ import annotations

import math


def number(value: float | None, digits: int = 2) -> str:
    """Formata com ponto de milhar e vírgula decimal; valores indefinidos viram travessão."""
    if value is None or not math.isfinite(value):
        return "—"
    return f"{value:,.{digits}f}".translate(str.maketrans(",.", ".,"))
