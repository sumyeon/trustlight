try:
    from supabase import create_client
    print("Supabase imported successfully")
except ImportError as e:
    print(f"Import failed: {e}")

import os
from dotenv import load_dotenv
load_dotenv()

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")

try:
    client = create_client(url, key)
    print("Client created")
    # Try a simple query
    res = client.table('verified_sites').select('*').limit(1).execute()
    print("Query success", res)
except Exception as e:
    print(f"Client usage failed: {e}")
