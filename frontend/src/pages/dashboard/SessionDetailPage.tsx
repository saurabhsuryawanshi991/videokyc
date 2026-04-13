import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Chip,
  Grid,
  Divider,
  CircularProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Alert,
} from '@mui/material';
import VideoCallIcon from '@mui/icons-material/VideoCall';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CancelIcon from '@mui/icons-material/Cancel';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import { useAppSelector, useAppDispatch } from '../../hooks';
import { fetchSession, approveSession, rejectSession, fetchActionLogs } from '../../store/slices/sessionsSlice';
import { addNotification } from '../../store/slices/uiSlice';
import SessionActivityLog from '../../components/common/SessionActivityLog';

const statusColors: Record<string, 'default' | 'primary' | 'secondary' | 'success' | 'error' | 'warning' | 'info'> = {
  SCHEDULED: 'info',
  WAITING: 'warning',
  IN_PROGRESS: 'primary',
  VERIFICATION_PENDING: 'secondary',
  APPROVED: 'success',
  REJECTED: 'error',
  CANCELLED: 'default',
  EXPIRED: 'default',
};

const SessionDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const dispatch = useAppDispatch();
  const { currentSession, isLoading, actionLogs, isLoadingLogs } = useAppSelector((state) => state.sessions);
  const { user } = useAppSelector((state) => state.auth);
  const [rejectDialogOpen, setRejectDialogOpen] = useState(false);
  const [rejectReason, setRejectReason] = useState('');

  console.log(currentSession, 'current session data')

  useEffect(() => {
    if (id) {
      dispatch(fetchSession(id));
      dispatch(fetchActionLogs(id));
    }
  }, [dispatch, id]);

  // Auto-refresh logs every 10 seconds
  useEffect(() => {
    if (id && currentSession && ['IN_PROGRESS', 'VERIFICATION_PENDING'].includes(currentSession.status)) {
      const interval = setInterval(() => {
        dispatch(fetchActionLogs(id));
      }, 10000);
      return () => clearInterval(interval);
    }
  }, [dispatch, id, currentSession?.status]);

  const handleApprove = async () => {
    if (id) {
      try {
        await dispatch(approveSession({ id })).unwrap();
        dispatch(addNotification({ type: 'success', message: 'Session approved successfully', duration: 3000 }));
      } catch (error) {
        dispatch(addNotification({ type: 'error', message: 'Failed to approve session', duration: 5000 }));
      }
    }
  };

  const handleReject = async () => {
    if (id && rejectReason) {
      try {
        await dispatch(rejectSession({ id, reason: rejectReason })).unwrap();
        dispatch(addNotification({ type: 'success', message: 'Session rejected', duration: 3000 }));
        setRejectDialogOpen(false);
      } catch (error) {
        dispatch(addNotification({ type: 'error', message: 'Failed to reject session', duration: 5000 }));
      }
    }
  };

  const handleJoinKYC = () => {
    if (user?.role === 'CUSTOMER') {
      navigate(`/kyc/customer/${id}`);
    } else {
      navigate(`/kyc/officer/${id}`);
    }
  };

  if (isLoading || !currentSession) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 400 }}>
        <CircularProgress />
      </Box>
    );
  }

  const canApproveReject =
    ['BANK_OFFICER', 'BANK_SUPERVISOR'].includes(user?.role || '') &&
    currentSession.status === 'VERIFICATION_PENDING';

  return (
    <Box>
      <Button startIcon={<ArrowBackIcon />} onClick={() => navigate('/sessions')} sx={{ mb: 2 }}>
        Back to Sessions
      </Button>

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Box>
              <Typography variant="h5" sx={{ fontWeight: 600 }}>
                Session: {currentSession.reference_number}
              </Typography>
              <Chip
                label={currentSession.status.replace('_', ' ')}
                color={statusColors[currentSession.status]}
                sx={{ mt: 1 }}
              />
            </Box>
            <Box sx={{ display: 'flex', gap: 2 }}>
              {['WAITING', 'IN_PROGRESS'].includes(currentSession.status) && (
                <Button variant="contained" startIcon={<VideoCallIcon />} onClick={handleJoinKYC}>
                  Join KYC Session
                </Button>
              )}
              {canApproveReject && (
                <>
                  <Button variant="contained" color="success" startIcon={<CheckCircleIcon />} onClick={handleApprove}>
                    Approve
                  </Button>
                  <Button variant="outlined" color="error" startIcon={<CancelIcon />} onClick={() => setRejectDialogOpen(true)}>
                    Reject
                  </Button>
                </>
              )}
            </Box>
          </Box>

          <Divider sx={{ my: 2 }} />

          <Grid container spacing={3}>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="text.secondary">
                Customer Details
              </Typography>
              <Typography variant="body1">
                {currentSession.customer?.first_name} {currentSession.customer?.last_name}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {currentSession.customer?.email}
              </Typography>
            </Grid>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="text.secondary">
                Bank Officer
              </Typography>
              <Typography variant="body1">
                {currentSession.bank_officer
                  ? `${currentSession.bank_officer.full_name}`
                  : 'Not assigned'}
              </Typography>
            </Grid>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="text.secondary">
                Location
              </Typography>
              <Typography variant="body1">
                {currentSession.customer_latitude && currentSession.customer_longitude
                  ? `${currentSession.customer_latitude}, ${currentSession.customer_longitude}`
                  : 'Not captured'}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                IP: {currentSession.customer_ip_address || 'Not captured'}
              </Typography>
            </Grid>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="text.secondary">
                Consent
              </Typography>
              <Chip
                label={currentSession.consent_given ? 'Given' : 'Not Given'}
                color={currentSession.consent_given ? 'success' : 'default'}
                size="small"
              />
              {currentSession.consent_timestamp && (
                <Typography variant="body2" color="text.secondary">
                  {new Date(currentSession.consent_timestamp).toLocaleString()}
                </Typography>
              )}
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Verification Status Card */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 2 }}>
            Verification Status
          </Typography>
          <Grid container spacing={2}>
            <Grid item xs={6} md={3}>
              <Box sx={{ textAlign: 'center', p: 2, borderRadius: 1, bgcolor: currentSession.consent_given ? 'success.light' : 'grey.100' }}>
                <Typography variant="subtitle2">Customer Consent</Typography>
                <Chip label={currentSession.consent_given ? 'Yes' : 'No'} color={currentSession.consent_given ? 'success' : 'default'} />
              </Box>
            </Grid>
            <Grid item xs={6} md={3}>
              <Box sx={{ textAlign: 'center', p: 2, borderRadius: 1, bgcolor: currentSession.id_verified ? 'success.light' : 'grey.100' }}>
                <Typography variant="subtitle2">ID Verified</Typography>
                <Chip label={currentSession.id_verified ? 'Yes' : 'No'} color={currentSession.id_verified ? 'success' : 'default'} />
              </Box>
            </Grid>
            <Grid item xs={6} md={3}>
              <Box sx={{ textAlign: 'center', p: 2, borderRadius: 1, bgcolor: currentSession.photo_captured ? 'success.light' : 'grey.100' }}>
                <Typography variant="subtitle2">Photo Captured</Typography>
                <Chip label={currentSession.photo_captured ? 'Yes' : 'No'} color={currentSession.photo_captured ? 'success' : 'default'} />
              </Box>
            </Grid>
            <Grid item xs={6} md={3}>
              <Box sx={{ textAlign: 'center', p: 2, borderRadius: 1, bgcolor: currentSession.face_matched ? 'success.light' : 'grey.100' }}>
                <Typography variant="subtitle2">Face Matched</Typography>
                <Chip label={currentSession.face_matched ? 'Yes' : 'No'} color={currentSession.face_matched ? 'success' : 'default'} />
              </Box>
            </Grid>
            <Grid item xs={6} md={3}>
              <Box sx={{ textAlign: 'center', p: 2, borderRadius: 1, bgcolor: currentSession.phrase_verified ? 'success.light' : 'grey.100' }}>
                <Typography variant="subtitle2">Phrase Verified</Typography>
                <Chip label={currentSession.phrase_verified ? 'Yes' : 'No'} color={currentSession.phrase_verified ? 'success' : 'default'} />
              </Box>
            </Grid>
            <Grid item xs={6} md={3}>
              <Box sx={{ textAlign: 'center', p: 2, borderRadius: 1, bgcolor: currentSession.movement_verified ? 'success.light' : 'grey.100' }}>
                <Typography variant="subtitle2">Movement Verified</Typography>
                <Chip label={currentSession.movement_verified ? 'Yes' : 'No'} color={currentSession.movement_verified ? 'success' : 'default'} />
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Session Activity Timeline */}
      <Box sx={{ mb: 3 }}>
        <SessionActivityLog 
          logs={actionLogs} 
          isLoading={isLoadingLogs}
          faceMatchScore={currentSession.face_match_score}
        />
      </Box>

      {currentSession.rejection_reason && (
        <Alert severity="error" sx={{ mb: 3 }}>
          <Typography variant="subtitle2">Rejection Reason:</Typography>
          {currentSession.rejection_reason}
        </Alert>
      )}

      {/* Reject Dialog */}
      <Dialog open={rejectDialogOpen} onClose={() => setRejectDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Reject KYC Session</DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            multiline
            rows={4}
            label="Rejection Reason"
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            required
            sx={{ mt: 2 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRejectDialogOpen(false)}>Cancel</Button>
          <Button variant="contained" color="error" onClick={handleReject} disabled={!rejectReason}>
            Reject
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default SessionDetailPage;

