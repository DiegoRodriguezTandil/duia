"""Valores de referencia del reporte, calculados sin LLM. Solo usa la biblioteca estándar (Python 3.9+).

  python3 scripts/referencia.py           # calcula desde data/productos.json
  python3 scripts/referencia.py --cobertura   # huecos para el recomendador (versión 2 de la skill)
  python3 scripts/referencia.py --mongo   # además comprueba que MongoDB tenga los mismos datos
"""
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TALLES = ["XS", "S", "M", "L", "XL"]


def reporte(productos: list) -> str:
    categorias = sorted({p["categoria"] for p in productos})
    lineas = [f"Productos: {len(productos)}", "", "Matriz (productos con stock / unidades)", "",
              "| categoría | " + " | ".join(TALLES) + " |", "|---" * 6 + "|"]
    peores = []
    for c in categorias:
        grupo = [p for p in productos if p["categoria"] == c]
        con_stock = {t: sum(p["stock"][t] > 0 for p in grupo) for t in TALLES}
        unidades = {t: sum(p["stock"][t] for p in grupo) for t in TALLES}
        lineas.append(f"| {c} | " + " | ".join(f"{con_stock[t]} / {unidades[t]}" for t in TALLES) + " |")
        minimo = min(con_stock.values())
        peores.append(f"- {c}: {', '.join(t for t in TALLES if con_stock[t] == minimo)} ({minimo} productos)")
    lineas += ["", "Talles peor cubiertos", *peores, "", "Agotados en todos los talles"]
    disponibles = {p["id"]: [t for t in TALLES if p["stock"][t] > 0] for p in productos}
    lineas += [f"- {p['id']} — {p['nombre']}" for p in productos if not disponibles[p["id"]]]
    lineas += ["", "Cobertura pobre (1 o 2 talles)"]
    lineas += [f"- {p['id']} — {p['nombre']}: {', '.join(disponibles[p['id']])}"
               for p in productos if 1 <= len(disponibles[p["id"]]) <= 2]
    return "\n".join(lineas)


def cobertura(productos: list) -> str:
    """Huecos por evento, temporada, categoría y talle. No reutiliza el script de la skill: es el control."""
    reglas = json.loads((RAIZ / "con-skill/.claude/skills/disponibilidad-talles/references/reglas.json").read_text(encoding="utf-8"))
    conteo = {(e, s, c, t): 0 for e in reglas["formalidad_min_por_evento"] for s in ("verano", "invierno")
              for c in {p["categoria"] for p in productos} for t in TALLES}
    for p in productos:
        formalidad, temporada = p["metadata"]["formalidad"], p["metadata"]["temporada"]
        for (e, s, c, t) in conteo:
            if (c == p["categoria"] and p["stock"][t] > 0 and formalidad >= reglas["formalidad_min_por_evento"][e]
                    and not (temporada in ("verano", "invierno") and temporada != s)):
                conteo[e, s, c, t] += 1
    huecos = sorted(k for k, n in conteo.items() if n == 0)
    unicos = sum(n == 1 for n in conteo.values())
    return "\n".join([f"Combinaciones: {len(conteo)} | Huecos: {len(huecos)} | Sin alternativa: {unicos}", "", "Huecos",
                      *(f"- {' / '.join(k)}" for k in huecos)])


def desde_mongo() -> list:
    salida = subprocess.run(
        ["docker", "compose", "exec", "-T", "mongo", "mongosh", "outfits_tp", "--quiet", "--eval",
         "JSON.stringify(db.productos.find().toArray())"],
        cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    return json.loads(salida)


def main() -> int:
    productos = json.loads((RAIZ / "data" / "productos.json").read_text(encoding="utf-8"))
    print(cobertura(productos) if "--cobertura" in sys.argv else reporte(productos))
    if "--mongo" in sys.argv:
        campos = ("nombre", "categoria", "precio", "stock", "metadata")
        archivo = {p["id"]: {c: p[c] for c in campos} for p in productos}
        mongo = {p["_id"]: {c: p[c] for c in campos} for p in desde_mongo()}
        distintos = sorted(i for i in archivo.keys() | mongo.keys() if archivo.get(i) != mongo.get(i))
        print("\nMongoDB vs productos.json:", f"DIFIEREN {distintos}" if distintos else f"iguales ({len(mongo)} productos)")
        return bool(distintos)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
