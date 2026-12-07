"""Agente Negociador (B). Cuando no hay conjunto viable, propone qué cambio podría aceptar la persona.

El agente elige qué consultar y qué proponer; el código verifica cada opción contra MongoDB y redacta
la respuesta, así ningún precio, talle, stock ni total sale del LLM. Si el agente falla o no deja ninguna
opción válida, el código genera las opciones de respaldo.

Tools (Mongo): consultar_inventario, buscar_alternativas.
Orden: 1) mismo producto en otro talle, 2) otro producto dentro del presupuesto,
3) subir el presupuesto diciendo cuánto, 4) otra prenda. Hasta 2 opciones y SIEMPRE pregunta.
"""
import json
import logging
from itertools import product
from typing import Literal

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from . import config, inventario, rag
from .contrato import CATEGORIAS, TALLES, TEMPORADAS_NEUTRAS
from .llm import get_llm

log = logging.getLogger("hilvan")

MAX_ALTERNATIVAS = 5  # productos que devuelve buscar_alternativas

TIPOS = {  # en el orden de preferencia acordado
    "otro_talle": "Mismo producto en otro talle",
    "otro_producto": "Otro producto dentro del presupuesto",
    "subir_presupuesto": "Subir el presupuesto",
    "otra_prenda": "Otra prenda",
}

PROMPT = f"""Sos el Negociador de Hilván. No se pudo armar el conjunto por la restricción indicada en el
diagnóstico. Proponé hasta {config.MAX_OPCIONES} opciones que la resuelvan.

Probá en este orden y quedate con las primeras que funcionen:
1. otro_talle: un producto candidato sin stock en el talle pedido, en otro talle con stock, dentro del presupuesto.
2. otro_producto: otro producto de la misma categoría, en el talle pedido, dentro del presupuesto.
3. subir_presupuesto: las prendas más convenientes aunque superen el presupuesto.
4. otra_prenda: reemplazar una categoría por otra que cumpla la misma función y que la persona no tenga ya,
   dentro del presupuesto.

Usá consultar_inventario y buscar_alternativas para conocer precios y stock; no los inventes.
Cada opción lleva el conjunto COMPLETO: un id y un talle por cada categoría buscada."""


class Item(BaseModel):
    id: str
    talle: Literal[tuple(TALLES)]


class Opcion(BaseModel):
    tipo: Literal[tuple(TIPOS)]
    items: list[Item] = Field(description="conjunto completo, un ítem por categoría")


class Propuesta(BaseModel):
    """Opciones finales para ofrecerle a la persona."""
    opciones: list[Opcion] = Field(description="hasta 2 opciones, en orden de preferencia")


def ids_aptos(formalidad_min: int | None, temporada: str | None) -> list[str]:
    """Ids de TODO el catálogo que cumplen las reglas duras del evento (formalidad y temporada).

    El Negociador busca acá y no solo entre los candidatos que ya fallaron. No pasan por el criterio blando.
    """
    metas = rag.coleccion(rag.COL_PRODUCTOS).get(include=["metadatas"])["metadatas"]
    return sorted(
        m["id"] for m in metas
        if m["formalidad"] >= (formalidad_min or 1)
        and (temporada not in ("verano", "invierno") or m["temporada"] in (temporada, *TEMPORADAS_NEUTRAS))
    )


def _tools(talle: str, aptos: list[str]):
    @tool
    def consultar_inventario(ids: list[str]) -> str:
        """Devuelve nombre, categoría, precio, stock en el talle de la persona y talles con stock."""
        return json.dumps(inventario.verificar_inventario(ids, talle), ensure_ascii=False)

    @tool
    def buscar_alternativas(categoria: Literal[tuple(CATEGORIAS)], precio_max: int | None = None) -> str:
        """Productos de una categoría aptos para el evento y con stock en el talle de la persona,
        del más barato al más caro. precio_max es opcional."""
        encontrados = inventario.buscar_en_stock(categoria, talle, precio_max, aptos)
        return json.dumps(encontrados[:MAX_ALTERNATIVAS], ensure_ascii=False)

    return [consultar_inventario, buscar_alternativas]


# ----------------------------------------------------------------------------- verificación (código)
def validar_opcion(opcion: Opcion, talle: str, presupuesto: int, categorias: list[str],
                   candidatos: set[str], aptos: set[str]) -> dict | None:
    """Verifica una opción contra Mongo y calcula el total. Devuelve None si no es válida."""
    datos = inventario.verificar_inventario([i.id for i in opcion.items], talle)
    items = []
    for it in opcion.items:
        p = datos.get(it.id)
        if not p or it.id not in aptos or it.talle not in p["talles_con_stock"]:
            return None
        if it.talle != talle:  # solo se cambia el talle de un candidato que no hay en el talle pedido
            if opcion.tipo != "otro_talle" or it.id not in candidatos or p["stock_talle"] > 0:
                return None
        items.append({"id": it.id, "nombre": p["nombre"], "categoria": p["categoria"],
                      "precio": p["precio"], "talle": it.talle})

    cats = [i["categoria"] for i in items]
    if len(cats) != len(categorias) or len(set(cats)) != len(cats):
        return None
    if (set(cats) != set(categorias)) != (opcion.tipo == "otra_prenda"):
        return None
    if opcion.tipo == "otro_talle" and all(i["talle"] == talle for i in items):
        return None

    total = sum(i["precio"] for i in items)
    if (total > presupuesto) != (opcion.tipo == "subir_presupuesto"):
        return None
    return {"tipo": opcion.tipo, "items": items, "total": total, "diferencia": total - presupuesto}


def _validas(propuestas: list[Opcion], *criterios) -> list[dict]:
    """Opciones que pasan la verificación, sin repetidas, ordenadas y recortadas."""
    opciones = []
    for o in propuestas:
        v = validar_opcion(o, *criterios)
        if v and v["items"] not in [x["items"] for x in opciones]:
            opciones.append(v)
    return sorted(opciones, key=lambda o: list(TIPOS).index(o["tipo"]))[: config.MAX_OPCIONES]


# ----------------------------------------------------------------------------- respaldo (código)
def _talle_cercano(talle: str, disponibles: list[str]) -> str:
    """El talle disponible más próximo; ante empate, el más grande."""
    pedido = TALLES.index(talle)
    return min(disponibles, key=lambda t: (abs(TALLES.index(t) - pedido), -TALLES.index(t)))


def _combinar(pools: list[list[dict]], presupuesto: int) -> list[dict] | None:
    """Combinación dentro del presupuesto con al menos un cambio: la de menos cambios y menor total."""
    validas = [c for c in product(*pools)
               if any(p["cambio"] for p in c) and sum(p["precio"] for p in c) <= presupuesto]
    if not validas:
        return None
    return list(min(validas, key=lambda c: (sum(p["cambio"] for p in c), sum(p["precio"] for p in c))))


def opciones_de_respaldo(talle: str, presupuesto: int, categorias: list[str],
                         candidatos: set[str], aptos: set[str]) -> list[Opcion]:
    """Opciones generadas por código, en el orden acordado. No genera "otra_prenda":
    decidir qué prenda reemplaza a otra es un criterio subjetivo."""
    datos = inventario.verificar_inventario(sorted(candidatos), talle)
    otro_talle, otro_producto, subir = [], [], []
    for cat in categorias:
        propios = sorted(({"id": i, **v} for i, v in datos.items() if v["categoria"] == cat),
                         key=lambda p: p["precio"])
        en_talle = [{"id": p["id"], "talle": talle, "precio": p["precio"], "cambio": False}
                    for p in propios if p["stock_talle"] > 0][:1]
        cambiados = [{"id": p["id"], "talle": _talle_cercano(talle, p["talles_con_stock"]),
                      "precio": p["precio"], "cambio": True}
                     for p in propios if p["stock_talle"] == 0 and p["talles_con_stock"]][:1]
        nuevos = [{"id": p["id"], "talle": talle, "precio": p["precio"], "cambio": True}
                  for p in inventario.buscar_en_stock(cat, talle, None, sorted(aptos))
                  if p["id"] not in candidatos][:1]
        otro_talle.append(en_talle + cambiados)
        otro_producto.append(en_talle + nuevos)
        subir.append(en_talle or nuevos)  # se priorizan las prendas ya aprobadas

    propuestas = [
        ("otro_talle", _combinar(otro_talle, presupuesto)),
        ("otro_producto", _combinar(otro_producto, presupuesto)),
        ("subir_presupuesto", [p[0] for p in subir] if all(subir) else None),
    ]
    return [Opcion(tipo=tipo, items=[Item(id=p["id"], talle=p["talle"]) for p in items])
            for tipo, items in propuestas if items]


# ----------------------------------------------------------------------------- redacción (código)
def _pesos(n: int) -> str:
    return "$" + f"{int(n):,}".replace(",", ".")


def redactar(opciones: list[dict], diagnostico: dict, talle: str, presupuesto: int) -> str:
    if diagnostico["restriccion"] == "presupuesto":
        motivo = (f"Entre las prendas que mejor responden a tu pedido, la combinación más barata en talle {talle} "
                  f"cuesta {_pesos(diagnostico['minimo'])}: faltan {_pesos(diagnostico['falta'])} para tu "
                  f"presupuesto de {_pesos(presupuesto)}.")
    else:
        motivo = diagnostico["detalle"]
    lineas = [f"No pude armar el conjunto tal como lo pediste. {motivo}"]

    if not opciones:
        otros = diagnostico.get("otros_talles", [])[: config.MAX_OPCIONES]
        if otros:  # existe, pero no entra como opción (p. ej. otro talle y además supera el presupuesto)
            lineas.append("\nHay en otros talles:")
            lineas += [f"- {o['id']} · {o['nombre']} (talle {'/'.join(o['talles_con_stock'])}): {_pesos(o['precio'])}"
                       for o in otros]
        lineas.append("\nNo encontré una alternativa que pueda confirmar en el inventario. "
                      "¿Querés cambiar el presupuesto, el talle o alguna prenda?")
        return "\n".join(lineas)

    for n, o in enumerate(opciones, 1):
        lineas.append(f"\nOpción {n}: {TIPOS[o['tipo']]}")
        lineas += [f"- {i['id']} · {i['nombre']} (talle {i['talle']}): {_pesos(i['precio'])}" for i in o["items"]]
        extra = f" (tendrías que subir el presupuesto {_pesos(o['diferencia'])})" if o["diferencia"] > 0 else ""
        lineas.append(f"Total: {_pesos(o['total'])}{extra}")
    lineas.append("\n¿Te sirve esta opción?" if len(opciones) == 1 else "\n¿Cuál de las dos preferís?")
    return "\n".join(lineas)


# ----------------------------------------------------------------------------- agente
def _proponer(entrada: dict, talle: str, aptos: list[str]) -> list[Opcion]:
    """Opciones que propone el agente, sin verificar. Lista vacía si falla."""
    try:
        agente = create_agent(get_llm(), _tools(talle, aptos), system_prompt=PROMPT,
                              response_format=ToolStrategy(Propuesta))
        salida = agente.invoke({"messages": [("user", json.dumps(entrada, ensure_ascii=False))]},
                               {"recursion_limit": 25})
        return salida["structured_response"].opciones
    except Exception as e:
        log.warning("Negociador: el agente falló (%s: %s)", type(e).__name__, str(e)[:200])
        return []


def negociar(prefs: dict, diagnostico: dict, ids_candidatos: list[str], aptos: list[str]) -> tuple[str, set[str]]:
    """-> (mensaje, ids_ofrecidos). `ids_candidatos`: aprobados por Check Relevance; `aptos`: ver ids_aptos."""
    talle, presupuesto = prefs["talle"], prefs["presupuesto"]
    categorias = list(dict.fromkeys(prefs["prendas_buscadas"]))
    candidatos = set(ids_candidatos)
    entrada = {
        "talle": talle, "presupuesto": presupuesto, "evento": prefs.get("evento"), "detalles": prefs.get("detalles"),
        "categorias": categorias, "prendas_propias": prefs.get("prendas_propias"), "diagnostico": diagnostico,
        "candidatos": inventario.verificar_inventario(ids_candidatos, talle),
    }
    criterios = (talle, presupuesto, categorias, candidatos, set(aptos))
    opciones = _validas(_proponer(entrada, talle, aptos), *criterios)
    if not opciones:
        log.warning("Negociador: sin opciones válidas del agente, se usa el respaldo")
        opciones = _validas(opciones_de_respaldo(*criterios), *criterios)
    return redactar(opciones, diagnostico, talle, presupuesto), {i["id"] for o in opciones for i in o["items"]}
