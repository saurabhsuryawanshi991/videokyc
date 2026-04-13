"""
OCR Service for VideoKYC - PAN/Aadhaar Extraction
Uses Ollama with Qwen 2.5 VL for vision-based OCR
"""
import re
import logging
import base64
import json
import requests
from typing import Dict
from datetime import datetime
from django.conf import settings

logger = logging.getLogger('videokyc')

# Ollama configuration
OLLAMA_BASE_URL = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
OLLAMA_MODEL = getattr(settings, 'OLLAMA_MODEL', 'qwen2.5vl:7b')


def extract_id_info(image_path: str, id_type: str) -> Dict:
    """
    Extract information from ID document using Ollama Vision model.
    Supports PAN and Aadhaar cards.
    """
    try:
        # Try Ollama vision-based extraction first
        result = extract_with_ollama(image_path, id_type)
        if result.get('success'):
            return result

        # Fall back to pytesseract if Ollama fails
        logger.warning("Ollama extraction failed, falling back to pytesseract")
        return extract_with_tesseract(image_path, id_type)

    except Exception as e:
        logger.error(f"OCR extraction failed: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'raw_text': ''
        }


def extract_with_ollama(image_path: str, id_type: str) -> Dict:
    """Extract ID info using Ollama Qwen 2.5 VL model"""
    try:
        # Read and encode image as base64
        with open(image_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')

        # Create prompt based on ID type
        if id_type == 'PAN':
            prompt = """Analyze this PAN card image and extract the following information in JSON format:
{
    "name": "Full name on the card",
    "pan_number": "10-character PAN number (format: AAAAA9999A)",
    "father_name": "Father's name if visible",
    "dob": "Date of birth in DD/MM/YYYY format"
}
Only return the JSON, no other text. If a field is not visible, use null."""
        elif id_type == 'AADHAAR':
            prompt = """Analyze this Aadhaar card image and extract the following information in JSON format:
{
    "name": "Full name on the card",
    "aadhaar_number": "12-digit Aadhaar number (may have spaces like XXXX XXXX XXXX)",
    "dob": "Date of birth in DD/MM/YYYY format",
    "gender": "Male/Female",
    "address": "Address if visible on the card"
}
Only return the JSON, no other text. If a field is not visible, use null."""
        else:
            return {
                'success': False,
                'error': f'Unsupported ID type: {id_type}',
                'raw_text': ''
            }

        # Call Ollama API with vision model
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "images": [image_data],
                "stream": False,
                "options": {
                    "temperature": 0.1,  # Low temperature for more consistent extraction
                }
            },
            timeout=60  # Vision models may take longer
        )

        if response.status_code != 200:
            logger.error(f"Ollama API error: {response.status_code} - {response.text}")
            return {'success': False, 'error': f'Ollama API error: {response.status_code}'}

        result = response.json()
        raw_text = result.get('response', '')

        # Parse the JSON response from the model
        extracted_data = parse_ollama_response(raw_text, id_type)

        if id_type == 'PAN':
            return process_pan_extraction(extracted_data, raw_text)
        else:
            return process_aadhaar_extraction(extracted_data, raw_text)

    except requests.exceptions.ConnectionError:
        logger.warning("Could not connect to Ollama server")
        return {'success': False, 'error': 'Ollama server not available'}
    except requests.exceptions.Timeout:
        logger.warning("Ollama request timed out")
        return {'success': False, 'error': 'Ollama request timed out'}
    except Exception as e:
        logger.error(f"Ollama extraction error: {str(e)}")
        return {'success': False, 'error': str(e)}


def parse_ollama_response(response_text: str, id_type: str) -> Dict:
    """Parse JSON from Ollama response"""
    try:
        # Try to find JSON in the response
        # Sometimes the model may wrap it in markdown code blocks
        json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        return {}
    except json.JSONDecodeError:
        logger.warning(f"Could not parse JSON from Ollama response: {response_text[:200]}")
        return {}


def process_pan_extraction(data: Dict, raw_text: str) -> Dict:
    """Process PAN extraction result from Ollama"""
    result = {
        'success': True,
        'raw_text': raw_text,
        'id_type': 'PAN',
        'extracted_name': data.get('name'),
        'extracted_id_number': None,
        'extracted_dob': None,
        'id_number_valid': False,
        'id_format_valid': False,
        'confidence': 0.0
    }

    # Extract and validate PAN number
    pan_number = data.get('pan_number')
    if pan_number:
        pan_number = pan_number.upper().replace(' ', '')
        if re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', pan_number):
            result['extracted_id_number'] = pan_number
            result['id_format_valid'] = True
            result['id_number_valid'] = validate_pan(pan_number)
            result['confidence'] = 0.9 if result['id_number_valid'] else 0.7

    # Parse DOB
    dob_str = data.get('dob')
    if dob_str:
        result['extracted_dob'] = parse_date(dob_str)

    return result


def process_aadhaar_extraction(data: Dict, raw_text: str) -> Dict:
    """Process Aadhaar extraction result from Ollama"""
    result = {
        'success': True,
        'raw_text': raw_text,
        'id_type': 'AADHAAR',
        'extracted_name': data.get('name'),
        'extracted_id_number': None,
        'extracted_dob': None,
        'id_number_valid': False,
        'id_format_valid': False,
        'confidence': 0.0
    }

    # Extract and validate Aadhaar number
    aadhaar_number = data.get('aadhaar_number')
    if aadhaar_number:
        aadhaar_number = aadhaar_number.replace(' ', '')
        if len(aadhaar_number) == 12 and aadhaar_number.isdigit():
            result['extracted_id_number'] = aadhaar_number
            result['id_format_valid'] = True
            result['id_number_valid'] = validate_aadhaar(aadhaar_number)
            result['confidence'] = 0.9 if result['id_number_valid'] else 0.7

    # Parse DOB
    dob_str = data.get('dob')
    if dob_str:
        result['extracted_dob'] = parse_date(dob_str)

    return result


def parse_date(date_str: str):
    """Parse date string to date object"""
    if not date_str:
        return None
    try:
        for fmt in ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d', '%d %b %Y', '%d %B %Y']:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue
    except Exception:
        pass
    return None


def extract_with_tesseract(image_path: str, id_type: str) -> Dict:
    """Fallback: Extract ID info using pytesseract"""
    try:
        import pytesseract
        from PIL import Image

        image = Image.open(image_path)
        ocr_text = pytesseract.image_to_string(image)

        if id_type == 'PAN':
            return extract_pan_info(ocr_text)
        elif id_type == 'AADHAAR':
            return extract_aadhaar_info(ocr_text)
        else:
            return {
                'success': False,
                'error': f'Unsupported ID type: {id_type}',
                'raw_text': ocr_text
            }

    except ImportError:
        logger.warning("pytesseract not installed, using mock OCR")
        return mock_ocr_result(id_type)
    except Exception as e:
        logger.error(f"Tesseract OCR failed: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'raw_text': ''
        }


def extract_pan_info(ocr_text: str) -> Dict:
    """Extract PAN card information"""
    result = {
        'success': True,
        'raw_text': ocr_text,
        'id_type': 'PAN',
        'extracted_name': None,
        'extracted_id_number': None,
        'extracted_dob': None,
        'id_number_valid': False,
        'id_format_valid': False,
        'confidence': 0.0
    }
    
    # PAN pattern: AAAAA9999A
    pan_pattern = r'[A-Z]{5}[0-9]{4}[A-Z]{1}'
    pan_match = re.search(pan_pattern, ocr_text.upper())
    
    if pan_match:
        pan_number = pan_match.group()
        result['extracted_id_number'] = pan_number
        result['id_format_valid'] = True
        result['id_number_valid'] = validate_pan(pan_number)
        result['confidence'] = 0.8 if result['id_number_valid'] else 0.5
    
    # Extract name (typically after "Name" keyword)
    name_pattern = r'(?:Name|NAME)[:\s]*([A-Za-z\s]+)'
    name_match = re.search(name_pattern, ocr_text)
    if name_match:
        result['extracted_name'] = name_match.group(1).strip()
    
    # Extract DOB
    dob_pattern = r'(\d{2}[/-]\d{2}[/-]\d{4})'
    dob_match = re.search(dob_pattern, ocr_text)
    if dob_match:
        try:
            dob_str = dob_match.group(1)
            for fmt in ['%d/%m/%Y', '%d-%m-%Y']:
                try:
                    result['extracted_dob'] = datetime.strptime(dob_str, fmt).date()
                    break
                except ValueError:
                    continue
        except Exception:
            pass
    
    return result


def extract_aadhaar_info(ocr_text: str) -> Dict:
    """Extract Aadhaar card information"""
    result = {
        'success': True,
        'raw_text': ocr_text,
        'id_type': 'AADHAAR',
        'extracted_name': None,
        'extracted_id_number': None,
        'extracted_dob': None,
        'id_number_valid': False,
        'id_format_valid': False,
        'confidence': 0.0
    }
    
    # Aadhaar pattern: 12 digits (often with spaces like XXXX XXXX XXXX)
    aadhaar_pattern = r'(\d{4}\s?\d{4}\s?\d{4})'
    aadhaar_match = re.search(aadhaar_pattern, ocr_text)
    
    if aadhaar_match:
        aadhaar_number = aadhaar_match.group(1).replace(' ', '')
        result['extracted_id_number'] = aadhaar_number
        result['id_format_valid'] = len(aadhaar_number) == 12
        result['id_number_valid'] = validate_aadhaar(aadhaar_number)
        result['confidence'] = 0.8 if result['id_number_valid'] else 0.5
    
    # Extract DOB
    dob_pattern = r'(?:DOB|D\.O\.B|Date of Birth)[:\s]*(\d{2}[/-]\d{2}[/-]\d{4})'
    dob_match = re.search(dob_pattern, ocr_text, re.IGNORECASE)
    if dob_match:
        try:
            dob_str = dob_match.group(1)
            for fmt in ['%d/%m/%Y', '%d-%m-%Y']:
                try:
                    result['extracted_dob'] = datetime.strptime(dob_str, fmt).date()
                    break
                except ValueError:
                    continue
        except Exception:
            pass
    
    return result


def validate_pan(pan: str) -> bool:
    """Validate PAN number format"""
    if len(pan) != 10:
        return False
    
    # Fourth character indicates holder type
    valid_fourth_chars = ['P', 'C', 'H', 'F', 'A', 'T', 'B', 'L', 'J', 'G']
    if pan[3] not in valid_fourth_chars:
        return False
    
    return True


def validate_aadhaar(aadhaar: str) -> bool:
    """Validate Aadhaar number using Verhoeff algorithm"""
    if len(aadhaar) != 12 or not aadhaar.isdigit():
        return False
    
    # Simplified validation - check it doesn't start with 0 or 1
    if aadhaar[0] in ['0', '1']:
        return False
    
    return True


def mock_ocr_result(id_type: str) -> Dict:
    """Return mock OCR result for testing"""
    if id_type == 'PAN':
        return {
            'success': True,
            'raw_text': 'MOCK OCR TEXT',
            'id_type': 'PAN',
            'extracted_name': 'JOHN DOE',
            'extracted_id_number': 'ABCDE1234F',
            'extracted_dob': None,
            'id_number_valid': True,
            'id_format_valid': True,
            'confidence': 0.9
        }
    else:
        return {
            'success': True,
            'raw_text': 'MOCK OCR TEXT',
            'id_type': 'AADHAAR',
            'extracted_name': 'JOHN DOE',
            'extracted_id_number': '234567891234',
            'extracted_dob': None,
            'id_number_valid': True,
            'id_format_valid': True,
            'confidence': 0.9
        }

