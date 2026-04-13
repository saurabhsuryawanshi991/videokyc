"""
Audit Views for VideoKYC
"""
from rest_framework import views, generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta

from .models import AuditLog, AuditSummary
from .serializers import (
    AuditLogSerializer, AuditLogListSerializer,
    AuditSummarySerializer, AuditFilterSerializer,
    ChainVerificationSerializer
)
from .utils import verify_audit_chain, get_session_audit_trail
from users.permissions import IsAdmin, IsBankUser


class AuditLogListView(generics.ListAPIView):
    """List audit logs with filtering"""
    serializer_class = AuditLogListSerializer
    permission_classes = [IsAuthenticated, IsBankUser]

    def get_queryset(self):
        queryset = AuditLog.objects.all()
        
        # Apply filters
        action = self.request.query_params.get('action')
        if action:
            queryset = queryset.filter(action=action)
        
        user_email = self.request.query_params.get('user_email')
        if user_email:
            queryset = queryset.filter(user_email__icontains=user_email)
        
        session_id = self.request.query_params.get('session_id')
        if session_id:
            queryset = queryset.filter(session_id=session_id)
        
        start_date = self.request.query_params.get('start_date')
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        
        end_date = self.request.query_params.get('end_date')
        if end_date:
            queryset = queryset.filter(created_at__lte=end_date)
        
        was_successful = self.request.query_params.get('was_successful')
        if was_successful is not None:
            queryset = queryset.filter(was_successful=was_successful.lower() == 'true')
        
        return queryset.select_related('user', 'session')[:1000]


class AuditLogDetailView(generics.RetrieveAPIView):
    """Get audit log detail"""
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsBankUser]
    queryset = AuditLog.objects.all()
    lookup_field = 'id'


class SessionAuditTrailView(views.APIView):
    """Get complete audit trail for a session"""
    permission_classes = [IsAuthenticated, IsBankUser]

    def get(self, request, session_id):
        trail = get_session_audit_trail(str(session_id))
        
        return Response({
            'success': True,
            'session_id': str(session_id),
            'audit_trail': trail,
            'total_entries': len(trail)
        })


class AuditChainVerifyView(views.APIView):
    """Verify audit log chain integrity"""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        
        result = verify_audit_chain(start_date, end_date)
        
        serializer = ChainVerificationSerializer(result)
        
        return Response({
            'success': True,
            'verification_result': serializer.data
        })


class AuditSummaryListView(generics.ListAPIView):
    """List audit summaries"""
    serializer_class = AuditSummarySerializer
    permission_classes = [IsAuthenticated, IsBankUser]
    
    def get_queryset(self):
        days = int(self.request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        return AuditSummary.objects.filter(date__gte=start_date)


class AuditSummaryDetailView(views.APIView):
    """Get audit summary for a specific date"""
    permission_classes = [IsAuthenticated, IsBankUser]

    def get(self, request, date):
        summary = get_object_or_404(AuditSummary, date=date)
        serializer = AuditSummarySerializer(summary)
        
        return Response({
            'success': True,
            'summary': serializer.data
        })


class AuditStatsView(views.APIView):
    """Get audit statistics"""
    permission_classes = [IsAuthenticated, IsBankUser]

    def get(self, request):
        from django.db.models import Count
        
        days = int(request.query_params.get('days', 7))
        start_date = timezone.now() - timedelta(days=days)
        
        # Get action counts
        action_counts = AuditLog.objects.filter(
            created_at__gte=start_date
        ).values('action').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Get daily counts
        daily_counts = AuditLog.objects.filter(
            created_at__gte=start_date
        ).extra(
            select={'date': 'CAST(created_at AS DATE)'}
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')
        
        # Get success/failure ratio
        total_logs = AuditLog.objects.filter(created_at__gte=start_date).count()
        successful_logs = AuditLog.objects.filter(
            created_at__gte=start_date,
            was_successful=True
        ).count()
        
        return Response({
            'success': True,
            'period_days': days,
            'total_logs': total_logs,
            'successful_logs': successful_logs,
            'failed_logs': total_logs - successful_logs,
            'success_rate': (successful_logs / total_logs * 100) if total_logs > 0 else 0,
            'action_counts': list(action_counts),
            'daily_counts': list(daily_counts)
        })

