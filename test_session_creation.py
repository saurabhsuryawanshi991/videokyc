#!/usr/bin/env python
"""
Test script for session creation API endpoint
Run this from the backend directory after starting the Django server
"""
import requests
import json
from datetime import datetime, timedelta

# Configuration
BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@gmail.com"
ADMIN_PASSWORD = "your_admin_password_here"  # Replace with your actual password

def get_auth_token(email, password):
    """Get JWT token for authentication"""
    url = f"{BASE_URL}/api/auth/token/"
    data = {
        "email": email,
        "password": password
    }
    response = requests.post(url, json=data)
    if response.status_code == 200:
        return response.json()['access']
    else:
        print(f"Login failed: {response.text}")
        return None

def test_create_session_new_customer(token):
    """Test creating a session for a new customer"""
    print("\n=== Test 1: Create Session for New Customer ===")
    
    url = f"{BASE_URL}/api/sessions/admin/create/"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Schedule for tomorrow at 10 AM
    scheduled_time = (datetime.now() + timedelta(days=1)).replace(hour=10, minute=0, second=0)
    
    data = {
        "customer_email": f"testcustomer_{datetime.now().timestamp()}@example.com",
        "customer_phone": "+91 9876543210",
        "customer_first_name": "Test",
        "customer_last_name": "Customer",
        "scheduled_at": scheduled_time.isoformat()
    }
    
    print(f"Request: POST {url}")
    print(f"Data: {json.dumps(data, indent=2)}")
    
    response = requests.post(url, headers=headers, json=data)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    if response.status_code == 201:
        print("✅ Test PASSED: Session created successfully")
        return response.json()
    else:
        print("❌ Test FAILED")
        return None

def test_create_session_existing_customer(token, existing_email):
    """Test creating a session for an existing customer"""
    print("\n=== Test 2: Create Session for Existing Customer ===")
    
    url = f"{BASE_URL}/api/sessions/admin/create/"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = {
        "customer_email": existing_email,
        "scheduled_at": (datetime.now() + timedelta(hours=2)).isoformat()
    }
    
    print(f"Request: POST {url}")
    print(f"Data: {json.dumps(data, indent=2)}")
    
    response = requests.post(url, headers=headers, json=data)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    if response.status_code == 201:
        print("✅ Test PASSED: Session created for existing customer")
        return response.json()
    else:
        print("❌ Test FAILED")
        return None

def test_validation_errors(token):
    """Test validation errors"""
    print("\n=== Test 3: Validation Errors ===")
    
    url = f"{BASE_URL}/api/sessions/admin/create/"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test with missing email
    data = {
        "customer_phone": "+91 9876543210"
    }
    
    print(f"Request: POST {url}")
    print(f"Data: {json.dumps(data, indent=2)}")
    
    response = requests.post(url, headers=headers, json=data)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    if response.status_code == 400:
        print("✅ Test PASSED: Validation error returned as expected")
    else:
        print("❌ Test FAILED: Expected 400 status code")

def main():
    print("=" * 60)
    print("Session Creation API Test Suite")
    print("=" * 60)
    
    # Get authentication token
    print("\n🔐 Authenticating...")
    token = get_auth_token(ADMIN_EMAIL, ADMIN_PASSWORD)
    
    if not token:
        print("❌ Authentication failed. Please check your credentials.")
        return
    
    print("✅ Authentication successful")
    
    # Run tests
    result1 = test_create_session_new_customer(token)
    
    if result1 and result1.get('session'):
        customer_email = result1['session']['customer']['email']
        test_create_session_existing_customer(token, customer_email)
    
    test_validation_errors(token)
    
    print("\n" + "=" * 60)
    print("Test Suite Complete")
    print("=" * 60)

if __name__ == "__main__":
    main()

