"""Pasos LLM de C: Intérprete y Recomendador. Prompt + salida estructurada; el código decide qué sigue."""
import json
import re
import unicodedata

from pydantic import BaseModel, Field

from .contrato import CATEGORIAS, EVENTOS, TALLES, Preferencias
from .llm import invocar_estructurado

SINONIMOS = {
    "pantalón": "pantalon", "pantalones": "pantalon", "zapato": "zapatos", "calzado": "zapatos",
    "sacos": "saco", "blazer": "saco", "camisas": "camisa", "vestidos": "vestido", "faldas": "falda",
    "blusas": "blusa", "corbatas": "corbata", "moño": "corbata",
}


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


# ----------------------------------------------------------------------------- Intérprete
SISTEMA_INTERPRETE = f"""Sos el Intérprete de un asistente de vestuario de la tienda Hilván. Convertís el ÚLTIMO mensaje
de la persona en datos estructurados, usando la conversación previa y las preferencias ya conocidas como contexto.

Reglas:
- intencion: nueva_busqueda | cambio_preferencia (cambia algo ya dicho: color, presupuesto, talle...) |
  pedir_alternativa ("otra opción", "mostrame otro") | responde_pregunta (contesta lo que el asistente preguntó) |
  fuera_de_tema (no tiene que ver con elegir ropa para una fiesta).
- Completá SOLO lo que dice o cambia el último mensaje; lo demás dejalo en null / lista vacía.
- evento: UNA de estas claves: {', '.join(k for k in EVENTOS if k != "otro")}.
  Un evento de trabajo o una cena de fin de año de la empresa = evento_corporativo; una recibida o fiesta de egresados
  = graduacion. Si el evento no encaja en ninguna clave (cena, fiesta en la playa, comunión...), usá "otro".
  Casamiento sin aclarar si es de día o de noche: evento = null (el sistema lo va a preguntar). Si en la conversación
  previa ya se habló de un casamiento y ahora aclara el horario, devolvé la clave completa (casamiento_dia o casamiento_noche).
- momento: "dia" o "noche". temporada: "verano", "invierno", "otoño" o "primavera". Estamos en Argentina
  (hemisferio sur): enero es verano, julio es invierno.
- talle: uno de {', '.join(TALLES)} (mayúsculas). presupuesto: entero en pesos, sin símbolos ("280 mil" = 280000).
- prendas_propias: lo que la persona YA tiene (categoria + descripcion). Categorías válidas: {', '.join(CATEGORIAS)}.
- prendas_buscadas: categorías que quiere COMPRAR. Si no lo dice, inferí 1 o 2 según sus prendas propias
  (tiene pantalón negro → ["saco", "camisa"]; tiene vestido → ["zapatos"]).
- detalles: color, tela o estilo pedidos ("verde oscuro", "lino")."""


def normalizar(p: Preferencias) -> dict:
    d = p.model_dump()
    if d["talle"]:
        t = d["talle"].strip().upper()
        d["talle"] = t if t in TALLES else None
    if d["evento"] and d["evento"] not in EVENTOS:
        d["evento"] = "otro"
    if d["momento"]:
        m = _sin_tildes(d["momento"].lower())
        d["momento"] = "noche" if "noche" in m else "dia" if "dia" in m else None
    if d["temporada"]:
        d["temporada"] = d["temporada"].strip().lower()
    if d["presupuesto"] is not None:
        d["presupuesto"] = int(d["presupuesto"]) if d["presupuesto"] > 0 else None
    cats = []
    for c in d["prendas_buscadas"]:
        c = SINONIMOS.get(c.lower(), c.lower())
        if c in CATEGORIAS and c not in cats:
            cats.append(c)
    d["prendas_buscadas"] = cats
    propias = []
    for x in d["prendas_propias"]:
        c = SINONIMOS.get(x["categoria"].lower(), x["categoria"].lower())
        if c in CATEGORIAS:
            propias.append({"categoria": c, "descripcion": x["descripcion"]})
    d["prendas_propias"] = propias
    return d


def interpretar(texto: str, historial: list[str], previas: dict) -> dict:
    usuario = json.dumps(
        {"preferencias_conocidas": {k: v for k, v in previas.items() if v}, "conversacion_previa": historial[-6:], "ultimo_mensaje": texto},
        ensure_ascii=False,
    )
    return normalizar(invocar_estructurado(Preferencias, SISTEMA_INTERPRETE, usuario))


def fusionar(previas: dict, nuevas: dict) -> dict:
    """La conversación manda: lo nuevo pisa lo anterior; lo no mencionado se conserva."""
    out = dict(previas)
    for k in ("evento", "momento", "temporada", "talle", "presupuesto", "detalles"):
        if nuevas.get(k) is not None:
            out[k] = nuevas[k]
    if nuevas.get("prendas_buscadas"):
        out["prendas_buscadas"] = nuevas["prendas_buscadas"]
    propias = list(out.get("prendas_propias", []))
    for x in nuevas.get("prendas_propias", []):
        if x not in propias:
            propias.append(x)
    out["prendas_propias"] = propias
    out["intencion"] = nuevas.get("intencion", "nueva_busqueda")
    return out


# ----------------------------------------------------------------------------- Recomendador
class Recomendacion(BaseModel):
    explicacion: str = Field(description="3 a 5 frases en español rioplatense: cómo el conjunto responde al evento y a las preferencias")
    guias_usadas: list[str] = Field(default_factory=list, description="citas con formato fuente#seccion de las guías que usaste")


SISTEMA_RECOMENDADOR = """Sos el Recomendador de Hilván. Ya hay un conjunto elegido y verificado por el sistema: tu trabajo es
EXPLICARLO. Reglas estrictas:
- Los ids, nombres, precios, talles y stock vienen de la tabla "conjunto": no los cambies ni agregues otros productos.
- Explicá por qué el conjunto sirve para el evento (formalidad, momento, temporada) y cómo combina con las prendas
  propias de la persona. Apoyate en las guías provistas y citalas en guias_usadas con el formato fuente#seccion.
- Si "nota_alternativa" no está vacía, mencionala en una frase (por ejemplo: el primer candidato estaba agotado en el talle).
- Si pidió un detalle (color/tela), decí si se cumplió. Tono cálido y breve; sin listas largas."""


def recomendar(contexto: dict) -> Recomendacion:
    r = invocar_estructurado(Recomendacion, SISTEMA_RECOMENDADOR, json.dumps(contexto, ensure_ascii=False))
    validas = {f"{g['fuente']}#{g['seccion']}" for g in contexto.get("guias", [])}
    r.guias_usadas = [g for g in r.guias_usadas if g in validas]
    return r


# ----------------------------------------------------------------------------- Verificador de respuesta (código)
ID_RE = re.compile(r"\b[A-Z]{3}-\d{3}\b")


def ids_en_texto(texto: str) -> set[str]:
    return set(ID_RE.findall(texto))


def verificar_respuesta(texto: str, ids_validos: set[str]) -> tuple[bool, set[str]]:
    """Todo id mencionado debe existir en lo verificado. -> (ok, ids_inventados)"""
    inventados = ids_en_texto(texto) - ids_validos
    return (not inventados), inventados
