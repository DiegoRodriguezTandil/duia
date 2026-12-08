"""Contrato entre partes (los 3). Esquemas, estado y firmas acordadas.

Si cambia algo acá, se avisa al grupo: A (rag.py), B (inventario.py) y C (grafo) dependen de estas firmas.
"""
from typing import Annotated, Literal, TypedDict

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

CATEGORIAS = ["saco", "camisa", "pantalon", "vestido", "falda", "blusa", "zapatos", "corbata"]
# Categoría como clave fija (igual que el evento): el Intérprete no puede devolver texto libre.
# Lo que la persona pide y no encaja en ninguna clave va a `prendas_no_disponibles` y se le avisa.
Categoria = Literal[tuple(CATEGORIAS)]
# Cómo se nombra cada categoría ante la persona (la clave va sin tilde).
NOMBRE_CATEGORIA = {"saco": "saco", "camisa": "camisa", "pantalon": "pantalón", "vestido": "vestido",
                    "falda": "falda", "blusa": "blusa", "zapatos": "zapatos", "corbata": "corbata"}
TALLES = ["XS", "S", "M", "L", "XL"]

# Eventos: clave fija -> cómo se nombra ante la persona. La clave coincide con el `evento:` del front matter
# de su guía (data/guias/<clave>.md), así la formalidad mínima se LEE por clave en vez de buscarse por parecido.
# "otro" no tiene guía: se recomienda igual, con advertencia.
EVENTOS = {
    "casamiento_dia": "un casamiento de día",
    "casamiento_noche": "un casamiento de noche",
    "cumpleanos": "un cumpleaños",
    "evento_corporativo": "un evento corporativo",
    "fiesta_casual": "una fiesta casual",
    "gala": "una gala",
    "graduacion": "una fiesta de graduación",
    "bautismo": "un bautismo",
    "otro": "tu evento",
}
Evento = Literal[tuple(EVENTOS)]


def nombre_evento(clave: str | None) -> str:
    return EVENTOS.get(clave or "", "tu evento")
# Temporadas de la ficha. Las neutras sirven para cualquier época del año (no se descartan por temporada).
TEMPORADAS = ["verano", "invierno", "media estación", "todo el año"]
TEMPORADAS_NEUTRAS = ("todo el año", "media estación")
# formalidad: 1 (muy informal) a 5 (etiqueta)

INTENCIONES = ["nueva_busqueda", "cambio_preferencia", "pedir_alternativa", "responde_pregunta", "fuera_de_tema"]


# --- Lo que sale del Intérprete (C) ---
class PrendaPropia(BaseModel):
    categoria: Categoria = Field(description="Clave de categoría de la prenda que la persona ya tiene")
    descripcion: str = Field(description="Descripción breve, ej: 'pantalón negro de vestir'")


class Preferencias(BaseModel):
    intencion: str = Field(
        default="nueva_busqueda",
        description="nueva_busqueda | cambio_preferencia | pedir_alternativa | responde_pregunta | fuera_de_tema",
    )
    evento: Evento | None = Field(
        default=None,
        description="Clave del evento; \"otro\" si no encaja en ninguna. Casamiento sin aclarar si es de día o de noche: null (se pregunta)",
    )
    momento: str | None = Field(default=None, description="dia | noche")
    temporada: str | None = Field(default=None, description="verano | invierno | otoño | primavera")
    talle: str | None = Field(default=None, description="XS | S | M | L | XL")
    presupuesto: int | None = Field(default=None, description="Máximo en pesos argentinos, número entero")
    prendas_propias: list[PrendaPropia] = Field(default_factory=list)
    prendas_buscadas: list[Categoria] = Field(
        default_factory=list,
        description="Claves de categoría que quiere comprar. Vacía si no lo dice y no hay de dónde deducirlo (se pregunta)",
    )
    prendas_no_disponibles: list[str] = Field(
        default_factory=list,
        description="Prendas que pide comprar y no encajan en ninguna categoría (cartera, sombrero...), tal como las nombra",
    )
    detalles: str | None = Field(default=None, description="preferencias extra: color, tela, estilo")


# --- Estado del grafo (C) ---
class Estado(TypedDict, total=False):
    mensajes: Annotated[list, add_messages]
    preferencias: dict
    busquedas: dict        # {categoria: {query, resultados, descartados, motivo, intentos}}
    guias_citadas: list    # [{fuente, seccion, texto}]
    verificados: dict      # {id: {precio, stock_talle, talles_con_stock, ...}}
    conjunto: list
    diagnostico: dict
    ids_mostrados: list
    ranking: dict          # {categoria: [{id, semantica, contexto, hibrido, viable, motivo}]}
    respuesta: str
    ui: dict               # payload estructurado para el frontend (ver docs/specs/05-api.md)


# =============================================================================================================
# Firmas entre partes. Son DOCUMENTACIÓN: el grafo importa las funciones reales de cada módulo, no estas.
# Verificadas contra el código y los datos reales (C10). Si una cambia, se actualiza acá y en
# docs/specs/02-contrato-datos.md, y se avisa al grupo.
# =============================================================================================================

# --- Lo que A le entrega a C ---------------------------------------------------------------------------------
# rag.py (Chroma). Nunca devuelve precio, stock ni talle: no están indexados.
def buscar_productos(query: str, categoria: str, excluir_ids: list[str] | None = None) -> list[dict]:
    """-> [{"id", "nombre", "score", "texto", "categoria", "formalidad", "color", "color_hex", "material",
            "temporada", "ocasiones"}]   score = 1 - distancia coseno"""
    raise NotImplementedError


def buscar_guia_estilo(query: str, evento: str | None = None) -> list[dict]:
    """-> [{"fuente", "seccion", "texto", "score", "formalidad_min", "evento"}]
    Con `evento`, busca solo dentro de la guía de esa clave (filtro exacto)."""
    raise NotImplementedError


# relevancia.py
def formalidad_minima(evento: str | None) -> int | None:
    """Formalidad mínima que declara la guía de la clave de evento. None si no hay guía (p. ej. "otro")."""
    raise NotImplementedError


def evaluar_categoria(categoria: str, query: str, prefs: dict, formalidad_min: int | None, guias: list[dict],
                      excluir_ids: list[str], candidatos_iniciales: list[dict] | None = None) -> dict:
    """Check Relevance (reglas duras + criterio blando) con Rewrite (hasta MAX_REINTENTOS).
    -> {"query", "resultados": [producto], "motivo", "intentos", "descartados": [{"id", "motivo"}], "todos": [producto]}
    resultados == [] => evidencia insuficiente para esa categoría."""
    raise NotImplementedError


# estilista.py (agente)
def ejecutar_estilista(prefs: dict, buscar: list[str], excluir_ids: list[str]) -> dict:
    """No recibe talle ni presupuesto (los usa solo B).
    -> {"guias": [guia], "candidatos": {categoria: {"query", "resultados": [producto]}}}"""
    raise NotImplementedError


# --- Lo que B le entrega a C ---------------------------------------------------------------------------------
# inventario.py (MongoDB). Única fuente de precio y stock.
def verificar_inventario(ids: list[str], talle: str) -> dict[str, dict]:
    """-> {id: {"nombre", "categoria", "precio", "stock_talle", "talles_con_stock"}}
    Los ids que no existen en Mongo se omiten."""
    raise NotImplementedError


def armar_conjuntos(verificados: dict, presupuesto: int, prendas_buscadas: list[str]) -> dict:
    """-> {"viable": bool,
           "conjuntos": [{"items": [id], "total", "puntaje"}],        # hasta 3, si es viable
           "diagnostico": {"restriccion", "categoria", "detalle", "falta", ...}}   # si no es viable
    Según `restriccion`:
      "presupuesto"   + "minimo" (lo que cuesta lo más barato), "mas_baratos"
      "stock"         + "otros_talles": [{"id", "nombre", "precio", "talles_con_stock"}]
      "sin_candidatos"  (sin claves extra)"""
    raise NotImplementedError


# negociador.py (agente)
def ids_aptos(formalidad_min: int | None, temporada: str | None) -> list[str]:
    """Ids del catálogo aptos por formalidad y temporada: el universo donde el Negociador busca alternativas."""
    raise NotImplementedError


def negociar(prefs: dict, diagnostico: dict, ids_candidatos: list[str], aptos: list[str]) -> tuple[str, set[str]]:
    """-> (texto para la persona, ids ofrecidos). El agente propone ids y talles; el código los verifica en Mongo
    y redacta el texto (montos incluidos). Hasta 2 opciones y siempre termina en pregunta."""
    raise NotImplementedError
