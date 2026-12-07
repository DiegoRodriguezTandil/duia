"""Convierte un catálogo en el formato de Martin al formato del proyecto y lo valida.

Uso:  python scripts/importar_productos.py RUTA/productos.json [--salida ../data/productos.json]

Diferencias que normaliza (todo lo demás ya coincide con docs/specs/02-contrato-datos.md):
  - temporada: `todo_el_anio` -> `todo el año`, `media_estacion` -> `media estación`
  - metadata.color_hex: no viene en el origen; se deriva del nombre del color (COLORES_HEX)
"""
import argparse
import json
import sys
from pathlib import Path

CATEGORIAS = {"saco", "camisa", "pantalon", "vestido", "falda", "blusa", "zapatos", "corbata"}
TALLES = ["XS", "S", "M", "L", "XL"]
TEMPORADAS = {"verano", "invierno", "media estación", "todo el año"}
TEMPORADA_ALIAS = {"todo_el_anio": "todo el año", "media_estacion": "media estación"}

# Hex aproximado de cada color del catálogo (solo se usa para dibujar la muestra en el frontend).
COLORES_HEX = {
    "arena": "#D8C3A0", "azul": "#2F5D9B", "azul marino": "#1B2A49", "azul medianoche": "#191970",
    "azul noche": "#1F2A44", "beige": "#D9C7A7", "blanco": "#F5F5F2", "bordó": "#6D1F2F",
    "celeste": "#A9CCE3", "champagne": "#E8D5B0", "crudo": "#EDE6D3", "dorado": "#C9A24B",
    "gris": "#8A8D91", "marfil": "#F2EBD9", "marrón": "#6B4A2F", "mostaza": "#D4A017",
    "multicolor": "#C0674B", "negro": "#1A1A1A", "nude": "#E0BFA8", "plata": "#C0C0C0",
    "rojo": "#B3202A", "rosa": "#F0C4CC", "suela": "#A8703F", "verde": "#3F7D58",
    "verde esmeralda": "#0F7B5F", "verde oliva": "#6B7142",
}


def convertir(origen: list[dict]) -> tuple[list[dict], list[str]]:
    salida, errores, vistos = [], [], set()
    for p in origen:
        pid = p.get("id", "?")
        m = dict(p.get("metadata", {}))
        m["temporada"] = TEMPORADA_ALIAS.get(m.get("temporada"), m.get("temporada"))
        if "color_hex" not in m:
            if m.get("color") in COLORES_HEX:
                m["color_hex"] = COLORES_HEX[m["color"]]
            else:
                errores.append(f"{pid}: color sin hex conocido: {m.get('color')!r} (agregalo a COLORES_HEX)")
                m["color_hex"] = "#999999"
        if pid in vistos:
            errores.append(f"{pid}: id repetido")
        vistos.add(pid)
        if p.get("categoria") not in CATEGORIAS:
            errores.append(f"{pid}: categoría inválida {p.get('categoria')!r}")
        if m["temporada"] not in TEMPORADAS:
            errores.append(f"{pid}: temporada inválida {m['temporada']!r}")
        if m.get("formalidad") not in (1, 2, 3, 4, 5):
            errores.append(f"{pid}: formalidad fuera de 1..5")
        if not isinstance(p.get("precio"), int) or p["precio"] <= 0:
            errores.append(f"{pid}: precio inválido")
        st = p.get("stock", {})
        if list(st) != TALLES or any(not isinstance(v, int) or v < 0 for v in st.values()):
            errores.append(f"{pid}: stock debe tener {TALLES} con enteros >= 0")
        if not m.get("ocasiones"):
            errores.append(f"{pid}: sin ocasiones")
        orden = ["color", "color_hex", "formalidad", "temporada", "material", "ocasiones"]
        meta = {k: m[k] for k in orden if k in m}
        salida.append({"id": pid, "nombre": p["nombre"], "categoria": p["categoria"],
                       "descripcion": p["descripcion"], "metadata": meta, "precio": p["precio"], "stock": st})
    return salida, errores


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada")
    ap.add_argument("--salida", default=str(Path(__file__).resolve().parents[2] / "data" / "productos.json"))
    a = ap.parse_args()
    datos, errs = convertir(json.loads(Path(a.entrada).read_text(encoding="utf-8")))
    if errs:
        print("\n".join(errs))
        sys.exit(1)
    Path(a.salida).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {len(datos)} productos -> {a.salida}")
