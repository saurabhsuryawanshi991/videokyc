"""
DMS Service for CRM Next integration
Handles document upload and download from CRM Next DMS
"""
import base64
import logging
from typing import Optional
from django.conf import settings
import requests

logger = logging.getLogger(__name__)


class CRMNextDMSError(Exception):
    """Custom exception for CRM Next DMS errors"""
    pass


class DMSService:
    """Service class for interacting with CRM Next DMS API"""
    
    LAYOUT_ID = "5008"
    CONFIG_ID = 1
    RELATED_TO_OBJECT_TYPE = "403"
    
    @classmethod
    def get_base_url(cls) -> str:
        """Get the appropriate CRM Next base URL from settings"""
        base_urls = getattr(settings, 'CRM_NEXT_BASE_URLS', {})
        default_url = base_urls.get('default', 'https://myuat.crmnextlab.com/restapidlp2')
        return default_url
    
    @classmethod
    def get_credentials(cls) -> dict:
        """Get CRM Next credentials from settings"""
        return {
            'userName': getattr(settings, 'CRM_NEXT_USERNAME', ''),
            'password': getattr(settings, 'CRM_NEXT_PASSWORD', '')
        }
    
    @classmethod
    def get_access_token(cls) -> str:
        """Obtain access token from CRM Next OAuth2 endpoint"""
        credentials = cls.get_credentials()
        
        if not credentials['userName'] or not credentials['password']:
            raise CRMNextDMSError("CRM Next credentials not configured")
        
        base_url = cls.get_base_url()
        token_url = f"{base_url}/oauth2/token"
        
        try:
            response = requests.post(
                token_url,
                json=credentials,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            if not response.ok:
                logger.error(f"CRM Next token request failed: {response.status_code} - {response.text}")
                raise CRMNextDMSError(f"Failed to obtain access token: {response.status_code}")
            
            token_data = response.json()
            access_token = token_data.get('access_token') or token_data.get('[0].access_token')
            
            if not access_token:
                raise CRMNextDMSError("No access token returned from CRM Next")
            
            return access_token
            
        except requests.RequestException as e:
            logger.error(f"CRM Next token request error: {str(e)}")
            raise CRMNextDMSError(f"Network error obtaining access token: {str(e)}")
    
    @classmethod
    def upload_document(
        cls,
        file_content: bytes,
        file_name: str,
        content_type: str,
        related_to_id: str,
        document_type: str = 'SELFIE'
    ) -> dict:
        """
        Upload a document to CRM Next DMS
        
        Args:
            file_content: Binary content of the file
            file_name: Name of the file
            content_type: MIME type (e.g., 'image/png')
            related_to_id: ID to link document to (e.g., application_id)
            document_type: Type of document ('SELFIE' or 'PAN')
        
        Returns:
            dict with 'success', 'dms_id', and 'message'
        """
        access_token = cls.get_access_token()
        base_url = cls.get_base_url()
        upload_url = f"{base_url}/crmWebApi/saveObject"
        
        base64_content = base64.b64encode(file_content).decode('utf-8')
        
        payload = [
            {
                "ItemId": 0,
                "ItemType": "DMS",
                "ProcessMode": "Create",
                "OutputFieldList": ["ItemID", "ObjectKey"],
                "ObjectData": {
                    "layoutid": cls.LAYOUT_ID,
                    "ConfigID": cls.CONFIG_ID,
                    "FileName": file_name,
                    "RelatedToObjectType": cls.RELATED_TO_OBJECT_TYPE,
                    "RelatedToID": str(related_to_id),
                    "ContentType": content_type,
                    "Base64Content": base64_content
                }
            }
        ]
        
        try:
            response = requests.post(
                upload_url,
                json=payload,
                headers={
                    'Authorization': f'Bearer {access_token}',
                    'Content-Type': 'application/json'
                },
                timeout=120
            )
            
            if not response.ok:
                logger.error(f"DMS upload failed: {response.status_code} - {response.text}")
                raise CRMNextDMSError(f"DMS upload failed: {response.status_code}")
            
            result = response.json()

            
            if not result or not isinstance(result, list):
                raise CRMNextDMSError("Invalid response from DMS")
            
            response_data = result[0]
            
            if response_data.get('IsSuccess'):
                # Get ObjectKey (not ItemID) as the DMS document ID
                object_key = response_data.get('ObjectKey')
                dms_id = str(object_key) if object_key else None
                logger.info(f"DMS upload successful: {document_type} -> DMS ID: {dms_id}")
                
                print(dms_id, 'this is the recording dmsid')

                return {
                    'success': True,
                    'dms_id': dms_id,
                    'message': response_data.get('Message', 'Document uploaded successfully')
                }
            else:
                raise CRMNextDMSError(response_data.get('Message', 'Upload failed'))
                
        except requests.RequestException as e:
            logger.error(f"DMS upload request error: {str(e)}")
            raise CRMNextDMSError(f"Network error during upload: {str(e)}")
    
    @classmethod
    def download_document(cls, dms_id: str) -> tuple[bytes, str]:
        """
        Download a document from CRM Next DMS
        
        Args:
            dms_id: The DMS document ID
        
        Returns:
            Tuple of (file_content, content_type)
        """
        if not dms_id:
            raise CRMNextDMSError("DMS ID is required")
        
        access_token = cls.get_access_token()
        base_url = cls.get_base_url()
        download_url = f"{base_url}/crmWebApi/Dms/downloadDocument/{dms_id}"
        
        try:
            response = requests.get(
                download_url,
                headers={'Authorization': f'Bearer {access_token}'},
                timeout=60
            )
            
            if not response.ok:
                logger.error(f"DMS download failed: {response.status_code} - {response.text}")
                raise CRMNextDMSError(f"DMS download failed: {response.status_code}")
            
            content_type = response.headers.get('content-type', 'application/octet-stream')
            
            logger.info(f"DMS download successful: {dms_id}, ContentType: {content_type}")
            
            return response.content, content_type
            
        except requests.RequestException as e:
            logger.error(f"DMS download request error: {str(e)}")
            raise CRMNextDMSError(f"Network error during download: {str(e)}")
    
    @classmethod
    def upload_selfie(cls, file_content: bytes, file_name: str, application_id: str) -> dict:
        """Upload selfie photo to DMS"""
        return cls.upload_document(
            file_content=file_content,
            file_name=file_name,
            content_type='image/jpeg',
            related_to_id=application_id,
            document_type='SELFIE'
        )
    
    @classmethod
    def upload_pan_card(cls, file_content: bytes, file_name: str, application_id: str) -> dict:
        """Upload PAN card photo to DMS"""
        return cls.upload_document(
            file_content=file_content,
            file_name=file_name,
            content_type='image/jpeg',
            related_to_id=application_id,
            document_type='PAN'
        )

    @classmethod
    def upload_recording(cls, file_content: bytes, file_name: str, application_id: str) -> dict:
        """Upload video recording to DMS"""

        print('In the recording function')

        return cls.upload_document(
            file_content=file_content,
            file_name=file_name,
            content_type='video/webm',
            related_to_id=application_id,
            document_type='RECORDING'
        )


def save_photo_to_dms(photo_type: str, file_content: bytes, file_name: str, application_id: str) -> str:
    """
    Utility function to save photo to DMS and return DMS ID
    
    Args:
        photo_type: 'selfie' or 'pan'
        file_content: Binary file content
        file_name: File name
        application_id: The application/customer ID from CRM
    
    Returns:
        DMS document ID
    """
    if photo_type == 'selfie':
        result = DMSService.upload_selfie(file_content, file_name, application_id)
    elif photo_type == 'pan':
        result = DMSService.upload_pan_card(file_content, file_name, application_id)
    else:
        raise ValueError(f"Invalid photo type: {photo_type}")
    
    if not result['success']:
        raise CRMNextDMSError(result.get('message', 'Upload failed'))
    
    return result['dms_id']
