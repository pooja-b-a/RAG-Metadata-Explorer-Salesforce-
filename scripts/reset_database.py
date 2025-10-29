#!/usr/bin/env python3
"""
Script to completely reset the database and re-ingest clean data.
WARNING: This will delete ALL existing data!
"""

from app.db.session import SessionLocal, engine
from app.db.models import Base
from app.ingest.objects_fields import ingest_objects_and_fields
from app.ingest.apex import ingest_apex
from app.ingest.flows_vr import ingest_flows_and_vr
from app.parse.refs import scan_all_refs

def reset_database():
    """Drop all tables and recreate with clean data."""
    print("WARNING: This will delete ALL existing data!")
    response = input("Are you sure you want to continue? (yes/no): ")
    
    if response.lower() != 'yes':
        print("Operation cancelled.")
        return
    
    print("Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    
    print("Creating fresh tables...")
    Base.metadata.create_all(bind=engine)
    
    print("Re-ingesting data...")
    ingest_objects_and_fields()
    ingest_apex()
    ingest_flows_and_vr()
    
    db = SessionLocal()
    try:
        scan_all_refs(db)
    finally:
        db.close()
    
    print("Database reset and re-ingestion completed!")

if __name__ == "__main__":
    reset_database()
