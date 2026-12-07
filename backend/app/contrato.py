"""Contrato entre partes (los 3). Esquemas, estado y firmas acordadas.

Si cambia algo acá, se avisa al grupo: A (rag.py), B (inventario.py) y C (grafo) dependen de estas firmas.
"""
from typing import Annotated, Literal, TypedDict, get_args

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

CATEGORIAS = ["saco", "camisa", "pantalon", "vestido", "falda", "blusa", "zapatos", "corbata"]
TALLES = ["XS", "S", "M", "L", "XL"]
# Temporadas de la ficha. Las neutras sirven para cualquier época del año (no se descartan por temporada).
TEMPORADAS = ["verano", "invierno", "media estación", "todo el año"]
TEMPORADAS_NEUTRAS = ("todo el año", "media estación")
# formalidad: 1 (muy informal) a 5 (etiqueta)

# Eventos: claves fijas (la guía de data/guias/ define una por clave, salvo "otro"). Ver docs/specs/02-contrato-datos.md.
Evento = Literal["casamiento_dia", "casamiento_noche", "cumpleanos", "evento_corporativo",
                 "fiesta_casual", "gala", "graduacion", "bautismo", "otro"]
EVENTOS = list(get_args(Evento))

INTENCIONES = ["nueva_busqueda", "cambio_preferencia", "pedir_alternativa", "responde_pregunta", "fuera_de_tema"]


# --- Lo que sale del Intérprete (C) ---
class PrendaPropia(BaseModel):
    categoria: str = Field(description=f"Una de: {', '.join(CATEGORIAS)}")
    descripcion: str = Field(description="Descripción breve, ej: 'pantalón negro de vestir'")


class Preferencias(BaseModel):
    intencion: str = Field(
        default="nueva_busqueda",
        description="nueva_busqueda | cambio_preferencia | pedir_alternativa | responde_pregunta | fuera_de_tema",
    )
    evento: Evento | None = Field(default=None, description="clave del tipo de evento; \"otro\" si no encaja en ninguna")
    momento: str | None = Field(default=None, description="dia | noche")
    temporada: str | None = Field(default=None, description="verano | invierno | otoño | primavera")
    talle: str | None = Field(default=None, description="XS | S | M | L | XL")
    presupuesto: int | None = Field(default=None, description="Máximo en pesos argentinos, número entero")
    prendas_propias: list[PrendaPropia] = Field(default_factory=list)
    prendas_buscadas: list[str] = Field(default_factory=list, description="categorías que quiere comprar")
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
