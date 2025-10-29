from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
from typing import List, Tuple, Optional


class EmbedIndex:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)
        self.dim = self.model.get_sentence_embedding_dimension()
        self.index = faiss.IndexFlatIP(self.dim)
        self.docs: List[str] = []


    def add(self, texts: List[str]):
        vecs = self.model.encode(texts, normalize_embeddings=True)
        self.index.add(np.asarray(vecs, dtype=np.float32))
        self.docs.extend(texts)


    def search(self, q: str, k: int = 5) -> List[Tuple[str, float]]:
        qv = self.model.encode([q], normalize_embeddings=True).astype(np.float32)
        D, I = self.index.search(qv, k)
        return [(self.docs[i], float(D[0][j])) for j, i in enumerate(I[0]) if i != -1]


# Singleton for app runtime (simple demo only) # Global in-memory index (set on startup)
embed_index: EmbedIndex | None = None

# ---------- Build from DB ----------
def build_index_from_db(db) -> EmbedIndex:
    """Create small 'cards' from Apex + ValidationRules and return a ready index."""
    from app.db.models import Apex, ValidationRule  # local import to avoid cycles
    cards: List[str] = []

    # Apex code cards (first ~30 lines per file for demo)
    for a in db.query(Apex).limit(1000).all():
        snippet = (a.body or "").splitlines()
        cards.append(f"Apex {a.kind} {a.name}:\n" + "\n".join(snippet[:30]))

    # Validation rule cards (object + name + formula)
    for vr in db.query(ValidationRule).limit(2000).all():
        cards.append(f"VR {vr.object_api}.{vr.name}: {vr.formula or ''}")

    idx = EmbedIndex()
    if cards:
        idx.add(cards)
    return idx