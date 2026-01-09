from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
client = create_client(url, key)

print("Attempting signup...")
try:
    res = client.auth.sign_up({"email": "test.trustlight.db@gmail.com", "password": "password123"})
    print("Signup result:", res)
except Exception as e:
    print(f"Signup failed: {e}")
