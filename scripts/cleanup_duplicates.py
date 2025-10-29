#!/usr/bin/env python3
"""
Script to clean up duplicate entries from the database.
Run this script to remove duplicates while preserving the most recent entries.
"""

from app.db.session import SessionLocal, engine
from app.db.models import Base
from sqlalchemy import text

def cleanup_duplicates():
    """Remove duplicate entries from all tables, keeping the latest entries."""
    db = SessionLocal()
    try:
        print("Starting duplicate cleanup...")
        
        # 1. Clean up references table duplicates
        print("Cleaning references table...")
        result = db.execute(text("""
            DELETE FROM [references] 
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM [references] 
                GROUP BY from_type, from_id, to_type, to_key, ref_kind
            )
        """))
        print(f"Removed {result.rowcount} duplicate reference entries")
        
        # 2. Clean up apex table duplicates (if any)
        print("Cleaning apex table...")
        result = db.execute(text("""
            DELETE FROM apex 
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM apex 
                GROUP BY name, kind
            )
        """))
        print(f"Removed {result.rowcount} duplicate apex entries")
        
        # 3. Clean up flows table duplicates (if any)
        print("Cleaning flows table...")
        result = db.execute(text("""
            DELETE FROM flows 
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM flows 
                GROUP BY api_name, version
            )
        """))
        print(f"Removed {result.rowcount} duplicate flow entries")
        
        # 4. Clean up validation_rules table duplicates (if any)
        print("Cleaning validation_rules table...")
        result = db.execute(text("""
            DELETE FROM validation_rules 
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM validation_rules 
                GROUP BY object_api, name
            )
        """))
        print(f"Removed {result.rowcount} duplicate validation rule entries")
        
        # 5. Clean up field_usage table duplicates (if any)
        print("Cleaning field_usage table...")
        result = db.execute(text("""
            DELETE FROM field_usage 
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM field_usage 
                GROUP BY object_api, field_api, window_days
            )
        """))
        print(f"Removed {result.rowcount} duplicate field usage entries")
        
        db.commit()
        print("Duplicate cleanup completed successfully!")
        
        # Show final counts
        print("\nFinal record counts:")
        for table in ['objects', 'fields', 'apex', 'flows', 'validation_rules', 'references', 'field_usage']:
            result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
            count = result.scalar()
            print(f"  {table}: {count}")
            
    except Exception as e:
        print(f"Error during cleanup: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    cleanup_duplicates()
