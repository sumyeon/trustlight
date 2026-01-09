import requests
import time
from bs4 import BeautifulSoup
from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "http://127.0.0.1:5000"
EMAIL = "test.trustlight.db@gmail.com"
PASSWORD = "password123"

def run_tests():
    session = requests.Session()
    
    # 1. Register
    print(f"Testing Registration with {EMAIL}...")
    res = session.get(f"{BASE_URL}/register")
    assert res.status_code == 200
    
    res = session.post(f"{BASE_URL}/register", data={
        "email": EMAIL,
        "password": PASSWORD
    })
    # Should redirect to login
    # In my app code: return redirect(url_for('login'))
    # Requests follows redirects by default? Yes.
    # Check if we are on login page text.
    if "Login" in res.text and "Registration successful" in res.text:
        print("Registration flow - PASSED (Redirected to login with flash)")
    elif res.url.endswith("/login"):
        print("Registration flow - PASSED (Url check)")
    else:
        print("Registration flow - FAILED or already exists")
        print("Response received:")
        print(res.text[:500]) # Print first 500 chars to see flash messages
        # Continue anyway if we can login

    # 2. Login
    print("Testing Login...")
    res = session.post(f"{BASE_URL}/login", data={
        "email": EMAIL,
        "password": PASSWORD
    })
    
    if "Dashboard" in res.text or res.url.endswith("/dashboard"):
        print("Login - PASSED")
    else:
        print(f"Login - FAILED. Url: {res.url}")
        return

    # 3. Submit Report
    print("Testing Report Submission...")
    res = session.get(f"{BASE_URL}/report")
    assert res.status_code == 200
    
    res = session.post(f"{BASE_URL}/report", data={
        "url": "https://suspicious-test.com",
        "content": "Automated test report"
    })
    
    if "Report submitted successfully" in res.text or res.url.endswith("/dashboard"):
        print("Report Submission - PASSED")
    else:
        print("Report Submission - FAILED")

    # 4. Check Dashboard for stats
    print("Checking Dashboard Stats...")
    res = session.get(f"{BASE_URL}/dashboard")
    soup = BeautifulSoup(res.text, 'html.parser')
    verified = soup.find(text="Verified Safe Sites").parent.parent.find("h3").text.strip()
    reports = soup.find(text="Total Reports").parent.parent.find("h3").text.strip()
    users = soup.find(text="Active Users").parent.parent.find("h3").text.strip()
    
    print(f"Stats - Verified: {verified}, Reports: {reports}, Users: {users}")
    
    if reports != "-" and int(reports) > 0:
        print("Stats Fetching - PASSED")
    else:
        print("Stats Fetching - FAILED or Empty")

    # 5. Admin Access (Expected Failure for normal user)
    print("Testing Admin Access (Should Fail)...")
    res = session.get(f"{BASE_URL}/admin/reports")
    if res.status_code == 403:
        print("Admin Access Control - PASSED (403 Forbidden)")
    else:
        print(f"Admin Access Control - FAILED or Unexpected: {res.status_code}")

    # 6. Verified Sites Public Page
    print("Testing Verified Sites Page...")
    res = session.get(f"{BASE_URL}/verified-sites")
    if res.status_code == 200:
        print("Verified Sites Page - PASSED")
    else:
        print("Verified Sites Page - FAILED")

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print(f"Test crashed: {e}")
