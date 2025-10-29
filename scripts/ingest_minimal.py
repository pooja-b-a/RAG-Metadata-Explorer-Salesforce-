from app.db.session import SessionLocal, engine
from app.db.models import Base

Base.metadata.create_all(bind=engine)

from app.ingest.objects_fields import ingest_objects_and_fields
from app.ingest.apex import ingest_apex
from app.ingest.flows_vr import ingest_flows_and_vr
from app.parse.refs import scan_apex_refs


if __name__ == "__main__":
# 1) Pull Objects/Fields, 2) Pull Apex + Flows/VR, 3) Build references
    ingest_objects_and_fields()
    ingest_apex()
    ingest_flows_and_vr()
    db = SessionLocal()
    try:
        scan_apex_refs(db)
    finally:
        db.close()
    print("Ingestion complete.")