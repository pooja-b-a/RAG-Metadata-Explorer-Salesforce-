#!/usr/bin/env python3
"""
Simple test script to verify your setup works
Run this to test each component individually
"""

import sys
import os

def test_imports():
    """Test if all required packages can be imported"""
    print("🔍 Testing imports...")
    
    try:
        import fastapi
        print("✅ FastAPI imported successfully")
    except ImportError as e:
        print(f"❌ FastAPI import failed: {e}")
        return False
    
    try:
        import jwt
        print("✅ JWT imported successfully")
    except ImportError as e:
        print(f"❌ JWT import failed: {e}")
        return False
    
    try:
        import cryptography
        print("✅ Cryptography imported successfully")
    except ImportError as e:
        print(f"❌ Cryptography import failed: {e}")
        return False
    
    try:
        import httpx
        print("✅ HTTPX imported successfully")
    except ImportError as e:
        print(f"❌ HTTPX import failed: {e}")
        return False
    
    try:
        import sentence_transformers
        print("✅ Sentence Transformers imported successfully")
    except ImportError as e:
        print(f"❌ Sentence Transformers import failed: {e}")
        return False
    
    try:
        import faiss
        print("✅ FAISS imported successfully")
    except ImportError as e:
        print(f"❌ FAISS import failed: {e}")
        return False
    
    return True

def test_config():
    """Test if configuration can be loaded"""
    print("\n🔍 Testing configuration...")
    
    try:
        from app.core.config import settings
        print("✅ Configuration loaded successfully")
        print(f"   SF Domain: {settings.SF_DOMAIN}")
        print(f"   SF Username: {settings.SF_USERNAME}")
        print(f"   Private Key Path: {settings.SF_PRIVATE_KEY_PATH}")
        return True
    except Exception as e:
        print(f"❌ Configuration failed: {e}")
        return False

def test_private_key():
    """Test if private key file exists and is readable"""
    print("\n🔍 Testing private key...")
    
    try:
        from app.core.config import settings
        key_path = settings.SF_PRIVATE_KEY_PATH
        
        if os.path.exists(key_path):
            with open(key_path, 'r') as f:
                key_content = f.read()
                if "-----BEGIN PRIVATE KEY-----" in key_content:
                    print("✅ Private key file exists and contains valid key")
                    return True
                else:
                    print("❌ Private key file exists but doesn't contain valid key")
                    return False
        else:
            print(f"❌ Private key file not found at: {key_path}")
            return False
    except Exception as e:
        print(f"❌ Private key test failed: {e}")
        return False

def test_salesforce_client():
    """Test if Salesforce client can be created"""
    print("\n🔍 Testing Salesforce client...")
    
    try:
        from app.sf.client import SFClient
        print("✅ SFClient class imported successfully")
        
        # Don't actually connect, just test the class
        client = SFClient.__new__(SFClient)
        print("✅ SFClient instance created successfully")
        return True
    except Exception as e:
        print(f"❌ Salesforce client test failed: {e}")
        return False

def test_database():
    """Test if database can be connected"""
    print("\n🔍 Testing database...")
    
    try:
        from app.db.session import engine
        from app.db.models import Base
        
        # Test if we can create tables
        Base.metadata.create_all(bind=engine)
        print("✅ Database connection and table creation successful")
        return True
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_embeddings():
    """Test if embedding functionality works"""
    print("\n🔍 Testing embeddings...")
    
    try:
        from app.ml.embed import EmbedIndex, build_index_from_db
        
        # Test EmbedIndex class
        idx = EmbedIndex()
        print("✅ EmbedIndex class works")
        
        # Test adding documents
        test_texts = ["Hello world", "Test document", "Another test"]
        idx.add(test_texts)
        print("✅ Adding documents works")
        
        # Test search
        results = idx.search("Hello", k=2)
        print(f"✅ Search works, found {len(results)} results")
        
        return True
    except Exception as e:
        print(f"❌ Embeddings test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Starting fresh setup test...\n")
    
    tests = [
        test_imports,
        test_config,
        test_private_key,
        test_salesforce_client,
        test_database,
        test_embeddings
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Your setup is ready.")
        print("\nNext steps:")
        print("1. Run: source .venv/bin/activate")
        print("2. Run: uvicorn app.main:app --reload")
    else:
        print("⚠️  Some tests failed. Let's fix them before running the full app.")
        print("\nFailed tests indicate what needs to be fixed.")

if __name__ == "__main__":
    main()
