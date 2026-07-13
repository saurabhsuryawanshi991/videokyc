"""
PAN Extraction and Face Match Service - External API Integration
This service extracts PAN card information using the CRM API and then performs face matching
"""
import base64
import logging
import requests
from django.conf import settings
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class PANExtractionMatchService:
    """Service for PAN extraction and face matching via external CRM API"""

    def __init__(self):
        self.pan_extraction_url = getattr(settings, 'PAN_EXTRACTION_API_URL', None)
        self.face_match_url = getattr(settings, 'FACE_MATCH_API_URL', None)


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

    def extract_pan_data(self, pan_file_path: str) -> Optional[Dict[str, Any]]:
        """
        Extract PAN card data using the external API.
        
        Args:
            pan_file_path: Path to the PAN card image
            
        Returns:
            Response data from API including PAN_NUMBER, NAME, PHOTO, etc.
        """
        if not self.pan_extraction_url:
            logger.error("PAN extraction API URL not configured")
            return None

        # Convert PAN image to base64
        pan_base64 = self.get_image_as_base64(pan_file_path)
        
        if not pan_base64:
            logger.error("Failed to convert PAN image to base64")
            return None

        try:
            # Prepare payload for the API
            payload = {
                "data": pan_base64,
                "photo_required": True,
                "sign_required": False
            }

            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }

            logger.info(f"Calling PAN extraction API: {self.pan_extraction_url}")

            response = requests.post(
                self.pan_extraction_url,
                json=payload,
                headers=headers,
                timeout=60
            )

            if response.status_code == 200:
                data = response.json()
                logger.info("PAN extraction successful")
                return data
            else:
                logger.error(f"PAN extraction API request failed with status {response.status_code}: {response.text}")
                return None

        except requests.RequestException as e:
            logger.error(f"Request exception during PAN extraction: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error during PAN extraction: {str(e)}")
            return None

    def extract_pan_data_base64(self, pan_base64: str) -> Optional[Dict[str, Any]]:
        """
        Extract PAN card data using base64 encoded image.
        
        Args:
            pan_base64: Base64 encoded PAN card image
            
        Returns:
            Response data from API including PAN_NUMBER, NAME, PHOTO, etc.
        """
        if not self.pan_extraction_url:
            logger.error("PAN extraction API URL not configured")
            return None

        try:
            payload = {
                "data": pan_base64,
                "photo_required": True,
                "sign_required": False
            }

            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }

            logger.info(f"Calling PAN extraction API with base64")

            response = requests.post(
                self.pan_extraction_url,
                json=payload,
                headers=headers,
                timeout=60
            )

            if response.status_code == 200:
                data = response.json()
                logger.info("PAN extraction successful")
                return data
            else:
                logger.error(f"PAN extraction API request failed with status {response.status_code}: {response.text}")
                return None

        except requests.RequestException as e:
            logger.error(f"Request exception during PAN extraction: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error during PAN extraction: {str(e)}")
            return None

    def match_faces(
        self,
        pan_photo_base64: str,
        selfie_file_path: str
    ) -> Optional[Dict[str, Any]]:
        """
        Compare faces between PAN card photo and selfie image.
        
        Args:
            pan_photo_base64: Base64 encoded photo from PAN card (extracted from first API)
            selfie_file_path: Path to the selfie image
            
        Returns:
            Response data from API with Match_Percentage
        """
        if not self.face_match_url:
            logger.error("Face match API URL not configured")
            return None

        # Convert selfie to base64
        selfie_base64 = self.get_image_as_base64(selfie_file_path)
        
        if not selfie_base64:
            logger.error("Failed to convert selfie image to base64")
            return None

        try:
            # Prepare payload for the API - note the key names as per user specification
            payload = {
                "id1_base64": pan_photo_base64,
                "id2_base64": selfie_base64
            }

            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }

            logger.info(f"Calling PAN face match API: {self.face_match_url}")

            response = requests.post(
                self.face_match_url,
                json=payload,
                headers=headers,
                timeout=60
            )

            if response.status_code == 200:
                data = response.json()
                logger.info("PAN face match successful")
                return data
            else:
                logger.error(f"Face match API request failed with status {response.status_code}: {response.text}")
                return None

        except requests.RequestException as e:
            logger.error(f"Request exception during face match: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error during face match: {str(e)}")
            return None

    def extract_and_match(
        self,
        pan_file_path: str,
        selfie_file_path: str
    ) -> Optional[Dict[str, Any]]:
        """
        Extract PAN data and perform face matching in one go.
        
        Args:
            pan_file_path: Path to the PAN card image
            selfie_file_path: Path to the selfie image
            
        Returns:
            Combined response data including PAN info and match score
        """
        # Step 1: Extract PAN data (which includes the photo)
        pan_data = self.extract_pan_data(pan_file_path)
        
        if not pan_data:
            logger.error("Failed to extract PAN data")
            return None
        
        # Get the photo from PAN extraction response
        pan_photo = pan_data.get('PHOTO')
        
        if not pan_photo:
            logger.error("No photo found in PAN extraction response")
            return None
        
        # Step 2: Match faces using the PAN photo and selfie
        match_result = self.match_faces(pan_photo, selfie_file_path)
        
        if not match_result:
            logger.error("Failed to match faces")
            return None
        
        # Return combined result
        return {
            'pan_data': pan_data,
            'match_result': match_result,
            'match_percentage': match_result.get('Match_Percentage', 0)
        }

    def extract_and_match_base64(
        self,
        pan_base64: str,
        selfie_base64: str
    ) -> Optional[Dict[str, Any]]:
        """
        Extract PAN data and perform face matching using base64 encoded images.
        
        Args:
            pan_base64: Base64 encoded PAN card image
            selfie_base64: Base64 encoded selfie image
            
        Returns:
            Combined response data including PAN info and match score
        """

        if not self.pan_extraction_url or not self.face_match_url:
            logger.error("PAN extraction or face match API URL not configured")
            return None
        
        try:
            # Step 1: Extract PAN data using base64
            payload = {
                "data": pan_base64,
                "photo_required": True,
                "sign_required": False
            }
            
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }
            
            logger.info(f"Calling PAN extraction API with base64 input")
            
            response = requests.post(
                self.pan_extraction_url,
                json=payload,
                headers=headers,
                timeout=60
            )
            
            if response.status_code != 200:
                logger.error(f"PAN extraction API failed: {response.status_code}")
                return None
            
            pan_data = response.json()
            
            # Get the photo from PAN extraction response
            pan_photo = pan_data.get('PHOTO')
            
            if not pan_photo:
                logger.error("No photo found in PAN extraction response")
                return None
            
            # Step 2: Match faces using base64 selfies
            match_payload = {
                "id1_base64": pan_photo,
                "id2_base64": selfie_base64
            }

            logger.info(f"Calling PAN face match API with base64 input")
            
            match_response = requests.post(
                self.face_match_url,
                json=match_payload,
                headers=headers,
                timeout=60
            )
            
            if match_response.status_code != 200:
                logger.error(f"Face match API failed: {match_response.status_code}")
                return None
            
            match_result = match_response.json()
            
            # Return combined result
            return {
                'pan_data': pan_data,
                'match_result': match_result,
                'match_percentage': match_result.get('Match_Percentage', 0)
            }
            
        except requests.RequestException as e:
            logger.error(f"Request exception during PAN extraction and match: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error during PAN extraction and match: {str(e)}")
            return None

    def match_faces_base64(
        self,
        pan_photo_base64: str,
        selfie_base64: str
    ) -> Optional[Dict[str, Any]]:
        """
        Compare faces between PAN card photo and selfie using base64.
        
        Args:
            pan_photo_base64: Base64 encoded photo from PAN card
            selfie_base64: Base64 encoded selfie image
            
        Returns:
            Response data from API with Match_Percentage
        """
        if not self.face_match_url:
            logger.error("Face match API URL not configured")
            return None
        
        try:
            payload = {
                "id1_base64": pan_photo_base64,
                "id2_base64": selfie_base64
            }
            
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }
            
            logger.info(f"Calling PAN face match API with base64")
            
            response = requests.post(
                self.face_match_url,
                json=payload,
                headers=headers,
                timeout=60
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info("PAN face match successful")
                return data
            else:
                logger.error(f"Face match API request failed with status {response.status_code}: {response.text}")
                return None
                
        except requests.RequestException as e:
            logger.error(f"Request exception during face match: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error during face match: {str(e)}")
            return None


# Singleton instance
_pan_extraction_match_service: Optional[PANExtractionMatchService] = None


def get_pan_extraction_match_service() -> PANExtractionMatchService:
    """Get or create PAN extraction and match service singleton"""
    global _pan_extraction_match_service
    if _pan_extraction_match_service is None:
        _pan_extraction_match_service = PANExtractionMatchService()
    return _pan_extraction_match_service
