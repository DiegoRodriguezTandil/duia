"""RAG sobre Chroma (A): fichas de productos y guías de estilo.

Chroma dice qué sirve; Mongo dice qué se puede comprar.
Talle, stock y precio NUNCA se indexan acá.
"""
import re
from functools import lru_cache
from pathlib import Path

import chromadb

from . import config
from .contrato import EVENTOS
from .llm import embed

COL_PRODUCTOS = "productos"
COL_GUIAS = "guias"


@lru_cache(maxsize=1)
def _client():
    if config.CHROMA_HOST:
        return chromadb.HttpClient(host=config.CHROMA_HOST, port=config.CHROMA_PORT)
    Path(config.CHROMA_PATH).mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=config.CHROMA_PATH)


def coleccion(nombre: str, recrear: bool = False):
    """Colección con distancia coseno. Los embeddings los calculamos nosotros (llm.embed)."""
    c = _client()
    if recrear:
        try:
            c.delete_collection(nombre)
        except Exception:
            pass
    return c.get_or_create_collection(
        nombre, configuration={"hnsw": {"space": "cosine"}}, embedding_function=None
    )


# ----------------------------------------------------------------------------- consulta
def _meta_a_producto(id_: str, texto: str, meta: dict, dist: float) -> dict:
    return {
        "id": id_,
        "score": round(1.0 - float(dist), 4),   # coseno: 1 = idéntico
        "texto": texto,
        "nombre": meta.get("nombre", id_),
        "categoria": meta.get("categoria"),
        "formalidad": int(meta.get("formalidad", 3)),
        "color": meta.get("color", ""),
        "color_hex": meta.get("color_hex", "#999999"),
        "temporada": meta.get("temporada", "todo el año"),
        "material": meta.get("material", ""),
        "ocasiones": [o for o in meta.get("ocasiones", "").split(",") if o],
    }


def buscar_productos(query: str, categoria: str, excluir_ids: list[str] | None = None) -> list[dict]:
    """-> [{"id", "score", "texto", "categoria", "formalidad", "color", ...}] ordenado por score desc."""
    excluir = set(excluir_ids or [])
    col = coleccion(COL_PRODUCTOS)
    res = col.query(
        query_embeddings=embed([query]),
        n_results=config.K_PRODUCTOS + len(excluir),
        where={"categoria": categoria},
        include=["documents", "metadatas", "distances"],
    )
    out = []
    for id_, doc, meta, dist in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]):
        if id_ in excluir:
            continue
        out.append(_meta_a_producto(id_, doc, meta, dist))
    return out[: config.K_PRODUCTOS]


def buscar_guia_estilo(query: str, evento: str | None = None) -> list[dict]:
    """-> [{"fuente", "seccion", "texto", "score", "formalidad_min", "evento"}]

    Con `evento`, busca solo dentro de la guía de ese evento (filtro exacto por clave).
    """
    col = coleccion(COL_GUIAS)
    res = col.query(
        query_embeddings=embed([query]),
        n_results=config.K_GUIAS,
        where={"evento": evento} if evento else None,
        include=["documents", "metadatas", "distances"],
    )
    return [
        {
            "fuente": m["fuente"],
            "seccion": m["seccion"],
            "texto": doc,
            "score": round(1.0 - float(d), 4),
            "formalidad_min": int(m.get("formalidad_min", 1)),
            "evento": m.get("evento", ""),
        }
        for doc, m, d in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]


@lru_cache(maxsize=1)
def formalidad_por_evento() -> dict[str, int]:
    """{evento: formalidad_min} leído del front matter de cada guía. Es un dato objetivo: se lee, no se busca."""
    out = {}
    for f in sorted((config.DATA_DIR / "guias").glob("*.md")):
        chunks = parsear_guia(f)
        if chunks:
            out[chunks[0]["meta"]["evento"]] = chunks[0]["meta"]["formalidad_min"]
    return out


# ----------------------------------------------------------------------------- indexación
def parsear_guia(path: Path) -> list[dict]:
    """Un chunk por sección (## ...). El front matter declara evento y formalidad_min."""
    raw = path.read_text(encoding="utf-8")
    fm = {}
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    body = raw
    if m:
        for linea in m.group(1).splitlines():
            if ":" in linea:
                k, v = linea.split(":", 1)
                fm[k.strip()] = v.strip()
        body = m.group(2)
    titulo = re.search(r"^# (.+)$", body, re.M)
    titulo = titulo.group(1).strip() if titulo else path.stem
    chunks = []
    for sec in re.split(r"^## ", body, flags=re.M)[1:]:
        nombre, _, cuerpo = sec.partition("\n")
        chunks.append(
            {
                "id": f"{path.stem}#{nombre.strip().lower().replace(' ', '_')}",
                "texto": f"{titulo} — {nombre.strip()}. {cuerpo.strip()}",
                "meta": {
                    "fuente": path.stem,
                    "seccion": nombre.strip(),
                    "evento": fm.get("evento", path.stem),
                    "formalidad_min": int(fm.get("formalidad_min", 1)),
                },
            }
        )
    return chunks


def indexar_productos(productos: list[dict]) -> int:
    col = coleccion(COL_PRODUCTOS, recrear=True)
    docs = [p["descripcion"] for p in productos]
    metas = []
    for p in productos:
        md = p["metadata"]
        metas.append(
            {
                "id": p["id"],
                "nombre": p["nombre"],
                "categoria": p["categoria"],
                "color": md["color"],
                "color_hex": md.get("color_hex", "#999999"),
                "formalidad": int(md["formalidad"]),
                "temporada": md["temporada"],
                "material": md["material"],
                "ocasiones": ",".join(md["ocasiones"]),  # Chroma no admite listas en metadata
            }
        )
    col.add(ids=[p["id"] for p in productos], documents=docs, metadatas=metas, embeddings=embed(docs))
    return len(productos)


def indexar_guias(directorio: Path) -> int:
    col = coleccion(COL_GUIAS, recrear=True)
    chunks = [c for f in sorted(directorio.glob("*.md")) for c in parsear_guia(f)]
    invalidos = {c["meta"]["evento"] for c in chunks} - set(EVENTOS) - {"general"}
    if invalidos:
        raise ValueError(f"Guías con evento fuera de las claves fijas {EVENTOS}: {sorted(invalidos)}")
    col.add(
        ids=[c["id"] for c in chunks],
        documents=[c["texto"] for c in chunks],
        metadatas=[c["meta"] for c in chunks],
        embeddings=embed([c["texto"] for c in chunks]),
    )
    return len(chunks)


def conteos() -> dict:
    return {COL_PRODUCTOS: coleccion(COL_PRODUCTOS).count(), COL_GUIAS: coleccion(COL_GUIAS).count()}
