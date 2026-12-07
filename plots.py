"""graficos em SVG gerados em Python (sem Chart.js). só produz strings."""
import math

W, H = 480, 280
ML, MR, MB = 56, 14, 40


def _bonitos(lo, hi, n=5):
    span = hi - lo
    if span <= 0:
        return [lo]
    bruto = span / n
    p = 10 ** math.floor(math.log10(bruto))
    passo = next(m * p for m in (1, 2, 5, 10) if m * p >= bruto)
    k = math.ceil(lo / passo - 1e-9)
    ticks = []
    while k * passo <= hi + 1e-9:
        ticks.append(round(k * passo, 12))
        k += 1
    return ticks


def _rot(x):
    return f"{x:.6g}"


class Grafico:
    """eixos, grade, séries estáticas e legenda. Se animado=True, cria a curva e o ponto
    '{uid}-curva' / '{uid}-ponto', atualizados por pontos() sem refazer o SVG"""

    def __init__(self, uid, titulo, ylab, estaticas=(), xmax=None, y=None, animado=True, xlab="t (s)"):
        self.uid, self.titulo, self.ylab, self.xlab, self.animado = uid, titulo, ylab, xlab, animado
        self.estaticas = list(estaticas)
        xs = [p[0] for s in self.estaticas for p in s["pts"]]
        ys = [p[1] for s in self.estaticas for p in s["pts"]]
        self.xmax = xmax if xmax else (max(xs) if xs else 1)
        if y is not None:
            lo, hi = min(0, *y), max(0, *y)
            self.ymin = lo * 1.08 if lo < 0 else 0
            self.ymax = hi * 1.08
        else:
            lo, hi = min(ys), max(ys)
            pad = (hi - lo) * 0.08 or 1
            self.ymin, self.ymax = lo - pad, hi + pad
        if self.ymax <= self.ymin:
            self.ymax = self.ymin + 1
        legenda = ([{"label": "curva", "color": "#2563eb"}, {"label": "instante", "color": "#dc2626"}] if animado else [])
        legenda += [s for s in self.estaticas if s.get("label")]
        self.legenda, self.mt = self._layout_legenda(legenda)

    def _layout_legenda(self, itens):
        x, linha, pos = ML, 0, []
        for it in itens:
            larg = 22 + 6.2 * len(it["label"]) + 10
            if x + larg > W - MR and x > ML:
                x, linha = ML, linha + 1
            pos.append((x, linha, it)); x += larg
        return pos, 30 + (linha + 1) * 15

    def sx(self, x):
        return ML + (x / self.xmax) * (W - ML - MR)

    def sy(self, y):
        return self.mt + (1 - (y - self.ymin) / (self.ymax - self.ymin)) * (H - self.mt - MB)

    def pontos(self, xs, ys, k):
        """Atributo 'points' da polilinha com as k primeiras amostras."""
        return " ".join(f"{self.sx(xs[j]):.1f},{self.sy(ys[j]):.1f}" for j in range(k))

    def svg(self):
        u, a = self.uid, []
        pw, ph = W - ML - MR, H - self.mt - MB
        a.append(f'<defs><clipPath id="{u}-clip"><rect x="{ML}" y="{self.mt}" width="{pw}" height="{ph}"/></clipPath></defs>')
        a.append('<g font-family="system-ui,Segoe UI,Roboto,sans-serif" font-size="11" fill="#667085">')
        a.append(f'<text x="{W / 2}" y="16" text-anchor="middle" font-size="13" font-weight="600" fill="#1f2430">{self.titulo}</text>')
        for x, linha, it in self.legenda:
            ly = 30 + linha * 15
            a.append(f'<rect x="{x}" y="{ly - 8}" width="16" height="8" fill="{it["color"]}" rx="1"/>'
                     f'<text x="{x + 20}" y="{ly}" fill="#1f2430">{it["label"]}</text>')
        for tk in _bonitos(self.ymin, self.ymax):
            y = self.sy(tk)
            a.append(f'<line x1="{ML}" x2="{W - MR}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e5e7eb"/>'
                     f'<text x="{ML - 6}" y="{y + 4:.1f}" text-anchor="end">{_rot(tk)}</text>')
        for tk in _bonitos(0, self.xmax):
            x = self.sx(tk)
            a.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{self.mt}" y2="{H - MB}" stroke="#e5e7eb"/>'
                     f'<text x="{x:.1f}" y="{H - MB + 14}" text-anchor="middle">{_rot(tk)}</text>')
        a.append(f'<rect x="{ML}" y="{self.mt}" width="{pw}" height="{ph}" fill="none" stroke="#9ca3af"/>')
        a.append(f'<text x="{ML + pw / 2}" y="{H - 6}" text-anchor="middle">{self.xlab}</text>')
        a.append(f'<text transform="translate(13 {self.mt + ph / 2}) rotate(-90)" text-anchor="middle">{self.ylab}</text>')
        a.append(f'<g clip-path="url(#{u}-clip)">')
        if self.animado:
            a.append(f'<polyline id="{u}-curva" fill="none" stroke="#2563eb" stroke-width="2" points=""/>')
        for s in self.estaticas:
            cor = s["color"]
            if s.get("tipo", "linha") == "linha":
                pts = " ".join(f"{self.sx(x):.1f},{self.sy(y):.1f}" for x, y in s["pts"])
                dash = f' stroke-dasharray="{s["dash"]}"' if s.get("dash") else ""
                a.append(f'<polyline fill="none" stroke="{cor}" stroke-width="{s.get("width", 2)}"{dash} points="{pts}"/>')
            else:
                r = s.get("r", 3)
                a.extend(f'<circle cx="{self.sx(x):.1f}" cy="{self.sy(y):.1f}" r="{r}" fill="{cor}"/>' for x, y in s["pts"])
        if self.animado:
            a.append(f'<circle id="{u}-ponto" r="5" fill="#dc2626" cx="-10" cy="-10"/>')
        a.append("</g></g>")
        return "".join(a)


def linha(label, pts, color="#2563eb", dash=None, width=2):
    return {"tipo": "linha", "label": label, "pts": pts, "color": color, "dash": dash, "width": width}


def pontos(label, pts, color="#2563eb", r=3):
    return {"tipo": "pontos", "label": label, "pts": pts, "color": color, "r": r}
