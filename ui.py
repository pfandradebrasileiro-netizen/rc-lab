"""interface: controles, gráficos (SVG em Python) e animação das curvas"""
import asyncio
import math

from pyodide.ffi import create_proxy
from pyscript import document, window

import analysis
import calculus
import plots
import rc
from util import fmt, parse_float

_proxies = []  # mantém os callbacks vivos
G = {}         # gráficos por chave
anim = {"raf": 0, "t": 0.0, "last": 0.0, "playing": False}
S = None


def el(i):
    return document.getElementById(i)


def read_params():
    g = lambda i: parse_float(el(i).value)
    return {"V0": g("V0"), "R": g("R") * 1e3, "C": g("C") * 1e-6, "mode": el("mode").value}


def show_error(i, msg=""):
    e = el(i)
    e.textContent = msg or ""
    e.hidden = not msg


def desenhar(key, canvas, g):
    G[key] = g
    el(canvas).innerHTML = g.svg()


def xy(xs, ys):
    return list(zip(xs, ys))


def build():
    t, cal, mode, V0 = S["t"], S["cal"], S["mode"], S["V0"]
    tm, ch = t[-1], mode == "charge"
    S["ys"] = {"v": S["v"], "i": [x * 1e6 for x in S["i"]], "dv": S["dv"], "p": [x * 1e6 for x in S["p"]]}
    vx = []
    if ch:
        s, g, r = cal["secante"], cal["tangente"], cal["taxa_media"]
        t0 = cal["taxa_instantanea"]["t0"]
        vx += [
            plots.linha("assíntota V₀", [(0, V0), (tm, V0)], "#6b7280", "6 4", 1),
            plots.linha("secante [t₁,t₂]", [(r["t1"], s["b"] + s["m"] * r["t1"]), (r["t2"], s["b"] + s["m"] * r["t2"])], "#16a34a"),
            plots.linha("tangente em t₀", [(t0 if g["m"] else 0, g["b"] + g["m"] * t0), (g["t_assintota"], V0)], "#ea580c", "4 3"),
            plots.pontos("c (TVM)", [(cal["tvm"]["c"], cal["tvm"]["v_em_c"])], "#16a34a", 5),
        ]
    desenhar("v", "cv", plots.Grafico("gv", "Tensão no capacitor v(t)" if ch else "Descarga v(t)", "V", vx, tm, S["v"] + [V0] if ch else S["v"]))
    desenhar("i", "ci", plots.Grafico("gi", "Corrente i(t)", "µA", [], tm, S["ys"]["i"]))
    desenhar("dv", "cd", plots.Grafico("gd", "Taxa de variação v′(t)", "V/s", [], tm, S["dv"]))
    px = [plots.pontos("máximo", [(cal["potencia"]["t"], cal["potencia"]["p"] * 1e6)], "#7c3aed", 5)] if ch else []
    desenhar("p", "cp", plots.Grafico("gp", "Potência no capacitor p(t)", "µW", px, tm, S["ys"]["p"]))


def paint(k):
    n = len(S["t"])
    k = max(1, min(n, k))
    for key, y in S["ys"].items():
        g = G[key]
        el(g.uid + "-curva").setAttribute("points", g.pontos(S["t"], y, k))
        p = el(g.uid + "-ponto")
        p.setAttribute("cx", f"{g.sx(S['t'][k - 1]):.1f}")
        p.setAttribute("cy", f"{g.sy(y[k - 1]):.1f}")
    j = k - 1
    el("live").textContent = (f"t = {fmt(S['t'][j])} s | v = {fmt(S['v'][j])} V | i = {fmt(S['ys']['i'][j])} µA"
                              f" | v′ = {fmt(S['dv'][j])} V/s | p = {fmt(S['ys']['p'][j])} µW")


def render(*_):
    global S
    show_error("erro")
    try:
        p = read_params()
        g = lambda i: parse_float(el(i).value)
        tau = p["R"] * p["C"]
        tmult = rc.chk(g("tmult"), "Janela (× τ)", 0, 1000)
        S = rc.simulate(p["V0"], p["R"], p["C"], p["mode"], t_max=tmult * tau, n=600)
        S["cal"] = calculus.calculus(p["V0"], p["R"], p["C"], t1=g("t1"), t2=g("t2"), t0=g("t0"), eps=g("eps"))
        stop()
        build()
        anim["t"] = S["t"][-1]
        paint(len(S["t"]))
    except ValueError as e:
        show_error("erro", str(e))


def tick(now):
    if not anim["playing"]:
        return
    anim["t"] += (now - anim["last"]) / 1000 * parse_float(el("speed").value)
    anim["last"] = now
    n, tm = len(S["t"]), S["t"][-1]
    paint(int(min(anim["t"], tm) / tm * (n - 1)) + 1)
    if anim["t"] >= tm:
        stop()
        return
    anim["raf"] = window.requestAnimationFrame(_tick_proxy)


def play():
    if S is None:
        return
    if anim["t"] >= S["t"][-1]:
        anim["t"] = 0.0
    anim["playing"] = True
    anim["last"] = window.performance.now()
    el("play").textContent = "Pausar"
    anim["raf"] = window.requestAnimationFrame(_tick_proxy)


def stop():
    anim["playing"] = False
    if anim["raf"]:
        window.cancelAnimationFrame(anim["raf"])
    el("play").textContent = "Animar"


def analyze_text(texto):
    show_error("erro2")
    try:
        p = read_params()
        rc.validate(p["V0"], p["R"], p["C"])
        if p["mode"] != "charge":
            raise ValueError("A análise de CSV usa ln(V₀ − v) e vale só para a carga: selecione o modo Carga.")
        V0, tau = p["V0"], p["R"] * p["C"]
        A = analysis.analyze(texto, V0, tau)
        tb = A["tabela"]
        th = lambda x: V0 * (1 - math.exp(-x / tau))
        dth = lambda x: V0 / tau * math.exp(-x / tau)
        err = lambda x, r: None if x is None else abs(x - r) / r * 100
        row = lambda nome, r, x: f"<tr><th>{nome}</th><td>{fmt(r)}</td><td>{fmt(x)}</td><td>{fmt(err(x, r))}</td></tr>"
        el("tab5").innerHTML = (
            "<tr><th>Grandeza</th><th>Teórico</th><th>Experimental</th><th>Erro (%)</th></tr>"
            + row("τ (s)", tau, A["tau_exp"]) + row("v(1 s) (V)", th(1), tb["v1"]) + row("v(3 s) (V)", th(3), tb["v3"])
            + row("v′(0) (V/s)", V0 / tau, tb["vp0"]) + row("Tempo para 63,2% (s)", tau, tb["t632"]))
        el("stats").textContent = (f"τ_exp = {fmt(A['tau_exp'])} s | erro = {fmt(A['erro_pct'])}% | R² = {fmt(A['r2'])}"
                                   f" | amostras = {A['n']} | pontos na regressão = {A['usados']}")
        tm = A["t"][-1]
        desenhar("am", "cm", plots.Grafico("gm", "Medido × teórico", "V", [
            plots.linha("medido", xy(A["t"], A["v"]), "#2563eb", None, 1.5),
            plots.linha("teórico", xy(A["t"], [th(x) for x in A["t"]]), "#dc2626", "5 3")], tm, animado=False))
        desenhar("ad", "cdn", plots.Grafico("gn", "Derivada numérica × analítica", "V/s", [
            plots.linha("numérica (central)", xy(A["derivada"]["t"], A["derivada"]["dv"]), "#2563eb", None, 1),
            plots.linha("analítica", xy(A["t"], [dth(x) for x in A["t"]]), "#dc2626")], tm, animado=False))
        u = A["ln"]["usado"]
        sel = lambda flag: [(x, y) for x, y, f in zip(A["ln"]["t"], A["ln"]["y"], u) if f == flag]
        ut = [x for x, f in zip(A["ln"]["t"], u) if f]
        reta = [(x, A["intercepto"] + A["inclinacao"] * x) for x in (ut[0], ut[-1])]
        desenhar("al", "cl", plots.Grafico("gl", "ln(V₀ − v) × t e regressão", "ln(V)", [
            plots.pontos("usados", sel(True), "#2563eb", 2),
            plots.pontos("descartados", sel(False), "#9ca3af", 2),
            plots.linha("regressão", reta, "#dc2626")], tm, animado=False))
    except ValueError as e:
        show_error("erro2", str(e))


def sample(*_):
    """Carga simulada: τ 8% acima, quantização de 10 bits e ruído de ±1 LSB."""
    try:
        p = read_params()
        rc.validate(p["V0"], p["R"], p["C"])
        tr = p["R"] * p["C"] * 1.08
        dt = 6 * p["R"] * p["C"] / 300
        s, linhas = 1, ["t,v"]
        for k in range(301):
            s = s * 16807 % 2147483647
            ruido = s / 2147483647 - 0.5
            t = k * dt
            v = math.floor(p["V0"] * (1 - math.exp(-t / tr)) * 1023 / 5 + ruido * 2 + 0.5) * 5 / 1023
            linhas.append(f"{t:.4f},{v:.3f}")
        analyze_text("\n".join(linhas) + "\n")
    except ValueError as e:
        show_error("erro2", str(e))


async def _ler_arquivo(arq):
    try:
        analyze_text(str(await arq.text()))
    except Exception:
        show_error("erro2", "Falha ao ler o arquivo.")


def _on_csv(ev):
    arq = ev.target.files.item(0)
    if arq is None:
        return
    if arq.size > analysis.MAX_CSV_BYTES:
        show_error("erro2", "Arquivo maior que 2 MB.")
        return
    asyncio.ensure_future(_ler_arquivo(arq))


def _on_submit(ev):
    ev.preventDefault()
    render()


def _on_play(*_):
    stop() if anim["playing"] else play()


def _on_reset(*_):
    stop()
    anim["t"] = 0.0
    if S:
        paint(1)


def _on(i, evento, fn):
    p = create_proxy(fn)
    _proxies.append(p)
    el(i).addEventListener(evento, p)


_tick_proxy = create_proxy(tick)


def init():
    _on("form", "submit", _on_submit)
    _on("play", "click", _on_play)
    _on("reset", "click", _on_reset)
    _on("csv", "change", _on_csv)
    _on("sample", "click", sample)
    render()
