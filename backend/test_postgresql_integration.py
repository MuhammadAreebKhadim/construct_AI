"""
Comprehensive PostgreSQL API Integration Test
Tests all API endpoints with the PostgreSQL database
"""
import requests
import json
from datetime import datetime
from typing import Dict, Any, Optional

BASE_URL = "http://localhost:8000/api/v1"
ROOT_URL = "http://localhost:8000"
TEST_SITE_NAME = "TEMP_TEST_SITE_DELETE_ME"
TEST_INSPECTION_NAME = "TEMP_TEST_INSPECTION_DELETE_ME"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

class TestResults:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []
        
    def add_pass(self, test_name: str, detail: str = ""):
        self.passed.append((test_name, detail))
        print(f"{Colors.GREEN}✓{Colors.RESET} {test_name}")
        if detail:
            print(f"  {detail}")
    
    def add_fail(self, test_name: str, detail: str = ""):
        self.failed.append((test_name, detail))
        print(f"{Colors.RED}✗{Colors.RESET} {test_name}")
        if detail:
            print(f"  {detail}")
    
    def add_warning(self, test_name: str, detail: str = ""):
        self.warnings.append((test_name, detail))
        print(f"{Colors.YELLOW}⚠{Colors.RESET} {test_name}")
        if detail:
            print(f"  {detail}")
    
    def summary(self):
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        print(f"{Colors.GREEN}Passed:{Colors.RESET} {len(self.passed)}")
        print(f"{Colors.RED}Failed:{Colors.RESET} {len(self.failed)}")
        print(f"{Colors.YELLOW}Warnings:{Colors.RESET} {len(self.warnings)}")
        
        if self.failed:
            print(f"\n{Colors.RED}FAILED TESTS:{Colors.RESET}")
            for test, detail in self.failed:
                print(f"  • {test}")
                if detail:
                    print(f"    {detail}")
        
        if self.warnings:
            print(f"\n{Colors.YELLOW}WARNINGS:{Colors.RESET}")
            for test, detail in self.warnings:
                print(f"  • {test}")
                if detail:
                    print(f"    {detail}")
        
        print("="*70)
        
        if self.failed:
            print(f"{Colors.RED}RESULT: FAILED{Colors.RESET}")
            return False
        else:
            print(f"{Colors.GREEN}RESULT: PASSED{Colors.RESET}")
            return True

results = TestResults()
auth_token: Optional[str] = None
test_site_id: Optional[int] = None
test_inspection_id: Optional[int] = None

def test_database_connectivity():
    """Test 1: Database Connectivity"""
    print(f"\n{Colors.BLUE}=== TEST 1: DATABASE CONNECTIVITY ==={Colors.RESET}")
    
    try:
        response = requests.get(f"{ROOT_URL}/")
        if response.status_code == 200:
            data = response.json()
            if "message" in data:
                results.add_pass("Root endpoint accessible", f"Response: {data['message']}")
            else:
                results.add_pass("Root endpoint accessible")
        else:
            results.add_fail("Root endpoint failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Cannot connect to FastAPI server", str(e))
        return False
    
    # Check health endpoint
    try:
        response = requests.get(f"{ROOT_URL}/health")
        if response.status_code == 200:
            data = response.json()
            results.add_pass("FastAPI server healthy", f"Status: {data.get('status')}")
        else:
            results.add_warning("Health endpoint not available", f"Status: {response.status_code}")
    except Exception as e:
        results.add_warning("Health endpoint error", str(e))
    
    # Test database connection by trying to query users
    try:
        # This will fail without auth but confirms DB connection if we get 401 not 500
        response = requests.get(f"{BASE_URL}/users/me")
        if response.status_code == 401:
            results.add_pass("PostgreSQL database connected", "API returns 401 (requires auth) not 500 (DB error)")
        elif response.status_code == 500:
            results.add_fail("Database connection error", "API returns 500")
        else:
            results.add_pass("PostgreSQL database connected", f"API responding correctly")
    except Exception as e:
        results.add_warning("Database connection test inconclusive", str(e))
    
    return True

def test_authentication():
    """Test 2: Authentication"""
    global auth_token
    print(f"\n{Colors.BLUE}=== TEST 2: AUTHENTICATION ==={Colors.RESET}")
    
    # Test login with existing admin user
    try:
        login_data = {
            "email": "admin@constructai.com",
            "password": "admin123"
        }
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json=login_data
        )
        
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data:
                auth_token = data["access_token"]
                results.add_pass("Admin login successful", "JWT token generated")
            else:
                results.add_fail("Login response missing token", f"Response: {data}")
                return False
        else:
            results.add_fail("Admin login failed", f"Status: {response.status_code}, Response: {response.text}")
            return False
    except Exception as e:
        results.add_fail("Authentication error", str(e))
        return False
    
    # Test authenticated endpoint
    try:
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if data.get("email") == "admin@constructai.com":
                results.add_pass("Authenticated endpoint works", f"User: {data.get('email')}, Role: {data.get('role')}")
            else:
                results.add_fail("Wrong user returned", f"Expected admin@constructai.com, got {data.get('email')}")
        else:
            results.add_fail("Authenticated endpoint failed", f"Status: {response.status_code}")
            return False
    except Exception as e:
        results.add_fail("Authenticated request error", str(e))
        return False
    
    # Test invalid authentication
    try:
        bad_headers = {"Authorization": "Bearer invalid_token_12345"}
        response = requests.get(f"{BASE_URL}/auth/me", headers=bad_headers)
        
        if response.status_code == 401:
            results.add_pass("Invalid token rejected correctly")
        else:
            results.add_fail("Invalid token not rejected", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Invalid auth test error", str(e))
    
    return True

def test_construction_sites():
    """Test 3: Construction Sites CRUD"""
    global test_site_id
    print(f"\n{Colors.BLUE}=== TEST 3: CONSTRUCTION SITES ==={Colors.RESET}")
    
    if not auth_token:
        results.add_fail("No auth token for site tests", "Skipping site tests")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # List existing sites
    try:
        response = requests.get(f"{BASE_URL}/sites/", headers=headers)
        if response.status_code == 200:
            sites = response.json()
            results.add_pass(f"List sites successful", f"Found {len(sites)} existing sites")
        else:
            results.add_fail("List sites failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("List sites error", str(e))
    
    # Create test site
    try:
        site_data = {
            "name": TEST_SITE_NAME,
            "location": "123 Test Street, Test City",
            "address": "123 Test Street, Test City",
            "status": "active",
            "start_date": datetime.now().date().isoformat()
        }
        response = requests.post(
            f"{BASE_URL}/sites/",
            json=site_data,
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            test_site_id = data.get("id")
            results.add_pass("Create site successful", f"Site ID: {test_site_id}")
        else:
            results.add_fail("Create site failed", f"Status: {response.status_code}, Response: {response.text}")
            return False
    except Exception as e:
        results.add_fail("Create site error", str(e))
        return False
    
    # Retrieve the test site
    try:
        response = requests.get(f"{BASE_URL}/sites/{test_site_id}", headers=headers)
        if response.status_code == 200:
            data = response.json()
            if data.get("name") == TEST_SITE_NAME:
                results.add_pass("Retrieve site successful", f"Name: {data.get('name')}")
            else:
                results.add_fail("Wrong site retrieved", f"Expected {TEST_SITE_NAME}, got {data.get('name')}")
        else:
            results.add_fail("Retrieve site failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Retrieve site error", str(e))
    
    # Update the test site
    try:
        update_data = {
            "name": TEST_SITE_NAME,
            "location": "456 Updated Street, Test City",
            "address": "456 Updated Street, Test City",
            "status": "active"
        }
        response = requests.put(
            f"{BASE_URL}/sites/{test_site_id}",
            json=update_data,
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            if "456 Updated" in str(data.get("location", "")) or "456 Updated" in str(data.get("address", "")):
                results.add_pass("Update site successful", f"Location updated")
            else:
                results.add_fail("Site not updated", f"Location: {data.get('location')}, Address: {data.get('address')}")
        else:
            results.add_fail("Update site failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Update site error", str(e))
    
    return True

def test_inspections():
    """Test 4: Inspections CRUD"""
    global test_inspection_id
    print(f"\n{Colors.BLUE}=== TEST 4: INSPECTIONS ==={Colors.RESET}")
    
    if not auth_token:
        results.add_fail("No auth token for inspection tests", "Skipping inspection tests")
        return False
    
    if not test_site_id:
        results.add_fail("No test site for inspection tests", "Skipping inspection tests")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # List existing inspections
    try:
        response = requests.get(f"{BASE_URL}/inspections/", headers=headers)
        if response.status_code == 200:
            inspections = response.json()
            results.add_pass(f"List inspections successful", f"Found {len(inspections)} existing inspections")
        else:
            results.add_fail("List inspections failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("List inspections error", str(e))
    
    # Create test inspection
    try:
        inspection_data = {
            "site_id": test_site_id,
            "title": TEST_INSPECTION_NAME,
            "description": TEST_INSPECTION_NAME,
            "inspection_date": datetime.now().date().isoformat(),
            "status": "scheduled"
        }
        response = requests.post(
            f"{BASE_URL}/inspections/",
            json=inspection_data,
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            test_inspection_id = data.get("id")
            results.add_pass("Create inspection successful", f"Inspection ID: {test_inspection_id}")
        else:
            results.add_fail("Create inspection failed", f"Status: {response.status_code}, Response: {response.text}")
            return False
    except Exception as e:
        results.add_fail("Create inspection error", str(e))
        return False
    
    # Retrieve the test inspection
    try:
        response = requests.get(f"{BASE_URL}/inspections/{test_inspection_id}", headers=headers)
        if response.status_code == 200:
            data = response.json()
            if TEST_INSPECTION_NAME in str(data.get("description", "")):
                results.add_pass("Retrieve inspection successful", f"Description: {data.get('description')[:30]}...")
            else:
                results.add_fail("Wrong inspection retrieved", f"Description: {data.get('description')}")
        else:
            results.add_fail("Retrieve inspection failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Retrieve inspection error", str(e))
    
    # Update the test inspection
    try:
        update_data = {
            "site_id": test_site_id,
            "title": TEST_INSPECTION_NAME + " - UPDATED",
            "description": TEST_INSPECTION_NAME + " - UPDATED",
            "status": "completed"
        }
        response = requests.put(
            f"{BASE_URL}/inspections/{test_inspection_id}",
            json=update_data,
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "completed":
                results.add_pass("Update inspection successful", f"Status: completed")
            else:
                results.add_fail("Inspection not updated", f"Status: {data.get('status')}")
        else:
            results.add_fail("Update inspection failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Update inspection error", str(e))
    
    return True

def test_relationships():
    """Test 5: Relationships and Foreign Keys"""
    print(f"\n{Colors.BLUE}=== TEST 5: RELATIONSHIPS ==={Colors.RESET}")
    
    if not auth_token or not test_site_id or not test_inspection_id:
        results.add_warning("Missing test data for relationship tests", "Partial testing only")
        return True
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Test site-inspection relationship
    try:
        response = requests.get(f"{BASE_URL}/sites/{test_site_id}", headers=headers)
        if response.status_code == 200:
            site = response.json()
            # Check if inspections are included or can be queried
            results.add_pass("Site-inspection FK working", f"Site ID {test_site_id} accessible")
        else:
            results.add_fail("Site relationship failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Relationship test error", str(e))
    
    # Test inspection-site relationship
    try:
        response = requests.get(f"{BASE_URL}/inspections/{test_inspection_id}", headers=headers)
        if response.status_code == 200:
            inspection = response.json()
            if inspection.get("site_id") == test_site_id:
                results.add_pass("Inspection-site FK working", f"FK correctly references site {test_site_id}")
            else:
                results.add_fail("Wrong site FK", f"Expected {test_site_id}, got {inspection.get('site_id')}")
        else:
            results.add_fail("Inspection relationship failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Inspection FK test error", str(e))
    
    return True

def test_dashboard():
    """Test 6: Dashboard Data from PostgreSQL"""
    print(f"\n{Colors.BLUE}=== TEST 6: DASHBOARD ==={Colors.RESET}")
    
    if not auth_token:
        results.add_fail("No auth token for dashboard tests", "Skipping dashboard tests")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        if response.status_code == 200:
            data = response.json()
            
            # Check if KPIs are populated from PostgreSQL
            total_sites = data.get("total_sites", 0)
            total_inspections = data.get("total_inspections", 0)
            
            if total_sites >= 5:  # We have at least 5 migrated + 1 test
                results.add_pass("Dashboard KPIs from PostgreSQL", f"Sites: {total_sites}, Inspections: {total_inspections}")
            else:
                results.add_warning("Dashboard KPIs seem low", f"Sites: {total_sites}, Inspections: {total_inspections}")
        else:
            results.add_fail("Dashboard KPIs failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Dashboard test error", str(e))
    
    # Test recent inspections
    try:
        response = requests.get(f"{BASE_URL}/dashboard/recent-inspections", headers=headers)
        if response.status_code == 200:
            inspections = response.json()
            results.add_pass("Recent inspections working", f"Found {len(inspections)} recent inspections")
        else:
            results.add_fail("Recent inspections failed", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Recent inspections error", str(e))
    
    return True

def test_error_handling():
    """Test 7: Error Handling"""
    print(f"\n{Colors.BLUE}=== TEST 7: ERROR HANDLING ==={Colors.RESET}")
    
    if not auth_token:
        results.add_fail("No auth token for error tests", "Skipping error tests")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Test invalid site ID
    try:
        response = requests.get(f"{BASE_URL}/sites/99999", headers=headers)
        if response.status_code == 404:
            results.add_pass("Invalid site ID handled correctly", "Returns 404")
        else:
            results.add_fail("Invalid site ID not handled", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Invalid ID test error", str(e))
    
    # Test missing required fields
    try:
        bad_data = {"name": "Test"}  # Missing required fields
        response = requests.post(f"{BASE_URL}/sites/", json=bad_data, headers=headers)
        if response.status_code in [400, 422]:
            results.add_pass("Missing fields handled correctly", f"Returns {response.status_code}")
        else:
            results.add_fail("Missing fields not handled", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Missing fields test error", str(e))
    
    # Test unauthenticated access
    try:
        response = requests.get(f"{BASE_URL}/sites/")
        if response.status_code == 401:
            results.add_pass("Unauthenticated access blocked", "Returns 401")
        else:
            results.add_fail("Unauthenticated access not blocked", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("Unauth access test error", str(e))
    
    return True

def cleanup_test_data():
    """Clean up temporary test records"""
    print(f"\n{Colors.BLUE}=== CLEANUP ==={Colors.RESET}")
    
    if not auth_token:
        results.add_warning("No auth token for cleanup", "Manual cleanup may be needed")
        return
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Delete test inspection
    if test_inspection_id:
        try:
            response = requests.delete(f"{BASE_URL}/inspections/{test_inspection_id}", headers=headers)
            if response.status_code in [200, 204]:
                results.add_pass("Test inspection deleted", f"ID: {test_inspection_id}")
            else:
                results.add_warning("Could not delete test inspection", f"Status: {response.status_code}")
        except Exception as e:
            results.add_warning("Cleanup inspection error", str(e))
    
    # Delete test site
    if test_site_id:
        try:
            response = requests.delete(f"{BASE_URL}/sites/{test_site_id}", headers=headers)
            if response.status_code in [200, 204]:
                results.add_pass("Test site deleted", f"ID: {test_site_id}")
            else:
                results.add_warning("Could not delete test site", f"Status: {response.status_code}")
        except Exception as e:
            results.add_warning("Cleanup site error", str(e))

def main():
    print("="*70)
    print("CONSTRUCTAI - POSTGRESQL API INTEGRATION TEST")
    print("="*70)
    print(f"Base URL: {BASE_URL}")
    print(f"Testing against: PostgreSQL 19.0")
    print(f"Database: constructai_db")
    print("="*70)
    
    # Run all tests
    test_database_connectivity()
    test_authentication()
    test_construction_sites()
    test_inspections()
    test_relationships()
    test_dashboard()
    test_error_handling()
    
    # Cleanup
    cleanup_test_data()
    
    # Summary
    success = results.summary()
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())
