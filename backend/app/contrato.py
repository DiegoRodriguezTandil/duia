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


# --- Lo que A le entrega a C (rag.py) ---
def buscar_productos(query: str, categoria: str, excluir_ids: list[str]) -> list[dict]:
    """-> [{"id", "score", "texto", "categoria", "formalidad", "color"}]"""
    raise NotImplementedError


def buscar_guia_estilo(query: str) -> list[dict]:
    """-> [{"fuente", "seccion", "texto", "score", "formalidad_min"}]"""
    raise NotImplementedError


# --- Lo que B le entrega a C (inventario.py) ---
def verificar_inventario(ids: list[str], talle: str) -> dict[str, dict]:
    """-> {id: {"nombre", "categoria", "precio", "stock_talle", "talles_con_stock"}}"""
    raise NotImplementedError


def armar_conjuntos(verificados: dict, presupuesto: int, prendas_buscadas: list[str]) -> dict:
    """-> {"viable": bool, "conjuntos": [...], "diagnostico": {"restriccion", "falta", ...}}"""
    raise NotImplementedError
