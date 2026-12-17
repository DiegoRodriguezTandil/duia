"""Cobertura del catálogo para el recomendador, y veredicto. Solo biblioteca estándar (Python 3.9+).

  python3 cobertura.py <export.json>      # archivo generado por la herramienta `export` del MCP de MongoDB

Para cada evento, temporada, categoría y talle cuenta los productos que el recomendador podría ofrecer:
formalidad >= mínima del evento, temporada del evento o neutra, y stock en ese talle.
  0 productos -> hueco        1 producto -> sin alternativa        2 o más -> cubierto
Veredicto: "no apto" si hay algún hueco, "con riesgos" si solo hay combinaciones sin alternativa, "apto" si no.
"""
import json
import sys
from pathlib import Path

REGLAS = json.loads((Path(__file__).resolve().parent.parent / "references" / "reglas.json").read_text(encoding="utf-8"))
TALLES = REGLAS["talles"]


def validar(productos: list) -> None:
    """Corta con un error claro antes de informar sobre datos incompletos."""
    if not productos:
        raise SystemExit("ERROR: el archivo no tiene productos.")
    temporadas = {*REGLAS["temporadas_evento"], *REGLAS["temporadas_neutras"]}
    malos = []
    for p in productos:
        m, stock = p.get("metadata") or {}, p.get("stock") or {}
        if (p.get("categoria") not in REGLAS["categorias"] or m.get("temporada") not in temporadas
                or m.get("formalidad") not in (1, 2, 3, 4, 5)
                or any(type(stock.get(t)) is not int or stock[t] < 0 for t in TALLES)):
            malos.append(str(p.get("_id")))
    if malos:
        raise SystemExit(f"ERROR: {len(malos)} productos con categoría, formalidad, temporada o stock inválidos: {', '.join(malos)}")


def veredicto(huecos: int, unicos: int) -> str:
    return "no apto" if huecos else "con riesgos" if unicos else "apto"


def listar(celdas: dict, n: int) -> str:
    """'saco XS, M; vestido L' con las combinaciones que tienen exactamente n productos."""
    partes = []
    for c in REGLAS["categorias"]:
        talles = [t for t in TALLES if celdas[c, t] == n]
        if talles:
            partes.append(f"{c} {', '.join(talles)}")
    return "; ".join(partes) or "-"


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    productos = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    validar(productos)
    filas, total, huecos, unicos = [], 0, 0, 0
    for evento, minima in REGLAS["formalidad_min_por_evento"].items():
        for temporada in REGLAS["temporadas_evento"]:
            aptos = [p for p in productos if p["metadata"]["formalidad"] >= minima
                     and p["metadata"]["temporada"] in (temporada, *REGLAS["temporadas_neutras"])]
            celdas = {(c, t): sum(p["categoria"] == c and p["stock"][t] > 0 for p in aptos)
                      for c in REGLAS["categorias"] for t in TALLES}
            h, u = (list(celdas.values()).count(n) for n in (0, 1))
            total, huecos, unicos = total + len(celdas), huecos + h, unicos + u
            filas.append(f"| {evento} | {temporada} | {minima} | {len(aptos)} | {veredicto(h, u)} | "
                         f"{h} | {listar(celdas, 0)} | {u} | {listar(celdas, 1)} |")
    print(f"VEREDICTO: {veredicto(huecos, unicos)}")
    print(f"Productos: {len(productos)} | Combinaciones: {total} | Huecos: {huecos} | Sin alternativa: {unicos}\n")
    print("| evento | temporada | formalidad mínima | productos aptos | veredicto | huecos | dónde (0 productos) | sin alternativa | dónde (1 producto) |")
    print("|---" * 9 + "|")
    print("\n".join(filas))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
