"""Agente Negociador (B). Cuando no hay conjunto viable, busca en Mongo qué cambio proponer.

Tools (Mongo): consultar_inventario, buscar_alternativas.
Orden: 1) mismo producto en otro talle, 2) otro producto dentro del presupuesto,
3) subir el presupuesto diciendo cuánto, 4) otra prenda. Hasta 2 opciones y SIEMPRE pregunta.
"""
import json

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

from . import config, inventario
from .llm import get_llm

PROMPT = f"""Sos el Negociador de Hilván. No hay un conjunto que cumpla todas las restricciones y tu trabajo es
proponer qué cambio podría aceptar la persona. Recibís el diagnóstico (qué restricción bloquea).

Orden de propuestas:
1) el mismo producto en otro talle (consultar_inventario);
2) otro producto de la misma categoría dentro del presupuesto (buscar_alternativas con precio_max);
3) subir el presupuesto, diciendo cuánto falta exactamente (buscar_alternativas sin precio_max);
4) cambiar de prenda.
Proponé hasta {config.MAX_OPCIONES} opciones, cada una con id, nombre, talle y precio EXACTOS de las tools.
NUNCA inventes ids, precios ni stock: si un dato no viene de una tool, no lo digas.
Escribí en español rioplatense, breve, y SIEMPRE terminá con una pregunta sobre qué cambio aceptaría."""


def _tools(talle: str, ids_permitidos: list[str]):
    @tool
    def consultar_inventario(id_producto: str) -> str:
        """Devuelve precio y stock por talle (XS, S, M, L, XL) de un producto por su id."""
        return json.dumps(inventario.consultar_producto(id_producto) or {"error": "id inexistente"}, ensure_ascii=False)

    @tool
    def buscar_alternativas(categoria: str, precio_max: int | None = None) -> str:
        """Lista productos relevantes de la categoría con stock en el talle de la persona; precio_max opcional."""
        return json.dumps(inventario.buscar_en_stock(categoria, talle, precio_max, ids_permitidos), ensure_ascii=False)

    return [consultar_inventario, buscar_alternativas]


def negociar(prefs: dict, diagnostico: dict, ids_permitidos: list[str]) -> tuple[str, set[str]]:
    """-> (mensaje, ids_citados_por_tools). Los ids de las tools sirven para verificar la respuesta."""
    agente = create_react_agent(get_llm(), _tools(prefs["talle"], ids_permitidos), prompt=PROMPT)
    brief = json.dumps(
        {"talle": prefs["talle"], "presupuesto": prefs["presupuesto"], "evento": prefs.get("evento"),
         "prendas_buscadas": prefs.get("prendas_buscadas"), "diagnostico": diagnostico},
        ensure_ascii=False,
    )
    res = agente.invoke({"messages": [HumanMessage(content=brief)]}, {"recursion_limit": 14})
    ids = set()
    for m in res["messages"]:
        if m.type == "tool":
            try:
                datos = json.loads(m.content)
            except ValueError:
                continue
            for d in datos if isinstance(datos, list) else [datos]:
                if isinstance(d, dict) and "id" in d:
                    ids.add(d["id"])
    return res["messages"][-1].content, ids
