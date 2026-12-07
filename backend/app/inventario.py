"""Inventario sobre MongoDB (B): precio y stock por talle, armado de conjuntos y puntaje.

Precio, talle y stock salen SOLO de acá, nunca del LLM.
Colección `productos`: {_id, nombre, categoria, precio, stock: {XS, S, M, L, XL}}
"""
from functools import lru_cache
from itertools import product

from pymongo import MongoClient

from . import config
from .contrato import TALLES

W_CTX, W_SEM = 0.6, 0.4  # puntaje híbrido = 0.6 contexto + 0.4 semántica


@lru_cache(maxsize=1)
def cliente() -> MongoClient:
    return MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=5000)


def db():
    return cliente()[config.MONGODB_DB]


def productos():
    return db()["productos"]


# ----------------------------------------------------------------------------- verificación
def verificar_inventario(ids: list[str], talle: str) -> dict[str, dict]:
    """-> {id: {"nombre", "categoria", "precio", "stock_talle", "talles_con_stock"}}"""
    out = {}
    for d in productos().find({"_id": {"$in": list(ids)}}):
        stock = d.get("stock", {})
        out[d["_id"]] = {
            "nombre": d["nombre"],
            "categoria": d["categoria"],
            "precio": int(d["precio"]),
            "stock_talle": int(stock.get(talle, 0)),
            "talles_con_stock": [t for t in TALLES if stock.get(t, 0) > 0],
        }
    return out


def consultar_producto(id_: str) -> dict | None:
    d = productos().find_one({"_id": id_})
    if not d:
        return None
    return {"id": id_, "nombre": d["nombre"], "categoria": d["categoria"], "precio": int(d["precio"]),
            "stock": {t: int(d.get("stock", {}).get(t, 0)) for t in TALLES}}


def buscar_en_stock(categoria: str, talle: str, precio_max: int | None = None, ids_permitidos: list[str] | None = None) -> list[dict]:
    """Productos de una categoría con stock en el talle (y bajo un tope de precio, si se da)."""
    filtro: dict = {"categoria": categoria, f"stock.{talle}": {"$gt": 0}}
    if precio_max is not None:
        filtro["precio"] = {"$lte": int(precio_max)}
    if ids_permitidos is not None:
        filtro["_id"] = {"$in": list(ids_permitidos)}
    return [
        {"id": d["_id"], "nombre": d["nombre"], "precio": int(d["precio"]), "stock_talle": int(d["stock"][talle])}
        for d in productos().find(filtro).sort("precio", 1)
    ]


# ----------------------------------------------------------------------------- puntaje
def puntaje_contexto(v: dict, cand: dict, prefs: dict, formalidad_min: int | None, presupuesto: int, n_buscadas: int) -> float:
    """Puntaje de compatibilidad de contexto (0..1). Reglas explicables, sin LLM."""
    # formalidad respecto del evento
    fm = formalidad_min or 1
    f = 1.0 if cand["formalidad"] >= fm else max(0.0, 1 - (fm - cand["formalidad"]) * 0.4)
    # temporada
    temp = (prefs.get("temporada") or "").lower()
    t = 1.0 if (not temp or cand["temporada"] in (temp, "todo el año")) else 0.2
    # disponibilidad en el talle
    d = 1.0 if v["stock_talle"] > 0 else 0.0
    # precio frente a la cuota del presupuesto
    cuota = presupuesto / max(1, n_buscadas)
    p = 1.0 if v["precio"] <= cuota else max(0.0, 1 - (v["precio"] - cuota) / cuota)
    # detalles pedidos (color/tela): coincidencia de palabras
    det = (prefs.get("detalles") or "").lower()
    if not det:
        c = 0.5
    else:
        palabras = {w for w in det.replace(",", " ").split() if len(w) > 3}
        ficha = f"{cand['color']} {cand['material']}".lower()
        c = 1.0 if any(w in ficha for w in palabras) else 0.3
    return round(0.30 * f + 0.20 * t + 0.20 * d + 0.15 * p + 0.15 * c, 4)


def puntaje_hibrido(ctx: float, semantico: float) -> float:
    return round(W_CTX * ctx + W_SEM * semantico, 4)


# ----------------------------------------------------------------------------- armado
def _no_viable(restriccion: str, categoria: str, detalle: str, falta: int | None = None, **extra) -> dict:
    return {"viable": False, "conjuntos": [],
            "diagnostico": {"restriccion": restriccion, "categoria": categoria, "falta": falta, "detalle": detalle, **extra}}


def armar_conjuntos(verificados: dict, presupuesto: int, prendas_buscadas: list[str]) -> dict:
    """-> {"viable": bool, "conjuntos": [{"items": [ids], "total", "puntaje"}], "diagnostico": {...}}

    Cada item de `verificados` puede traer "puntaje" (híbrido); si no, se usa 0.5.
    """
    por_cat: dict[str, list[dict]] = {c: [] for c in prendas_buscadas}
    for id_, v in verificados.items():
        if v["categoria"] in por_cat:
            por_cat[v["categoria"]].append({"id": id_, **v})

    for cat, items in por_cat.items():
        if not items:
            return _no_viable("sin_candidatos", cat, f"No hay candidatos relevantes de {cat}.")
        if not any(i["stock_talle"] > 0 for i in items):
            otros = [{"id": i["id"], "nombre": i["nombre"], "precio": i["precio"], "talles_con_stock": i["talles_con_stock"]}
                     for i in items if i["talles_con_stock"]]
            return _no_viable("stock", cat, f"Todos los candidatos de {cat} están agotados en tu talle.", otros_talles=otros)

    con_stock = [sorted([i for i in items if i["stock_talle"] > 0], key=lambda x: -x.get("puntaje", 0.5))[:5] for items in por_cat.values()]
    combos = []
    for combo in product(*con_stock):
        total = sum(i["precio"] for i in combo)
        if total <= presupuesto:
            puntaje = round(sum(i.get("puntaje", 0.5) for i in combo) / len(combo), 4)
            combos.append({"items": [i["id"] for i in combo], "total": total, "puntaje": puntaje})
    if combos:
        combos.sort(key=lambda c: (-c["puntaje"], c["total"]))
        return {"viable": True, "conjuntos": combos[:3], "diagnostico": {}}

    minimo = sum(min(i["precio"] for i in items) for items in con_stock)
    baratos = {cat: min(items, key=lambda x: x["precio"]) for cat, items in zip(por_cat, con_stock)}
    return _no_viable(
        "presupuesto",
        max(baratos, key=lambda c: baratos[c]["precio"]),
        f"La combinación más barata disponible en tu talle cuesta ${minimo:,} y tu presupuesto es ${presupuesto:,}.".replace(",", "."),
        falta=minimo - presupuesto,
        minimo=minimo,
        mas_baratos=[{"id": b["id"], "nombre": b["nombre"], "precio": b["precio"]} for b in baratos.values()],
    )
