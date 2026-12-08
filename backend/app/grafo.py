"""Grafo LangGraph (C): nodos, bifurcaciones y checkpointer.

Flujo: Intérprete → Validador → Estilista (agente) → Check Relevance (+Rewrite) → Verificador de inventario
       → (viable) Recomendador → Verificador de respuesta | (no viable) Negociador (agente) → Verificador de respuesta

Entre nodos viajan solo datos estructurados. El lenguaje natural aparece en el mensaje del usuario y en la respuesta final.
Las salidas que terminan el turno esperan al usuario; el estado queda guardado en MongoDB (conversaciones).
"""
import logging
from functools import lru_cache

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, StateGraph

from . import config, inventario, rag, relevancia
from .contrato import NOMBRE_CATEGORIA, Estado, nombre_evento
from .estilista import ejecutar_estilista
from .negociador import ids_aptos, negociar
from .pasos_llm import fusionar, interpretar, montos_en_texto, recomendar, verificar_respuesta

log = logging.getLogger("hilvan")

CAMPOS_TRANSITORIOS = {"busquedas": {}, "verificados": {}, "conjunto": [], "diagnostico": {}, "respuesta": "", "ui": {}, "guias_citadas": [], "ranking": {}}


def money(n: int) -> str:
    return "$" + f"{int(n):,}".replace(",", ".")


def _contexto(prefs: dict) -> dict:
    return {k: prefs.get(k) for k in ("evento", "momento", "temporada", "talle", "presupuesto", "prendas_propias", "prendas_buscadas", "detalles")}


def _terminar(prefs: dict, estado: str, respuesta: str, **extra) -> dict:
    ui = {"estado": estado, "contexto": _contexto(prefs), "conjunto": [], "total": None, "explicacion": None,
          "citas": [], "ranking": {}, "diagnostico": None, "sugerencias": [], "advertencias": [], "respaldo": None, **extra}
    return {"respuesta": respuesta, "ui": ui, "mensajes": [AIMessage(content=respuesta)]}


# ----------------------------------------------------------------------------- nodos
def n_interprete(s: Estado) -> dict:
    texto = next(m.content for m in reversed(s["mensajes"]) if isinstance(m, HumanMessage))
    historial = [f"{'usuario' if isinstance(m, HumanMessage) else 'asistente'}: {m.content}" for m in s["mensajes"][:-1]]
    previas = s.get("preferencias", {})
    nuevas = interpretar(texto, historial, previas)
    if nuevas["intencion"] == "fuera_de_tema":
        msg = "Soy el asistente de vestuario de Hilván: te ayudo a armar un conjunto para una fiesta. Contame qué evento tenés."
        return {**CAMPOS_TRANSITORIOS, **_terminar(previas, "fuera_de_tema", msg)}
    # ¿El turno anterior terminó pidiendo datos? (todavía no se reinició `ui`: es la del turno anterior)
    prefs = fusionar(previas, nuevas, pregunta_pendiente=s.get("ui", {}).get("estado") == "faltan_datos")
    ids_prev = s.get("ids_mostrados", []) if nuevas["intencion"] == "pedir_alternativa" else []
    return {**CAMPOS_TRANSITORIOS, "preferencias": prefs, "ids_mostrados": ids_prev}


def n_validador(s: Estado) -> dict:
    prefs = dict(s["preferencias"])
    obligatorios = (
        ("evento", "el tipo de evento (si es un casamiento, si es de día o de noche)"),
        ("talle", "tu talle (XS, S, M, L o XL)"),
        ("presupuesto", "tu presupuesto máximo"),
        # Sin prenda no se inventa una por defecto: se pregunta junto con el resto (regla 8: una sola pregunta).
        ("prendas_buscadas", f"qué prendas querés comprar ({', '.join(list(NOMBRE_CATEGORIA.values())[:-1])} o {list(NOMBRE_CATEGORIA.values())[-1]})"),
    )
    faltan = [txt for k, txt in obligatorios if not prefs.get(k)]
    if faltan:
        lista = faltan[0] if len(faltan) == 1 else ", ".join(faltan[:-1]) + " y " + faltan[-1]
        aviso = _aviso_no_disponibles(prefs) if not prefs.get("prendas_buscadas") else ""
        pregunta = f"{aviso}Para buscarte un conjunto necesito {lista}. ¿Me {'lo' if len(faltan) == 1 else 'los'} contás?"
        return _terminar(prefs, "faltan_datos", pregunta, diagnostico={"faltan": faltan})
    return {"preferencias": prefs}


def _aviso_no_disponibles(prefs: dict) -> str:
    """'No tenemos cartera en el catálogo. ' si pidió algo que no es una categoría; '' si no."""
    nd = prefs.get("prendas_no_disponibles") or []
    if not nd:
        return ""
    lista = nd[0] if len(nd) == 1 else ", ".join(nd[:-1]) + " ni " + nd[-1]
    return f"No tenemos {lista} en el catálogo. "


def n_estilista(s: Estado) -> dict:
    prefs = s["preferencias"]
    r = ejecutar_estilista(prefs, prefs["prendas_buscadas"], s.get("ids_mostrados", []))
    return {"guias_citadas": r["guias"],
            "busquedas": {cat: {"query": b["query"], "inicial": b["resultados"]} for cat, b in r["candidatos"].items()}}


def n_relevancia(s: Estado) -> dict:
    prefs = s["preferencias"]
    evento = prefs.get("evento")
    fmin = relevancia.formalidad_minima(evento)  # por clave: se lee de la guía del evento, no se busca por parecido
    # Solo se citan guías del evento pedido (o la general), nunca la de un evento parecido.
    guias = [g for g in s["guias_citadas"] if g["score"] >= config.UMBRAL_GUIA and g.get("evento") in (evento, "general")]
    if fmin is not None and not any(g.get("evento") == evento for g in guias):
        # El Estilista no trajo la guía del evento: se busca dentro de ella (filtro exacto) para poder citarla.
        q = " ".join(str(p) for p in (nombre_evento(evento), prefs.get("momento"), prefs.get("temporada"), prefs.get("detalles")) if p)
        guias = rag.buscar_guia_estilo(q, evento=evento) + guias
    advertencias = [] if fmin is not None else [f"No tengo una guía de estilo para {nombre_evento(evento)}: la selección se apoya solo en las fichas de producto."]
    if aviso := _aviso_no_disponibles(prefs):  # pidió algo que no hay y además algo que sí: se busca lo que sí, avisando
        advertencias.append(aviso + "Busqué solo " + ", ".join(NOMBRE_CATEGORIA[c] for c in prefs["prendas_buscadas"]) + ".")
    out = {}
    for cat in prefs["prendas_buscadas"]:
        b = s["busquedas"][cat]
        out[cat] = relevancia.evaluar_categoria(cat, b["query"], prefs, fmin, guias, s.get("ids_mostrados", []), b["inicial"])
    out["_meta"] = {"formalidad_min": fmin, "advertencias": advertencias}
    return {"busquedas": out, "guias_citadas": guias}


def n_sin_evidencia(s: Estado) -> dict:
    prefs, b = s["preferencias"], s["busquedas"]
    vacias = [c for c in prefs["prendas_buscadas"] if not b[c]["resultados"]]
    fmin = b["_meta"]["formalidad_min"]
    if prefs.get("intencion") == "pedir_alternativa":
        msg = "No tengo más alternativas relevantes para este pedido. ¿Querés cambiar algún criterio (color, tipo de prenda) o el tipo de evento?"
    else:
        det = f" (el evento pide formalidad mínima {fmin} de 5)" if fmin else ""
        msg = (f"No encontré {', '.join(vacias)} en el catálogo que sirvan para {nombre_evento(prefs['evento'])}{det}. "
               f"Prefiero no recomendarte algo que no corresponde. ¿Probamos con otra prenda o ajustamos el pedido?")
    return _terminar(prefs, "sin_evidencia", msg,
                     diagnostico={"restriccion": "evidencia", "categorias": vacias, "motivos": {c: b[c]["motivo"] for c in vacias}, "intentos": {c: b[c]["intentos"] for c in vacias}},
                     sugerencias=["Probar con otra prenda", "Cambiar el tipo de evento"], advertencias=b["_meta"]["advertencias"])


def _ranking(s: Estado, ver: dict) -> dict:
    prefs, b = s["preferencias"], s["busquedas"]
    out = {}
    for cat in prefs["prendas_buscadas"]:
        desc = {d["id"]: d["motivo"] for d in b[cat]["descartados"]}
        elegidos = {c["id"] for c in b[cat]["resultados"]}
        filas = []
        for c in sorted(b[cat]["todos"], key=lambda c: -c["score"]):
            v = ver.get(c["id"])
            if not v:
                continue
            if c["id"] in desc:
                motivo = desc[c["id"]]
            elif v["stock_talle"] == 0:
                motivo = f"agotado en {prefs['talle']}"
            elif v["precio"] > prefs["presupuesto"]:
                motivo = "fuera de presupuesto"
            else:
                motivo = None
            filas.append({"id": c["id"], "nombre": v["nombre"], "semantica": c["score"], "contexto": v["ctx"], "hibrido": v["puntaje"],
                          "viable": motivo is None and c["id"] in elegidos, "motivo": motivo})
        por_hib = {f["id"]: i + 1 for i, f in enumerate(sorted(filas, key=lambda f: -f["hibrido"]))}
        for i, f in enumerate(filas):
            f["pos_semantica"], f["pos_hibrido"] = i + 1, por_hib[f["id"]]
        out[cat] = filas
    return out


def n_inventario(s: Estado) -> dict:
    prefs, b = s["preferencias"], s["busquedas"]
    fmin, buscar = b["_meta"]["formalidad_min"], prefs["prendas_buscadas"]
    todos = {c["id"]: c for cat in buscar for c in b[cat]["todos"]}
    ver = inventario.verificar_inventario(list(todos), prefs["talle"])
    for id_, v in ver.items():
        c = todos[id_]
        ctx = inventario.puntaje_contexto(v, c, prefs, fmin, prefs["presupuesto"], len(buscar))
        v.update(score=c["score"], ctx=ctx, puntaje=inventario.puntaje_hibrido(ctx, c["score"]), color=c["color"],
                 color_hex=c["color_hex"], formalidad=c["formalidad"], temporada=c["temporada"], material=c["material"])
    elegibles = {c["id"] for cat in buscar for c in b[cat]["resultados"]}
    res = inventario.armar_conjuntos({i: ver[i] for i in elegibles if i in ver}, prefs["presupuesto"], buscar)
    return {"verificados": ver, "conjunto": res["conjuntos"], "diagnostico": res["diagnostico"], "ranking": _ranking(s, ver)}


def _item_ui(id_: str, v: dict, talle: str) -> dict:
    return {"origen": "catalogo", "id": id_, "nombre": v["nombre"], "categoria": v["categoria"], "talle": talle,
            "stock": v["stock_talle"], "precio": v["precio"], "color": v["color"], "color_hex": v["color_hex"]}


def n_recomendador(s: Estado) -> dict:
    prefs, ver, b = s["preferencias"], s["verificados"], s["busquedas"]
    mejor = s["conjunto"][0]
    items = [_item_ui(i, ver[i], prefs["talle"]) for i in mejor["items"]]
    # ¿el primer candidato semántico quedó afuera? Se lo contamos a la persona.
    nota = ""
    cat0 = prefs["prendas_buscadas"][0]
    primero = max(b[cat0]["todos"], key=lambda c: c["score"])
    if primero["id"] not in mejor["items"]:
        fila = next((f for f in s["ranking"][cat0] if f["id"] == primero["id"]), None)
        if fila and fila["motivo"]:
            nota = f"El primer candidato por búsqueda semántica era {primero['id']} ({primero['nombre']}) pero quedó afuera: {fila['motivo']}."
    contexto = {
        "evento": nombre_evento(prefs["evento"]), "momento": prefs.get("momento"), "temporada": prefs.get("temporada"),
        "prendas_propias": prefs["prendas_propias"], "detalles": prefs.get("detalles"),
        "conjunto": [{**i, "material": ver[i["id"]]["material"], "formalidad": ver[i["id"]]["formalidad"], "temporada_prenda": ver[i["id"]]["temporada"]} for i in items],
        "total": mejor["total"], "presupuesto": prefs["presupuesto"], "nota_alternativa": nota,
        "guias": [{"fuente": g["fuente"], "seccion": g["seccion"], "texto": g["texto"]} for g in s["guias_citadas"][:3]],
    }
    # Montos que el LLM puede nombrar: todos salen de MongoDB o de la nota que recibió.
    montos_validos = {i["precio"] for i in items} | {mejor["total"], prefs["presupuesto"], prefs["presupuesto"] - mejor["total"]}
    montos_validos |= montos_en_texto(nota)
    explicacion, citas, respaldo = None, [], None
    try:
        rec = recomendar(contexto)
        ok, problemas = verificar_respuesta(rec.explicacion, set(ver), montos_validos)
        if ok:
            explicacion, citas = rec.explicacion, rec.guias_usadas
        else:
            respaldo = "el verificador rechazó el texto del LLM: " + ", ".join(sorted(problemas))
    except Exception as e:  # falla del LLM (red, cuota, salida inválida): se registra y se usa el texto determinista
        log.exception("Recomendador: se usa el texto determinista")
        respaldo = f"falló el LLM: {type(e).__name__}"
    if explicacion is None:  # verificador de respuesta: ids o montos no verificados, o sin LLM → texto determinista
        log.warning("Recomendador: texto de respaldo (%s)", respaldo)
        explicacion = "Te propongo este conjunto, con talle, stock y precio verificados en el catálogo. " + nota
    resto = prefs["presupuesto"] - mejor["total"]
    texto = f"{explicacion}\n\nTotal del catálogo: {money(mejor['total'])} (te quedan {money(resto)} de tu presupuesto)."
    out = _terminar(prefs, "recomendacion", texto, conjunto=items + [{"origen": "propia", **p} for p in prefs["prendas_propias"]],
                   total=mejor["total"], explicacion=explicacion, citas=[dict(zip(("fuente", "seccion"), c.split("#", 1))) for c in citas],
                   ranking=s["ranking"], sugerencias=["Otra alternativa", "Cambiar el presupuesto", "Prefiero otro color"],
                   advertencias=b["_meta"]["advertencias"], respaldo=respaldo)
    out["ids_mostrados"] = list(dict.fromkeys(s.get("ids_mostrados", []) + mejor["items"]))  # para "otra alternativa"
    out["conjunto"] = mejor["items"]  # campo de estado: ids elegidos (el detalle va en out["ui"]["conjunto"])
    return out


def _fallback_negociacion(diag: dict, prefs: dict) -> str:
    if diag["restriccion"] == "presupuesto":
        return (f"Con {money(prefs['presupuesto'])} no alcanza: {diag['detalle']} Faltan {money(diag['falta'])}. "
                f"¿Podés subir el presupuesto a {money(diag['minimo'])} o preferís cambiar de prenda?")
    otros = "; ".join(f"{o['id']} ({o['nombre']}, {money(o['precio'])}) en talle {'/'.join(o['talles_con_stock'])}" for o in diag.get("otros_talles", [])[:2])
    return f"{diag['detalle']}" + (f" Lo tenemos en otros talles: {otros}." if otros else "") + " ¿Aceptarías otro talle u otra prenda?"


def n_negociador(s: Estado) -> dict:
    prefs, ver, b, diag = s["preferencias"], s["verificados"], s["busquedas"], s["diagnostico"]
    candidatos = sorted({c["id"] for cat in prefs["prendas_buscadas"] for c in b[cat]["resultados"]})
    texto, ids_ofrecidos, respaldo = None, set(), None
    try:
        aptos = ids_aptos(b["_meta"]["formalidad_min"], prefs.get("temporada"))
        texto, ids_ofrecidos = negociar(prefs, diag, candidatos, aptos)
    except Exception as e:
        log.exception("Negociador: se usa el texto determinista")
        respaldo = f"falló el Negociador: {type(e).__name__}"
    # Los montos del Negociador los escribe el código (negociador.redactar) a partir de Mongo: acá se controlan solo los ids.
    ok, problemas = verificar_respuesta(texto or "", set(ver) | ids_ofrecidos)
    if not texto or not ok:  # verificador de respuesta: nada de ids inventados
        respaldo = respaldo or ("el verificador rechazó el texto: " + ", ".join(sorted(problemas)) if problemas else "el Negociador no devolvió texto")
        texto = _fallback_negociacion(diag, prefs)
    if diag["restriccion"] == "presupuesto":
        sug = [f"Subir el presupuesto a {money(diag['minimo'])}", "Cambiar de prenda", "Mostrar opciones más económicas"]
    else:
        talles = sorted({t for o in diag.get("otros_talles", []) for t in o["talles_con_stock"]})
        sug = [f"Probar talle {t}" for t in talles[:2]] + ["Cambiar de prenda"]
    return _terminar(prefs, "restriccion", texto, diagnostico=diag, ranking=s["ranking"], sugerencias=sug,
                     advertencias=b["_meta"]["advertencias"], respaldo=respaldo)


# ----------------------------------------------------------------------------- armado
def _termino(siguiente: str):
    return lambda s: END if s.get("ui", {}).get("estado") else siguiente


def _hay_evidencia(s: Estado) -> str:
    prefs, b = s["preferencias"], s["busquedas"]
    return "inventario" if all(b[c]["resultados"] for c in prefs["prendas_buscadas"]) else "sin_evidencia"


def construir_grafo(checkpointer=None):
    g = StateGraph(Estado)
    for nombre, fn in [("interprete", n_interprete), ("validador", n_validador), ("estilista", n_estilista), ("relevancia", n_relevancia),
                       ("sin_evidencia", n_sin_evidencia), ("inventario", n_inventario), ("recomendador", n_recomendador), ("negociador", n_negociador)]:
        g.add_node(nombre, fn)
    g.add_edge(START, "interprete")
    g.add_conditional_edges("interprete", _termino("validador"), {END: END, "validador": "validador"})
    g.add_conditional_edges("validador", _termino("estilista"), {END: END, "estilista": "estilista"})
    g.add_edge("estilista", "relevancia")
    g.add_conditional_edges("relevancia", _hay_evidencia, {"inventario": "inventario", "sin_evidencia": "sin_evidencia"})
    g.add_edge("sin_evidencia", END)
    g.add_conditional_edges("inventario", lambda s: "recomendador" if s["conjunto"] else "negociador",
                            {"recomendador": "recomendador", "negociador": "negociador"})
    g.add_edge("recomendador", END)
    g.add_edge("negociador", END)
    return g.compile(checkpointer=checkpointer)


@lru_cache(maxsize=1)
def grafo():
    from langgraph.checkpoint.mongodb import MongoDBSaver

    saver = MongoDBSaver(inventario.cliente(), db_name=config.MONGODB_DB,
                         checkpoint_collection_name="conversaciones", writes_collection_name="conversaciones_writes")
    return construir_grafo(saver)


def conversar(session_id: str, texto: str, g=None) -> dict:
    """Un turno. El estado de la conversación persiste por thread_id (= session_id)."""
    g = g or grafo()
    return g.invoke({"mensajes": [HumanMessage(content=texto)]}, {"configurable": {"thread_id": session_id}})
