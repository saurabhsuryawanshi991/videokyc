# RBI-Compliant Video KYC (V-CIP) System

## Complete Technical Documentation

### Version: 1.0.0
### Last Updated: February 2026

---

## Table of Contents

1. [Overview](#1-overview)
2. [Architecture](#2-architecture)
3. [Technology Stack](#3-technology-stack)
4. [Backend Implementation](#4-backend-implementation)
5. [Frontend Implementation](#5-frontend-implementation)
6. [WebRTC & Real-time Communication](#6-webrtc--real-time-communication)
7. [RBI Compliance Features](#7-rbi-compliance-features)
8. [Security Implementation](#8-security-implementation)
9. [Database Schema](#9-database-schema)
10. [API Reference](#10-api-reference)
11. [Deployment Guide](#11-deployment-guide)
12. [Testing](#12-testing)
13. [Troubleshooting](#13-troubleshooting)

---

## 1. Overview

### 1.1 Purpose

This system implements a **Video-based Customer Identification Process (V-CIP)** compliant with Reserve Bank of India (RBI) guidelines for digital KYC verification. It enables banks and financial institutions to conduct real-time video verification of customers remotely.

### 1.2 Key Features

- **Live Video KYC Sessions**: Real-time video calls between bank officers and customers
- **Identity Document Verification**: PAN/Aadhaar OCR extraction and validation
- **Liveness Detection**: Random phrase verification and movement challenges
- **Face Matching**: Compare live face with ID document photo
- **Geo-tagging**: Capture customer location during verification
- **Recording & Storage**: Secure video recording with 10-year retention
- **Audit Trail**: Immutable, hash-chained audit logs
- **Fraud Detection**: AI-powered risk scoring engine

### 1.3 RBI Compliance

The system adheres to RBI's V-CIP guidelines including:
- Mandatory video recording of entire session
- Customer consent capture before session
- Geo-location and IP address logging
- Random phrase verification for liveness
- Minimum 10-year retention of recordings
- End-to-end encryption of data
- Tamper-proof audit trails

---

## 2. Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND                                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │   React 18  │  │ Material UI │  │Redux Toolkit│  │  WebRTC     │    │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ HTTPS / WSS
┌────────────────────────────────┼────────────────────────────────────────┐
│                         NGINX REVERSE PROXY                              │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
        ┌────────────────────────┼────────────────────────────────┐
        │                        │                                │
        ▼                        ▼                                ▼
┌───────────────┐      ┌─────────────────┐              ┌─────────────────┐
│  Django REST  │      │ Django Channels │              │     Celery      │
│  Framework    │      │   (WebSocket)   │              │    Workers      │
└───────┬───────┘      └────────┬────────┘              └────────┬────────┘
        │                       │                                │
        └───────────────────────┼────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        │                       │                       │
        ▼                       ▼                       ▼
┌───────────────┐      ┌───────────────┐      ┌───────────────┐
│  SQL Server   │      │     Redis     │      │ File Storage  │
│  (Database)   │      │ (Cache/Broker)│      │  (Recordings) │
└───────────────┘      └───────────────┘      └───────────────┘
```

### 2.2 Component Interaction Flow

```
Customer                    Bank Officer                 System
    │                            │                          │
    │──── Request KYC Session ───┼─────────────────────────▶│
    │                            │                          │
    │                            │◀──── Session Created ────│
    │                            │                          │
    │◀───── Session Link ────────┼──────────────────────────│
    │                            │                          │
    │──── Join Session ──────────┼─────────────────────────▶│
    │                            │                          │
    │◀═══════════ WebRTC P2P Connection ══════════════════▶│
    │                            │                          │
    │──── Give Consent ──────────┼─────────────────────────▶│
    │                            │                          │
    │                            │──── Start Recording ────▶│
    │                            │                          │
    │◀──── Display Phrase ───────│                          │
    │                            │                          │
    │──── Speak Phrase ──────────┼─────────────────────────▶│
    │                            │                          │
    │◀──── Movement Challenge ───│                          │
    │                            │                          │
    │──── Upload ID Document ────┼─────────────────────────▶│
    │                            │           │              │
    │                            │           │ OCR + Face   │
    │                            │           │ Matching     │
    │                            │           ▼              │
    │                            │◀─── Verification Result ─│
    │                            │                          │
    │                            │──── Approve/Reject ─────▶│
    │                            │                          │
    │◀───── Session Complete ────┼──────────────────────────│
```

---

## 3. Technology Stack

### 3.1 Backend Technologies

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11 | Core programming language |
| Django | 4.2 | Web framework |
| Django REST Framework | 3.14 | REST API development |
| Django Channels | 4.0 | WebSocket support |
| Celery | 5.3 | Async task processing |
| Redis | 7.x | Cache, message broker, channel layer |
| mssql-django | 1.3 | SQL Server database driver |
| SimpleJWT | 5.3 | JWT authentication |
| Pillow | 10.x | Image processing |
| pytesseract | 0.3 | OCR text extraction |
| face_recognition | 1.3 | Facial recognition |
| OpenCV | 4.8 | Computer vision |
| FFmpeg | 6.x | Video processing |

### 3.2 Frontend Technologies

| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.2 | UI framework |
| TypeScript | 5.x | Type-safe JavaScript |
| Material UI | 5.14 | Component library |
| Redux Toolkit | 1.9 | State management |
| Redux Persist | 6.0 | State persistence |
| Axios | 1.5 | HTTP client |
| WebRTC | Native | Peer-to-peer video |
| Vite | 4.x | Build tool |

### 3.3 Infrastructure

| Technology | Purpose |
|------------|---------|
| Docker | Containerization |
| Docker Compose | Multi-container orchestration |
| Nginx | Reverse proxy, static files |
| SQL Server | Primary database |
| Redis | Caching, WebSocket channels, Celery broker |

---

## 4. Backend Implementation

### 4.1 Project Structure

```
backend/
├── config/                     # Project configuration
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py            # Base settings
│   │   └── production.py      # Production overrides
│   ├── asgi.py                # ASGI config (WebSocket)
│   ├── celery.py              # Celery configuration
│   ├── routing.py             # WebSocket URL routing
│   ├── urls.py                # URL configuration
│   └── wsgi.py                # WSGI config
├── users/                      # User management app
├── sessions/                   # KYC sessions app
├── verification/               # Verification logic app
├── recording/                  # Video recording app
├── transcript/                 # Speech-to-text app
├── audit/                      # Audit logging app
├── risk/                       # Fraud detection app
├── manage.py
├── requirements.txt
└── Dockerfile
```

### 4.2 Users App

**Purpose**: Manages user authentication, roles, and permissions.

**Models**:

```python
class User(AbstractUser):
    """Custom user model with KYC-specific fields."""

    class Role(models.TextChoices):
        CUSTOMER = 'CUSTOMER', 'Customer'
        BANK_OFFICER = 'BANK_OFFICER', 'Bank Officer'
        BANK_SUPERVISOR = 'BANK_SUPERVISOR', 'Bank Supervisor'
        ADMIN = 'ADMIN', 'Administrator'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    role = models.CharField(max_length=20, choices=Role.choices)
    phone_number = models.CharField(max_length=15, unique=True)
    aadhaar_number = models.CharField(max_length=12)  # Encrypted
    pan_number = models.CharField(max_length=10)      # Encrypted
    date_of_birth = models.DateField()
    address = models.TextField()
    is_verified = models.BooleanField(default=False)
```

**Endpoints**:

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/users/register/` | User registration |
| POST | `/api/auth/token/` | JWT login |
| POST | `/api/auth/token/refresh/` | Refresh token |
| GET | `/api/users/me/` | Current user profile |
| PUT | `/api/users/me/` | Update profile |

**Permissions**:

```python
class IsAdmin(BasePermission):
    """Allow only admin users."""
    def has_permission(self, request, view):
        return request.user.role == 'ADMIN'

class IsBankOfficer(BasePermission):
    """Allow bank officers and above."""
    def has_permission(self, request, view):
        return request.user.role in ['BANK_OFFICER', 'BANK_SUPERVISOR', 'ADMIN']

class CanConductKYC(BasePermission):
    """Allow users who can conduct KYC sessions."""
    def has_permission(self, request, view):
        return request.user.role in ['BANK_OFFICER', 'BANK_SUPERVISOR']
```

### 4.3 Sessions App

**Purpose**: Manages Video KYC session lifecycle.

**Models**:

```python
class Session(models.Model):
    """Video KYC Session with RBI compliance fields."""

    class Status(models.TextChoices):
        SCHEDULED = 'SCHEDULED', 'Scheduled'
        WAITING = 'WAITING', 'Waiting for Customer'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        VERIFICATION_PENDING = 'VERIFICATION_PENDING', 'Verification Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        CANCELLED = 'CANCELLED', 'Cancelled'
        EXPIRED = 'EXPIRED', 'Expired'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    customer = models.ForeignKey(User, related_name='customer_sessions')
    bank_officer = models.ForeignKey(User, related_name='officer_sessions')
    status = models.CharField(max_length=25, choices=Status.choices)

    # RBI Compliance Fields
    customer_ip_address = models.GenericIPAddressField()
    customer_latitude = models.DecimalField(max_digits=10, decimal_places=8)
    customer_longitude = models.DecimalField(max_digits=11, decimal_places=8)
    customer_geo_address = models.TextField()
    consent_given = models.BooleanField(default=False)
    consent_timestamp = models.DateTimeField(null=True)
    consent_ip_address = models.GenericIPAddressField(null=True)

    # Session Metadata
    scheduled_at = models.DateTimeField()
    started_at = models.DateTimeField(null=True)
    ended_at = models.DateTimeField(null=True)
    duration_seconds = models.IntegerField(null=True)

    # Verification Results
    face_match_score = models.FloatField(null=True)
    id_verification_passed = models.BooleanField(default=False)
    liveness_verified = models.BooleanField(default=False)
    overall_risk_score = models.FloatField(null=True)

    # Officer Decision
    officer_remarks = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
```

**Session State Machine**:

```
    ┌──────────┐
    │ SCHEDULED│
    └────┬─────┘
         │ Customer joins
         ▼
    ┌──────────┐
    │ WAITING  │
    └────┬─────┘
         │ Both parties connected
         ▼
    ┌────────────┐
    │IN_PROGRESS │
    └────┬───────┘
         │ Verification complete
         ▼
    ┌─────────────────────┐
    │VERIFICATION_PENDING │
    └────┬────────────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌────────┐ ┌────────┐
│APPROVED│ │REJECTED│
└────────┘ └────────┘
```

**Endpoints**:

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/sessions/` | List sessions |
| POST | `/api/sessions/` | Create session |
| GET | `/api/sessions/{id}/` | Session details |
| POST | `/api/sessions/{id}/start/` | Start session |
| POST | `/api/sessions/{id}/consent/` | Record consent |
| POST | `/api/sessions/{id}/complete/` | Complete session |
| POST | `/api/sessions/{id}/approve/` | Approve KYC |
| POST | `/api/sessions/{id}/reject/` | Reject KYC |

### 4.4 Verification App

**Purpose**: Handles liveness verification and identity document processing.

**Components**:

1. **Phrase Verification**: Random phrase generation and speech verification
2. **Movement Verification**: Head movement challenge (left, right, up, down)
3. **ID Verification**: Document OCR and data extraction
4. **Face Matching**: Compare live photo with ID document photo

**OCR Service**:

```python
class OCRService:
    """Extract text from identity documents."""

    def extract_pan_details(self, image_path: str) -> dict:
        """Extract PAN card details using Tesseract OCR."""
        image = cv2.imread(image_path)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Preprocessing for better OCR
        denoised = cv2.fastNlMeansDenoising(gray)
        thresh = cv2.threshold(denoised, 0, 255,
                               cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

        text = pytesseract.image_to_string(thresh)

        return {
            'pan_number': self._extract_pan_number(text),
            'name': self._extract_name(text),
            'father_name': self._extract_father_name(text),
            'dob': self._extract_dob(text),
        }

    def extract_aadhaar_details(self, image_path: str) -> dict:
        """Extract Aadhaar card details."""
        # Similar processing for Aadhaar
        pass
```

**Face Matching Service**:

```python
class FaceMatchService:
    """Compare faces between ID document and live capture."""

    def compare_faces(self, id_image_path: str, live_image_path: str) -> dict:
        """Compare two faces and return similarity score."""

        id_encoding = face_recognition.face_encodings(
            face_recognition.load_image_file(id_image_path)
        )[0]

        live_encoding = face_recognition.face_encodings(
            face_recognition.load_image_file(live_image_path)
        )[0]

        distance = face_recognition.face_distance([id_encoding], live_encoding)[0]
        similarity = 1 - distance

        return {
            'similarity_score': float(similarity),
            'is_match': similarity >= 0.6,  # 60% threshold
            'confidence': 'HIGH' if similarity >= 0.8 else
                         'MEDIUM' if similarity >= 0.6 else 'LOW'
        }
```

**Endpoints**:

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/verification/phrase/generate/` | Generate random phrase |
| POST | `/api/verification/phrase/verify/` | Verify spoken phrase |
| POST | `/api/verification/movement/` | Log movement verification |
| POST | `/api/verification/id/upload/` | Upload ID document |
| POST | `/api/verification/face/match/` | Face comparison |
| POST | `/api/verification/face/capture/` | Capture live photo |

### 4.5 Recording App

**Purpose**: Manages video recording storage with RBI-compliant retention.

**Models**:

```python
class SessionRecording(models.Model):
    """Video recording with integrity verification."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    session = models.ForeignKey(Session, related_name='recordings')

    # File Information
    file_path = models.CharField(max_length=500)
    file_size = models.BigIntegerField()
    duration_seconds = models.IntegerField()
    format = models.CharField(max_length=10)  # webm, mp4
    resolution = models.CharField(max_length=20)  # 1280x720

    # Integrity Verification (RBI Requirement)
    file_hash = models.CharField(max_length=64)  # SHA256
    hash_algorithm = models.CharField(max_length=10, default='sha256')

    # Retention Policy
    retention_until = models.DateField()  # 10 years from creation
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True)
    archive_location = models.CharField(max_length=500, blank=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)


class RecordingChunk(models.Model):
    """Chunked upload for large recordings."""

    recording = models.ForeignKey(SessionRecording, related_name='chunks')
    chunk_number = models.IntegerField()
    file_path = models.CharField(max_length=500)
    file_size = models.IntegerField()
    chunk_hash = models.CharField(max_length=64)
    uploaded_at = models.DateTimeField(auto_now_add=True)
```

**Chunked Upload Flow**:

```
┌────────────┐     ┌────────────┐     ┌────────────┐
│  Chunk 1   │────▶│  Chunk 2   │────▶│  Chunk N   │
│  (5 MB)    │     │  (5 MB)    │     │  (≤5 MB)   │
└────────────┘     └────────────┘     └────────────┘
       │                 │                   │
       └─────────────────┼───────────────────┘
                         │
                         ▼
                ┌─────────────────┐
                │  Assemble Task  │
                │    (Celery)     │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Final Recording │
                │ + SHA256 Hash   │
                └─────────────────┘
```

**Streaming Implementation**:

```python
class RecordingStreamView(APIView):
    """Stream video with range request support."""

    def get(self, request, recording_id):
        recording = get_object_or_404(SessionRecording, id=recording_id)

        # Verify file integrity
        if not self._verify_hash(recording):
            return Response({'error': 'File integrity check failed'},
                          status=500)

        # Handle range requests for video seeking
        range_header = request.META.get('HTTP_RANGE', '')
        if range_header:
            return self._range_response(recording, range_header)

        return FileResponse(open(recording.file_path, 'rb'))
```

### 4.6 Audit App

**Purpose**: Maintains immutable, hash-chained audit logs for RBI compliance.

**Models**:

```python
class AuditLog(models.Model):
    """Immutable audit log with hash chain for tamper detection."""

    class Action(models.TextChoices):
        SESSION_CREATED = 'SESSION_CREATED'
        SESSION_STARTED = 'SESSION_STARTED'
        CONSENT_GIVEN = 'CONSENT_GIVEN'
        RECORDING_STARTED = 'RECORDING_STARTED'
        DOCUMENT_UPLOADED = 'DOCUMENT_UPLOADED'
        VERIFICATION_COMPLETED = 'VERIFICATION_COMPLETED'
        SESSION_APPROVED = 'SESSION_APPROVED'
        SESSION_REJECTED = 'SESSION_REJECTED'
        DATA_ACCESSED = 'DATA_ACCESSED'
        # ... more actions

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    # Actor Information
    user = models.ForeignKey(User, null=True, on_delete=models.PROTECT)
    user_role = models.CharField(max_length=20)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()

    # Action Details
    action = models.CharField(max_length=50, choices=Action.choices)
    resource_type = models.CharField(max_length=50)  # Session, Recording, etc.
    resource_id = models.UUIDField()

    # Detailed Information
    details = models.JSONField(default=dict)

    # Hash Chain (Tamper Detection)
    previous_hash = models.CharField(max_length=64)
    current_hash = models.CharField(max_length=64, unique=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['action', 'timestamp']),
            models.Index(fields=['resource_type', 'resource_id']),
        ]
```

**Hash Chain Implementation**:

```python
class AuditChainService:
    """Maintains hash chain integrity for audit logs."""

    def create_log(self, action: str, user: User, resource_type: str,
                   resource_id: str, details: dict, request) -> AuditLog:
        """Create new audit log with hash chain."""

        # Get previous log's hash
        previous_log = AuditLog.objects.order_by('-timestamp').first()
        previous_hash = previous_log.current_hash if previous_log else '0' * 64

        # Create hash of current entry
        hash_content = f"{action}|{user.id}|{resource_type}|{resource_id}|" \
                      f"{json.dumps(details)}|{previous_hash}|{timezone.now()}"
        current_hash = hashlib.sha256(hash_content.encode()).hexdigest()

        return AuditLog.objects.create(
            user=user,
            user_role=user.role,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            previous_hash=previous_hash,
            current_hash=current_hash,
        )

    def verify_chain_integrity(self) -> dict:
        """Verify entire audit chain hasn't been tampered."""

        logs = AuditLog.objects.order_by('timestamp')
        previous_hash = '0' * 64
        broken_at = None

        for log in logs:
            if log.previous_hash != previous_hash:
                broken_at = log.id
                break
            previous_hash = log.current_hash

        return {
            'is_valid': broken_at is None,
            'total_logs': logs.count(),
            'broken_at': broken_at,
        }
```

### 4.7 Risk App

**Purpose**: Fraud detection and risk scoring engine.

**Models**:

```python
class RiskAssessment(models.Model):
    """Comprehensive risk assessment for a session."""

    session = models.OneToOneField(Session, related_name='risk_assessment')

    # Risk Scores (0.0 - 1.0)
    overall_score = models.FloatField()
    identity_risk = models.FloatField()
    document_risk = models.FloatField()
    behavior_risk = models.FloatField()
    technical_risk = models.FloatField()
    compliance_risk = models.FloatField()

    # Risk Level
    risk_level = models.CharField(max_length=10)  # LOW, MEDIUM, HIGH, CRITICAL

    # Flags
    requires_manual_review = models.BooleanField(default=False)
    is_flagged_fraud = models.BooleanField(default=False)

    assessed_at = models.DateTimeField(auto_now_add=True)


class RiskIndicator(models.Model):
    """Individual risk indicator detected during session."""

    assessment = models.ForeignKey(RiskAssessment, related_name='indicators')

    category = models.CharField(max_length=20)  # identity, document, etc.
    indicator_code = models.CharField(max_length=50)
    description = models.TextField()
    severity = models.CharField(max_length=10)  # low, medium, high
    score_impact = models.FloatField()
    evidence = models.JSONField(default=dict)
```

**Risk Engine Implementation**:

```python
class RiskEngine:
    """AI-powered fraud detection and risk scoring."""

    # Category weights (sum = 1.0)
    WEIGHTS = {
        'identity': 0.25,
        'document': 0.25,
        'behavior': 0.20,
        'technical': 0.15,
        'compliance': 0.15,
    }

    # Risk indicators and their scores
    INDICATORS = {
        'face_mismatch': {'category': 'identity', 'score': 0.8, 'severity': 'high'},
        'low_face_confidence': {'category': 'identity', 'score': 0.4, 'severity': 'medium'},
        'document_tampering': {'category': 'document', 'score': 0.9, 'severity': 'high'},
        'ocr_name_mismatch': {'category': 'document', 'score': 0.6, 'severity': 'medium'},
        'suspicious_behavior': {'category': 'behavior', 'score': 0.5, 'severity': 'medium'},
        'multiple_faces': {'category': 'behavior', 'score': 0.7, 'severity': 'high'},
        'vpn_detected': {'category': 'technical', 'score': 0.6, 'severity': 'medium'},
        'location_mismatch': {'category': 'technical', 'score': 0.5, 'severity': 'medium'},
        'consent_issues': {'category': 'compliance', 'score': 0.4, 'severity': 'medium'},
    }

    def assess_session(self, session: Session) -> RiskAssessment:
        """Perform comprehensive risk assessment."""

        indicators = []
        category_scores = {cat: 0.0 for cat in self.WEIGHTS.keys()}

        # Identity checks
        if session.face_match_score and session.face_match_score < 0.6:
            indicators.append(self._create_indicator('face_mismatch', session))
            category_scores['identity'] += 0.8

        # Document checks
        id_verification = session.id_verifications.first()
        if id_verification and not id_verification.is_verified:
            indicators.append(self._create_indicator('document_tampering', session))
            category_scores['document'] += 0.9

        # Technical checks
        if self._is_vpn_detected(session.customer_ip_address):
            indicators.append(self._create_indicator('vpn_detected', session))
            category_scores['technical'] += 0.6

        # Calculate overall score
        overall_score = sum(
            category_scores[cat] * weight
            for cat, weight in self.WEIGHTS.items()
        )

        # Determine risk level
        risk_level = self._get_risk_level(overall_score)

        return RiskAssessment.objects.create(
            session=session,
            overall_score=overall_score,
            identity_risk=category_scores['identity'],
            document_risk=category_scores['document'],
            behavior_risk=category_scores['behavior'],
            technical_risk=category_scores['technical'],
            compliance_risk=category_scores['compliance'],
            risk_level=risk_level,
            requires_manual_review=overall_score >= 0.5,
            is_flagged_fraud=overall_score >= 0.8,
        )
```

### 4.8 Celery Tasks

**Async Task Processing**:

```python
# config/celery.py

from celery import Celery
from celery.schedules import crontab

app = Celery('videokyc')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Scheduled tasks
app.conf.beat_schedule = {
    'verify-audit-chain-daily': {
        'task': 'audit.tasks.verify_chain_integrity',
        'schedule': crontab(hour=2, minute=0),  # 2 AM daily
    },
    'archive-old-recordings': {
        'task': 'recording.tasks.archive_old_recordings',
        'schedule': crontab(hour=3, minute=0),  # 3 AM daily
    },
    'cleanup-expired-sessions': {
        'task': 'sessions.tasks.cleanup_expired_sessions',
        'schedule': crontab(minute='*/30'),  # Every 30 minutes
    },
    'generate-risk-reports': {
        'task': 'risk.tasks.generate_daily_report',
        'schedule': crontab(hour=6, minute=0),  # 6 AM daily
    },
}
```

**Task Examples**:

```python
# verification/tasks.py

@shared_task(bind=True, max_retries=3)
def process_id_document(self, verification_id: str):
    """Process uploaded ID document with OCR."""
    try:
        verification = IDVerification.objects.get(id=verification_id)

        ocr_service = OCRService()
        if verification.document_type == 'PAN':
            result = ocr_service.extract_pan_details(verification.document_image.path)
        else:
            result = ocr_service.extract_aadhaar_details(verification.document_image.path)

        verification.extracted_data = result
        verification.is_processed = True
        verification.save()

        # Trigger face matching
        perform_face_match.delay(verification_id)

    except Exception as e:
        self.retry(countdown=60, exc=e)


@shared_task
def perform_face_match(verification_id: str):
    """Compare ID photo with live capture."""
    verification = IDVerification.objects.get(id=verification_id)

    face_service = FaceMatchService()
    result = face_service.compare_faces(
        verification.document_image.path,
        verification.live_photo.path
    )

    verification.face_match_score = result['similarity_score']
    verification.is_face_matched = result['is_match']
    verification.save()

    # Update session
    session = verification.session
    session.face_match_score = result['similarity_score']
    session.save()


# recording/tasks.py

@shared_task
def assemble_recording_chunks(recording_id: str):
    """Assemble uploaded chunks into final recording."""
    recording = SessionRecording.objects.get(id=recording_id)
    chunks = recording.chunks.order_by('chunk_number')

    output_path = f'/app/media/recordings/{recording.session_id}/{recording.id}.webm'

    with open(output_path, 'wb') as outfile:
        for chunk in chunks:
            with open(chunk.file_path, 'rb') as infile:
                outfile.write(infile.read())

    # Calculate final hash
    file_hash = calculate_sha256(output_path)

    recording.file_path = output_path
    recording.file_hash = file_hash
    recording.save()

    # Cleanup chunks
    for chunk in chunks:
        os.remove(chunk.file_path)
        chunk.delete()
```

