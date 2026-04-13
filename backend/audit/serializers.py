"""
Audit Serializers for VideoKYC
"""
from rest_framework import serializers
from .models import AuditLog, AuditSummary


class AuditLogSerializer(serializers.ModelSerializer):
    """Serializer for audit logs"""
    
    class Meta:
        model = AuditLog
        fields = [
            'id', 'action', 'action_description', 'user_email', 'user_role',
            'session_reference', 'ip_address', 'request_method', 'request_path',
            'latitude', 'longitude', 'metadata', 'was_successful',
            'error_message', 'created_at', 'log_hash'
        ]
        read_only_fields = fields  # All fields are read-only


class AuditLogListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for audit log listings"""
    
    class Meta:
        model = AuditLog
        fields = [
            'id', 'action', 'user_email', 'session_reference',
            'ip_address', 'was_successful', 'created_at'
        ]
        read_only_fields = fields


class AuditSummarySerializer(serializers.ModelSerializer):
    """Serializer for audit summaries"""
    
    class Meta:
        model = AuditSummary
        fields = [
            'id', 'date', 'total_sessions', 'approved_sessions',
            'rejected_sessions', 'total_verifications', 'successful_verifications',
            'failed_verifications', 'total_logins', 'unique_users',
            'high_risk_sessions', 'flagged_sessions', 'generated_at'
        ]
        read_only_fields = fields


class AuditFilterSerializer(serializers.Serializer):
    """Serializer for audit log filtering"""
    action = serializers.CharField(required=False)
    user_email = serializers.EmailField(required=False)
    session_id = serializers.UUIDField(required=False)
    start_date = serializers.DateTimeField(required=False)
    end_date = serializers.DateTimeField(required=False)
    was_successful = serializers.BooleanField(required=False)


class ChainVerificationSerializer(serializers.Serializer):
    """Serializer for chain verification results"""
    total_logs = serializers.IntegerField()
    verified_logs = serializers.IntegerField()
    chain_intact = serializers.BooleanField()
    broken_chain_at = serializers.CharField(allow_null=True)
    verified_at = serializers.CharField()

