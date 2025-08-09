
# Firestore Upload Script
# This script shows how to upload your dream symbols data to Firestore
# Make sure you have your Firebase credentials configured

import firebase_admin
from firebase_admin import credentials, firestore
import json

def initialize_firestore():
    """
    Initialize Firestore connection using your service account key
    """
    # Using your Firebase service account key file
    cred = credentials.Certificate('dreamgpt-fd8b3-firebase-adminsdk-fbsvc-aaf9951c43.json')
    firebase_admin.initialize_app(cred)
    
    return firestore.client()

def upload_documents_to_firestore(documents, collection_name='dream_symbols'):
    """Upload documents to Firestore in batches"""
    
    db = initialize_firestore()
    
    # Firestore batch limit is 500 operations
    batch_size = 500
    total_docs = len(documents)
    
    print(f"Uploading {total_docs} documents to collection '{collection_name}'...")
    
    for i in range(0, total_docs, batch_size):
        batch = db.batch()
        batch_docs = documents[i:i + batch_size]
        
        for doc in batch_docs:
            doc_id = doc['id']
            doc_ref = db.collection(collection_name).document(doc_id)
            batch.set(doc_ref, doc)
        
        try:
            batch.commit()
            print(f"Uploaded batch {i//batch_size + 1}: documents {i+1} to {min(i+batch_size, total_docs)}")
        except Exception as e:
            print(f"Error uploading batch {i//batch_size + 1}: {e}")
            continue
    
    print("Upload completed!")

def create_indexes():
    """
    Note: You may need to create indexes in Firestore Console for efficient querying
    
    Recommended indexes:
    1. Collection: dream_symbols
       Fields: symbol_name (Ascending), created_at (Descending)
    
    2. Collection: dream_symbols  
       Fields: category (Ascending), symbol_name (Ascending)
    
    3. Collection: dream_symbols
       Fields: category (Ascending), created_at (Descending)
    """
    pass

# Load the prepared documents and upload
if __name__ == "__main__":
    # Load documents from JSON file
    with open('dream_symbols_firestore.json', 'r', encoding='utf-8') as f:
        documents = json.load(f)
    
    # Upload to Firestore
    upload_documents_to_firestore(documents, 'dream_symbols')
    
    print("\nDon't forget to create indexes in Firestore Console for better performance!")
