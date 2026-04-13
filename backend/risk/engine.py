"""
Risk Engine for VideoKYC - Fraud Detection and Scoring
"""
import logging
from typing import Dict, List, Optional
from django.utils import timezone

logger = logging.getLogger('videokyc')


class RiskEngine:
    """
    Risk assessment engine for VideoKYC sessions.
    Evaluates multiple risk factors and generates comprehensive risk score.
    """
    
    def __init__(self, session):
        self.session = session
        self.risk_factors = []
        self.mitigating_factors = []
        self.scores = {
            'identity': 0.0,
            'document': 0.0,
            'behavior': 0.0,
            'technical': 0.0,
            'compliance': 0.0
        }
    
    def assess(self) -> Dict:
        """Run full risk assessment"""
        self._assess_identity_risk()
        self._assess_document_risk()
        self._assess_behavior_risk()
        self._assess_technical_risk()
        self._assess_compliance_risk()
        
        return self._generate_assessment()
    
    def _assess_identity_risk(self):
        """Assess identity-related risks"""
        score = 0.0
        
        # Check face match score
        if hasattr(self.session, 'face_match_score'):
            face_score = self.session.face_match_score or 0
            if face_score < 0.5:
                score += 40
                self.risk_factors.append({
                    'category': 'IDENTITY',
                    'type': 'low_face_match',
                    'description': f'Low face match score: {face_score:.2f}',
                    'severity': 'HIGH',
                    'impact': 40
                })
            elif face_score < 0.7:
                score += 20
                self.risk_factors.append({
                    'category': 'IDENTITY',
                    'type': 'moderate_face_match',
                    'description': f'Moderate face match score: {face_score:.2f}',
                    'severity': 'MEDIUM',
                    'impact': 20
                })
            else:
                self.mitigating_factors.append({
                    'type': 'good_face_match',
                    'description': f'Strong face match: {face_score:.2f}'
                })
        
        # Check phrase verification
        if not self.session.phrase_verified:
            score += 25
            self.risk_factors.append({
                'category': 'IDENTITY',
                'type': 'phrase_not_verified',
                'description': 'Phrase verification failed or not completed',
                'severity': 'MEDIUM',
                'impact': 25
            })
        
        # Check movement/liveness
        if not self.session.movement_verified:
            score += 30
            self.risk_factors.append({
                'category': 'IDENTITY',
                'type': 'liveness_not_verified',
                'description': 'Liveness/movement verification failed',
                'severity': 'HIGH',
                'impact': 30
            })
        
        self.scores['identity'] = min(score, 100)
    
    def _assess_document_risk(self):
        """Assess document-related risks"""
        score = 0.0
        
        # Check ID verification
        if not self.session.id_verified:
            score += 35
            self.risk_factors.append({
                'category': 'DOCUMENT',
                'type': 'id_not_verified',
                'description': 'ID document verification failed',
                'severity': 'HIGH',
                'impact': 35
            })
        
        # Check for ID verifications
        from verification.models import IDVerification
        id_verifications = IDVerification.objects.filter(session=self.session)
        
        for id_ver in id_verifications:
            if not id_ver.id_format_valid:
                score += 20
                self.risk_factors.append({
                    'category': 'DOCUMENT',
                    'type': 'invalid_id_format',
                    'description': f'{id_ver.id_type} format validation failed',
                    'severity': 'MEDIUM',
                    'impact': 20
                })
            
            if id_ver.ocr_confidence and id_ver.ocr_confidence < 0.6:
                score += 15
                self.risk_factors.append({
                    'category': 'DOCUMENT',
                    'type': 'low_ocr_confidence',
                    'description': f'Low OCR confidence: {id_ver.ocr_confidence:.2f}',
                    'severity': 'MEDIUM',
                    'impact': 15
                })
        
        self.scores['document'] = min(score, 100)
    
    def _assess_behavior_risk(self):
        """Assess behavioral risks during session"""
        score = 0.0
        
        # Check session duration
        if self.session.ended_at and self.session.started_at:
            duration = (self.session.ended_at - self.session.started_at).total_seconds()
            
            if duration < 60:  # Less than 1 minute - suspiciously fast
                score += 25
                self.risk_factors.append({
                    'category': 'BEHAVIOR',
                    'type': 'session_too_short',
                    'description': f'Session completed in {duration:.0f} seconds',
                    'severity': 'MEDIUM',
                    'impact': 25
                })
            elif duration > 1800:  # More than 30 minutes - unusual
                score += 15
                self.risk_factors.append({
                    'category': 'BEHAVIOR',
                    'type': 'session_too_long',
                    'description': f'Session took {duration/60:.0f} minutes',
                    'severity': 'LOW',
                    'impact': 15
                })
        
        # Check retry counts
        from verification.models import PhraseVerification
        phrase_attempts = PhraseVerification.objects.filter(
            session=self.session
        ).count()
        
        if phrase_attempts > 3:
            score += 20
            self.risk_factors.append({
                'category': 'BEHAVIOR',
                'type': 'multiple_phrase_attempts',
                'description': f'{phrase_attempts} phrase verification attempts',
                'severity': 'MEDIUM',
                'impact': 20
            })
        
        self.scores['behavior'] = min(score, 100)
    
    def _assess_technical_risk(self):
        """Assess technical/environmental risks"""
        score = 0.0
        
        # Check geo-location
        if not self.session.customer_latitude or not self.session.customer_longitude:
            score += 20
            self.risk_factors.append({
                'category': 'TECHNICAL',
                'type': 'no_geolocation',
                'description': 'Customer geolocation not captured',
                'severity': 'MEDIUM',
                'impact': 20
            })
        
        # Check IP address
        if not self.session.customer_ip:
            score += 15
            self.risk_factors.append({
                'category': 'TECHNICAL',
                'type': 'no_ip_address',
                'description': 'Customer IP address not captured',
                'severity': 'LOW',
                'impact': 15
            })
        
        self.scores['technical'] = min(score, 100)
    
    def _assess_compliance_risk(self):
        """Assess RBI compliance risks"""
        score = 0.0
        
        # Check consent
        if not self.session.consent_given:
            score += 50
            self.risk_factors.append({
                'category': 'COMPLIANCE',
                'type': 'no_consent',
                'description': 'Customer consent not captured',
                'severity': 'CRITICAL',
                'impact': 50
            })
        
        # Check recording
        from recording.models import SessionRecording
        has_recording = SessionRecording.objects.filter(
            session=self.session,
            status='COMPLETED'
        ).exists()
        
        if not has_recording:
            score += 40
            self.risk_factors.append({
                'category': 'COMPLIANCE',
                'type': 'no_recording',
                'description': 'Session recording not available',
                'severity': 'HIGH',
                'impact': 40
            })
        
        self.scores['compliance'] = min(score, 100)
    
    def _generate_assessment(self) -> Dict:
        """Generate final assessment results"""
        # Calculate weighted overall score
        weights = {
            'identity': 0.30,
            'document': 0.25,
            'behavior': 0.20,
            'technical': 0.10,
            'compliance': 0.15
        }
        
        overall_score = sum(
            self.scores[cat] * weight 
            for cat, weight in weights.items()
        )
        
        # Determine risk level
        if overall_score >= 80:
            risk_level = 'CRITICAL'
        elif overall_score >= 60:
            risk_level = 'HIGH'
        elif overall_score >= 40:
            risk_level = 'MEDIUM'
        else:
            risk_level = 'LOW'
        
        return {
            'overall_score': overall_score,
            'risk_level': risk_level,
            'category_scores': self.scores,
            'risk_factors': self.risk_factors,
            'mitigating_factors': self.mitigating_factors,
            'is_flagged': risk_level in ['HIGH', 'CRITICAL'],
            'requires_manual_review': risk_level == 'CRITICAL',
            'recommendations': self._generate_recommendations(risk_level)
        }
    
    def _generate_recommendations(self, risk_level: str) -> List[str]:
        """Generate recommendations based on risk factors"""
        recommendations = []
        
        for factor in self.risk_factors:
            if factor['severity'] == 'CRITICAL':
                recommendations.append(f"CRITICAL: Address {factor['type']} immediately")
            elif factor['severity'] == 'HIGH':
                recommendations.append(f"Verify {factor['description']}")
        
        if risk_level == 'CRITICAL':
            recommendations.append("Escalate to supervisor for manual review")
            recommendations.append("Do not approve without additional verification")
        elif risk_level == 'HIGH':
            recommendations.append("Request additional documentation")
        
        return recommendations

