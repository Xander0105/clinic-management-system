#!/usr/bin/env python3
"""
Backend API Testing for Clinic Management System
Tests all endpoints with proper authentication and role-based access control
"""

import requests
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')

# Get backend URL from frontend env
BACKEND_URL = os.environ.get('REACT_APP_BACKEND_URL')
if not BACKEND_URL:
    print("❌ REACT_APP_BACKEND_URL not found in frontend/.env")
    exit(1)

BASE_URL = f"{BACKEND_URL}/api"
print(f"🔗 Testing backend at: {BASE_URL}")

# Test credentials from seeded users
DOCTOR_CREDS = {"username": "dr_smith", "password": "doctor123"}
RECEPTIONIST_CREDS = {"username": "reception_one", "password": "recept123"}

# Global tokens storage
tokens = {}

def test_health_check():
    """Test 1: Health/root endpoint"""
    print("\n🏥 Testing Health Check...")
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200 and response.json().get('message') == 'Clinic API up':
            print("✅ Health check passed")
            return True
        else:
            print("❌ Health check failed")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

def test_auth_login():
    """Test 2: Authentication - Login for both roles"""
    print("\n🔐 Testing Authentication...")
    
    # Test doctor login
    print("Testing doctor login...")
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=DOCTOR_CREDS)
        print(f"Doctor login status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Doctor response: {data}")
            
            if data.get('role') == 'doctor' and 'access_token' in data:
                tokens['doctor'] = data['access_token']
                print("✅ Doctor login successful")
                doctor_success = True
            else:
                print("❌ Doctor login failed - invalid response format")
                doctor_success = False
        else:
            print(f"❌ Doctor login failed with status {response.status_code}")
            print(f"Response: {response.text}")
            doctor_success = False
    except Exception as e:
        print(f"❌ Doctor login error: {e}")
        doctor_success = False
    
    # Test receptionist login
    print("\nTesting receptionist login...")
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=RECEPTIONIST_CREDS)
        print(f"Receptionist login status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Receptionist response: {data}")
            
            if data.get('role') == 'receptionist' and 'access_token' in data:
                tokens['receptionist'] = data['access_token']
                print("✅ Receptionist login successful")
                receptionist_success = True
            else:
                print("❌ Receptionist login failed - invalid response format")
                receptionist_success = False
        else:
            print(f"❌ Receptionist login failed with status {response.status_code}")
            print(f"Response: {response.text}")
            receptionist_success = False
    except Exception as e:
        print(f"❌ Receptionist login error: {e}")
        receptionist_success = False
    
    return doctor_success and receptionist_success

def test_auth_me():
    """Test 3: Authentication - Me endpoint with tokens"""
    print("\n👤 Testing /auth/me endpoint...")
    
    success = True
    
    for role, token in tokens.items():
        print(f"\nTesting /auth/me with {role} token...")
        try:
            headers = {"Authorization": f"Bearer {token}"}
            response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {data}")
                
                if data.get('role') == role:
                    print(f"✅ /auth/me successful for {role}")
                else:
                    print(f"❌ /auth/me failed for {role} - wrong role returned")
                    success = False
            else:
                print(f"❌ /auth/me failed for {role} with status {response.status_code}")
                print(f"Response: {response.text}")
                success = False
        except Exception as e:
            print(f"❌ /auth/me error for {role}: {e}")
            success = False
    
    return success

def test_receptionist_create_patient():
    """Test 4: Receptionist flow - Create new patient"""
    print("\n🏥 Testing Receptionist - Create Patient...")
    
    patient_data = {
        "name": "John Doe",
        "phone": "9999",
        "reason": "Fever"
    }
    
    # Test with receptionist token (should work)
    print("Testing with receptionist token...")
    try:
        headers = {"Authorization": f"Bearer {tokens['receptionist']}"}
        response = requests.post(f"{BASE_URL}/queue/new", json=patient_data, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {data}")
            
            if 'token_number' in data and 'queue_id' in data:
                print("✅ Patient creation successful with receptionist token")
                # Store for later tests
                global created_patient
                created_patient = data
                receptionist_success = True
            else:
                print("❌ Patient creation failed - missing required fields")
                receptionist_success = False
        else:
            print(f"❌ Patient creation failed with status {response.status_code}")
            print(f"Response: {response.text}")
            receptionist_success = False
    except Exception as e:
        print(f"❌ Patient creation error with receptionist: {e}")
        receptionist_success = False
    
    # Test with doctor token (should fail with 403)
    print("\nTesting with doctor token (should fail)...")
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.post(f"{BASE_URL}/queue/new", json=patient_data, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 403:
            print("✅ Doctor token correctly rejected (403)")
            doctor_rejection_success = True
        else:
            print(f"❌ Doctor token should have been rejected with 403, got {response.status_code}")
            print(f"Response: {response.text}")
            doctor_rejection_success = False
    except Exception as e:
        print(f"❌ Error testing doctor token rejection: {e}")
        doctor_rejection_success = False
    
    return receptionist_success and doctor_rejection_success

def test_queue_list():
    """Test 5: Queue list endpoint"""
    print("\n📋 Testing Queue List...")
    
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.get(f"{BASE_URL}/queue/list", headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Queue list response: {data}")
            
            if isinstance(data, list):
                # Check if our created patient is in the list
                found_patient = False
                for item in data:
                    if (item.get('status') == 'queued' and 
                        item.get('patient', {}).get('name') == 'John Doe'):
                        found_patient = True
                        break
                
                if found_patient:
                    print("✅ Queue list successful - created patient found")
                    return True
                else:
                    print("❌ Queue list failed - created patient not found")
                    return False
            else:
                print("❌ Queue list failed - response is not an array")
                return False
        else:
            print(f"❌ Queue list failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Queue list error: {e}")
        return False

def test_doctor_call_next():
    """Test 6: Doctor flow - Call next patient"""
    print("\n👨‍⚕️ Testing Doctor - Call Next...")
    
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.post(f"{BASE_URL}/queue/next", headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Call next response: {data}")
            
            if data and data.get('status') == 'called':
                print("✅ Call next successful - patient status changed to 'called'")
                # Store for completion test
                global called_patient
                called_patient = data
                return True
            else:
                print("❌ Call next failed - patient not properly called")
                return False
        else:
            print(f"❌ Call next failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Call next error: {e}")
        return False

def test_queue_current():
    """Test 7: Get current called patient"""
    print("\n📞 Testing Queue Current...")
    
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.get(f"{BASE_URL}/queue/current", headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Current patient response: {data}")
            
            if data and data.get('status') == 'called':
                print("✅ Queue current successful - called patient returned")
                return True
            else:
                print("❌ Queue current failed - no called patient found")
                return False
        else:
            print(f"❌ Queue current failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Queue current error: {e}")
        return False

def test_doctor_complete():
    """Test 8: Doctor flow - Complete patient"""
    print("\n✅ Testing Doctor - Complete Patient...")
    
    if 'called_patient' not in globals():
        print("❌ No called patient available for completion test")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        complete_data = {"queue_id": called_patient['id']}
        response = requests.post(f"{BASE_URL}/queue/complete", json=complete_data, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Complete response: {data}")
            
            if data.get('status') == 'done':
                print("✅ Complete patient successful - status changed to 'done'")
                return True
            else:
                print("❌ Complete patient failed - status not changed to 'done'")
                return False
        else:
            print(f"❌ Complete patient failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Complete patient error: {e}")
        return False

def test_edge_cases():
    """Test 9: Edge cases"""
    print("\n🔍 Testing Edge Cases...")
    
    success = True
    
    # Test unauthorized access (no token)
    print("Testing unauthorized access...")
    try:
        response = requests.get(f"{BASE_URL}/queue/list")
        print(f"No token status: {response.status_code}")
        
        if response.status_code == 401:
            print("✅ Unauthorized access correctly rejected (401)")
        else:
            print(f"❌ Unauthorized access should return 401, got {response.status_code}")
            success = False
    except Exception as e:
        print(f"❌ Error testing unauthorized access: {e}")
        success = False
    
    # Test call next when no queued patients
    print("\nTesting call next with no queued patients...")
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.post(f"{BASE_URL}/queue/next", headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {data}")
            
            if data is None:
                print("✅ Call next with no patients correctly returns null")
            else:
                print("❌ Call next with no patients should return null")
                success = False
        else:
            print(f"❌ Call next with no patients failed with status {response.status_code}")
            success = False
    except Exception as e:
        print(f"❌ Error testing call next with no patients: {e}")
        success = False
    
    return success

def main():
    """Run all tests"""
    print("🚀 Starting Backend API Tests for Clinic Management System")
    print("=" * 60)
    
    test_results = []
    
    # Run all tests
    test_results.append(("Health Check", test_health_check()))
    test_results.append(("Auth Login", test_auth_login()))
    test_results.append(("Auth Me", test_auth_me()))
    test_results.append(("Receptionist Create Patient", test_receptionist_create_patient()))
    test_results.append(("Queue List", test_queue_list()))
    test_results.append(("Doctor Call Next", test_doctor_call_next()))
    test_results.append(("Queue Current", test_queue_current()))
    test_results.append(("Doctor Complete", test_doctor_complete()))
    test_results.append(("Edge Cases", test_edge_cases()))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:<30} {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\nTotal: {passed + failed} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    
    if failed == 0:
        print("\n🎉 All tests passed!")
        return True
    else:
        print(f"\n⚠️  {failed} test(s) failed!")
        return False

if __name__ == "__main__":
    main()