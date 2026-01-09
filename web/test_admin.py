import requests
from bs4 import BeautifulSoup
import time

BASE_URL = "http://127.0.0.1:5000"
EMAIL = "test.trustlight.db@gmail.com"
PASSWORD = "password123"

def run_admin_tests():
    session = requests.Session()
    
    # Login
    print("Logging in as Admin...")
    res = session.post(f"{BASE_URL}/login", data={"email": EMAIL, "password": PASSWORD})
    if "Dashboard" not in res.text:
        print("Login failed")
        return

    # Create a Report first to ensure we have something to test
    print("Creating a Test Report...")
    res = session.post(f"{BASE_URL}/report", data={
        "url": f"https://bad-site-{int(time.time())}.com",
        "content": "Fresh test report for admin"
    })
    if "Report submitted successfully" not in res.text and "/dashboard" not in res.url:
        print("Report creation failed")
        return

    # List Reports
    print("Fetching Reports...")
    res = session.get(f"{BASE_URL}/admin/reports")
    if res.status_code == 200 and "Admin: Report Review" in res.text:
        print("Admin Access - PASSED")
    else:
        print(f"Admin Access - FAILED: {res.status_code}")
        return

    # Find the report we created (parse HTML to find ID)
    soup = BeautifulSoup(res.text, 'html.parser')
    # Look for the first 'Review' button
    review_btn = soup.find('a', string='Review')
    if not review_btn:
        print("No reports found to review")
        print(res.text[:500])
        return
    
    report_url = review_btn['href'] # /admin/report/<id>
    report_id = report_url.split('/')[-1]
    print(f"Found Report ID: {report_id}")

    # Confirm Report
    print(f"Confirming Report {report_id}...")
    res = session.post(f"{BASE_URL}/admin/report/{report_id}/update", data={
        "status": "Confirmed",
        "score": "10", # Dangerous
        "note": "Verified by Automated Test"
    })
    
    if "Report updated successfully" in res.text or res.url.endswith("Confirmed"):
        print("Report Confirmation - PASSED")
    else:
        print("Report Confirmation - FAILED")
        print(res.text[:500])

    # Check Verified Sites
    print("Checking Verified Sites Public List...")
    res = session.get(f"{BASE_URL}/verified-sites")
    if "High Risk (10)" in res.text:
        print("Verified Site Sync - PASSED (Found High Risk site)")
    else:
        print("Verified Site Sync - FAILED (Site not found in list)")

if __name__ == "__main__":
    try:
        run_admin_tests()
    except Exception as e:
        print(f"Admin Test Crashed: {e}")
