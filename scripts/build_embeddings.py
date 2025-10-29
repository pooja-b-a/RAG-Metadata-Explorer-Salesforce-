from app.db.session import SessionLocal
from app.db.models import Apex, ValidationRule
from app.ml.embed import EmbedIndex
from app.ml import embed


# Build index from small, meaningful text "cards"
''' if __name__ == "__main__":
    db = SessionLocal()
    try:
        cards = []
        for a in db.query(Apex).limit(200).all():
            snippet = (a.body or "").splitlines()[:20]
            cards.append(f"Apex {a.kind} {a.name}:\n" + "\n".join(snippet))
        for vr in db.query(ValidationRule).limit(200).all():
            cards.append(f"VR {vr.object_api}.{vr.name}: {vr.formula}")
        idx = EmbedIndex()
        if cards:
            idx.add(cards)
            from app.ml import embed
            embed.embed_index = idx
            print(f"Indexed {len(cards)} cards.")
        else:
            print("No cards found. Did you ingest first?")
    finally:
        db.close() '''

if __name__ == "__main__":
    db = SessionLocal()
    try:
        idx = embed.build_index_from_db(db)
        print(f"Indexed {len(idx.docs)} cards. Saving to disk...")
        embed.embed_index = idx
    finally:
        db.close()