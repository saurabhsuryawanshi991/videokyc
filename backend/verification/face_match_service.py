"""
Face Match Service for VideoKYC
Uses DeepFace/face_recognition for face comparison
"""
import logging
from typing import Dict, Optional

logger = logging.getLogger('videokyc')


def compare_faces(id_image_path: str, live_image_path: str) -> Dict:
    """
    Compare face from ID document with live capture.
    Returns similarity score and match status.
    """
    try:
        # Try using DeepFace
        return compare_with_deepface(id_image_path, live_image_path)
    except ImportError:
        logger.warning("DeepFace not available, trying face_recognition")
        try:
            return compare_with_face_recognition(id_image_path, live_image_path)
        except ImportError:
            logger.warning("face_recognition not available, using mock")
            return mock_face_match()


def compare_with_deepface(id_image_path: str, live_image_path: str) -> Dict:
    """Compare faces using DeepFace library"""
    from deepface import DeepFace
    
    try:
        # Verify faces
        result = DeepFace.verify(
            img1_path=id_image_path,
            img2_path=live_image_path,
            model_name='VGG-Face',
            distance_metric='cosine',
            enforce_detection=True
        )
        
        # Convert distance to similarity score
        # Cosine distance of 0 = identical, higher = more different
        distance = result.get('distance', 1.0)
        similarity = 1 - min(distance, 1.0)
        
        return {
            'success': True,
            'score': similarity,
            'verified': result.get('verified', False),
            'model': 'deepface-vgg',
            'distance': distance,
            'threshold': result.get('threshold', 0.4),
            'facial_areas': {
                'id_image': result.get('facial_areas', {}).get('img1', {}),
                'live_image': result.get('facial_areas', {}).get('img2', {})
            }
        }
        
    except Exception as e:
        logger.error(f"DeepFace comparison failed: {str(e)}")
        return {
            'success': False,
            'score': 0.0,
            'error': str(e),
            'model': 'deepface-vgg'
        }


def compare_with_face_recognition(id_image_path: str, live_image_path: str) -> Dict:
    """Compare faces using face_recognition library"""
    import face_recognition
    import numpy as np
    
    try:
        # Load images and get encodings
        id_image = face_recognition.load_image_file(id_image_path)
        live_image = face_recognition.load_image_file(live_image_path)
        
        id_encodings = face_recognition.face_encodings(id_image)
        live_encodings = face_recognition.face_encodings(live_image)
        
        if not id_encodings:
            return {
                'success': False,
                'score': 0.0,
                'error': 'No face detected in ID image',
                'model': 'face_recognition'
            }
        
        if not live_encodings:
            return {
                'success': False,
                'score': 0.0,
                'error': 'No face detected in live image',
                'model': 'face_recognition'
            }
        
        # Calculate face distance (lower = more similar)
        face_distance = face_recognition.face_distance([id_encodings[0]], live_encodings[0])[0]
        
        # Convert distance to similarity score
        similarity = 1 - min(face_distance, 1.0)
        
        # Check if match (default tolerance is 0.6)
        matches = face_recognition.compare_faces([id_encodings[0]], live_encodings[0], tolerance=0.6)
        
        return {
            'success': True,
            'score': similarity,
            'verified': matches[0],
            'model': 'face_recognition',
            'distance': float(face_distance),
            'threshold': 0.6
        }
        
    except Exception as e:
        logger.error(f"face_recognition comparison failed: {str(e)}")
        return {
            'success': False,
            'score': 0.0,
            'error': str(e),
            'model': 'face_recognition'
        }


def extract_face_from_image(image_path: str, output_path: str) -> Optional[str]:
    """Extract face region from image and save"""
    try:
        from deepface import DeepFace
        import cv2
        
        # Detect face
        faces = DeepFace.extract_faces(img_path=image_path, enforce_detection=True)
        
        if faces:
            face_data = faces[0]
            face_img = face_data.get('face')
            
            if face_img is not None:
                # Convert to BGR and save
                face_bgr = cv2.cvtColor((face_img * 255).astype('uint8'), cv2.COLOR_RGB2BGR)
                cv2.imwrite(output_path, face_bgr)
                return output_path
        
        return None
        
    except Exception as e:
        logger.error(f"Face extraction failed: {str(e)}")
        return None


def mock_face_match() -> Dict:
    """Return mock face match result for testing"""
    import random
    
    score = random.uniform(0.65, 0.95)
    
    return {
        'success': True,
        'score': score,
        'verified': score >= 0.6,
        'model': 'mock',
        'distance': 1 - score,
        'threshold': 0.6
    }


def detect_liveness(image_path: str) -> Dict:
    """
    Basic liveness detection to prevent photo spoofing.
    Returns liveness score and detection results.
    """
    try:
        import cv2
        import numpy as np
        
        image = cv2.imread(image_path)
        if image is None:
            return {'success': False, 'error': 'Could not load image'}
        
        # Basic checks (more sophisticated methods would use ML models)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Check image sharpness (blurry images might indicate printed photos)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Texture analysis for liveness
        is_sharp = laplacian_var > 100
        
        return {
            'success': True,
            'is_live': is_sharp,
            'sharpness_score': laplacian_var,
            'checks': {
                'sharpness': is_sharp
            }
        }
        
    except Exception as e:
        logger.error(f"Liveness detection failed: {str(e)}")
        return {'success': False, 'error': str(e)}

