"""
PAN Face Match Service - External API Integration
Compares selfie image with PAN card image using external CRM API
"""
import base64
import logging
import requests
from django.conf import settings
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class PANFaceMatchService:
    """Service for PAN face matching via external API"""

    def __init__(self):
        self.api_url = getattr(settings, 'FACE_MATCH_API_URL', None)

    def get_image_as_base64(self, file_path: str) -> Optional[str]:
        """
        Convert image file to base64 string.
        
        Args:
            file_path: Path to the image file
            
        Returns:
            Base64 encoded string or None on failure
        """
        try:
            with open(file_path, 'rb') as f:
                image_data = f.read()
                return base64.b64encode(image_data).decode('utf-8')
        except Exception as e:
            logger.error(f"Error reading image file {file_path}: {str(e)}")
            return None

    def compare_faces(
        self,
        selfie_file_path: str,
        pan_file_path: str
    ) -> Optional[Dict[str, Any]]:
        """
        Compare faces between selfie and PAN card images.
        
        Args:
            selfie_file_path: Path to the selfie image
            pan_file_path: Path to the PAN card image
            
        Returns:
            Response data from API or None on failure
        """
        if not self.api_url:
            logger.error("Face match API URL not configured")
            return None

        # Convert images to base64
        selfie_base64 = self.get_image_as_base64(selfie_file_path)
        pan_base64 = self.get_image_as_base64(pan_file_path)

        if not selfie_base64:
            logger.error("Failed to convert selfie image to base64")
            return None

        if not pan_base64:
            logger.error("Failed to convert PAN image to base64")
            return None

        try:
            # Prepare payload for the API
            payload = {
                "id1_base64": selfie_base64,
                "id2_base64": pan_base64
            }

            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }

            logger.info(f"Calling PAN face match API: {self.api_url}")

            response = requests.post(
                self.api_url,
                json=payload,
                headers=headers,
                timeout=60
            )

            if response.status_code == 200:
                data = response.json()
                logger.info("PAN face match successful")
                return data
            else:
                logger.error(f"API request failed with status {response.status_code}: {response.text}")
                return None

        except requests.RequestException as e:
            logger.error(f"Request exception during face match: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error during face match: {str(e)}")
            return None


# Singleton instance
_pan_face_match_service: Optional[PANFaceMatchService] = None


def get_pan_face_match_service() -> PANFaceMatchService:
    """Get or create PAN face match service singleton"""
    global _pan_face_match_service
    if _pan_face_match_service is None:
        _pan_face_match_service = PANFaceMatchService()
    return _pan_face_match_service