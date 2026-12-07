"""(A) Calibra el umbral de score y mide la recuperación: Recall@k y MRR sobre consultas etiquetadas a mano.

Uso: python -m scripts.calibrar_umbral
Las etiquetas ("relevantes") son un juicio manual sobre data/productos.json.
"""
from app import rag

# (query, categoria, ids relevantes)
ETIQUETAS = [
    ("saco oscuro y liviano para casamiento de noche en verano", "saco", {"SAC-001", "SAC-002", "SAC-004", "SAC-005"}),
    ("saco elegante de lino azul para evento formal", "saco", {"SAC-001", "SAC-002"}),
    ("saco abrigado de terciopelo para gala de invierno", "saco", {"SAC-007", "SAC-010"}),
    ("camisa blanca clásica para usar bajo un saco oscuro", "camisa", {"CAM-001", "CAM-002"}),
    ("zapatos negros de cuero formales", "zapatos", {"ZAP-001", "ZAP-005"}),
    ("vestido largo elegante para gala", "vestido", {"VES-001", "VES-004"}),
    ("vestido liviano para casamiento de noche en verano", "vestido", {"VES-005", "VES-002"}),
    ("pantalón informal de verano", "pantalon", {"PAN-003"}),
    ("corbata o moño de etiqueta", "corbata", {"COR-002", "COR-001"}),
    ("blusa de seda para cena elegante", "blusa", {"BLU-001"}),
]


def main():
    resultados = [(rag.buscar_productos(q, c, []), rel) for q, c, rel in ETIQUETAS]
    for k in (1, 3, 5):
        recall = sum(len({r["id"] for r in res[:k]} & rel) / len(rel) for res, rel in resultados) / len(resultados)
        print(f"Recall@{k}: {recall:.2f}")
    mrr = 0.0
    for res, rel in resultados:
        mrr += next((1 / (i + 1) for i, r in enumerate(res) if r["id"] in rel), 0.0)
    print(f"MRR: {mrr / len(resultados):.2f}")
    print("\nScores de relevantes vs no relevantes (para elegir UMBRAL_SCORE):")
    rel_s = [r["score"] for res, rel in resultados for r in res if r["id"] in rel]
    no_s = [r["score"] for res, rel in resultados for r in res if r["id"] not in rel]
    print(f"  relevantes     min={min(rel_s):.2f}  media={sum(rel_s)/len(rel_s):.2f}")
    print(f"  no relevantes  max={max(no_s):.2f}  media={sum(no_s)/len(no_s):.2f}")
    for u in (0.15, 0.20, 0.25, 0.30, 0.35, 0.40):
        tp = sum(s >= u for s in rel_s)
        fp = sum(s >= u for s in no_s)
        print(f"  umbral {u:.2f}: relevantes que pasan {tp}/{len(rel_s)} · no relevantes que pasan {fp}/{len(no_s)}")


if __name__ == "__main__":
    main()
