#!/usr/bin/env python3
"""
Safe ingestion script that prevents duplicates and can be run multiple times.
This script uses the updated ingestion methods with duplicate prevention.
"""

from app.db.session import SessionLocal, engine
from app.db.models import Base
from app.ingest.objects_fields import ingest_objects_and_fields
from app.ingest.apex import ingest_apex
from app.ingest.flows_vr import ingest_flows_and_vr
from app.parse.refs import scan_apex_refs
from sqlalchemy import text

def safe_ingest():
    """Run ingestion with duplicate prevention."""
    print("Starting safe ingestion (duplicate prevention enabled)...")
    
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    
    try:
        print("1. Ingesting objects and fields...")
        ingest_objects_and_fields()
        
        print("2. Ingesting Apex classes and triggers...")
        ingest_apex()
        
        print("3. Ingesting flows and validation rules...")
        ingest_flows_and_vr()
        
        print("4. Building reference relationships...")
        db = SessionLocal()
        try:
            scan_apex_refs(db)
        finally:
            db.close()
        
        print("Safe ingestion completed successfully!")
        
        # Show final counts
        db = SessionLocal()
        try:
            print("\nFinal record counts:")
            for table in ['objects', 'fields', 'apex', 'flows', 'validation_rules', 'references', 'field_usage']:
                result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.scalar()
                print(f"  {table}: {count}")
        finally:
            db.close()
            
    except Exception as e:
        print(f"Error during ingestion: {e}")
        raise

if __name__ == "__main__":
    safe_ingest()
