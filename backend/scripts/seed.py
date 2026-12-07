"""Carga inicial completa (MongoDB + Chroma). Lo corre el servicio `seed` de docker-compose."""
import time

from scripts import cargar_mongo, indexar_chroma


def esperar(fn, nombre: str, intentos: int = 30):
    for i in range(intentos):
        try:
            return fn()
        except Exception as e:  # el servicio puede estar arrancando
            print(f"[{nombre}] esperando ({i + 1}/{intentos}): {type(e).__name__}")
            time.sleep(2)
    raise SystemExit(f"{nombre} no respondió")


if __name__ == "__main__":
    esperar(cargar_mongo.main, "mongodb")
    esperar(indexar_chroma.main, "chroma")
    print("Seed OK")
