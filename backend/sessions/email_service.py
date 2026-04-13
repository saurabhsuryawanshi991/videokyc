"""
Email Service for Video KYC Session Notifications
"""
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
import logging

logger = logging.getLogger(__name__)


def send_session_invitation_email(session, otp, frontend_url=None):
    """
    Send session invitation email with OTP to customer
    
    Args:
        session: Session object
        otp: SessionOTP object
        frontend_url: Optional frontend URL (default from settings)
    
    Returns:
        bool: True if email sent successfully
    """
    if frontend_url is None:
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
    
    customer = session.customer
    join_url = f"{frontend_url}/join/{session.id}"
    
    # Email subject
    subject = f"Your Video KYC Session is Ready - OTP: {otp.otp_code}"
    
    # Plain text content
    plain_message = f"""
Dear {customer.first_name} {customer.last_name},

Your Video KYC session has been scheduled. Please use the following details to join:

Session Link: {join_url}
Your OTP: {otp.otp_code}

This OTP is valid for 30 minutes and can only be used once.

Instructions:
1. Click on the session link above
2. Enter the OTP when prompted
3. Allow camera and microphone access when requested
4. Ensure you are in a well-lit room
5. Keep your ID documents ready (Aadhaar, PAN, etc.)

Important Notes:
- Do not share your OTP with anyone
- The entire session will be recorded for compliance purposes
- Ensure a stable internet connection

If you did not request this session, please ignore this email.

Thank you,
Video KYC Team
"""

    # HTML content
    html_message = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #1976d2; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background-color: #f5f5f5; }}
        .otp-box {{ background-color: #fff; border: 2px dashed #1976d2; padding: 20px; text-align: center; margin: 20px 0; }}
        .otp-code {{ font-size: 32px; font-weight: bold; color: #1976d2; letter-spacing: 5px; }}
        .btn {{ display: inline-block; background-color: #1976d2; color: white; padding: 15px 30px; text-decoration: none; border-radius: 5px; margin: 10px 0; }}
        .instructions {{ background-color: #fff; padding: 15px; margin: 15px 0; border-left: 4px solid #1976d2; }}
        .warning {{ background-color: #fff3e0; padding: 15px; margin: 15px 0; border-left: 4px solid #ff9800; }}
        .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎥 Video KYC Session</h1>
        </div>
        <div class="content">
            <p>Dear <strong>{customer.first_name} {customer.last_name}</strong>,</p>
            <p>Your Video KYC session has been scheduled. Please use the following details to join:</p>
            
            <div class="otp-box">
                <p>Your One-Time Password (OTP)</p>
                <div class="otp-code">{otp.otp_code}</div>
                <p style="color: #666; font-size: 12px;">Valid for 30 minutes</p>
            </div>
            
            <center>
                <a href="{join_url}" class="btn">Join KYC Session</a>
            </center>
            
            <div class="instructions">
                <strong>📋 Instructions:</strong>
                <ol>
                    <li>Click the "Join KYC Session" button above</li>
                    <li>Enter the OTP when prompted</li>
                    <li>Allow camera and microphone access</li>
                    <li>Ensure you are in a well-lit room</li>
                    <li>Keep your ID documents ready (Aadhaar, PAN, etc.)</li>
                </ol>
            </div>
            
            <div class="warning">
                <strong>⚠️ Important:</strong>
                <ul>
                    <li>Do not share your OTP with anyone</li>
                    <li>The session will be recorded for compliance</li>
                    <li>Ensure a stable internet connection</li>
                </ul>
            </div>
        </div>
        <div class="footer">
            <p>If you did not request this session, please ignore this email.</p>
            <p>© Video KYC - RBI Compliant V-CIP</p>
        </div>
    </div>
</body>
</html>
"""

    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[customer.email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"Session invitation email sent to {customer.email} for session {session.id}")
        return True
    except Exception as e:
        logger.error(f"Failed to send session invitation email: {e}")
        return False


def send_otp_resend_email(session, otp):
    """Send a new OTP to customer (for resend requests)"""
    return send_session_invitation_email(session, otp)

