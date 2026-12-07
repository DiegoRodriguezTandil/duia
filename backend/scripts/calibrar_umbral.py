"""(A) Calibra el umbral de score y mide la recuperación: Recall@k y MRR sobre consultas etiquetadas a mano.

Uso: python -m scripts.calibrar_umbral
Las etiquetas ("relevantes") son un juicio manual sobre data/productos.json.
"""
from app import rag

# (query, categoria, ids relevantes)
ETIQUETAS = [
    ("saco oscuro y elegante para casamiento de noche", "saco", {"SAC-007", "SAC-008", "SAC-009", "SAC-010"}),
    ("blazer de lino para un cumpleaños de verano", "saco", {"SAC-003", "SAC-002"}),
    ("saco abrigado de terciopelo para gala de invierno", "saco", {"SAC-008", "SAC-010"}),
    ("camisa blanca clásica para usar bajo un saco", "camisa", {"CAM-005", "CAM-009", "CAM-010", "CAM-003"}),
    ("zapatos negros de cuero formales", "zapatos", {"ZAP-007", "ZAP-009"}),
    ("vestido largo elegante para gala", "vestido", {"VES-009", "VES-010", "VES-007"}),
    ("vestido liviano para casamiento de día en verano", "vestido", {"VES-005", "VES-004"}),
    ("pantalón cómodo e informal para una fiesta casual", "pantalon", {"PAN-001", "PAN-002"}),
    ("corbata de seda para casamiento de noche", "corbata", {"COR-007", "COR-008", "COR-009"}),
    ("falda larga elegante para una gala", "falda", {"FAL-009", "FAL-010", "FAL-007"}),
    ("moño de etiqueta para smoking", "corbata", {"COR-009", "COR-010"}),
    ("blusa de seda elegante para una gala", "blusa", {"BLU-009", "BLU-010"}),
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
