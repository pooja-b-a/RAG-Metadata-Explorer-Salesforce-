from app.sf.client import SFClient
from app.db.session import SessionLocal
from app.db.models import SFObject, Field, Base
from sqlalchemy import select
from sqlalchemy.orm import Session


DEFAULT_OBJECTS = ["Account","Contact","Opportunity","Case"]


def ingest_objects(sf: SFClient, db: Session):
    # Pull only common, queryable objects
    for obj in DEFAULT_OBJECTS:
        # Minimal describe via Tooling EntityDefinition
        q = ("SELECT QualifiedApiName, Label, IsCustomizable, DurableId "
            f"FROM EntityDefinition WHERE QualifiedApiName = '{obj}'")
        res = sf.tooling(q)["records"]
        if not res: continue
        r = res[0]
        row = db.execute(select(SFObject).where(SFObject.api_name==obj)).scalar_one_or_none()
        if not row:
            db.add(SFObject(api_name=obj, label=r.get("Label",""), is_custom=False))
    db.commit()


def ingest_fields_for(sf: SFClient, db: Session, object_api: str):
    q = ("SELECT QualifiedApiName, DataType, Label, EntityDefinition.QualifiedApiName "
        f"FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName = '{object_api}'")
    data = sf.tooling(q)
    for r in data.get("records", []):
        field_api = r["QualifiedApiName"]
        row = db.execute(select(Field).where(Field.object_api==object_api, Field.field_api==field_api)).scalar_one_or_none()
        if not row:
            db.add(Field(object_api=object_api, field_api=field_api, label=r.get("Label",""),
                    data_type=r.get("DataType",""), is_custom=field_api.endswith("__c"), helptext=""))
    db.commit()


def ingest_objects_and_fields():
    sf = SFClient(); db = SessionLocal()
    try:
        ingest_objects(sf, db)
        for obj in DEFAULT_OBJECTS:
            ingest_fields_for(sf, db, obj)
    finally:
        db.close()