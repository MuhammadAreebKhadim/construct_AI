"""
Integration test for PPE detection workflow
Tests the complete flow: upload -> detect -> results -> review
"""

import sys
import os
from pathlib import Path
import requests
import json
import time

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
TEST_IMAGE_PATH = "validation_dataset/simuletic_cctv/images"

# Test credentials (should exist in database)
TEST_CREDENTIALS = {
    "email": "admin@constructai.com",
    "password": "admin123"
}


class IntegrationTester:
    def __init__(self):
        self.token = None
        self.inspection_id = None
        self.media_file_id = None
        self.violations = []
        
    def print_step(self, step: str, message: str):
        """Print a test step"""
        print(f"\n{'='*70}")
        print(f"STEP {step}: {message}")
        print('='*70)
    
    def print_success(self, message: str):
        """Print success message"""
        print(f"✅ {message}")
    
    def print_error(self, message: str):
        """Print error message"""
        print(f"❌ {message}")
    
    def login(self) -> bool:
        """Step 1: Login and get token"""
        self.print_step("1", "Login")
        
        try:
            response = requests.post(
                f"{API_BASE_URL}/auth/login",
                data=TEST_CREDENTIALS
            )
            
            if response.status_code == 200:
                data = response.json()
                self.token = data['access_token']
                self.print_success(f"Logged in as: {data['user']['email']}")
                self.print_success(f"Token: {self.token[:20]}...")
                return True
            else:
                self.print_error(f"Login failed: {response.status_code}")
                self.print_error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            self.print_error(f"Login exception: {e}")
            return False
    
    def create_inspection(self) -> bool:
        """Step 2: Create a test inspection"""
        self.print_step("2", "Create Test Inspection")
        
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            
            # First, get a site
            sites_response = requests.get(
                f"{API_BASE_URL}/sites",
                headers=headers
            )
            
            if sites_response.status_code == 200:
                sites = sites_response.json().get('sites', [])
                if not sites:
                    self.print_error("No sites found. Create a site first.")
                    return False
                
                site_id = sites[0]['id']
                self.print_success(f"Using site ID: {site_id}")
                
                # Create inspection
                inspection_data = {
                    "site_id": site_id,
                    "title": "AI Detection Integration Test",
                    "description": "Automated test for PPE detection workflow",
                    "inspection_date": "2024-12-14",
                    "status": "in_progress"
                }
                
                response = requests.post(
                    f"{API_BASE_URL}/inspections",
                    headers=headers,
                    json=inspection_data
                )
                
                if response.status_code == 200 or response.status_code == 201:
                    inspection = response.json()
                    self.inspection_id = inspection['id']
                    self.print_success(f"Created inspection ID: {self.inspection_id}")
                    return True
                else:
                    self.print_error(f"Failed to create inspection: {response.status_code}")
                    self.print_error(f"Response: {response.text}")
                    return False
            else:
                self.print_error(f"Failed to get sites: {sites_response.status_code}")
                return False
                
        except Exception as e:
            self.print_error(f"Create inspection exception: {e}")
            return False
    
    def upload_image(self) -> bool:
        """Step 3: Upload test image"""
        self.print_step("3", "Upload Construction Site Image")
        
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            
            # Find first available test image
            image_dir = Path(TEST_IMAGE_PATH)
            if not image_dir.exists():
                self.print_error(f"Test image directory not found: {image_dir}")
                return False
            
            image_files = list(image_dir.glob("*.jpg"))
            if not image_files:
                self.print_error("No test images found")
                return False
            
            test_image = image_files[0]
            self.print_success(f"Using test image: {test_image.name}")
            
            with open(test_image, 'rb') as f:
                files = {'file': (test_image.name, f, 'image/jpeg')}
                
                response = requests.post(
                    f"{API_BASE_URL}/media/upload?inspection_id={self.inspection_id}",
                    headers=headers,
                    files=files
                )
                
                if response.status_code == 200:
                    media_file = response.json()
                    self.media_file_id = media_file['id']
                    self.print_success(f"Uploaded media file ID: {self.media_file_id}")
                    self.print_success(f"File name: {media_file['file_name']}")
                    self.print_success(f"File size: {media_file['file_size']} bytes")
                    return True
                else:
                    self.print_error(f"Upload failed: {response.status_code}")
                    self.print_error(f"Response: {response.text}")
                    return False
                    
        except Exception as e:
            self.print_error(f"Upload exception: {e}")
            return False
    
    def run_detection(self) -> bool:
        """Step 4: Run AI detection"""
        self.print_step("4", "Run AI Detection")
        
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            
            self.print_success("Triggering AI detection...")
            
            response = requests.post(
                f"{API_BASE_URL}/media/{self.media_file_id}/detect",
                headers=headers
            )
            
            if response.status_code == 200:
                result = response.json()
                
                self.print_success(f"Detection completed!")
                self.print_success(f"Detections: {len(result.get('detections', []))}")
                self.print_success(f"PPE Compliance: {len(result.get('ppe_compliance', []))}")
                self.print_success(f"Violations: {len(result.get('violations', []))}")
                self.print_success(f"Processing time: {result.get('processing_time_ms', 0)}ms")
                
                self.violations = result.get('violations', [])
                
                # Print detection details
                detections = result.get('detections', [])
                if detections:
                    print("\n📊 Detection Details:")
                    class_counts = {}
                    for det in detections:
                        class_name = det['class_name']
                        class_counts[class_name] = class_counts.get(class_name, 0) + 1
                    
                    for class_name, count in sorted(class_counts.items()):
                        print(f"   • {class_name}: {count}")
                
                # Print compliance details
                compliance = result.get('ppe_compliance', [])
                if compliance:
                    print("\n👷 PPE Compliance:")
                    for idx, worker in enumerate(compliance, 1):
                        status = worker['compliance_status']
                        icon = "✅" if status == 'compliant' else "❌"
                        print(f"   {icon} Worker #{idx}: {status.upper()}")
                        print(f"      Helmet: {'✓' if worker.get('helmet_detected') else '✗'}")
                        print(f"      Vest: {'✓' if worker.get('vest_detected') else '✗'}")
                
                return True
            else:
                self.print_error(f"Detection failed: {response.status_code}")
                self.print_error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            self.print_error(f"Detection exception: {e}")
            return False
    
    def review_violation(self) -> bool:
        """Step 5: Review a violation"""
        self.print_step("5", "Review Violation")
        
        if not self.violations:
            self.print_success("No violations to review - all workers compliant!")
            return True
        
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            
            violation = self.violations[0]
            violation_id = violation['id']
            
            self.print_success(f"Reviewing violation ID: {violation_id}")
            self.print_success(f"Type: {violation['violation_type']}")
            self.print_success(f"Severity: {violation['severity']}")
            
            review_data = {
                "review_status": "confirmed",
                "reviewer_notes": "Automated integration test - violation confirmed"
            }
            
            response = requests.patch(
                f"{API_BASE_URL}/media/violations/{violation_id}/review",
                headers=headers,
                json=review_data
            )
            
            if response.status_code == 200:
                self.print_success("Violation reviewed successfully!")
                return True
            else:
                self.print_error(f"Review failed: {response.status_code}")
                self.print_error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            self.print_error(f"Review exception: {e}")
            return False
    
    def get_summary(self) -> bool:
        """Step 6: Get inspection summary"""
        self.print_step("6", "Get Inspection Summary")
        
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            
            response = requests.get(
                f"{API_BASE_URL}/media/inspections/{self.inspection_id}/summary",
                headers=headers
            )
            
            if response.status_code == 200:
                summary = response.json()
                
                self.print_success("Summary retrieved successfully!")
                print("\n📈 Inspection Summary:")
                print(f"   Total media files: {summary.get('total_media_files', 0)}")
                print(f"   Processed files: {summary.get('processed_files', 0)}")
                print(f"   Total detections: {summary.get('total_detections', 0)}")
                print(f"   Total violations: {summary.get('total_violations', 0)}")
                print(f"   Pending violations: {summary.get('pending_violations', 0)}")
                print(f"   Confirmed violations: {summary.get('confirmed_violations', 0)}")
                print(f"   Compliance rate: {summary.get('compliance_rate', 0)*100:.1f}%")
                
                return True
            else:
                self.print_error(f"Summary failed: {response.status_code}")
                self.print_error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            self.print_error(f"Summary exception: {e}")
            return False
    
    def run_all_tests(self) -> bool:
        """Run all integration tests"""
        print("\n" + "="*70)
        print("CONSTRUCTAI PPE DETECTION - INTEGRATION TEST")
        print("="*70)
        
        steps = [
            ("Login", self.login),
            ("Create Inspection", self.create_inspection),
            ("Upload Image", self.upload_image),
            ("Run AI Detection", self.run_detection),
            ("Review Violation", self.review_violation),
            ("Get Summary", self.get_summary)
        ]
        
        for step_name, step_func in steps:
            if not step_func():
                self.print_error(f"Integration test FAILED at: {step_name}")
                return False
            time.sleep(1)  # Small delay between steps
        
        print("\n" + "="*70)
        print("✅ ALL INTEGRATION TESTS PASSED!")
        print("="*70)
        print("\n🎉 The complete PPE detection workflow is working!")
        print("   • Upload ✓")
        print("   • AI Detection ✓")
        print("   • Violation Review ✓")
        print("   • Summary Statistics ✓")
        print("\n" + "="*70)
        
        return True


def main():
    """Main entry point"""
    print("Checking if backend server is running...")
    
    try:
        response = requests.get(f"{API_BASE_URL.replace('/api/v1', '')}/health", timeout=5)
        if response.status_code != 200:
            print("❌ Backend server is not responding")
            print("   Please start the backend server first:")
            print("   cd backend && uvicorn app.main:app --reload")
            return False
    except:
        print("❌ Cannot connect to backend server at http://localhost:8000")
        print("   Please start the backend server first:")
        print("   cd backend && uvicorn app.main:app --reload")
        return False
    
    print("✅ Backend server is running\n")
    
    tester = IntegrationTester()
    success = tester.run_all_tests()
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
