"""Quick test script to verify login works"""
import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def test_login():
    """Test login endpoint"""
    print("🧪 Testing Login Endpoint...")
    print("=" * 50)
    
    # Test credentials
    credentials = {
        "email": "admin@constructai.com",
        "password": "Admin@123"
    }
    
    try:
        print(f"\n📤 POST {BASE_URL}/auth/login")
        print(f"📋 Data: {json.dumps(credentials, indent=2)}")
        
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json=credentials,
            headers={"Content-Type": "application/json"}
        )
        
        print(f"\n📥 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ LOGIN SUCCESSFUL!")
            print(f"\n🎫 Access Token: {data.get('access_token', 'N/A')[:50]}...")
            print(f"🔐 Token Type: {data.get('token_type', 'N/A')}")
            print(f"\n👤 User Info:")
            user = data.get('user', {})
            print(f"   ID: {user.get('id')}")
            print(f"   Email: {user.get('email')}")
            print(f"   Name: {user.get('full_name')}")
            print(f"   Role: {user.get('role')}")
            print(f"   Active: {user.get('is_active')}")
            
            # Test /auth/me endpoint
            print(f"\n\n🧪 Testing Auth Verification...")
            print("=" * 50)
            token = data.get('access_token')
            me_response = requests.get(
                f"{BASE_URL}/auth/me",
                headers={"Authorization": f"Bearer {token}"}
            )
            print(f"📥 GET /auth/me Status: {me_response.status_code}")
            if me_response.status_code == 200:
                print("✅ TOKEN VERIFICATION SUCCESSFUL!")
                me_data = me_response.json()
                print(f"   Verified User: {me_data.get('email')}")
            else:
                print(f"❌ TOKEN VERIFICATION FAILED")
                print(f"   Error: {me_response.text}")
                
        else:
            print("❌ LOGIN FAILED!")
            print(f"   Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ CONNECTION ERROR!")
        print("   Backend is not running or not accessible")
        print("   Make sure backend is running on http://localhost:8000")
    except Exception as e:
        print(f"❌ UNEXPECTED ERROR: {str(e)}")

if __name__ == "__main__":
    test_login()
