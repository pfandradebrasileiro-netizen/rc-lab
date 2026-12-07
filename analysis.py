"""analise de dados experimentais (CSV t,v) da carga do circuito RC"""
import math
import re

import rc

MAX_CSV_BYTES = 2 * 1024 * 1024


def _como_float(s):
    if s == "" or "_" in s:
        return None
    try:
        x = float(s)
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def parse_csv(texto):
    """cabeçalho opcional; separadores , ; ou tab; CRLF/LF. t estritamente crescente e ≥ 0"""
    if not isinstance(texto, str):
        raise ValueError("CSV inválido: conteúdo não é texto.")
    if len(texto) > MAX_CSV_BYTES:
        raise ValueError("Arquivo maior que 2 MB.")
    t, v, cabecalho = [], [], False
    if texto.startswith("\ufeff"):
        texto = texto[1:]
    for k, bruto in enumerate(re.split(r"\r?\n", texto)):
        ln = bruto.strip()
        if not ln:
            continue
        c = [s.strip() for s in re.split(r"[,;\t]", ln)]
        x = y = None
        if len(c) == 2:
            x, y = _como_float(c[0]), _como_float(c[1])
        if x is not None and y is not None:
            L = f"Linha {k + 1}: "
            if x < 0:
                raise ValueError(L + "t não pode ser negativo.")
            if abs(y) > 1000:
                raise ValueError(L + "v fora da faixa (±1000 V).")
            if t and x <= t[-1]:
                raise ValueError(L + "t deve ser estritamente crescente.")
            t.append(x); v.append(y)
        elif not t and not cabecalho and len(c) == 2:
            cabecalho = True
        else:
            raise ValueError(f'Linha {k + 1} malformada: esperado "t,v" numérico.')
    return t, v


def linfit(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sxy = syy = 0.0
    for a, b in zip(x, y):
        sxx += (a - mx) ** 2; sxy += (a - mx) * (b - my); syy += (b - my) ** 2
    return {"m": sxy / sxx, "b": my - sxy / sxx * mx, "r2": 1 if syy == 0 else sxy * sxy / (sxx * syy)}


def analyze(texto, V0, tau_teorico):
    """Derivada central, τ por regressão de ln(V0 − v) (V0 − v > 0,1 V), erro e R²."""
    rc.chk(V0, "V0 (V)", 0, 1000)
    rc.chk(tau_teorico, "τ teórico (s)", 0, 1_000_000)
    t, v = parse_csv(texto)
    n = len(t)
    if n < 5:
        raise ValueError(f"São necessárias ao menos 5 amostras (lidas: {n}).")

    dt = [t[i] for i in range(1, n - 1)]
    dv = [(v[i + 1] - v[i - 1]) / (t[i + 1] - t[i - 1]) for i in range(1, n - 1)]

    lt, ly, usado = [], [], []
    for i in range(n):
        if V0 - v[i] > 0:
            lt.append(t[i]); ly.append(math.log(V0 - v[i])); usado.append(V0 - v[i] > 0.1)
    ut = [x for x, u in zip(lt, usado) if u]
    uy = [y for y, u in zip(ly, usado) if u]
    if len(ut) < 3:
        raise ValueError("Menos de 3 pontos com V0 − v > 0,1 V: confira V0 e os dados.")
    reg = linfit(ut, uy)
    if not reg["m"] < 0:
        raise ValueError("Inclinação de ln(V0 − v) não é negativa: os dados não seguem uma carga RC com este V0.")
    tau_exp = -1 / reg["m"]

    def at(x):
        if x < t[0] or x > t[-1]:
            return None
        k = 1
        while t[k] < x:
            k += 1
        return v[k - 1] + (v[k] - v[k - 1]) * (x - t[k - 1]) / (t[k] - t[k - 1])

    t632, lim = None, (1 - math.exp(-1)) * V0
    for k in range(n):
        if v[k] >= lim:
            t632 = t[0] if k == 0 else t[k - 1] + (lim - v[k - 1]) * (t[k] - t[k - 1]) / (v[k] - v[k - 1])
            break
    ip = []
    for i in range(n):
        if t[i] - t[0] > 0.1 * tau_teorico:
            break
        ip.append(i)
    vp0 = linfit([t[i] for i in ip], [v[i] for i in ip])["m"] if len(ip) >= 3 else None  # inclinação média em [0, 0,1τ]

    return {
        "n": n, "t": t, "v": v, "derivada": {"t": dt, "dv": dv}, "tau_exp": tau_exp,
        "erro_pct": abs(tau_exp - tau_teorico) / tau_teorico * 100,
        "r2": reg["r2"], "inclinacao": reg["m"], "intercepto": reg["b"], "usados": len(ut),
        "ln": {"t": lt, "y": ly, "usado": usado},
        "tabela": {"v1": at(1), "v3": at(3), "vp0": vp0, "t632": t632},
    }
