import requests
import uuid
import sys
import os

# Add project root to sys.path to allow importing app
sys.path.append(os.getcwd())

BASE_URL = "http://127.0.0.1:8000"

def test_flow():
    # 1. Start Server (Assumed running)
    print("Testing Conversation Flow...")
    
    # Register and Login to get valid Business ID
    email = f"test_{uuid.uuid4()}@example.com"
    password = "Password123!"
    
    print(f"Registering user {email}...")
    try:
        # Register
        requests.post(f"{BASE_URL}/auth/registro", json={
            "email": email,
            "password": password,
            "nombre": "Test User",
            "telefono": "1122334455"
        })
        
        # We need to verify email/phone manually in DB or just bypass?
        # Only login checks verification?
        # app/routers/auth.py: line 411: check email_verified.
        
        # Hack: Login might fail if not verified.
        # But we are in dev mode. 
        # Actually, let's use a workaround or creating business directly?
        # No, better to rely on API.
        
        # Wait, I cannot verify easily without reading DB or logs for code.
        # I can use a simpler approach: 
        # Create a user directly via Models if I could run script in backend context.
        # But this script runs externally via requests.
        
        # Alternative: The verification script can import crud and create user/business directly since it is in tests/ folder?
        # Yes, if run with python tests/verify... it can import app.
        
        from app.database import SessionLocal
        from app import crud, models
        
        db = SessionLocal()
        import random
        phone = f"11{random.randint(10000000, 99999999)}"
        # Set password
        from app.services.password_service import PasswordService
        pwd_hash = PasswordService.hash_password(password)
        
        user = crud.create_user(db, phone=phone, email=email, name="Test", password_hash=pwd_hash)
        # Manually verify
        user.email_verified = True
        user.phone_verified = True
        db.commit()
        
        # Create Business
        business = crud.create_business(db, owner_user_id=user.id, archetype="test")
        business_id = business.id
        print(f"Created Business: {business_id}")
        
    except Exception as e:
        import traceback
        with open("verification_error.log", "w") as f:
            traceback.print_exc(file=f)
        print(f"Setup failed: {e}")
        return

    # 2. Check initial status
    print(f"Checking status for business {business_id}...")
    try:
        resp = requests.get(f"{BASE_URL}/periodic/status/{business_id}")
        if resp.status_code != 200:
             print(f"Status check failed: {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"Connection failed: {e}")
        return

    # 3. Start Weekly
    print("Starting Weekly Decision...")
    resp = requests.post(f"{BASE_URL}/periodic/weekly/start", json={"business_id": business_id})
    if resp.status_code == 200:
        data = resp.json()
        conversation_id = data.get("conversation_id")
        print(f"Weekly started. Conversation ID: {conversation_id}")
        
        # 4. Send Message to Conversation
        print("Sending message...")
        msg_payload = {
            "user_id": user.id,
            "business_id": business_id,
            "conversation_id": conversation_id,
            "message": "Hola, quiero analizar mis ventas.",
            "channel": "web"
        }
        resp = requests.post(f"{BASE_URL}/chat", json=msg_payload)
        if resp.status_code == 200:
            print("Message sent successfully.")
            chat_resp = resp.json()
            print(f"Agent response: {chat_resp.get('agent_message')}")
            
            # 5. Get Messages
            print("Retrieving history...")
            resp = requests.get(f"{BASE_URL}/conversations/{conversation_id}/messages")
            if resp.status_code == 200:
                msgs = resp.json()
                print(f"Retrieved {len(msgs)} messages.")
            else:
                print(f"Failed to get messages: {resp.status_code}")
        else:
            print(f"Failed to send message: {resp.status_code} - {resp.text}")
            
    else:
        print(f"Failed to start weekly: {resp.status_code} - {resp.text}")

if __name__ == "__main__":
    test_flow()
