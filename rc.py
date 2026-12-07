"""modelo do circuito RC em unidades SI."""
import math

LN2, LN10 = math.log(2), math.log(10)


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def chk(x, nome, minimo, maximo):
    """Exige número finito em (minimo, maximo]."""
    if not _num(x):
        raise ValueError(f"{nome} deve ser um número finito.")
    if x <= minimo or x > maximo:
        raise ValueError(f"{nome} deve estar em ({minimo}, {maximo}].")
    return x


def validate(V0, R, C):
    chk(V0, "V0 (V)", 0, 1000)
    chk(R, "R (Ω)", 0, 1_000_000_000)
    chk(C, "C (F)", 0, 10)


def simulate(V0, R, C, mode="charge", t_max=None, n=500):
    """Séries t, v, i, vR, dv, p + τ, t50, t90, fc, energia."""
    validate(V0, R, C)
    tau = R * C
    if mode not in ("charge", "discharge"):
        raise ValueError("mode deve ser 'charge' ou 'discharge'.")
    t_max = 5 * tau if t_max is None else chk(t_max, "tMax (s)", 0, 1_000_000)
    if isinstance(n, bool) or not isinstance(n, int) or n < 2 or n > 20000:
        raise ValueError("n deve ser inteiro entre 2 e 20000.")
    s = 1 if mode == "charge" else -1
    out = {"mode": mode, "V0": V0, "R": R, "C": C, "t": [], "v": [], "i": [], "vR": [], "dv": [], "p": []}
    for k in range(n):
        t = t_max * k / (n - 1)
        e = math.exp(-t / tau)
        v = V0 * (1 - e) if mode == "charge" else V0 * e
        dv = s * (V0 / tau) * e
        i = C * dv
        out["t"].append(t); out["v"].append(v); out["i"].append(i)
        out["vR"].append(R * i); out["dv"].append(dv); out["p"].append(v * i)
    E = 0.5 * C * V0 * V0
    out["tau"] = tau
    out["t50"] = tau * LN2
    out["t90"] = tau * LN10
    out["fc"] = 1 / (2 * math.pi * tau)
    out["energia"] = {"armazenada": E, "resistor": E, "fonte": 2 * E if mode == "charge" else 0}
    return out


def step(v, Vs, R, C, dt):
    """Passo exato: v(t+dt) = Vs + (v − Vs)e^(−dt/τ); i = (Vs − v)/R.
    Vs = V0 (chave em A, D8 HIGH) ou 0 (chave em B, D8 LOW)."""
    chk(R, "R (Ω)", 0, 1_000_000_000)
    chk(C, "C (F)", 0, 10)
    for nome, x in (("v", v), ("Vs", Vs), ("dt", dt)):
        if not _num(x):
            raise ValueError(f"{nome} deve ser um número finito.")
    if dt < 0:
        raise ValueError("dt não pode ser negativo.")
    v_novo = Vs + (v - Vs) * math.exp(-dt / (R * C))
    return v_novo, (Vs - v_novo) / R


def poly_length(P):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(P, P[1:]))


def point_at(P, d):
    """Ponto a distância d ao longo da polilinha (percurso circular)."""
    L = poly_length(P)
    d = d % L  # em Python, % já devolve valor em [0, L) para L > 0
    for k in range(1, len(P)):
        a, b = P[k - 1], P[k]
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        if d <= l:
            u = d / l if l else 0
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        d -= l
    return tuple(P[-1])
