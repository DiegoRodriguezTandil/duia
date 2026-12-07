"""Configuración (C). Lee el .env; nada de credenciales en el código."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # en Docker las variables ya vienen del entorno

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR.parent / "data"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "openai/gpt-oss-20b")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "outfits_tp")

# Chroma: si CHROMA_HOST está definido se usa el servidor (Docker); si no, modo persistente local.
CHROMA_HOST = os.getenv("CHROMA_HOST", "")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
CHROMA_PATH = os.getenv("CHROMA_PATH", str(DATA_DIR / "chroma"))

# Umbrales y parámetros de recuperación (calibrar con scripts/calibrar_umbral.py)
K_PRODUCTOS = int(os.getenv("K_PRODUCTOS", "6"))
K_GUIAS = int(os.getenv("K_GUIAS", "3"))
UMBRAL_SCORE = float(os.getenv("UMBRAL_SCORE", "0.25"))   # score = 1 - distancia coseno
UMBRAL_GUIA = float(os.getenv("UMBRAL_GUIA", "0.30"))
MAX_REINTENTOS = int(os.getenv("MAX_REINTENTOS", "2"))
MAX_OPCIONES = 2  # el Negociador propone hasta 2 opciones

# Permite editar el stock desde la UI/API para armar escenarios de prueba (make seed lo restablece).
PERMITIR_EDITAR_STOCK = os.getenv("PERMITIR_EDITAR_STOCK", "1") == "1"

CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")]
