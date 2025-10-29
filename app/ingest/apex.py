from app.sf.client import SFClient
from app.db.session import SessionLocal
from app.db.models import Apex
from sqlalchemy import select


TABLES = ("ApexClass", "ApexTrigger")


def ingest_apex():
    sf = SFClient(); db = SessionLocal()
    try:
        for tbl in TABLES:
            q = f"SELECT Id, Name, Body FROM {tbl} LIMIT 5000"
            for r in sf.tooling(q).get("records", []):
                name = r["Name"]
                kind = "Class" if tbl == "ApexClass" else "Trigger"
                
                # Check if record already exists
                existing = db.execute(
                    select(Apex).where(Apex.name == name, Apex.kind == kind)
                ).scalar_one_or_none()
                
                if not existing:
                    db.add(Apex(name=name, kind=kind, body=r.get("Body", "")))
                else:
                    # Update existing record with latest body content
                    existing.body = r.get("Body", "")
        db.commit()
    finally:
        db.close()