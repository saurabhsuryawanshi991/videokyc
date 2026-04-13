"""
Session Decision Views for VideoKYC
"""
from rest_framework import views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import Session, SessionStatus, SessionActionLog
from .serializers import SessionDecisionSerializer, SessionDetailSerializer
from users.permissions import CanConductKYC
from audit.utils import log_audit
from risk.utils import calculate_session_risk


class SessionDecisionView(views.APIView):
    """Make decision on KYC session (Bank Officer)"""
    permission_classes = [IsAuthenticated, CanConductKYC]

    def post(self, request, pk):
        session = get_object_or_404(
            Session, pk=pk,
            status=SessionStatus.VERIFICATION_PENDING
        )
        
        serializer = SessionDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        decision = serializer.validated_data['decision']
        reason = serializer.validated_data.get('reason', '')
        
        if decision == 'APPROVED':
            session.approve(request.user, reason)
            action = 'SESSION_APPROVED'
            action_type = 'KYC_APPROVED'
        else:
            session.reject(request.user, reason)
            action = 'SESSION_REJECTED'
            action_type = 'KYC_REJECTED'
        
        # Create action log for decision
        SessionActionLog.objects.create(
            session=session,
            action=action_type,
            description=f'KYC {decision.lower()} by bank officer. Reason: {reason or "Not provided"}',
            metadata={
                'decision': decision,
                'reason': reason,
                'decision_by': str(request.user.id)
            }
        )
        
        log_audit(
            request=request,
            action=action,
            user=request.user,
            session=session,
            metadata={
                'decision': decision,
                'reason': reason,
                'decision_by': str(request.user.id)
            }
        )
        
        return Response({
            'success': True,
            'message': f'Session {decision.lower()} successfully',
            'session': SessionDetailSerializer(session).data
        })


class SessionRetryView(views.APIView):
    """Create retry session for failed/rejected KYC"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        original_session = get_object_or_404(
            Session, pk=pk,
            customer=request.user,
            status__in=[SessionStatus.REJECTED, SessionStatus.FAILED, SessionStatus.EXPIRED]
        )
        
        # Check max attempts
        if original_session.attempt_number >= 3:
            return Response({
                'success': False,
                'message': 'Maximum retry attempts exceeded'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create new session
        new_session = Session.objects.create(
            customer=request.user,
            status=SessionStatus.SCHEDULED,
            attempt_number=original_session.attempt_number + 1,
            previous_session=original_session,
            customer_latitude=request.data.get('latitude'),
            customer_longitude=request.data.get('longitude'),
            customer_ip_address=get_client_ip(request),
        )
        
        log_audit(
            request=request,
            action='SESSION_RETRY_CREATED',
            user=request.user,
            session=new_session,
            metadata={
                'original_session_id': str(original_session.id),
                'attempt_number': new_session.attempt_number
            }
        )
        
        return Response({
            'success': True,
            'message': 'Retry session created successfully',
            'session': SessionDetailSerializer(new_session).data
        }, status=status.HTTP_201_CREATED)


class SessionStatsView(views.APIView):
    """Get session statistics (Bank Users)"""
    permission_classes = [IsAuthenticated, CanConductKYC]

    def get(self, request):
        from django.db.models import Count, Avg
        from datetime import timedelta
        from django.utils import timezone
        
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        
        stats = {
            'total_sessions': Session.objects.count(),
            'pending_queue': Session.objects.filter(
                status__in=[SessionStatus.SCHEDULED, SessionStatus.WAITING]
            ).count(),
            'in_progress': Session.objects.filter(
                status=SessionStatus.IN_PROGRESS
            ).count(),
            'approved_today': Session.objects.filter(
                status=SessionStatus.APPROVED,
                decision_at__date=today
            ).count(),
            'rejected_today': Session.objects.filter(
                status=SessionStatus.REJECTED,
                decision_at__date=today
            ).count(),
            'status_breakdown': dict(
                Session.objects.values('status').annotate(count=Count('id')).values_list('status', 'count')
            ),
            'weekly_trend': list(
                Session.objects.filter(created_at__date__gte=week_ago)
                .extra({'date': "CAST(created_at AS DATE)"})
                .values('date')
                .annotate(count=Count('id'))
                .order_by('date')
            )
        }
        
        # My stats for officer
        if request.user.can_conduct_kyc():
            stats['my_sessions_today'] = Session.objects.filter(
                bank_officer=request.user,
                started_at__date=today
            ).count()
            stats['my_approvals_today'] = Session.objects.filter(
                decision_by=request.user,
                status=SessionStatus.APPROVED,
                decision_at__date=today
            ).count()
        
        return Response(stats)


def get_client_ip(request):
    """Get client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')

