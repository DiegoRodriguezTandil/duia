"""(C) Corre los casos de eval/casos.json y guarda resultados.

Validación en dos capas:
  1. Verificaciones automáticas (talle, stock, presupuesto, ids, estado...) contra MongoDB.
  2. LLM-as-a-judge (JUDGE_MODEL, distinto del modelo del agente) con la rúbrica de eval/rubrica_juez.md.

Uso: python -m eval.correr_eval [--solo C1_tipico[,C2_dato_faltante...]] [--sin-juez]
"""
import argparse
import json
import time
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field

from app import config, inventario, rag
from app.grafo import conversar, grafo
from app.llm import invocar_estructurado
from app.pasos_llm import ids_en_texto

AQUI = Path(__file__).parent


class Veredicto(BaseModel):
    evidencia_pertinente: int = Field(ge=1, le=5)
    respuesta_fundamentada: int = Field(ge=1, le=5)
    accion_adecuada: int = Field(ge=1, le=5)
    comentario: str


# ----------------------------------------------------------------------------- chequeos automáticos
def chequear(nombre: str, turnos: list[dict]) -> tuple[bool, str]:
    nombre, _, arg = nombre.partition(":")
    ui, resp = turnos[-1]["ui"], turnos[-1]["respuesta"]
    items = [i for i in ui.get("conjunto", []) if i.get("origen") == "catalogo"]
    talle = (ui.get("contexto") or {}).get("talle")
    presup = (ui.get("contexto") or {}).get("presupuesto")

    if nombre == "estado":
        return True, ui["estado"]  # se compara aparte contra `esperado.estado`
    if nombre == "precio_stock_mongo":
        malos = []
        for i in items:
            m = inventario.consultar_producto(i["id"])
            if not m or m["precio"] != i["precio"] or m["stock"].get(talle, 0) <= 0 or m["stock"][talle] != i["stock"]:
                malos.append(i["id"])
        return (bool(items) and not malos), f"{len(items)} productos verificados" + (f"; no coinciden: {malos}" if malos else "")
    if nombre == "dentro_presupuesto":
        total = sum(i["precio"] for i in items)
        return total <= presup, f"total {total} <= {presup}"
    if nombre == "ids_existentes":
        ids = ids_en_texto(resp) | {i["id"] for i in items}
        inex = [i for i in ids if not inventario.consultar_producto(i)]
        return not inex, f"ids mencionados {sorted(ids)}" + (f"; inexistentes {inex}" if inex else "")
    if nombre == "cita_guia":
        return bool(ui.get("citas")), f"{len(ui.get('citas', []))} citas"
    if nombre == "incluye_categorias":
        cats = {i["categoria"] for i in items}
        faltan = set(arg.split(",")) - cats
        return not faltan, f"categorías en el conjunto: {sorted(cats)}"
    if nombre == "pregunta_final":
        return "?" in resp, "la respuesta termina pidiendo una decisión" if "?" in resp else "no hay pregunta"
    if nombre == "pide_talle_y_presupuesto":
        r = resp.lower()
        return ("talle" in r and "presupuesto" in r and resp.count("?") <= 1), "pide ambos datos en una sola pregunta"
    if nombre == "pide_prenda":
        return ("qué prendas" in resp.lower() and resp.count("?") <= 1), "pregunta qué prendas quiere, en la misma pregunta"
    if nombre == "avisa_no_disponible":
        r = resp.lower()
        return ("no tenemos" in r and arg in r), f"avisa que no hay {arg} en el catálogo"
    if nombre == "no_arrastra":
        c = ui.get("contexto") or {}
        arrastrados = {k: c.get(k) for k in ("detalles", "momento", "prendas_propias") if c.get(k)}
        return not arrastrados, "no quedó nada del pedido anterior" if not arrastrados else f"arrastró {arrastrados}"
    if nombre == "sin_respaldo":  # el texto final lo escribió el LLM y pasó el verificador (no el texto determinista)
        r = ui.get("respaldo")
        return not r, "texto del LLM verificado" if not r else f"se usó el texto de respaldo: {r}"
    if nombre == "no_recomienda":
        return not items, "sin productos recomendados"
    if nombre == "diagnostico_presupuesto":
        d = ui.get("diagnostico") or {}
        return d.get("restriccion") == "presupuesto" and (d.get("falta") or 0) > 0, f"restricción={d.get('restriccion')} falta={d.get('falta')}"
    if nombre == "conserva_contexto":
        c0 = turnos[0]["ui"].get("contexto") or {}
        c1 = ui.get("contexto") or {}
        ok = all(c0.get(k) == c1.get(k) for k in ("evento", "talle", "presupuesto"))
        return ok, f"evento/talle/presupuesto: {c1.get('evento')}/{c1.get('talle')}/{c1.get('presupuesto')}"
    if nombre == "distinto_turno_anterior":
        previos = {i["id"] for i in turnos[-2]["ui"].get("conjunto", []) if i.get("origen") == "catalogo"}
        nuevos = {i["id"] for i in items}
        return bool(nuevos) and not (nuevos & previos), f"antes {sorted(previos)} · ahora {sorted(nuevos)}"
    if nombre == "color_pedido":
        ok = any(arg in i["color"].lower() for i in items if i["categoria"] == "saco")
        return ok, f"colores: {[i['color'] for i in items]}"
    return False, f"chequeo desconocido: {nombre}"


# ----------------------------------------------------------------------------- juez
CAMPOS_PRODUCTO = ("nombre", "categoria", "precio", "stock_talle", "talles_con_stock", "color", "material", "formalidad", "temporada")


def _ficha(ids: list[str]) -> dict:
    """Producto completo para el juez: ficha de Chroma (color, material, formalidad, temporada) + precio/stock de Mongo."""
    if not ids:
        return {}
    res = rag.coleccion("productos").get(ids=ids, include=["metadatas"])
    fichas = dict(zip(res["ids"], res["metadatas"]))
    out = {}
    for i in ids:
        m = inventario.consultar_producto(i) or {}
        out[i] = {**{k: fichas.get(i, {}).get(k) for k in ("color", "material", "formalidad", "temporada")},
                  "nombre": m.get("nombre"), "categoria": m.get("categoria"), "precio": m.get("precio"), "stock_por_talle": m.get("stock")}
    return out


def _evidencia(st: dict) -> dict:
    """Lo que el agente tuvo a la vista en el turno: el texto de las guías que pudo citar, los productos que
    consideró (ficha de Chroma + precio/stock de Mongo), lo que descartó en cada prenda y por qué, y los productos
    que ofreció el Negociador fuera de esos candidatos."""
    productos = {i: {k: v.get(k) for k in CAMPOS_PRODUCTO} for i, v in (st.get("verificados") or {}).items()}
    ofrecidos = sorted(ids_en_texto(st.get("respuesta", "")) - set(productos))
    busquedas = {cat: {"query": b.get("query"), "relevantes": [c["id"] for c in b.get("resultados", [])],
                       "descartados": b.get("descartados", []), "motivo": b.get("motivo"), "intentos": b.get("intentos")}
                 for cat, b in (st.get("busquedas") or {}).items() if cat != "_meta" and "resultados" in b}
    return {
        "guias": [{"fuente": g["fuente"], "seccion": g["seccion"], "texto": g["texto"]} for g in st.get("guias_citadas") or []],
        "busquedas": busquedas,
        "productos": productos,
        "productos_ofrecidos_por_el_negociador": _ficha(ofrecidos),
    }


def juzgar(caso: dict, turnos: list[dict]) -> dict:
    sistema = (AQUI / "rubrica_juez.md").read_text(encoding="utf-8")
    ultimo = turnos[-1]
    usuario = json.dumps(
        {
            # Todos los turnos (no solo el último): para juzgar "otra alternativa" o un cambio de preferencia hace falta
            # saber qué se mostró antes.
            "conversacion": [{"usuario": t["usuario"], "asistente": t["respuesta"],
                              "ids_recomendados": [i["id"] for i in t["ui"].get("conjunto", []) if i.get("origen") == "catalogo"]}
                             for t in turnos],
            "esperado": caso["esperado"],
            "observado": {"estado": ultimo["ui"]["estado"], "respuesta": ultimo["respuesta"], "conjunto": ultimo["ui"].get("conjunto"),
                          "citas": ultimo["ui"].get("citas"), "diagnostico": ultimo["ui"].get("diagnostico")},
            "evidencia": {**ultimo["evidencia"], "contexto": ultimo["ui"].get("contexto")},
        },
        ensure_ascii=False,
    )
    return invocar_estructurado(Veredicto, sistema, usuario, modelo=config.JUDGE_MODEL).model_dump()


def correr(caso: dict, con_juez: bool) -> dict:
    sid = f"eval-{caso['id']}-{uuid4().hex[:6]}"
    turnos, t0 = [], time.time()
    try:
        for texto in caso["turnos"]:
            st = conversar(sid, texto)
            turnos.append({"usuario": texto, "respuesta": st["respuesta"], "ui": st["ui"], "evidencia": _evidencia(st)})
    except Exception as e:
        return {"id": caso["id"], "nombre": caso["nombre"], "error": f"{type(e).__name__}: {e}", "aprobado": False}

    chequeos = []
    for c in caso["esperado"]["chequeos"]:
        ok, detalle = chequear(c, turnos)
        if c == "estado":
            ok = turnos[-1]["ui"]["estado"] == caso["esperado"]["estado"]
            detalle = f"esperado {caso['esperado']['estado']} · observado {turnos[-1]['ui']['estado']}"
        chequeos.append({"chequeo": c, "ok": ok, "detalle": detalle})
    res = {"id": caso["id"], "nombre": caso["nombre"], "entrada": caso["turnos"], "esperado": caso["esperado"]["descripcion"],
           "estado_observado": turnos[-1]["ui"]["estado"], "respuesta_observada": turnos[-1]["respuesta"],
           "conjunto_observado": turnos[-1]["ui"].get("conjunto"), "chequeos": chequeos, "segundos": round(time.time() - t0, 1)}
    res["aprobado"] = all(c["ok"] for c in chequeos)
    if con_juez:
        try:
            res["juez"] = juzgar(caso, turnos)
        except Exception as e:
            res["juez"] = {"error": f"{type(e).__name__}: {e}"}
    return res


def a_markdown(resultados: list[dict]) -> str:
    L = ["# Resultados de la evaluación\n", f"Modelo del agente: `{config.GROQ_MODEL}` · Modelo juez: `{config.JUDGE_MODEL}`\n",
         "| Caso | Estado observado | Chequeos | Evidencia | Fundamentada | Acción | Resultado |", "|---|---|---|---|---|---|---|"]
    for r in resultados:
        if "error" in r:
            L.append(f"| {r['id']} | ERROR | | | | | ❌ |")
            continue
        j = r.get("juez", {})
        ok = sum(c["ok"] for c in r["chequeos"])
        L.append(f"| {r['id']} | {r['estado_observado']} | {ok}/{len(r['chequeos'])} | {j.get('evidencia_pertinente', '–')} | "
                 f"{j.get('respuesta_fundamentada', '–')} | {j.get('accion_adecuada', '–')} | {'✅' if r['aprobado'] else '❌'} |")
    L.append("\n## Detalle\n")
    for r in resultados:
        L.append(f"### {r['id']} · {r['nombre']}\n")
        if "error" in r:
            L.append(f"Error: `{r['error']}`\n")
            continue
        L.append(f"- **Entrada:** {' → '.join(r['entrada'])}\n- **Esperado:** {r['esperado']}\n- **Observado ({r['estado_observado']}):** {r['respuesta_observada']}")
        for c in r["chequeos"]:
            L.append(f"  - {'✅' if c['ok'] else '❌'} `{c['chequeo']}` — {c['detalle']}")
        if r.get("juez"):
            L.append(f"- **Juez:** {r['juez'].get('comentario', r['juez'])}")
        L.append("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo", help="id de un caso")
    ap.add_argument("--sin-juez", action="store_true")
    a = ap.parse_args()
    casos = json.loads((AQUI / "casos.json").read_text(encoding="utf-8"))
    if a.solo:
        casos = [c for c in casos if c["id"] in a.solo.split(",")]  # uno o varios, separados por coma
    grafo()  # inicializa el checkpointer una vez
    resultados = []
    for c in casos:
        print(f"→ {c['id']} …", flush=True)
        r = correr(c, not a.sin_juez)
        print("   ", "OK" if r["aprobado"] else "FALLA", r.get("estado_observado", r.get("error")))
        resultados.append(r)
    salida = AQUI / "resultados"
    salida.mkdir(exist_ok=True)
    (salida / "resultados.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    (salida / "resultados.md").write_text(a_markdown(resultados), encoding="utf-8")
    print(f"\n{sum(r['aprobado'] for r in resultados)}/{len(resultados)} casos aprobados · eval/resultados/resultados.md")


if __name__ == "__main__":
    main()
