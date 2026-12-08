"""Agente Estilista (A). Un agente ReAct decide qué tool llamar, con qué argumentos y cuándo parar.

Tools (Chroma): buscar_guia_estilo, buscar_productos. No recibe talle ni presupuesto.
"""
import json

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

from . import rag
from .contrato import nombre_evento
from .llm import get_llm

PROMPT = """Sos el Estilista de Hilván, una tienda de ropa. Tu trabajo es BUSCAR en dos fuentes: guías de estilo y
fichas de productos. No inventes productos ni precios.

Pasos:
1. Llamá UNA vez a buscar_guia_estilo con el tipo de evento, el momento (día/noche) y la temporada.
2. Para CADA categoría de la lista "buscar", llamá UNA vez a buscar_productos con una query que describa la prenda
   ideal: ocasión, momento, temporada, formalidad, con qué combina (tené en cuenta las prendas propias de la persona)
   y color o tela si los pidió. NO incluyas talle ni presupuesto: no los conocés y no se buscan acá.
3. Pasá en excluir_ids los ids que ya se mostraron.
4. Cuando hayas hecho todas las búsquedas, respondé solo: listo."""


def _compactar(items: list[dict]) -> str:
    return json.dumps(
        [{k: i[k] for k in i if k in ("id", "score", "fuente", "seccion", "evento", "formalidad_min", "categoria", "formalidad", "color", "texto")} for i in items],
        ensure_ascii=False,
    )


def _crear_tools(excluir_base: list[str]):
    @tool
    def buscar_guia_estilo(query: str) -> str:
        """Busca guías de estilo (códigos de vestimenta, combinaciones, telas por temporada) para un evento."""
        return _compactar(rag.buscar_guia_estilo(query))

    @tool
    def buscar_productos(query: str, categoria: str, excluir_ids: list[str] | None = None) -> str:
        """Busca fichas de productos de UNA categoría (saco, camisa, pantalon, vestido, falda, blusa, zapatos, corbata) por descripción semántica."""
        return _compactar(rag.buscar_productos(query, categoria, sorted(set(excluir_base) | set(excluir_ids or []))))

    return [buscar_guia_estilo, buscar_productos]


def query_por_defecto(prefs: dict, categoria: str) -> str:
    partes = [categoria, nombre_evento(prefs.get("evento")), prefs.get("momento"), prefs.get("temporada"), prefs.get("detalles")]
    return " ".join(str(p) for p in partes if p)


def ejecutar_estilista(prefs: dict, buscar: list[str], excluir_ids: list[str]) -> dict:
    """-> {"guias": [...], "candidatos": {categoria: {"query", "resultados"}}}"""
    agente = create_react_agent(get_llm(), _crear_tools(excluir_ids), prompt=PROMPT)
    brief = json.dumps(
        {
            "evento": nombre_evento(prefs.get("evento")), "momento": prefs.get("momento"), "temporada": prefs.get("temporada"),
            "prendas_propias": prefs.get("prendas_propias"), "detalles": prefs.get("detalles"),
            "buscar": buscar, "ids_ya_mostrados": excluir_ids,
        },
        ensure_ascii=False,
    )
    res = agente.invoke({"messages": [HumanMessage(content=brief)]}, {"recursion_limit": 3 * (len(buscar) + 2) + 4})

    llamadas = {}  # tool_call_id -> (nombre, args)
    guias, candidatos = [], {}
    for m in res["messages"]:
        if isinstance(m, AIMessage):
            for tc in m.tool_calls:
                llamadas[tc["id"]] = (tc["name"], tc["args"])
        elif isinstance(m, ToolMessage) and m.tool_call_id in llamadas:
            nombre, args = llamadas[m.tool_call_id]
            try:
                datos = json.loads(m.content)
            except (TypeError, ValueError):
                continue
            if nombre == "buscar_guia_estilo":
                guias.extend(datos)
            elif nombre == "buscar_productos":
                candidatos.setdefault(args.get("categoria"), {"query": args.get("query", ""), "resultados": datos})

    # Red de seguridad: si el agente se salteó algo, el código completa la búsqueda.
    if not guias:
        guias = rag.buscar_guia_estilo(" ".join(str(p) for p in (nombre_evento(prefs.get("evento")), prefs.get("momento"), prefs.get("temporada")) if p))
    for cat in buscar:
        if cat not in candidatos:
            q = query_por_defecto(prefs, cat)
            candidatos[cat] = {"query": q, "resultados": rag.buscar_productos(q, cat, excluir_ids)}

    # El agente devuelve texto recortado; recuperamos fichas completas (con metadata) desde Chroma.
    for cat, bloque in list(candidatos.items()):
        if cat in buscar:
            bloque["resultados"] = rag.buscar_productos(bloque["query"], cat, excluir_ids)
        else:
            del candidatos[cat]
    return {"guias": guias, "candidatos": candidatos}
