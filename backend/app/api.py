"""API FastAPI (C): interfaz de la cátedra. Documentación interactiva en /docs."""
import logging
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


@app.get("/api/catalogo", tags=["catálogo"])
def catalogo(categoria: str | None = None, talle: str | None = None):
    """Consulta directa a MongoDB (útil para la defensa y para verificar a mano lo que recomienda el asistente)."""
    if categoria and categoria not in CATEGORIAS:
        raise HTTPException(422, f"categoria debe ser una de {CATEGORIAS}")
    if talle and talle not in TALLES:
        raise HTTPException(422, f"talle debe ser uno de {TALLES}")
    filtro: dict = {}
    if categoria:
        filtro["categoria"] = categoria
    if talle:
        filtro[f"stock.{talle}"] = {"$gt": 0}
    return [{"id": d["_id"], "nombre": d["nombre"], "categoria": d["categoria"], "precio": d["precio"], "stock": d["stock"]}
            for d in inventario.productos().find(filtro).sort([("categoria", 1), ("precio", 1)])]


@app.get("/api/productos/{id_producto}", tags=["catálogo"])
def producto(id_producto: str):
    p = inventario.consultar_producto(id_producto)
    if not p:
        raise HTTPException(404, "Producto inexistente")
    return p
