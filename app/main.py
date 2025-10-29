from fastapi import FastAPI
from app.api.routes import router
from app.db.session import engine, SessionLocal
from app.db.models import Base
from app.ml import embed
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path


app = FastAPI(title="Smart Metadata Explorer")
app.include_router(router, prefix="/api")

# CORS (if you keep UI on a different port)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # lock down as needed
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount / (serve the index.html UI)
ui_dir = Path(__file__).parent.parent / "ui"
app.mount("/", StaticFiles(directory=str(ui_dir), html=True), name="ui")
# Ensure tables exist on startup (SQLite demo)
Base.metadata.create_all(bind=engine)


@app.get("/")
async def root():
    return {"message": "Smart Metadata Explorer API"}

@app.on_event("startup")
def startup_embeddings():
    # Try to load from disk; if missing, build from DB
    db = SessionLocal()
    try:
        idx = embed.build_index_from_db(db)   # <— now exists
        embed.embed_index = idx
        print(f"Embedding index ready with {len(idx.docs)} docs.")
    finally:
        db.close()