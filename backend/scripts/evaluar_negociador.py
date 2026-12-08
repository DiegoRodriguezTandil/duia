"""(B) Mide la calidad del inventario y la negociación. No modifica el flujo del asistente: importa sus funciones.

Uso:
  python -m scripts.evaluar_negociador                  # sin LLM: resolución, abstención y ranking
  python -m scripts.evaluar_negociador --agente --n 12  # además mide el agente Negociador (usa Groq)
Salida: eval/resultados/negociador*.{md,json}

Los candidatos salen de la recuperación + reglas duras (sin el criterio blando del LLM).
"""
import argparse
import json
import logging
import time
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path

from app import config, inventario, rag, relevancia
from app import negociador as n
from app.contrato import CATEGORIAS, EVENTOS, TALLES, TEMPORADAS_NEUTRAS
from scripts.calibrar_umbral import ETIQUETAS

SALIDA = Path(__file__).resolve().parent.parent / "eval" / "resultados"

# Grilla de pedidos para buscar casos sin conjunto viable
TEMPORADAS = ("verano", "invierno")
PRENDAS = [[c] for c in CATEGORIAS] + [["saco", "camisa"], ["camisa", "pantalon"], ["vestido", "zapatos"], ["blusa", "falda"]]
TOPE_POR_PRENDA = (60_000, 120_000, 200_000)

# Contexto de cada consulta de ETIQUETAS (mismo orden): (evento, temporada, detalles con las palabras de la consulta)
CONTEXTOS = [
    ("casamiento_noche", None, None), ("cumpleanos", "verano", "lino"), ("gala", "invierno", "terciopelo"),
    (None, None, "blanca"), (None, None, "negros, cuero"), ("gala", None, None),
    ("casamiento_dia", "verano", None), ("fiesta_casual", None, None), ("casamiento_noche", None, "seda"),
    ("gala", None, None), ("gala", None, None), ("gala", None, "seda"),
]
PESOS_CONTEXTO = {"semántico": 0.0, "híbrido 0.4/0.6": 0.4, "híbrido 0.6/0.4 (actual)": 0.6}


@lru_cache(maxsize=None)
def _aptos(evento: str, temporada: str) -> tuple:
    return tuple(n.ids_aptos(relevancia.formalidad_minima(evento), temporada))


@lru_cache(maxsize=None)
def _candidatos(evento: str, temporada: str, categoria: str) -> tuple:
    encontrados = rag.buscar_productos(f"{categoria} para {evento.replace('_', ' ')} en {temporada}", categoria, [])
    ok, _ = relevancia.reglas_duras(encontrados, categoria, relevancia.formalidad_minima(evento), config.UMBRAL_SCORE, temporada)
    return tuple(c["id"] for c in ok)


def escenarios_inviables() -> list[dict]:
    """Pedidos de la grilla que llegan al Negociador (hay candidatos, pero ningún conjunto viable). Sin repetidos."""
    vistos, out = set(), []
    for evento, temporada, cats, talle, tope in product(
            [e for e in EVENTOS if e != "otro"], TEMPORADAS, PRENDAS, TALLES, TOPE_POR_PRENDA):
        por_cat = [_candidatos(evento, temporada, c) for c in cats]
        if not all(por_cat):
            continue  # eso es "sin evidencia", no llega al Negociador
        cands = sorted(i for ids in por_cat for i in ids)
        aptos, presupuesto = _aptos(evento, temporada), tope * len(cats)
        clave = (tuple(cats), talle, presupuesto, tuple(cands), aptos)
        if clave in vistos:
            continue
        vistos.add(clave)
        res = inventario.armar_conjuntos(inventario.verificar_inventario(cands, talle), presupuesto, cats)
        if not res["viable"]:
            out.append({"evento": evento, "temporada": temporada, "categorias": cats, "talle": talle,
                        "presupuesto": presupuesto, "candidatos": cands, "aptos": list(aptos), "diagnostico": res["diagnostico"]})
    return out


def _criterios(e: dict, alcance: list[str]) -> tuple:
    return (e["talle"], e["presupuesto"], e["categorias"], set(e["candidatos"]), set(alcance))


def _respaldo(e: dict, alcance: list[str]) -> list[dict]:
    c = _criterios(e, alcance)
    return n._validas(n.opciones_de_respaldo(*c), *c)


# ----------------------------------------------------------------------------- oráculo y verificación independiente
def hay_solucion(e: dict, catalogo: dict) -> bool:
    """Por fuerza bruta sobre el catálogo: ¿existe alguna opción válida? (sin "otra_prenda", que es subjetiva)."""
    talle, cats = e["talle"], e["categorias"]
    if all(any(p["categoria"] == c and i in e["aptos"] and p["stock"][talle] > 0 for i, p in catalogo.items()) for c in cats):
        return True  # otro producto en presupuesto, o subir el presupuesto
    pools = [[(catalogo[i]["precio"], catalogo[i]["stock"][talle] == 0) for i in e["candidatos"]
              if catalogo[i]["categoria"] == c and any(catalogo[i]["stock"].values())] for c in cats]
    return any(any(cambia for _, cambia in combo) and sum(p for p, _ in combo) <= e["presupuesto"]
               for combo in product(*pools))  # mismo producto en otro talle


def violaciones(e: dict, opciones: list[dict], catalogo: dict, fichas: dict) -> int:
    """Revisa las opciones ofrecidas contra Mongo y productos.json, sin usar validar_opcion."""
    fmin = relevancia.formalidad_minima(e["evento"]) or 1
    mal = 0
    for o in opciones:
        for i in o["items"]:
            p, m = catalogo.get(i["id"]), fichas.get(i["id"])
            mal += (not p or p["stock"][i["talle"]] <= 0 or p["precio"] != i["precio"]
                    or m["formalidad"] < fmin or m["temporada"] not in (e["temporada"], *TEMPORADAS_NEUTRAS))
        total = sum(catalogo[i["id"]]["precio"] for i in o["items"])
        mal += total != o["total"] or (total > e["presupuesto"]) != (o["tipo"] == "subir_presupuesto")
    return mal


def abstiene_bien(e: dict, catalogo: dict) -> bool:
    """Sin solución posible: no ofrece opciones, solo menciona productos con stock en algún talle y pregunta."""
    opciones = _respaldo(e, e["aptos"])
    texto = n.redactar(opciones, e["diagnostico"], e["talle"], e["presupuesto"])
    mencionados = [o["id"] for o in e["diagnostico"].get("otros_talles", [])]
    return (not opciones and "Opción" not in texto and texto.rstrip().endswith("?")
            and all(any(catalogo[i]["stock"].values()) for i in mencionados if i in texto))


# ----------------------------------------------------------------------------- 1 y 4: resolución y abstención
def medir_resolucion(escenarios: list[dict], catalogo: dict, fichas: dict) -> dict:
    posibles = [e for e in escenarios if hay_solucion(e, catalogo)]
    imposibles = [e for e in escenarios if not hay_solucion(e, catalogo)]
    out = {"escenarios": len(escenarios), "por_restriccion": dict(Counter(e["diagnostico"]["restriccion"] for e in escenarios)),
           "con_solucion": len(posibles), "sin_solucion": len(imposibles), "alcances": {}}
    for nombre, alcance in (("solo candidatos (anterior)", "candidatos"), ("catálogo apto (actual)", "aptos")):
        res = [(e, _respaldo(e, e[alcance])) for e in escenarios]
        out["alcances"][nombre] = {
            "con_opcion": sum(bool(o) for _, o in res),
            "dentro_presupuesto": sum(any(x["tipo"] != "subir_presupuesto" for x in o) for _, o in res),
            "violaciones": sum(violaciones(e, o, catalogo, fichas) for e, o in res),
        }
    out["abstencion_correcta"] = sum(abstiene_bien(e, catalogo) for e in imposibles)
    return out


# ----------------------------------------------------------------------------- 2: ranking semántico vs híbrido
def _mrr_y_top1(ordenes: list[tuple[list[str], set[str]]]) -> tuple[float, float]:
    rr = [next((1 / (i + 1) for i, id_ in enumerate(o) if id_ in rel), 0.0) for o, rel in ordenes]
    top1 = [bool(o) and o[0] in rel for o, rel in ordenes]
    return sum(rr) / len(rr), sum(top1) / len(top1)


def medir_ranking() -> dict:
    """MRR de cada orden sobre las consultas etiquetadas, promediado sobre talles, presupuestos y cantidad de prendas."""
    vistas = {v: {p: [] for p in PESOS_CONTEXTO} for v in ("recuperados", "elegibles")}
    for (consulta, categoria, relevantes), (evento, temporada, detalles) in zip(ETIQUETAS, CONTEXTOS, strict=True):
        encontrados = rag.buscar_productos(consulta, categoria, [])
        fmin = relevancia.formalidad_minima(evento)
        pasan, _ = relevancia.reglas_duras(encontrados, categoria, fmin, config.UMBRAL_SCORE, temporada)
        prefs = {"temporada": temporada, "detalles": detalles}
        for talle, presupuesto, prendas in product(TALLES, (150_000, 300_000, 600_000), (1, 2)):
            ver = inventario.verificar_inventario([c["id"] for c in encontrados], talle)
            ctx = {c["id"]: inventario.puntaje_contexto(ver[c["id"]], c, prefs, fmin, presupuesto, prendas) for c in encontrados}
            elegibles = [c for c in pasan if ver[c["id"]]["stock_talle"] > 0 and ver[c["id"]]["precio"] <= presupuesto]
            for vista, lista in (("recuperados", encontrados), ("elegibles", elegibles)):
                if len(lista) < 2:
                    continue  # no hay nada que ordenar
                for nombre, w in PESOS_CONTEXTO.items():
                    orden = sorted(lista, key=lambda c: -(w * ctx[c["id"]] + (1 - w) * c["score"]))
                    vistas[vista][nombre].append(([c["id"] for c in orden], relevantes))
    out = {}
    for vista, por_peso in vistas.items():
        base = por_peso["semántico"]
        out[vista] = {"listas": len(base), "ordenes": {}}
        for nombre, ordenes in por_peso.items():
            mrr, top1 = _mrr_y_top1(ordenes)
            out[vista]["ordenes"][nombre] = {"mrr": round(mrr, 3), "top1": round(top1, 3),
                                             "cambian": sum(a[0] != b[0] for a, b in zip(base, ordenes))}
    return out


# ----------------------------------------------------------------------------- 3: agente (usa Groq)
class _Fallos(logging.Handler):
    def __init__(self):
        super().__init__()
        self.mensajes: list[str] = []

    def emit(self, record):
        self.mensajes.append(record.getMessage())


def muestrear(escenarios: list[dict], catalogo: dict, cantidad: int) -> list[dict]:
    """Muestra fija y repartida entre tipos de restricción y de salida esperada."""
    grupos: dict[tuple, list] = {}
    for e in escenarios:
        resp = _respaldo(e, e["aptos"])
        grupo = (e["diagnostico"]["restriccion"], resp[0]["tipo"] if resp else "sin_opcion", hay_solucion(e, catalogo))
        grupos.setdefault(grupo, []).append(e)
    muestra, vuelta = [], 0
    while len(muestra) < min(cantidad, len(escenarios)):
        for g in sorted(grupos):
            paso = max(1, len(grupos[g]) // 7)
            if vuelta * paso < len(grupos[g]) and len(muestra) < cantidad:
                muestra.append(grupos[g][vuelta * paso])
        vuelta += 1
    return muestra


def medir_agente(muestra: list[dict], catalogo: dict, fichas: dict) -> dict:
    fallos = _Fallos()
    logging.getLogger("hilvan").addHandler(fallos)
    original, crudas, detalle = n._proponer, [], []

    def espia(*args):
        crudas[:] = original(*args)
        return crudas

    n._proponer = espia
    try:
        for k, e in enumerate(muestra, 1):
            crudas.clear()
            fallos.mensajes.clear()
            prefs = {"talle": e["talle"], "presupuesto": e["presupuesto"], "prendas_buscadas": e["categorias"], "evento": e["evento"]}
            t0 = time.time()
            n.negociar(prefs, e["diagnostico"], e["candidatos"], e["aptos"])
            error = next((m for m in fallos.mensajes if "el agente falló" in m), None)
            if error and "RateLimit" in error:
                print(f"Cuota de Groq agotada en el escenario {k}: se informa solo lo ya medido.")
                break
            criterios = _criterios(e, e["aptos"])
            validas = n._validas(crudas, *criterios)
            esperado = _respaldo(e, e["aptos"])
            rango = lambda ops: min(list(n.TIPOS).index(o["tipo"]) for o in ops)
            detalle.append({
                "escenario": {x: e[x] for x in ("evento", "temporada", "categorias", "talle", "presupuesto")},
                "propuestas": len(crudas), "propuestas_validas": sum(n.validar_opcion(o, *criterios) is not None for o in crudas),
                "uso_respaldo": bool(esperado) and not validas,  # había solución y el agente no la dio
                "fallo": bool(error), "segundos": round(time.time() - t0, 1),
                "respeta_orden": rango(validas) <= rango(esperado) if validas and esperado else None,
                "tipo_repetido": len({o["tipo"] for o in validas}) < len(validas),
                "violaciones": violaciones(e, validas, catalogo, fichas),
                "opciones": [(o["tipo"], [(i["id"], i["talle"]) for i in o["items"]], o["total"]) for o in validas],
            })
            print(f"  {k}/{len(muestra)} propuestas={len(crudas)} válidas={detalle[-1]['propuestas_validas']}", flush=True)
    finally:
        n._proponer = original
        logging.getLogger("hilvan").removeHandler(fallos)
    con_orden = [d["respeta_orden"] for d in detalle if d["respeta_orden"] is not None]
    return {
        "escenarios": len(detalle), "propuestas": sum(d["propuestas"] for d in detalle),
        "propuestas_validas": sum(d["propuestas_validas"] for d in detalle),
        "uso_respaldo": sum(d["uso_respaldo"] for d in detalle), "fallos": sum(d["fallo"] for d in detalle),
        "respeta_orden": f"{sum(con_orden)}/{len(con_orden)}", "tipo_repetido": sum(d["tipo_repetido"] for d in detalle),
        "violaciones": sum(d["violaciones"] for d in detalle),
        "segundos_promedio": round(sum(d["segundos"] for d in detalle) / len(detalle), 1) if detalle else None,
        "detalle": detalle,
    }


# ----------------------------------------------------------------------------- salida
def a_markdown(r: dict) -> str:
    res = r["resolucion"]
    total = res["escenarios"]
    pct = lambda x, d: f"{x}/{d} ({x / d:.0%})" if d else "0/0"
    L = ["# Evaluación del inventario y la negociación\n", "## Resolución",
         f"Escenarios sin conjunto viable: {total} {res['por_restriccion']} · con solución posible: {res['con_solucion']}\n",
         "| Alcance de búsqueda | Ofrece alguna opción | Opción dentro del presupuesto | Violaciones |", "|---|---|---|---|"]
    for nombre, a in res["alcances"].items():
        L.append(f"| {nombre} | {pct(a['con_opcion'], total)} | {pct(a['dentro_presupuesto'], total)} | {a['violaciones']} |")
    L += ["\n## Abstención", f"Sin solución posible, responde sin inventar y pregunta: {pct(res['abstencion_correcta'], res['sin_solucion'])}\n",
          "## Ranking"]
    for vista, v in r["ranking"].items():
        L += [f"\n**{vista}** ({v['listas']} listas)\n", "| Orden | MRR | Primero relevante | Listas que cambian |", "|---|---|---|---|"]
        for nombre, o in v["ordenes"].items():
            L.append(f"| {nombre} | {o['mrr']:.3f} | {o['top1']:.0%} | {o['cambian']} |")
    if a := r.get("agente"):
        L += ["\n## Agente", "| Métrica | Valor |", "|---|---|"]
        L += [f"| {k} | {v} |" for k, v in a.items() if k != "detalle"]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agente", action="store_true", help="mide también el agente (usa Groq)")
    ap.add_argument("--n", type=int, default=12, help="escenarios para el agente")
    args = ap.parse_args()

    catalogo = {p["id"]: p for p in inventario.listar_catalogo()}
    fichas = {p["id"]: p["metadata"] for p in json.loads((config.DATA_DIR / "productos.json").read_text(encoding="utf-8"))}
    escenarios = escenarios_inviables()
    r = {"resolucion": medir_resolucion(escenarios, catalogo, fichas), "ranking": medir_ranking()}
    if args.agente:
        r["agente"] = medir_agente(muestrear(escenarios, catalogo, args.n), catalogo, fichas)

    SALIDA.mkdir(exist_ok=True)
    nombre = "negociador_agente" if args.agente else "negociador"
    (SALIDA / f"{nombre}.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    (SALIDA / f"{nombre}.md").write_text(a_markdown(r), encoding="utf-8")
    print(a_markdown(r))


if __name__ == "__main__":
    main()
