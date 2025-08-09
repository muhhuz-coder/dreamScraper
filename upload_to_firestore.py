import csv
import json
from datetime import datetime
import re
import hashlib

def clean_text(text):
    """Clean and normalize text data"""
    if not text:
        return ""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())
    return text

def create_document_id(symbol_name):
    """Create a consistent document ID from symbol name"""
    # Remove special characters and convert to lowercase
    clean_name = re.sub(r'[^\w\s-]', '', symbol_name.lower())
    clean_name = re.sub(r'[-\s]+', '_', clean_name)
    return clean_name

def process_csv_to_firestore_format(csv_file_path):
    """
    Read CSV and convert to Firestore-ready format
    Returns a list of documents to upload
    """
    documents = []
    
    print(f"Reading CSV file: {csv_file_path}")
    
    try:
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.reader(file)
            
            for row_num, row in enumerate(csv_reader, 1):
                if len(row) >= 3:
                    symbol_name = clean_text(row[0])
                    description = clean_text(row[1])
                    source_url = clean_text(row[2])
                    
                    if symbol_name and description:
                        # Create document ID
                        doc_id = create_document_id(symbol_name)
                        
                        # Create document data
                        document = {
                            'id': doc_id,
                            'symbol_name': symbol_name,
                            'description': description,
                            'source_url': source_url,
                            'created_at': datetime.now().isoformat(),
                            'category': extract_category_from_url(source_url)
                        }
                        
                        documents.append(document)
                        
                        if row_num % 100 == 0:
                            print(f"Processed {row_num} rows...")
                            
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return []
    
    print(f"Total documents prepared: {len(documents)}")
    return documents

def extract_category_from_url(url):
    """Extract category from the URL (a.html, b.html, etc.)"""
    if not url:
        return "unknown"
    
    # Extract letter from URL like /dreamdictionary/a.html
    match = re.search(r'/([a-z])\.html', url.lower())
    if match:
        return match.group(1).upper()
    return "unknown"

def save_as_json(documents, output_file):
    """Save documents as JSON file for review before uploading"""
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(documents, f, indent=2, ensure_ascii=False)
        print(f"Documents saved to {output_file}")
    except Exception as e:
        print(f"Error saving JSON: {e}")

def create_firestore_batch_script(documents):
    """Create a script showing how to batch upload to Firestore"""
    
    script_content = '''
# Firestore Upload Script
# This script shows how to upload your dream symbols data to Firestore
# Make sure you have your Firebase credentials configured

import firebase_admin
from firebase_admin import credentials, firestore
import json

def initialize_firestore():
    """
    Initialize Firestore connection
    Replace 'path/to/serviceAccountKey.json' with your actual service account key path
    """
    # Option 1: Using service account key file
    # cred = credentials.Certificate('path/to/serviceAccountKey.json')
    # firebase_admin.initialize_app(cred)
    
    # Option 2: If using default credentials (when deployed on Google Cloud)
    # firebase_admin.initialize_app()
    
    # Option 3: Using environment variables
    # Make sure GOOGLE_APPLICATION_CREDENTIALS environment variable is set
    firebase_admin.initialize_app()
    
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
    
    print("\\nDon't forget to create indexes in Firestore Console for better performance!")
'''
    
    with open('firestore_upload_script.py', 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    print("Firestore upload script created: firestore_upload_script.py")

# Main execution
if __name__ == "__main__":
    csv_file = "complete_dream_symbols.csv"
    
    print("=== Dream Symbols to Firestore Converter ===")
    print("Step 1: Processing CSV data...")
    
    # Process CSV and prepare documents
    documents = process_csv_to_firestore_format(csv_file)
    
    if documents:
        print("Step 2: Saving processed data as JSON...")
        save_as_json(documents, "dream_symbols_firestore.json")
        
        print("Step 3: Creating Firestore upload script...")
        create_firestore_batch_script(documents)
        
        print("\n=== Summary ===")
        print(f"✓ Processed {len(documents)} dream symbols")
        print("✓ Created dream_symbols_firestore.json (review this file)")
        print("✓ Created firestore_upload_script.py (use this to upload)")
        
        print("\n=== Next Steps ===")
        print("1. Review the dream_symbols_firestore.json file")
        print("2. Configure your Firebase credentials")
        print("3. Run: python firestore_upload_script.py")
        print("4. Create indexes in Firestore Console for better performance")
        
        # Show sample document
        print(f"\n=== Sample Document Structure ===")
        if documents:
            print(json.dumps(documents[0], indent=2))
    else:
        print("❌ No documents were processed. Please check your CSV file.")
