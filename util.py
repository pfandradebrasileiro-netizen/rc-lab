"""utilitarios: conversão e formatação numérica"""
import math


def parse_float(texto):
    """equivalente a parseFloat para o valor de um <input>: devolve NaN se inválido"""
    try:
        s = str(texto).strip()
        if "_" in s:
            return math.nan
        return float(s)
    except (TypeError, ValueError):
        return math.nan


def prec(x, p=4):
    """equivalente a Number.prototype.toPrecision(p): 5 -> '5.000', 0.6931 -> '0.6931'"""
    if x == 0:
        return "0." + "0" * (p - 1) if p > 1 else "0"
    sinal = "-" if x < 0 else ""
    mant, exp = f"{abs(x):.{p - 1}e}".split("e")
    e = int(exp)
    if e < -6 or e >= p:
        return f"{sinal}{mant}e{'+' if e >= 0 else '-'}{abs(e)}"
    return f"{sinal}{abs(x):.{max(p - 1 - e, 0)}f}"


def fmt(x):
    """numero com 4 algarismos significativos; '—' para None/NaN/∞ """
    if x is None or not isinstance(x, (int, float)) or not math.isfinite(x):
        return "—"
    return prec(x, 4)
