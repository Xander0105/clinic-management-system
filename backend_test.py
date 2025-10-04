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

def test_patient_profiles_queue_linkage():
    """Test 9: Patient Profiles - Queue linkage with patient_id"""
    print("\n👥 Testing Patient Profiles - Queue Linkage...")
    
    success = True
    
    # Test 1: Create patient Alice and verify patient_id is returned
    print("Testing queue/new with Alice - should return patient_id...")
    alice_data = {
        "name": "Alice",
        "phone": "1001", 
        "reason": "Cough"
    }
    
    try:
        headers = {"Authorization": f"Bearer {tokens['receptionist']}"}
        response = requests.post(f"{BASE_URL}/queue/new", json=alice_data, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {data}")
            
            if 'patient_id' in data and data['patient_id']:
                print("✅ Queue/new returns patient_id for Alice")
                global alice_patient_id, alice_queue_id
                alice_patient_id = data['patient_id']
                alice_queue_id = data['queue_id']
            else:
                print("❌ Queue/new failed - missing patient_id")
                success = False
        else:
            print(f"❌ Queue/new failed with status {response.status_code}")
            print(f"Response: {response.text}")
            success = False
    except Exception as e:
        print(f"❌ Queue/new error: {e}")
        success = False
    
    # Test 2: Create another entry with same phone but different name (upsert test)
    print("\nTesting queue/new with same phone, different name (upsert)...")
    alice_updated_data = {
        "name": "Alice Smith",  # Different name
        "phone": "1001",        # Same phone
        "reason": "Follow-up"
    }
    
    try:
        headers = {"Authorization": f"Bearer {tokens['receptionist']}"}
        response = requests.post(f"{BASE_URL}/queue/new", json=alice_updated_data, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {data}")
            
            if 'patient_id' in data and data['patient_id'] == alice_patient_id:
                print("✅ Queue/new upsert successful - same patient_id returned")
                global alice_queue_id_2
                alice_queue_id_2 = data['queue_id']
            else:
                print("❌ Queue/new upsert failed - different patient_id returned")
                success = False
        else:
            print(f"❌ Queue/new upsert failed with status {response.status_code}")
            print(f"Response: {response.text}")
            success = False
    except Exception as e:
        print(f"❌ Queue/new upsert error: {e}")
        success = False
    
    return success

def test_patients_list_and_search():
    """Test 10: Patient Profiles - List and search patients"""
    print("\n🔍 Testing Patient Profiles - List and Search...")
    
    success = True
    
    # Test 1: GET /api/patients with no query (should list all patients including Alice)
    print("Testing GET /api/patients (no query)...")
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.get(f"{BASE_URL}/patients", headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Patients list response: {len(data)} patients found")
            
            # Look for Alice in the list
            alice_found = False
            for patient in data:
                if patient.get('phone') == '1001':
                    alice_found = True
                    print(f"Found Alice: {patient}")
                    break
            
            if alice_found:
                print("✅ Patients list successful - Alice found")
            else:
                print("❌ Patients list failed - Alice not found")
                success = False
        else:
            print(f"❌ Patients list failed with status {response.status_code}")
            print(f"Response: {response.text}")
            success = False
    except Exception as e:
        print(f"❌ Patients list error: {e}")
        success = False
    
    # Test 2: GET /api/patients?q=Ali (case-insensitive search)
    print("\nTesting GET /api/patients?q=Ali (search)...")
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.get(f"{BASE_URL}/patients?q=Ali", headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Search response: {len(data)} patients found")
            
            # Should find Alice (case-insensitive)
            alice_found = False
            for patient in data:
                if 'Ali' in patient.get('name', ''):
                    alice_found = True
                    print(f"Found Alice via search: {patient}")
                    break
            
            if alice_found:
                print("✅ Patient search successful - Alice found with 'Ali' query")
            else:
                print("❌ Patient search failed - Alice not found with 'Ali' query")
                success = False
        else:
            print(f"❌ Patient search failed with status {response.status_code}")
            print(f"Response: {response.text}")
            success = False
    except Exception as e:
        print(f"❌ Patient search error: {e}")
        success = False
    
    return success

def test_patient_get_and_history():
    """Test 11: Patient Profiles - Get patient and history"""
    print("\n📋 Testing Patient Profiles - Get Patient and History...")
    
    success = True
    
    if 'alice_patient_id' not in globals():
        print("❌ Alice patient_id not available for testing")
        return False
    
    # Test 1: GET /api/patients/{patient_id}
    print(f"Testing GET /api/patients/{alice_patient_id}...")
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.get(f"{BASE_URL}/patients/{alice_patient_id}", headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Patient profile response: {data}")
            
            if data.get('id') == alice_patient_id and data.get('phone') == '1001':
                print("✅ Get patient successful - correct patient returned")
            else:
                print("❌ Get patient failed - incorrect patient data")
                success = False
        else:
            print(f"❌ Get patient failed with status {response.status_code}")
            print(f"Response: {response.text}")
            success = False
    except Exception as e:
        print(f"❌ Get patient error: {e}")
        success = False
    
    # Test 2: GET /api/patients/{patient_id}/history
    print(f"\nTesting GET /api/patients/{alice_patient_id}/history...")
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.get(f"{BASE_URL}/patients/{alice_patient_id}/history", headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Patient history response: {len(data)} visits found")
            
            # Should include the queue entries we created
            queue_entries_found = 0
            for visit in data:
                if visit.get('patient_id') == alice_patient_id:
                    queue_entries_found += 1
                    print(f"Found queue entry: {visit.get('id')} - Status: {visit.get('status')}")
            
            if queue_entries_found >= 2:  # We created 2 queue entries for Alice
                print("✅ Patient history successful - queue entries found with correct patient_id")
            else:
                print(f"❌ Patient history failed - expected 2+ entries, found {queue_entries_found}")
                success = False
        else:
            print(f"❌ Patient history failed with status {response.status_code}")
            print(f"Response: {response.text}")
            success = False
    except Exception as e:
        print(f"❌ Patient history error: {e}")
        success = False
    
    return success

def test_patient_upsert():
    """Test 12: Patient Profiles - Upsert endpoint"""
    print("\n✏️ Testing Patient Profiles - Upsert Endpoint...")
    
    success = True
    
    if 'alice_patient_id' not in globals():
        print("❌ Alice patient_id not available for testing")
        return False
    
    # Test: POST /api/patients/upsert to update notes
    print("Testing POST /api/patients/upsert to update notes...")
    upsert_data = {
        "name": "Alice Smith",
        "phone": "1001",
        "notes": "Patient has chronic cough, prescribed medication"
    }
    
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.post(f"{BASE_URL}/patients/upsert", json=upsert_data, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Upsert response: {data}")
            
            if data.get('notes') == upsert_data['notes'] and data.get('id') == alice_patient_id:
                print("✅ Patient upsert successful - notes updated")
                
                # Verify by getting the patient again
                print("Verifying notes update with GET...")
                get_response = requests.get(f"{BASE_URL}/patients/{alice_patient_id}", headers=headers)
                if get_response.status_code == 200:
                    get_data = get_response.json()
                    if get_data.get('notes') == upsert_data['notes']:
                        print("✅ Notes update confirmed via GET")
                    else:
                        print("❌ Notes update not confirmed via GET")
                        success = False
                else:
                    print("❌ Failed to verify notes update")
                    success = False
            else:
                print("❌ Patient upsert failed - notes not updated correctly")
                success = False
        else:
            print(f"❌ Patient upsert failed with status {response.status_code}")
            print(f"Response: {response.text}")
            success = False
    except Exception as e:
        print(f"❌ Patient upsert error: {e}")
        success = False
    
    return success

def test_patient_security():
    """Test 13: Patient Profiles - Security (Authorization required)"""
    print("\n🔒 Testing Patient Profiles - Security...")
    
    success = True
    
    # Test endpoints without Authorization header
    endpoints_to_test = [
        ("GET", "/patients", None),
        ("POST", "/patients/upsert", {"name": "Test", "phone": "123"}),
        ("GET", f"/patients/{alice_patient_id if 'alice_patient_id' in globals() else 'test-id'}", None),
        ("GET", f"/patients/{alice_patient_id if 'alice_patient_id' in globals() else 'test-id'}/history", None)
    ]
    
    for method, endpoint, data in endpoints_to_test:
        print(f"\nTesting {method} {endpoint} without Authorization...")
        try:
            if method == "GET":
                response = requests.get(f"{BASE_URL}{endpoint}")
            elif method == "POST":
                response = requests.post(f"{BASE_URL}{endpoint}", json=data)
            
            print(f"Status: {response.status_code}")
            
            if response.status_code in [401, 403]:
                print(f"✅ {method} {endpoint} correctly rejected without auth")
            else:
                print(f"❌ {method} {endpoint} should require auth, got {response.status_code}")
                success = False
        except Exception as e:
            print(f"❌ Error testing {method} {endpoint}: {e}")
            success = False
    
    # Test with wrong role (if applicable - but according to requirements, both roles are allowed)
    print("\nTesting patient endpoints with both doctor and receptionist roles...")
    test_endpoints = [
        ("GET", "/patients", None),
        ("GET", f"/patients/{alice_patient_id if 'alice_patient_id' in globals() else 'test-id'}", None)
    ]
    
    for role in ['doctor', 'receptionist']:
        for method, endpoint, data in test_endpoints:
            try:
                headers = {"Authorization": f"Bearer {tokens[role]}"}
                if method == "GET":
                    response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
                
                print(f"{role} access to {endpoint}: {response.status_code}")
                
                if response.status_code == 200:
                    print(f"✅ {role} can access {endpoint}")
                else:
                    print(f"❌ {role} cannot access {endpoint} (status: {response.status_code})")
                    # Note: According to requirements, both roles should be allowed
            except Exception as e:
                print(f"❌ Error testing {role} access to {endpoint}: {e}")
    
    return success

def test_existing_flows_verification():
    """Test 14: Verify existing flows still work"""
    print("\n🔄 Testing Existing Flows - Verification...")
    
    success = True
    
    # Test existing queue endpoints still work
    print("Testing existing queue/billing endpoints...")
    
    # Create a new patient for testing
    test_patient = {
        "name": "Bob Wilson",
        "phone": "2002",
        "reason": "Checkup"
    }
    
    try:
        # Test queue/new
        headers = {"Authorization": f"Bearer {tokens['receptionist']}"}
        response = requests.post(f"{BASE_URL}/queue/new", json=test_patient, headers=headers)
        if response.status_code == 200:
            print("✅ queue/new still working")
            test_queue_data = response.json()
        else:
            print(f"❌ queue/new failed: {response.status_code}")
            success = False
            return success
        
        # Test queue/list
        response = requests.get(f"{BASE_URL}/queue/list", headers=headers)
        if response.status_code == 200:
            print("✅ queue/list still working")
        else:
            print(f"❌ queue/list failed: {response.status_code}")
            success = False
        
        # Test queue/next (doctor)
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        response = requests.post(f"{BASE_URL}/queue/next", headers=headers)
        if response.status_code == 200:
            print("✅ queue/next still working")
            next_data = response.json()
        else:
            print(f"❌ queue/next failed: {response.status_code}")
            success = False
            return success
        
        # Test queue/current
        response = requests.get(f"{BASE_URL}/queue/current", headers=headers)
        if response.status_code == 200:
            print("✅ queue/current still working")
        else:
            print(f"❌ queue/current failed: {response.status_code}")
            success = False
        
        # Test queue/complete
        if next_data:
            complete_data = {"queue_id": next_data['id']}
            response = requests.post(f"{BASE_URL}/queue/complete", json=complete_data, headers=headers)
            if response.status_code == 200:
                print("✅ queue/complete still working")
            else:
                print(f"❌ queue/complete failed: {response.status_code}")
                success = False
        
        # Test billing endpoints
        if 'test_queue_data' in locals():
            # Test billing/by-queue
            response = requests.get(f"{BASE_URL}/billing/by-queue/{test_queue_data['queue_id']}", headers=headers)
            if response.status_code == 200:
                print("✅ billing/by-queue still working")
            else:
                print(f"❌ billing/by-queue failed: {response.status_code}")
                success = False
            
            # Test billing/add-item
            bill_item = {
                "queue_id": test_queue_data['queue_id'],
                "description": "Consultation",
                "amount": 50.0,
                "quantity": 1
            }
            response = requests.post(f"{BASE_URL}/billing/add-item", json=bill_item, headers=headers)
            if response.status_code == 200:
                print("✅ billing/add-item still working")
            else:
                print(f"❌ billing/add-item failed: {response.status_code}")
                success = False
    
    except Exception as e:
        print(f"❌ Error testing existing flows: {e}")
        success = False
    
    return success

def test_edge_cases():
    """Test 15: Edge cases"""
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
    print("Including Patient Profiles v1 Testing")
    print("=" * 60)
    
    test_results = []
    
    # Run all tests - Original tests first
    test_results.append(("Health Check", test_health_check()))
    test_results.append(("Auth Login", test_auth_login()))
    test_results.append(("Auth Me", test_auth_me()))
    test_results.append(("Receptionist Create Patient", test_receptionist_create_patient()))
    test_results.append(("Queue List", test_queue_list()))
    test_results.append(("Doctor Call Next", test_doctor_call_next()))
    test_results.append(("Queue Current", test_queue_current()))
    test_results.append(("Doctor Complete", test_doctor_complete()))
    
    # New Patient Profiles v1 tests
    test_results.append(("Patient Profiles - Queue Linkage", test_patient_profiles_queue_linkage()))
    test_results.append(("Patient Profiles - List & Search", test_patients_list_and_search()))
    test_results.append(("Patient Profiles - Get & History", test_patient_get_and_history()))
    test_results.append(("Patient Profiles - Upsert", test_patient_upsert()))
    test_results.append(("Patient Profiles - Security", test_patient_security()))
    test_results.append(("Existing Flows Verification", test_existing_flows_verification()))
    test_results.append(("Edge Cases", test_edge_cases()))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:<35} {status}")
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