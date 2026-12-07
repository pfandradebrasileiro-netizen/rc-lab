"""circuito RC 'físico' em SVG: fonte/pino D8, chave A/B, resistor, capacitor, medidores,
corrente animada e osciloscópio. requer rc.py."""
from collections import deque

from pyodide.ffi import create_proxy
from pyscript import document, window

import rc
from util import parse_float, prec

N, SPEED = 16, 220
LOOP = {
    "A": [(80, 300), (80, 60), (180, 60), (240, 90), (460, 90), (460, 170), (460, 190), (460, 300), (80, 300)],
    "B": [(460, 170), (460, 90), (240, 90), (180, 120), (180, 300), (460, 300), (460, 190), (460, 170)],
}
st = {"v": 0.0, "i": 0.0, "t": 0.0, "pos": "A", "playing": True, "last": 0.0,
      "hist": deque(), "ph": {"A": 0.0, "B": 0.0}, "p": None}
_cache, _proxies = {}, []


def el(i):
    if i not in _cache:
        _cache[i] = document.getElementById(i)
    return _cache[i]


def clamp(x, a, b):
    return min(b, max(a, x))


def put(i, k, v):
    el(i).setAttribute(k, str(v))


def markup():
    s = (
        '<g font-family="system-ui,sans-serif" font-size="12" fill="#334155">'
        '<g stroke="#334155" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round">'
        '<g id="gA"><path d="M80 135V60H180 M80 150V300H180"/><path d="M62 135H98 M70 150H90" stroke-width="4"/></g>'
        '<path d="M180 120V300H560 M240 90H284 M316 90H350 M410 90H460V170 M460 190V300 M460 90H560V152 M560 188V300 M320 300V312 M308 312H332 M312 318H328 M316 324H324"/></g>'
        '<g><circle cx="460" cy="90" r="4"/><circle cx="460" cy="300" r="4"/><circle cx="180" cy="300" r="4"/><circle cx="560" cy="90" r="4"/></g>'
        '<text x="56" y="146" text-anchor="end">V₀</text><text x="104" y="139">+</text><text x="104" y="159">−</text>'
        '<text x="190" y="50">A · D8 = HIGH (V₀)</text><text x="192" y="138">B · D8 = LOW (GND)</text><text x="468" y="80">nó A0</text>'
        '<circle cx="180" cy="60" r="5" fill="#fff" stroke="#334155" stroke-width="2"/><circle cx="180" cy="120" r="5" fill="#fff" stroke="#334155" stroke-width="2"/><circle cx="240" cy="90" r="5"/>'
        '<line id="blade" x1="240" y1="90" x2="184" y2="63" stroke="#0f766e" stroke-width="5" stroke-linecap="round"/>'
        '<circle id="hit" cx="215" cy="90" r="40" fill="transparent" style="cursor:pointer"/>'
        '<circle cx="300" cy="90" r="16" fill="#fff" stroke="#334155" stroke-width="3"/><text x="300" y="95" text-anchor="middle" font-weight="700">A</text><text id="tI" x="300" y="128" text-anchor="middle"></text>'
        '<circle cx="560" cy="170" r="18" fill="#fff" stroke="#334155" stroke-width="3"/><text x="560" y="175" text-anchor="middle" font-weight="700">V</text><text id="tV" x="560" y="208" text-anchor="middle"></text>'
        '<rect id="glow" x="350" y="68" width="60" height="44" rx="6" fill="#ef4444" opacity="0"/>'
        '<polyline points="350,90 358,74 370,106 382,74 394,106 402,74 410,90" fill="none" stroke="#334155" stroke-width="3" stroke-linejoin="round"/><text x="380" y="60" text-anchor="middle">R</text>'
        '<rect id="fld" x="445" y="172" width="30" height="16" fill="#3b82f6" opacity="0"/><path d="M440 170H480 M440 190H480" stroke="#334155" stroke-width="4"/><text x="492" y="184">C</text>'
    )
    for k in range(5):
        s += (f'<text id="pT{k}" x="{442 + k * 9}" y="164" fill="#dc2626" font-weight="700" opacity="0">+</text>'
              f'<text id="pB{k}" x="{442 + k * 9}" y="206" fill="#2563eb" font-weight="700" opacity="0">−</text>')
    s += '<g fill="#f59e0b" stroke="#b45309" stroke-width="1">'
    for k in range(N):
        s += f'<circle id="dA{k}" r="3.5" visibility="hidden"/><circle id="dB{k}" r="3.5" visibility="hidden"/>'
    s += ('</g><rect x="610" y="80" width="140" height="170" fill="#fff" stroke="#94a3b8"/><text x="610" y="72">osciloscópio (janela 6τ)</text>'
          '<text x="614" y="96" fill="#2563eb">v/V₀</text><text x="660" y="96" fill="#d97706">|i|/I_máx</text>'
          '<polyline id="trV" fill="none" stroke="#2563eb" stroke-width="2" points=""/><polyline id="trI" fill="none" stroke="#f59e0b" stroke-width="2" points=""/></g>')
    return s


def set_err(m):
    e = el("erro3")
    if e.textContent != m:
        e.textContent = m
    e.hidden = not m


def params():
    g = lambda i: parse_float(el(i).value)
    try:
        V0, R, C = g("V0"), g("R") * 1e3, g("C") * 1e-6
        rc.validate(V0, R, C)
        set_err("")
        return {"V0": V0, "R": R, "C": C}
    except ValueError as e:
        set_err(str(e))
        return None


def advance(dt):
    p = st["p"]
    st["v"], st["i"] = rc.step(st["v"], p["V0"] if st["pos"] == "A" else 0, p["R"], p["C"], dt)
    if dt > 0:
        st["t"] += dt
        st["hist"].append((st["t"], st["v"], st["i"]))


def draw(real):
    p = st["p"]
    Imax = p["V0"] / p["R"]
    fi = abs(st["i"]) / Imax
    fv = clamp(st["v"] / p["V0"], 0, 1)
    put("blade", "y2", 63 if st["pos"] == "A" else 117)
    put("gA", "opacity", 1 if st["pos"] == "A" else 0.3)
    put("fld", "opacity", 0.65 * fv)
    put("glow", "opacity", min(1, fi * fi) * 0.85)
    for k in range(5):
        o = clamp(fv * 5 - k, 0, 1)
        put(f"pT{k}", "opacity", o)
        put(f"pB{k}", "opacity", o)
    for key in ("A", "B"):
        on = key == st["pos"] and fi > 0.004
        L = rc.poly_length(LOOP[key])
        if on and st["playing"]:
            st["ph"][key] += (-1 if key == "A" and st["i"] < 0 else 1) * SPEED * (0.15 + 0.85 * min(fi, 1)) * real
        for k in range(N):
            q = rc.point_at(LOOP[key], st["ph"][key] + k * L / N)
            gap = q[0] == 460 and 170 < q[1] < 190
            put(f"d{key}{k}", "cx", f"{q[0]:.1f}")
            put(f"d{key}{k}", "cy", f"{q[1]:.1f}")
            put(f"d{key}{k}", "visibility", "visible" if on and not gap else "hidden")
    el("tV").textContent = prec(st["v"], 3) + " V"
    el("tI").textContent = prec(st["i"] * 1e6, 3) + " µA"
    el("medidas").textContent = (f"t = {st['t']:.2f} s | v = {st['v']:.3f} V ({fv * 100:.1f}% de V₀) | i = {prec(st['i'] * 1e6, 4)}"
                                 f" µA | potência no R = {prec(st['i'] ** 2 * p['R'] * 1e6, 3)} µW | chave em {st['pos']}")
    W = 6 * p["R"] * p["C"]
    t0 = max(0, st["t"] - W)
    h = st["hist"]
    while h and h[0][0] < t0:
        h.popleft()
    X = lambda t: f"{610 + 140 * (t - t0) / W:.1f}"
    Y = lambda f: f"{245 - 155 * clamp(f, 0, 1):.1f}"
    put("trV", "points", " ".join(f"{X(a[0])},{Y(a[1] / p['V0'])}" for a in h))
    put("trI", "points", " ".join(f"{X(a[0])},{Y(abs(a[2]) / Imax)}" for a in h))


def frame(now):
    real = clamp((now - st["last"]) / 1000, 0, 0.1)
    st["last"] = now
    st["p"] = params()
    if st["p"]:
        escala = parse_float(el("cscale").value)
        dt_sim = real * (escala if escala == escala and escala else 1) if st["playing"] else 0
        W = 6 * st["p"]["R"] * st["p"]["C"]
        n = int(clamp(-(-dt_sim // (W / 240)), 1, 60))  # ceil
        for _ in range(n):
            advance(dt_sim / n)
        draw(real)
    window.requestAnimationFrame(_frame_proxy)


def label():
    el("cchave").textContent = "Chave em " + st["pos"] + (" (D8 HIGH · carga)" if st["pos"] == "A" else " (D8 LOW · descarga)") + " — alternar"


def toggle(*_):
    st["pos"] = "B" if st["pos"] == "A" else "A"
    label()


def _zero(*_):
    st["v"] = st["i"] = st["t"] = 0.0
    st["hist"].clear()


def _play(*_):
    st["playing"] = not st["playing"]
    el("cplay").textContent = "Pausar" if st["playing"] else "Retomar"


def _on(i, fn):
    p = create_proxy(fn)
    _proxies.append(p)
    el(i).addEventListener("click", p)


_frame_proxy = create_proxy(frame)


def init():
    el("svgc").innerHTML = markup()
    _on("hit", toggle)
    _on("cchave", toggle)
    _on("czero", _zero)
    _on("cplay", _play)
    st["last"] = window.performance.now()
    label()
    window.requestAnimationFrame(_frame_proxy)
