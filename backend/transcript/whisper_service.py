"""
Whisper Speech-to-Text Service for VideoKYC
"""
import logging
from typing import Dict, List, Optional
import os

logger = logging.getLogger('videokyc')


def transcribe_audio(
    audio_path: str,
    language: str = 'en',
    model_size: str = 'base'
) -> Dict:
    """
    Transcribe audio file using OpenAI Whisper.
    
    Args:
        audio_path: Path to audio/video file
        language: Language code (e.g., 'en', 'hi')
        model_size: Whisper model size ('tiny', 'base', 'small', 'medium', 'large')
    
    Returns:
        Dict with transcription results
    """
    try:
        import whisper
        import time
        
        logger.info(f"Whisper: Loading model '{model_size}' for transcription...")
        start_time = time.time()
        
        # Load model
        model = whisper.load_model(model_size)
        logger.info(f"Whisper: Model loaded successfully")
        
        # Transcribe
        logger.info(f"Whisper: Starting transcription of {audio_path}...")
        result = model.transcribe(
            audio_path,
            language=language if language != 'auto' else None,
            task='transcribe',
            verbose=False
        )
        logger.info(f"Whisper: Transcription completed!")
        
        processing_time = time.time() - start_time
        
        # Extract segments
        segments = []
        for i, seg in enumerate(result.get('segments', [])):
            segments.append({
                'segment_number': i,
                'text': seg['text'].strip(),
                'start_time': seg['start'],
                'end_time': seg['end'],
                'confidence': seg.get('avg_logprob', 0),
                'words': seg.get('words', [])
            })
        
        return {
            'success': True,
            'full_text': result['text'].strip(),
            'segments': segments,
            'language': result.get('language', language),
            'model_used': f'whisper-{model_size}',
            'processing_time_seconds': processing_time,
            'word_count': len(result['text'].split())
        }
        
    except ImportError as e:
        logger.error(f"Whisper not installed! Please run: pip install openai-whisper - Error: {str(e)}")
        return {
            'success': False,
            'error': f"Whisper not installed: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def extract_audio_from_video(video_path: str, output_path: str) -> Optional[str]:
    """
    Extract audio track from video file.
    """
    try:
        import subprocess
        
        # Use ffmpeg to extract audio
        command = [
            'ffmpeg', '-i', video_path,
            '-vn', '-acodec', 'pcm_s16le',
            '-ar', '16000', '-ac', '1',
            output_path, '-y'
        ]
        
        subprocess.run(command, check=True, capture_output=True)
        
        if os.path.exists(output_path):
            return output_path
        return None
        
    except Exception as e:
        logger.error(f"Audio extraction failed: {str(e)}")
        return None


def identify_speakers(segments: List[Dict]) -> List[Dict]:
    """
    Basic speaker diarization to identify customer vs officer.
    """
    # Simple heuristic: alternate speakers based on pauses
    current_speaker = 'officer'
    last_end_time = 0
    
    for segment in segments:
        # If there's a significant pause (>2 seconds), switch speaker
        if segment['start_time'] - last_end_time > 2.0:
            current_speaker = 'customer' if current_speaker == 'officer' else 'officer'
        
        segment['speaker'] = current_speaker
        segment['speaker_confidence'] = 0.7  # Placeholder confidence
        last_end_time = segment['end_time']
    
    return segments


def extract_keywords(text: str, language: str = 'en') -> List[Dict]:
    """
    Extract keywords and key phrases from transcript.
    """
    try:
        from collections import Counter
        import re
        
        # Basic keyword extraction
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        
        # Filter out common stop words
        stop_words = {
            'that', 'this', 'with', 'from', 'have', 'were', 'they',
            'been', 'will', 'would', 'could', 'should', 'there',
            'their', 'what', 'when', 'where', 'which', 'your', 'about'
        }
        
        filtered_words = [w for w in words if w not in stop_words]
        word_counts = Counter(filtered_words)
        
        # Compliance keywords to flag
        compliance_keywords = {
            'kyc', 'verification', 'identity', 'document', 'aadhaar',
            'pan', 'consent', 'agree', 'terms', 'conditions', 'confirm',
            'authorize', 'bank', 'account', 'signature'
        }
        
        # Risk indicators
        risk_keywords = {
            'refuse', 'reject', 'fraud', 'suspicious', 'cancel',
            'complaint', 'dispute', 'illegal', 'unauthorized'
        }
        
        keywords = []
        for word, count in word_counts.most_common(50):
            keywords.append({
                'keyword': word,
                'frequency': count,
                'is_compliance_keyword': word in compliance_keywords,
                'is_risk_indicator': word in risk_keywords,
                'importance_score': count / len(filtered_words) if filtered_words else 0
            })
        
        return keywords
        
    except Exception as e:
        logger.error(f"Keyword extraction failed: {str(e)}")
        return []


def mock_transcription(audio_path: str) -> Dict:
    """
    Return mock transcription for testing.
    """
    return {
        'success': True,
        'full_text': (
            "Good morning, I am calling from ABC Bank for your Video KYC verification. "
            "Can you please confirm your name and date of birth? "
            "Yes, my name is John Doe and my date of birth is 15th January 1990. "
            "Thank you. I can see your PAN card. Can you please show it clearly? "
            "Sure, here is my PAN card. "
            "I can see the details clearly. Now please repeat after me: "
            "I hereby authorize ABC Bank to verify my identity. "
            "I hereby authorize ABC Bank to verify my identity. "
            "Thank you. Your KYC verification is now complete."
        ),
        'segments': [
            {
                'segment_number': 0,
                'text': 'Good morning, I am calling from ABC Bank for your Video KYC verification.',
                'start_time': 0.0,
                'end_time': 4.5,
                'confidence': 0.95,
                'speaker': 'officer'
            },
            {
                'segment_number': 1,
                'text': 'Can you please confirm your name and date of birth?',
                'start_time': 4.5,
                'end_time': 7.0,
                'confidence': 0.94,
                'speaker': 'officer'
            },
            {
                'segment_number': 2,
                'text': 'Yes, my name is John Doe and my date of birth is 15th January 1990.',
                'start_time': 8.0,
                'end_time': 12.0,
                'confidence': 0.93,
                'speaker': 'customer'
            }
        ],
        'language': 'en',
        'model_used': 'mock',
        'processing_time_seconds': 0.1,
        'word_count': 80
    }

