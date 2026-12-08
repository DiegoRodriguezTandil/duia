"""Pasos LLM: Intérprete y Recomendador. Prompt + salida estructurada; el código decide qué sigue."""
import json
import re
import unicodedata

from pydantic import BaseModel, Field

from .contrato import CATEGORIAS, EVENTOS, TALLES, Preferencias
from .llm import invocar_estructurado

def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


# ----------------------------------------------------------------------------- Intérprete
SISTEMA_INTERPRETE = f"""Sos el Intérprete de un asistente de vestuario de la tienda Hilván. Convertís el ÚLTIMO mensaje
de la persona en datos estructurados, usando la conversación previa y las preferencias ya conocidas como contexto.

Reglas:
- intencion: nueva_busqueda (primer pedido, o el evento pasa a ser OTRO: arranca de cero) |
  cambio_preferencia (cambia algo del MISMO evento: color, presupuesto, talle, prenda...) |
  pedir_alternativa ("otra opción", "mostrame otro") | responde_pregunta (contesta lo que el asistente preguntó) |
  fuera_de_tema (no tiene que ver con elegir ropa para una fiesta).
  Si cambia el tipo de evento ("cambio de planes, ahora es un cumpleaños", "en realidad es para una graduación"), es
  nueva_busqueda aunque use la palabra "cambio". Aclarar o corregir el horario de un casamiento NO es otro evento.
- Completá SOLO lo que dice o cambia el último mensaje; lo demás dejalo en null / lista vacía.
- evento: UNA de estas claves: {', '.join(k for k in EVENTOS if k != "otro")}.
  Un evento de trabajo o una cena de fin de año de la empresa = evento_corporativo; una recibida o fiesta de egresados
  = graduacion. Si el evento no encaja en ninguna clave (cena, fiesta en la playa, comunión...), usá "otro".
  Casamiento sin aclarar si es de día o de noche: evento = null (el sistema lo va a preguntar). Si en la conversación
  previa ya se habló de un casamiento y ahora aclara el horario, devolvé la clave completa (casamiento_dia o casamiento_noche).
- momento: "dia" o "noche". temporada: "verano", "invierno", "otoño" o "primavera". Estamos en Argentina
  (hemisferio sur): enero es verano, julio es invierno.
- talle: uno de {', '.join(TALLES)} (mayúsculas). presupuesto: entero en pesos, sin símbolos ("280 mil" = 280000).
- Categorías (claves fijas): {', '.join(CATEGORIAS)}. Sinónimos: blazer = saco, calzado = zapatos, moño = corbata.
- prendas_propias: lo que la persona YA tiene (categoria + descripcion), SOLO si la nombra en el último mensaje. Las de
  mensajes anteriores ya están guardadas: no las repitas. Si no encaja en ninguna categoría, no la incluyas.
- prendas_buscadas: categorías que quiere COMPRAR. Si no lo dice pero menciona prendas propias, inferí 1 o 2 que
  las completen (tiene pantalón negro → ["saco", "camisa"]; tiene vestido → ["zapatos"]). Si no lo dice y no hay
  prendas propias de donde deducirlo, dejala vacía: el sistema le va a preguntar. Nunca inventes una por defecto.
- prendas_no_disponibles: lo que pide COMPRAR y no encaja en ninguna categoría (cartera, sombrero, traje de baño...),
  con el nombre que usó. No lo fuerces a una categoría parecida.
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
    # Las categorías ya son claves válidas (Literal en el esquema): solo se quitan repetidos.
    d["prendas_buscadas"] = list(dict.fromkeys(d["prendas_buscadas"]))
    d["prendas_no_disponibles"] = [x.strip() for x in d["prendas_no_disponibles"] if x.strip()]
    return d


def interpretar(texto: str, historial: list[str], previas: dict) -> dict:
    usuario = json.dumps(
        {"preferencias_conocidas": {k: v for k, v in previas.items() if v}, "conversacion_previa": historial[-6:], "ultimo_mensaje": texto},
        ensure_ascii=False,
    )
    return normalizar(invocar_estructurado(Preferencias, SISTEMA_INTERPRETE, usuario))


# Datos de la persona, no del pedido: sobreviven a una búsqueda nueva.
CAMPOS_DE_LA_PERSONA = ("talle",)


def fusionar(previas: dict, nuevas: dict, pregunta_pendiente: bool = False) -> dict:
    """La conversación manda: lo nuevo pisa lo anterior; lo no mencionado se conserva.

    Excepción: una búsqueda nueva arranca de cero salvo los datos de la persona (talle), para no arrastrar
    detalles, prendas ni horario del pedido anterior. El LLM clasifica la intención; el código decide qué se borra.
    Si el turno anterior fue una pregunta del Validador, el mensaje probablemente la está contestando: no se borra nada
    aunque el Intérprete lo haya clasificado como búsqueda nueva, salvo que nombre un evento distinto (eso sí es otro pedido).
    """
    cambia_evento = nuevas.get("evento") is not None and nuevas.get("evento") != previas.get("evento")
    if nuevas.get("intencion") == "nueva_busqueda" and (not pregunta_pendiente or cambia_evento):
        previas = {k: previas[k] for k in CAMPOS_DE_LA_PERSONA if k in previas}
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
    # No se arrastra entre turnos: es lo que pidió en ESTE mensaje y no hay en el catálogo.
    out["prendas_no_disponibles"] = nuevas.get("prendas_no_disponibles", [])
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


# Montos en pesos: "$282.000", "$ 282000", "282.000 pesos", "282 mil", "$282k", "282 lucas".
MONTO_RE = re.compile(
    r"(?:\$\s?(?P<a>\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)(?:\s?(?P<ma>mil|k|lucas)\b)?)"
    r"|(?:\b(?P<b>\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s?(?:(?P<mb>mil|k|lucas)\b(?:\s?pesos)?|pesos\b))",
    re.I,
)


def ids_en_texto(texto: str) -> set[str]:
    return set(ID_RE.findall(texto))


def montos_en_texto(texto: str) -> set[int]:
    """Montos en pesos escritos en el texto, como enteros (282 mil -> 282000)."""
    out = set()
    for m in MONTO_RE.finditer(texto):
        num, mult = (m["a"], m["ma"]) if m["a"] else (m["b"], m["mb"])
        if mult:  # "282 mil", "1,5 mil": la coma/punto es decimal
            valor = float(num.replace(",", ".")) * 1000
        else:     # "$282.000": el punto/coma separa miles
            valor = float(num.replace(".", "").replace(",", ""))
        out.add(int(round(valor)))
    return out


def verificar_respuesta(texto: str, ids_validos: set[str], montos_validos: set[int] | None = None) -> tuple[bool, set[str]]:
    """Todo id mencionado debe existir en lo verificado y, si se pasan montos, todo monto debe ser uno de ellos.

    -> (ok, problemas). Los montos válidos los arma quien llama, a partir de MongoDB (precios, total, presupuesto...).
    """
    problemas = {f"id inventado {i}" for i in ids_en_texto(texto) - ids_validos}
    if montos_validos is not None:
        problemas |= {f"monto no verificado ${m:,}".replace(",", ".") for m in montos_en_texto(texto) - montos_validos}
    return (not problemas), problemas
