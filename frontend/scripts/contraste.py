"""Contraste WCAG de cndc-tokens.css en las 4 combinaciones (tema x paleta).
Uso: python contraste.py [ruta/cndc-tokens.css]. Sale con 1 si algún par falla."""
import re, sys
css = open(sys.argv[1] if len(sys.argv) > 1 else "src/cndc-tokens.css", encoding="utf-8").read()
blocks = re.findall(r"(:root[^{]*)\{(.*?)\n\}", css, re.S)
def vars_of(body): return {k[2:]: v.strip() for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", body)}
base = {}; sel = {}
for s, b in blocks: sel[s.strip()] = vars_of(b)
K = {"light": [":root"], "dark": [":root", ':root[data-theme="dark"]']}
def combo(tema, pal):
    v = {}
    for k in K[tema]: v.update(sel[k])
    if pal:
        v.update(sel[':root[data-paleta="coral"]:not([data-theme="dark"])'] if tema == "light"
                 else sel[':root[data-paleta="coral"][data-theme="dark"]'])
    return v
def rgb(h):
    h = h.strip().lstrip("#"); h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
def lum(h):
    r, g, b = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in rgb(h)]
    return .2126 * r + .7152 * g + .0722 * b
def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + .05) / (lb + .05)
TEXT = [("ink", "bg"), ("ink", "panel"), ("muted", "bg"), ("muted", "panel"), ("muted-soft", "panel"),
        ("ink-soft", "panel"), ("brand", "panel"), ("brand-ink", "brand"), ("ok", "panel"), ("warn", "panel"),
        ("danger", "panel"), ("rail-ink", "rail"), ("rail-muted", "rail"), ("danger-ink", "danger-bg"),
        ("warn-ink", "warn-bg"), ("good-ink", "good-bg")]
BORDE = [("line-strong", "panel"), ("line-strong", "bg")]
fallos = 0
for tema in ("light", "dark"):
    for pal in (False, True):
        v = combo(tema, pal); name = f"{'grafito' if pal else 'petroleo'}/{tema}"
        for pares, minimo in ((TEXT, 4.5), (BORDE, 3.0)):
            for a, b in pares:
                if a not in v or b not in v: print(f"{name}: falta {a} o {b}"); fallos += 1; continue
                r = ratio(v[a], v[b])
                if r < minimo: print(f"FALLA {name}: {a} sobre {b} = {r:.2f} (< {minimo})"); fallos += 1
print("OK: todos los pares cumplen" if not fallos else f"{fallos} fallo(s)")
sys.exit(1 if fallos else 0)
