# How Customers Join KYC Sessions

## 📋 Overview

This document explains the complete flow of how customers join and participate in Video KYC sessions.

## 🔄 Complete Session Flow

### Step 1: Session Creation (Admin/Supervisor)

**Who:** Admin or Bank Supervisor  
**Where:** Sessions Page → "New Session" button

1. Admin logs in to the system
2. Navigates to Sessions page
3. Clicks "New Session" button
4. Fills in customer details:
   - Customer Email (required)
   - Customer Phone (optional)
   - First Name (required for new customers)
   - Last Name (required for new customers)
   - Scheduled Date/Time (optional)
5. Clicks "Create Session"

**What Happens:**
- System checks if customer exists by email
- If customer doesn't exist:
  - Creates new customer account
  - Generates random password
  - Sets role as CUSTOMER
- Creates KYC session with status "SCHEDULED"
- Returns session details

### Step 2: Customer Notification (CURRENTLY MANUAL)

**Current State:** ⚠️ Email notification is NOT yet implemented

**Manual Process:**
1. Admin manually shares credentials with customer:
   - Email: customer@example.com
   - Password: (the auto-generated password)
   - Session Link: `http://localhost:3000/sessions`

**Future Enhancement:** 
- Automatic email with login credentials
- Direct session join link
- SMS notification

### Step 3: Customer Login

**Who:** Customer  
**Where:** Login Page (`http://localhost:3000/login`)

1. Customer receives credentials from admin
2. Navigates to login page
3. Enters email and password
4. Clicks "Sign In"
5. System authenticates and redirects to dashboard

### Step 4: Customer Views Sessions

**Who:** Customer  
**Where:** Dashboard → Sessions Page

1. Customer clicks "Sessions" in sidebar
2. System shows list of customer's sessions
3. Customer sees sessions with status:
   - **SCHEDULED** - Session is scheduled for future
   - **WAITING** - Ready to join, waiting for officer
   - **IN_PROGRESS** - Currently active

### Step 5: Customer Joins Session

**Who:** Customer  
**Where:** Session Detail Page

**Option A: From Sessions List**
1. Customer clicks on a session row
2. Opens Session Detail page
3. Clicks "Join KYC Session" button (if status is WAITING or IN_PROGRESS)

**Option B: Direct Link**
1. Customer navigates to `/kyc/customer/{sessionId}`
2. System loads the KYC interface

**What Happens:**
1. Browser requests camera and microphone permissions
2. Customer grants permissions
3. Local video stream starts
4. WebSocket connection established to backend
5. Customer sends join message: `{type: 'join', role: 'customer'}`
6. Customer waits for bank officer to join

### Step 6: Bank Officer Joins

**Who:** Bank Officer/Supervisor  
**Where:** Sessions Page → Session Detail

1. Officer logs in to system
2. Navigates to Sessions page
3. Finds the customer's session (status: WAITING)
4. Clicks on the session
5. Clicks "Join KYC Session" button
6. System calls `/api/sessions/{id}/start/`
7. Session status changes to "IN_PROGRESS"
8. Officer's video interface loads
9. WebSocket connection established
10. Officer sends join message: `{type: 'join', role: 'officer'}`

### Step 7: WebRTC Connection Established

**What Happens Automatically:**

1. **Officer creates WebRTC offer:**
   - Officer's browser creates RTCPeerConnection
   - Generates SDP offer
   - Sends offer via WebSocket to backend
   - Backend forwards to customer

2. **Customer creates answer:**
   - Customer receives offer
   - Sets remote description
   - Creates SDP answer
   - Sends answer via WebSocket to backend
   - Backend forwards to officer

3. **ICE candidates exchange:**
   - Both parties exchange ICE candidates
   - NAT traversal negotiation
   - Best connection path established

4. **Video call connected!**
   - Peer-to-peer video/audio streaming
   - Both parties can see and hear each other

### Step 8: KYC Process

**Customer Side:**
1. **Consent Form** - Customer gives consent for KYC
2. **Document Upload** - Customer uploads ID documents
3. **Live Verification** - Officer verifies customer via video
4. **Completion** - Session ends

**Officer Side:**
1. **Start Recording** - Officer starts session recording
2. **Verify Identity** - Officer asks questions, verifies documents
3. **AI Verification** - System runs face matching, liveness detection
4. **Risk Assessment** - System calculates risk score
5. **End Session** - Officer ends the session
6. **Approve/Reject** - Officer or supervisor makes final decision

## 🔑 Current Implementation Status

### ✅ Implemented Features

- Session creation by admin
- Customer account auto-creation
- Session listing for customers
- Join session button
- WebRTC video call setup
- WebSocket signaling
- Camera/microphone access
- Video call interface
- Session status management

### ⚠️ Missing Features (Manual Workaround Required)

1. **Email Notification System**
   - **Current:** Admin must manually share credentials
   - **Future:** Automatic email with login link

2. **Password Reset**
   - **Current:** Admin must create new session or manually reset
   - **Future:** Self-service password reset

3. **SMS Notification**
   - **Current:** No SMS alerts
   - **Future:** SMS with session reminders

4. **Customer Dashboard**
   - **Current:** Basic session list
   - **Future:** Enhanced dashboard with session history, documents

## 🧪 Testing the Flow

### Test Scenario: Complete Session Flow

**Prerequisites:**
- Backend running on `http://localhost:8000`
- Frontend running on `http://localhost:3000`
- Admin account created

**Steps:**

1. **Create Session (as Admin)**
   ```
   Login: admin@gmail.com
   Navigate to: Sessions → New Session
   Fill:
     - Email: testcustomer@example.com
     - Phone: +91 9876543210
     - First Name: Test
     - Last Name: Customer
   Click: Create Session
   ```

2. **Note the Auto-Generated Password**
   - Check Django console logs for password
   - Or check database: `SELECT * FROM users_user WHERE email='testcustomer@example.com';`

3. **Login as Customer**
   ```
   Logout from admin
   Login:
     - Email: testcustomer@example.com
     - Password: [auto-generated password]
   ```

4. **Join Session (as Customer)**
   ```
   Navigate to: Sessions
   Click on: The session you created
   Click: Join KYC Session
   Allow: Camera and Microphone permissions
   Wait: For officer to join
   ```

5. **Join Session (as Officer)**
   ```
   Open new browser/incognito window
   Login: admin@gmail.com (or bank officer account)
   Navigate to: Sessions
   Click on: The same session
   Click: Join KYC Session
   ```

6. **Verify Video Call**
   - Both parties should see each other's video
   - Audio should work
   - Controls (mute, video off, end call) should work

## 📧 Future: Email Notification Implementation

When implemented, the email will contain:

```
Subject: Your Video KYC Session is Ready

Dear [Customer Name],

Your Video KYC session has been scheduled.

Login Credentials:
- Email: customer@example.com
- Password: [auto-generated]

Session Details:
- Reference: KYC-2026-001234
- Scheduled: 2026-02-25 10:00 AM

Join Session:
Click here to join: http://localhost:3000/sessions

Please ensure:
✓ Good internet connection
✓ Well-lit room
✓ Valid ID documents ready
✓ Camera and microphone working

Thank you,
VideoKYC Team
```

## 🔒 Security Notes

1. **Auto-generated passwords** are secure random strings
2. **JWT tokens** expire after configured time
3. **WebSocket connections** require authentication
4. **Session access** is restricted to participants only
5. **Video streams** are peer-to-peer (not stored on server during call)
6. **Recordings** are stored securely with encryption

