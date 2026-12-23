"""
Comprehensive test script for Milestone 2 functionality.
Tests all API endpoints and verifies data integrity.
"""
import requests
import json
from datetime import date, datetime

BASE_URL = "http://localhost:8000/api/v1"
TOKEN = None
HEADERS = {}

# Colors for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_success(msg):
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def print_error(msg):
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def print_info(msg):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.END}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")

def test_login():
    """Test authentication"""
    global TOKEN, HEADERS
    print_info("Testing authentication...")
    
    response = requests.post(
        f"{BASE_URL}/auth/login",
        json={"email": "admin@constructai.com", "password": "Admin@123"}
    )
    
    if response.status_code == 200:
        data = response.json()
        TOKEN = data['access_token']
        HEADERS = {"Authorization": f"Bearer {TOKEN}"}
        print_success(f"Login successful - Token received")
        print_success(f"Logged in as: {data['user']['full_name']} ({data['user']['role']})")
        return True
    else:
        print_error(f"Login failed: {response.status_code} - {response.text}")
        return False

def test_create_site():
    """Test creating a construction site"""
    print_info("Testing site creation...")
    
    site_data = {
        "name": "Test Construction Site",
        "location": "123 Test Street",
        "city": "Test City",
        "description": "This is a test site for Milestone 2",
        "status": "planning",
        "start_date": str(date.today()),
        "expected_completion_date": str(date(2024, 12, 31))
    }
    
    response = requests.post(
        f"{BASE_URL}/sites",
        json=site_data,
        headers=HEADERS
    )
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Site created - ID: {data['id']}, Name: {data['name']}")
        return data['id']
    else:
        print_error(f"Site creation failed: {response.status_code}")
        print_error(f"Response: {response.text}")
        return None

def test_get_sites():
    """Test retrieving all sites"""
    print_info("Testing get all sites...")
    
    response = requests.get(f"{BASE_URL}/sites", headers=HEADERS)
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Retrieved {data['total']} sites")
        return data['sites']
    else:
        print_error(f"Get sites failed: {response.status_code}")
        return []

def test_get_site_details(site_id):
    """Test retrieving a single site"""
    print_info(f"Testing get site details (ID: {site_id})...")
    
    response = requests.get(f"{BASE_URL}/sites/{site_id}", headers=HEADERS)
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Retrieved site: {data['name']}")
        return data
    else:
        print_error(f"Get site details failed: {response.status_code}")
        return None

def test_update_site(site_id):
    """Test updating a site"""
    print_info(f"Testing site update (ID: {site_id})...")
    
    update_data = {
        "name": "Updated Test Site",
        "status": "active"
    }
    
    response = requests.put(
        f"{BASE_URL}/sites/{site_id}",
        json=update_data,
        headers=HEADERS
    )
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Site updated - New name: {data['name']}, Status: {data['status']}")
        return True
    else:
        print_error(f"Site update failed: {response.status_code}")
        return False

def test_search_sites():
    """Test site search"""
    print_info("Testing site search...")
    
    response = requests.get(
        f"{BASE_URL}/sites",
        params={"search": "Test"},
        headers=HEADERS
    )
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Search returned {len(data['sites'])} sites")
        return True
    else:
        print_error(f"Site search failed: {response.status_code}")
        return False

def test_filter_sites():
    """Test site filtering by status"""
    print_info("Testing site filtering...")
    
    response = requests.get(
        f"{BASE_URL}/sites",
        params={"status": "active"},
        headers=HEADERS
    )
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Filter returned {len(data['sites'])} active sites")
        return True
    else:
        print_error(f"Site filtering failed: {response.status_code}")
        return False

def test_create_inspection(site_id):
    """Test creating an inspection"""
    print_info(f"Testing inspection creation for site {site_id}...")
    
    inspection_data = {
        "site_id": site_id,
        "title": "Test Safety Inspection",
        "description": "This is a test inspection",
        "inspection_date": str(date.today()),
        "status": "scheduled"
    }
    
    response = requests.post(
        f"{BASE_URL}/inspections",
        json=inspection_data,
        headers=HEADERS
    )
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Inspection created - ID: {data['id']}, Title: {data['title']}")
        return data['id']
    else:
        print_error(f"Inspection creation failed: {response.status_code}")
        print_error(f"Response: {response.text}")
        return None

def test_get_inspections():
    """Test retrieving all inspections"""
    print_info("Testing get all inspections...")
    
    response = requests.get(f"{BASE_URL}/inspections", headers=HEADERS)
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Retrieved {data['total']} inspections")
        return data['inspections']
    else:
        print_error(f"Get inspections failed: {response.status_code}")
        return []

def test_update_inspection(inspection_id):
    """Test updating an inspection"""
    print_info(f"Testing inspection update (ID: {inspection_id})...")
    
    update_data = {
        "title": "Updated Test Inspection",
        "status": "in_progress"
    }
    
    response = requests.put(
        f"{BASE_URL}/inspections/{inspection_id}",
        json=update_data,
        headers=HEADERS
    )
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Inspection updated - Title: {data['title']}, Status: {data['status']}")
        return True
    else:
        print_error(f"Inspection update failed: {response.status_code}")
        return False

def test_dashboard_stats():
    """Test dashboard statistics"""
    print_info("Testing dashboard statistics...")
    
    response = requests.get(f"{BASE_URL}/dashboard/stats", headers=HEADERS)
    
    if response.status_code == 200:
        data = response.json()
        print_success("Dashboard stats retrieved:")
        print(f"  - Total Sites: {data['total_sites']}")
        print(f"  - Active Sites: {data['active_sites']}")
        print(f"  - Total Inspections: {data['total_inspections']}")
        print(f"  - Pending Inspections: {data['pending_inspections']}")
        print(f"  - Compliance Rate: {data['compliance_rate']}%")
        return True
    else:
        print_error(f"Dashboard stats failed: {response.status_code}")
        return False

def test_recent_inspections():
    """Test recent inspections endpoint"""
    print_info("Testing recent inspections...")
    
    response = requests.get(
        f"{BASE_URL}/dashboard/recent-inspections",
        headers=HEADERS
    )
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Retrieved {len(data)} recent inspections")
        return True
    else:
        print_error(f"Recent inspections failed: {response.status_code}")
        return False

def test_site_statistics(site_id):
    """Test site statistics endpoint"""
    print_info(f"Testing site statistics (ID: {site_id})...")
    
    response = requests.get(
        f"{BASE_URL}/sites/{site_id}/statistics",
        headers=HEADERS
    )
    
    if response.status_code == 200:
        data = response.json()
        print_success(f"Site statistics retrieved:")
        print(f"  - Total Inspections: {data['total_inspections']}")
        print(f"  - Completed: {data['completed_inspections']}")
        print(f"  - Pending: {data['pending_inspections']}")
        return True
    else:
        print_error(f"Site statistics failed: {response.status_code}")
        return False

def run_all_tests():
    """Run all tests in sequence"""
    print("\n" + "="*60)
    print("CONSTRUCTAI MILESTONE 2 - COMPREHENSIVE TESTING")
    print("="*60 + "\n")
    
    results = {
        "passed": 0,
        "failed": 0
    }
    
    # Test 1: Authentication
    if test_login():
        results["passed"] += 1
    else:
        results["failed"] += 1
        print_error("Cannot proceed without authentication")
        return results
    
    print()
    
    # Test 2: Create Site
    site_id = test_create_site()
    if site_id:
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 3: Get All Sites
    sites = test_get_sites()
    if sites:
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 4: Get Site Details
    if site_id and test_get_site_details(site_id):
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 5: Update Site
    if site_id and test_update_site(site_id):
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 6: Search Sites
    if test_search_sites():
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 7: Filter Sites
    if test_filter_sites():
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 8: Create Inspection
    inspection_id = None
    if site_id:
        inspection_id = test_create_inspection(site_id)
        if inspection_id:
            results["passed"] += 1
        else:
            results["failed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 9: Get All Inspections
    if test_get_inspections():
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 10: Update Inspection
    if inspection_id and test_update_inspection(inspection_id):
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 11: Dashboard Stats
    if test_dashboard_stats():
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 12: Recent Inspections
    if test_recent_inspections():
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Test 13: Site Statistics
    if site_id and test_site_statistics(site_id):
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    print()
    
    # Print summary
    print("="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"{Colors.GREEN}Passed: {results['passed']}{Colors.END}")
    print(f"{Colors.RED}Failed: {results['failed']}{Colors.END}")
    print(f"Total: {results['passed'] + results['failed']}")
    
    if results['failed'] == 0:
        print(f"\n{Colors.GREEN}✓ ALL TESTS PASSED!{Colors.END}")
    else:
        print(f"\n{Colors.RED}✗ SOME TESTS FAILED{Colors.END}")
    
    print("="*60 + "\n")
    
    return results

if __name__ == "__main__":
    try:
        results = run_all_tests()
        exit(0 if results['failed'] == 0 else 1)
    except Exception as e:
        print_error(f"Test suite failed with error: {e}")
        exit(1)
