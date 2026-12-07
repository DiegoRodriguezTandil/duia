"""Check Relevance en dos capas + Rewrite (A).

Capa 1 (código): reglas duras: categoría, formalidad mínima del evento, umbral de score.
Capa 2 (LLM): criterio blando: color, estilo, combinación con prendas propias, temporada.
Rewrite: reformula SOLO la query de la categoría que falló (hasta MAX_REINTENTOS veces).
"""
import json

from pydantic import BaseModel, Field

from . import config, rag
from .contrato import TEMPORADAS_NEUTRAS
from .llm import invocar_estructurado


class Juicio(BaseModel):
    ids_relevantes: list[str] = Field(description="ids de los candidatos que sirven para el pedido")
    motivo: str = Field(description="una frase: por qué sirven o por qué ninguno sirve")


class NuevaQuery(BaseModel):
    query: str = Field(description="nueva descripción de la prenda ideal, en español")


def formalidad_minima(guias: list[dict]) -> int | None:
    """Formalidad mínima del evento: la declara la guía específica más parecida (no la general)."""
    especificas = [g for g in guias if g.get("evento") != "general" and g["score"] >= config.UMBRAL_GUIA]
    if not especificas:
        return None
    return max(especificas, key=lambda g: g["score"])["formalidad_min"]


def reglas_duras(candidatos: list[dict], categoria: str, formalidad_min: int | None, umbral: float, temporada: str | None = None):
    """Verificaciones objetivas sobre la metadata de la ficha (no dependen del LLM)."""
    ok, descartados = [], []
    for c in candidatos:
        if c["categoria"] != categoria:
            motivo = "categoría distinta"
        elif formalidad_min and c["formalidad"] < formalidad_min:
            motivo = f"formalidad {c['formalidad']} menor a la mínima del evento ({formalidad_min})"
        elif temporada in ("verano", "invierno") and c["temporada"] not in (temporada, *TEMPORADAS_NEUTRAS):
            motivo = f"prenda de {c['temporada']}, el evento es de {temporada}"
        elif c["score"] < umbral:
            motivo = f"score {c['score']:.2f} menor al umbral {umbral:.2f}"
        else:
            ok.append(c)
            continue
        descartados.append({"id": c["id"], "motivo": motivo})
    return ok, descartados


def criterio_blando(candidatos: list[dict], prefs: dict, guias: list[dict]) -> Juicio:
    fichas = [
        {"id": c["id"], "descripcion": c["texto"], "color": c["color"], "temporada": c["temporada"], "formalidad": c["formalidad"]}
        for c in candidatos
    ]
    sistema = (
        "Sos un filtro de relevancia para un asistente de vestuario. Te doy el pedido de la persona, extractos de "
        "guías de estilo y una lista de productos candidatos. Elegí los ids que realmente sirven considerando color, "
        "estilo, temporada y cómo combinan con las prendas propias de la persona. Si piden un color o detalle "
        "concreto, priorizá lo que lo cumple. No tengas en cuenta precio ni talle (se verifican aparte). "
        "Devolvé SOLO ids que estén en la lista. Si ninguno sirve, devolvé una lista vacía y explicá por qué."
    )
    usuario = json.dumps(
        {
            "pedido": {k: prefs.get(k) for k in ("evento", "momento", "temporada", "prendas_propias", "detalles")},
            "guias": [f"[{g['fuente']}#{g['seccion']}] {g['texto']}" for g in guias[:3]],
            "candidatos": fichas,
        },
        ensure_ascii=False,
    )
    j = invocar_estructurado(Juicio, sistema, usuario)
    validos = {c["id"] for c in candidatos}
    j.ids_relevantes = [i for i in j.ids_relevantes if i in validos]
    return j


def rewrite_query(query_anterior: str, categoria: str, motivo: str, prefs: dict) -> str:
    sistema = (
        "Reformulá una consulta de búsqueda semántica de prendas que no devolvió resultados útiles. "
        "Escribí una descripción distinta de la prenda ideal (ocasión, momento, temporada, formalidad, con qué "
        "combina, tela o color). Sin talle ni precio. Una sola descripción, en español."
    )
    usuario = json.dumps(
        {"categoria": categoria, "query_anterior": query_anterior, "por_que_fallo": motivo,
         "pedido": {k: prefs.get(k) for k in ("evento", "momento", "temporada", "prendas_propias", "detalles")}},
        ensure_ascii=False,
    )
    return invocar_estructurado(NuevaQuery, sistema, usuario).query


def evaluar_categoria(
    categoria: str,
    query: str,
    prefs: dict,
    formalidad_min: int | None,
    guias: list[dict],
    excluir_ids: list[str],
    candidatos_iniciales: list[dict] | None = None,
) -> dict:
    """Devuelve {query, resultados, descartados, todos, motivo, intentos}. resultados == [] => evidencia insuficiente."""
    vistos: dict[str, dict] = {}
    descartados: dict[str, str] = {}
    cands = candidatos_iniciales
    intentos, motivo = 0, ""
    while True:
        intentos += 1
        if cands is None:
            cands = rag.buscar_productos(query, categoria, excluir_ids)
        for c in cands:
            vistos.setdefault(c["id"], c)
        ok, desc = reglas_duras(cands, categoria, formalidad_min, config.UMBRAL_SCORE, prefs.get("temporada"))
        for d in desc:
            descartados.setdefault(d["id"], d["motivo"])
        if ok:
            juicio = criterio_blando(ok, prefs, guias)
            elegidos = [c for c in ok if c["id"] in juicio.ids_relevantes]
            if elegidos:
                return {"query": query, "resultados": elegidos, "motivo": juicio.motivo, "intentos": intentos,
                        "descartados": [{"id": i, "motivo": m} for i, m in descartados.items()], "todos": list(vistos.values())}
            motivo = juicio.motivo or "el criterio blando descartó todos los candidatos"
            for c in ok:
                descartados.setdefault(c["id"], f"criterio blando: {motivo}")
        else:
            motivo = "ningún candidato pasó las reglas duras (" + "; ".join(d["motivo"] for d in desc[:2]) + ")" if desc else "sin candidatos"
        if intentos - 1 >= config.MAX_REINTENTOS:
            break
        query = rewrite_query(query, categoria, motivo, prefs)
        cands = None
    return {"query": query, "resultados": [], "motivo": motivo, "intentos": intentos,
            "descartados": [{"id": i, "motivo": m} for i, m in descartados.items()], "todos": list(vistos.values())}
