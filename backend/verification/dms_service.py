"""
DMS (Document Management System) Service for BusinessByWire Integration
Handles OAuth token generation and document upload to DMS.
"""
import base64
import logging
import requests
from django.conf import settings
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class DMSService:
    """Service for interacting with BusinessByWire DMS API"""

    def __init__(self):
        self.settings = getattr(settings, 'DMS_SETTINGS', {})
        self.token_url = self.settings.get('TOKEN_URL')
        self.api_url = self.settings.get('API_URL')
        self.username = self.settings.get('USERNAME')
        self.password = self.settings.get('PASSWORD')
        self.layout_id = self.settings.get('LAYOUT_ID')
        self.config_id = self.settings.get('CONFIG_ID')
        self.object_type = self.settings.get('OBJECT_TYPE')
        
        # Cache token in memory
        self._cached_token: Optional[str] = None

    def get_oauth_token(self, force_refresh: bool = False) -> Optional[str]:
        """
        Get OAuth token from DMS API.
        
        Args:
            force_refresh: Force regeneration of token even if cached
            
        Returns:
            OAuth token string or None on failure
        """
        if self._cached_token and not force_refresh:
            return self._cached_token

        if not self.token_url or not self.username or not self.password:
            logger.error("DMS configuration missing: TOKEN_URL, USERNAME, or PASSWORD")
            return None

        try:
            payload = {
                "userName": self.username,
                "password": self.password
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            logger.info(f"Requesting OAuth token from: {self.token_url}")
            
            response = requests.post(
                self.token_url,
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                # The API returns the token in different formats depending on implementation
                # Try common response patterns
                token = data.get('access_token') or data.get('token') or data.get('accessToken')
                
                if token:
                    self._cached_token = token
                    logger.info("Successfully obtained OAuth token from DMS")
                    return token
                else:
                    logger.error(f"DMS token response missing token field: {data}")
                    return None
            else:
                logger.error(f"DMS token request failed: {response.status_code} - {response.text}")
                return None
                
        except requests.RequestException as e:
            logger.error(f"DMS token request exception: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"DMS token unexpected error: {str(e)}")
            return None

    def upload_document(
        self,
        file_path: str,
        file_name: str,
        content_type: str,
        related_to_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Upload document to DMS.
        
        Args:
            file_path: Path to the file to upload
            file_name: Name of the file
            content_type: MIME type of the file (e.g., 'image/png', 'application/pdf')
            related_to_id: Related object ID in DMS
            session_id: VideoKYC session ID for reference
            
        Returns:
            Response data from DMS or None on failure
        """
        token = self.get_oauth_token()
        if not token:
            logger.error("Failed to get OAuth token for document upload")
            return None

        if not self.api_url:
            logger.error("DMS API URL not configured")
            return None

        try:
            # Read and encode file to base64
            with open(file_path, 'rb') as f:
                file_content = f.read()
                base64_content = base64.b64encode(file_content).decode('utf-8')

            # Build the saveObject request
            save_object_url = f"{self.api_url}/saveObject"
            
            # Prepare object data
            object_data = {
                "layoutid": self.layout_id,
                "ConfigID": self.config_id,
                "FileName": file_name,
                "RelatedToObjectType": self.object_type,
                "RelatedToID": related_to_id or "0",  # Default to 0 if not provided
                "ContentType": content_type,
                "Base64Content": base64_content
            }
            
            # Add session reference if available
            if session_id:
                object_data["SessionID"] = session_id

            payload = [
                {
                    "ItemId": 0,
                    "ItemType": "DMS",
                    "ProcessMode": "Create",
                    "OutputFieldList": ["ItemID"],
                    "ObjectData": object_data
                }
            ]
            
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json'
            }
            
            logger.info(f"Uploading document to DMS: {file_name}")
            
            response = requests.post(
                save_object_url,
                json=payload,
                headers=headers,
                timeout=60
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Document uploaded successfully to DMS: {file_name}")
                return data
            else:
                logger.error(f"DMS upload failed: {response.status_code} - {response.text}")
                # If unauthorized, try to refresh token and retry once
                if response.status_code == 401:
                    logger.info("Token may have expired, refreshing and retrying...")
                    token = self.get_oauth_token(force_refresh=True)
                    if token:
                        headers['Authorization'] = f'Bearer {token}'
                        response = requests.post(
                            save_object_url,
                            json=payload,
                            headers=headers,
                            timeout=60
                        )
                        if response.status_code == 200:
                            return response.json()
                return None
                
        except requests.RequestException as e:
            logger.error(f"DMS upload request exception: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"DMS upload unexpected error: {str(e)}")
            return None

    def upload_id_document(
        self,
        file_path: str,
        id_type: str,
        customer_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Convenience method to upload an ID document with proper naming and content type.
        
        Args:
            file_path: Path to the ID document
            id_type: Type of ID (PAN, AADHAAR, etc.)
            customer_id: Customer identifier
            session_id: VideoKYC session ID
            
        Returns:
            Response data from DMS or None on failure
        """
        import os
        
        # Determine content type from file extension
        ext = os.path.splitext(file_path)[1].lower()
        content_type_map = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.pdf': 'application/pdf'
        }
        content_type = content_type_map.get(ext, 'application/octet-stream')
        
        # Build file name
        file_name = f"{id_type}_{session_id or 'unknown'}.{ext.lstrip('.')}"
        
        return self.upload_document(
            file_path=file_path,
            file_name=file_name,
            content_type=content_type,
            related_to_id=customer_id,
            session_id=session_id
        )


# Singleton instance for reuse
_dms_service_instance: Optional[DMSService] = None


def get_dms_service() -> DMSService:
    """Get or create DMS service singleton instance"""
    global _dms_service_instance
    if _dms_service_instance is None:
        _dms_service_instance = DMSService()
    return _dms_service_instance
