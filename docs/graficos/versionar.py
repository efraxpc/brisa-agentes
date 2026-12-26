"""Versiones de los gráficos. Cada versión se guarda y no se borra; las cajas que cambiaron llevan la marca MODIFICADO o NUEVO.

Para una versión nueva: guarda el dibujo en fuentes/<grafico>_v<N>.html, agrega su entrada en
versiones.json y corre: python docs/graficos/versionar.py
"""
import json, re, shutil, subprocess
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
COR = {"MODIFICADO": "#f97316", "NUEVO": "#a3e635"}


def dibujar(grafico: str, v: dict, ultima: bool) -> None:
    nome = f"{grafico}_v{v['version']}"
    s = (AQUI / "fuentes" / f"{nome}.html").read_text(encoding="utf-8")
    m = re.search(r'<svg[^>]*?width="(\d+)" height="(\d+)"[^>]*>', s)
    w, h = int(m[1]), int(m[2])
    alto = h + 70 + 30 * len(v["cambios"])
    extra = [f'<rect y="{h}" width="{w}" height="{alto - h}" fill="#0f172a"/>',
             f'<text x="40" y="{h + 34}" font-size="21" font-weight="700" fill="#fff">Versão {v["version"]} · {v["fecha"]}'
             f'{" · versão atual" if ultima else " · versão anterior"}</text>']
    extra += [f'<text x="40" y="{h + 66 + 30 * i}" font-size="18" fill="#cbd5e1">• {c}</text>' for i, c in enumerate(v["cambios"])]
    for x, y, an, al, tipo in v.get("marcas", []):
        t = 17 + 9.6 * len(tipo)
        extra.append(f'<rect x="{x - 5}" y="{y - 5}" width="{an + 10}" height="{al + 10}" rx="14" fill="none" stroke="{COR[tipo]}" stroke-width="4"/>'
                     f'<rect x="{x + an - t}" y="{y - 19}" width="{t}" height="25" rx="6" fill="{COR[tipo]}"/>'
                     f'<text x="{x + an - t / 2}" y="{y - 1}" font-size="15" font-weight="700" fill="#111" text-anchor="middle">{tipo}</text>')
    cab = re.sub(r'viewBox="[^"]*"', "", m[0]).replace(f'height="{h}"', f'height="{alto}"', 1)
    s = s.replace(m[0], cab, 1).replace("</svg>", "".join(extra) + "</svg>")
    tmp = AQUI / f"_{nome}.html"
    tmp.write_text(s, encoding="utf-8")
    png = AQUI / f"{nome}.png"
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.5",
                    f"--window-size={w},{alto}", f"--screenshot={png}", tmp.as_uri()], check=True, capture_output=True, timeout=60)
    tmp.unlink()
    if ultima:
        shutil.copy(png, AQUI.parent / f"{grafico}.png")   # el nombre sin número siempre es la versão atual


if __name__ == "__main__":
    for grafico, versiones in json.loads((AQUI / "versiones.json").read_text(encoding="utf-8")).items():
        for v in versiones:
            dibujar(grafico, v, v is versiones[-1])
        print(grafico, "->", len(versiones), "versiones")
