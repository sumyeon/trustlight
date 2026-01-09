from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
client = create_client(url, key)

email = "dmin@trustlight.com"
password = "xmfjtmxmfkdlxm"

print(f"Creating admin user {email}...")
try:
    res = client.auth.sign_up({"email": email, "password": password})
    print("User created:", res.user.id)
except Exception as e:
    print(f"Creation failed (maybe exists): {e}")
