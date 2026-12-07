"""calculo sobre a CARGA do circuito RC: v = V0(1 − e^(−t/τ))"""
import math

import rc


def _tt(x, nome):
    if not rc._num(x) or x < 0 or x > 1e6:
        raise ValueError(f"{nome} deve ser um número em [0, 1e6] s.")
    return x


def calculus(V0, R, C, t1=0, t2=None, t0=0, eps=None):
    rc.validate(V0, R, C)
    tau = R * C
    t1 = _tt(t1, "t1")
    t2 = _tt(tau if t2 is None else t2, "t2")
    t0 = _tt(t0, "t0")
    eps = 0.01 * V0 if eps is None else eps
    if not rc._num(eps) or eps <= 0:
        raise ValueError("eps deve ser um número > 0 (V).")
    if not t2 > t1:
        raise ValueError("t2 deve ser maior que t1.")

    v = lambda t: V0 * (1 - math.exp(-t / tau))
    dv = lambda t: (V0 / tau) * math.exp(-t / tau)
    m = (v(t2) - v(t1)) / (t2 - t1)
    c = tau * math.log(V0 / (m * tau))  # v′(c) = m (TVM)
    E = 0.5 * C * V0 * V0

    return {
        "tau": tau,
        "taxa_media": {"t1": t1, "t2": t2, "delta_v": v(t2) - v(t1), "valor": m},
        "taxa_instantanea": {"t0": t0, "valor": dv(t0)},
        "tvm": {"c": c, "derivada_em_c": dv(c), "v_em_c": v(c)},
        "limites": {"v_inf": V0, "i_inf": 0, "v_zero_mais": 0, "i_zero_mais": V0 / R, "i_zero_menos": 0, "salto_i": V0 / R},
        "t_eps": {"eps": eps, "t": 0 if eps >= V0 else tau * math.log(V0 / eps)},  # |v − V0| < ε para t > τ ln(V0/ε)
        "potencia": {"t": tau * math.log(2), "p": V0 * V0 / (4 * R), "v": V0 / 2, "i": V0 / (2 * R)},
        "secante": {"m": m, "b": v(t1) - m * t1},
        "tangente": {"m": dv(t0), "b": v(t0) - dv(t0) * t0, "t_assintota": t0 + tau},
        "energia": {"armazenada": E, "resistor": E, "fonte": 2 * E, "eficiencia": 0.5},
    }
