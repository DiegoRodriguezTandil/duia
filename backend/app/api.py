"""API FastAPI (C): interfaz de la cátedra. Documentación interactiva en /docs."""
import logging
import unicodedata
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import config, inventario, rag
from .contrato import CATEGORIAS, TALLES

log = logging.getLogger("hilvan")
app = FastAPI(title="Hilván · Asistente de vestuario", version="0.1.0",
              description="TP6 Módulo 6 · Tema 2. Workflow agéntico (LangGraph) con RAG (Chroma), inventario (MongoDB) y LLM (Groq).")
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


class ChatIn(BaseModel):
    mensaje: str = Field(min_length=1, max_length=1000, examples=["Tengo un casamiento de noche en enero. Busco un saco para mi pantalón negro. Talle M, hasta $280.000"])
    session_id: str | None = Field(default=None, description="Si se omite se crea una conversación nueva")


@app.get("/api/health", tags=["sistema"])
def health():
    estado = {"groq_api_key": bool(config.GROQ_API_KEY), "modelo": config.GROQ_MODEL}
    try:
        inventario.cliente().admin.command("ping")
        estado["mongodb"] = {"ok": True, "productos": inventario.productos().count_documents({})}
    except Exception as e:
        estado["mongodb"] = {"ok": False, "error": str(e)[:120]}
    try:
        estado["chroma"] = {"ok": True, **rag.conteos()}
    except Exception as e:
        estado["chroma"] = {"ok": False, "error": str(e)[:120]}
    estado["ok"] = estado["mongodb"]["ok"] and estado["chroma"]["ok"] and estado["groq_api_key"]
    return estado


@app.post("/api/chat", tags=["conversación"])
def chat(body: ChatIn):
    """Un turno de conversación. Devuelve el texto y el payload estructurado que dibuja el frontend."""
    from .grafo import conversar

    sid = body.session_id or uuid4().hex
    try:
        st = conversar(sid, body.mensaje)
    except Exception as e:
        log.exception("error en el turno")
        raise HTTPException(status_code=503, detail=f"No pude procesar el mensaje: {type(e).__name__}: {str(e)[:200]}") from e
    return {"session_id": sid, "respuesta": st["respuesta"], **st["ui"]}


@app.get("/api/sesiones/{session_id}", tags=["conversación"])
def sesion(session_id: str):
    """Recupera una conversación guardada en MongoDB (checkpointer)."""
    from .grafo import grafo

    snap = grafo().get_state({"configurable": {"thread_id": session_id}})
    v = snap.values
    if not v:
        raise HTTPException(404, "Sesión inexistente")
    return {"session_id": session_id,
            "mensajes": [{"rol": "usuario" if m.type == "human" else "asistente", "texto": m.content} for m in v.get("mensajes", [])],
            "preferencias": v.get("preferencias", {}), "ui": v.get("ui"), "respuesta": v.get("respuesta", "")}


@app.delete("/api/sesiones/{session_id}", tags=["conversación"])
def borrar_sesion(session_id: str):
    d = inventario.db()
    n = d["conversaciones"].delete_many({"thread_id": session_id}).deleted_count
    d["conversaciones_writes"].delete_many({"thread_id": session_id})
    return {"borrados": n}


def _sin_tildes(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _metadata_chroma() -> dict:
    """Metadata semántica de cada ficha (color, formalidad, temporada). Solo para mostrar: no decide nada."""
    try:
        r = rag.coleccion(rag.COL_PRODUCTOS).get(include=["metadatas"])
        return dict(zip(r["ids"], r["metadatas"], strict=True))
    except Exception:
        return {}


@app.get("/api/catalogo", tags=["catálogo"])
def catalogo(categoria: str | None = None, talle: str | None = None, con_stock: bool = False,
             precio_max: int | None = None, q: str | None = None):
    """Catálogo con stock por talle (MongoDB) + color, formalidad y temporada (Chroma).

    `talle`: solo productos con stock en ese talle · `con_stock`: con stock en algún talle · `q`: texto en id o nombre.
    """
    if categoria and categoria not in CATEGORIAS:
        raise HTTPException(422, f"categoria debe ser una de {CATEGORIAS}")
    if talle and talle not in TALLES:
        raise HTTPException(422, f"talle debe ser uno de {TALLES}")
    items = inventario.listar_catalogo(categoria, talle, con_stock, precio_max)
    if q:
        n = _sin_tildes(q.strip())
        items = [i for i in items if n in _sin_tildes(i["id"] + " " + i["nombre"])]
    meta = _metadata_chroma()
    for i in items:
        m = meta.get(i["id"], {})
        i["color"], i["color_hex"] = m.get("color"), m.get("color_hex")
        i["formalidad"], i["temporada"], i["material"] = m.get("formalidad"), m.get("temporada"), m.get("material")
    return items


class StockIn(BaseModel):
    talle: Literal["XS", "S", "M", "L", "XL"]
    cantidad: int = Field(ge=0, le=999)


@app.put("/api/productos/{id_producto}/stock", tags=["catálogo"])
def editar_stock(id_producto: str, body: StockIn):
    """Fija el stock de un talle para armar escenarios de prueba (p. ej. dejar un saco agotado). `make seed` lo restablece."""
    if not config.PERMITIR_EDITAR_STOCK:
        raise HTTPException(403, "La edición de stock está deshabilitada (PERMITIR_EDITAR_STOCK=0)")
    p = inventario.ajustar_stock(id_producto, body.talle, body.cantidad)
    if not p:
        raise HTTPException(404, "Producto inexistente")
    return p


class ConjuntoIn(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=10, examples=[["SAC-002", "CAM-001"]])
    talle: Literal["XS", "S", "M", "L", "XL"]
    presupuesto: int | None = Field(default=None, ge=0)


@app.post("/api/conjuntos/verificar", tags=["catálogo"])
def verificar_conjunto(body: ConjuntoIn):
    """Probador: verifica talle, stock y total de un conjunto armado a mano, con la misma fuente que el asistente.

    Sirve para contrastar a mano lo que recomienda el chat.
    """
    return inventario.verificar_conjunto(body.ids, body.talle, body.presupuesto)


@app.get("/api/productos/{id_producto}", tags=["catálogo"])
def producto(id_producto: str):
    p = inventario.consultar_producto(id_producto)
    if not p:
        raise HTTPException(404, "Producto inexistente")
    return p
