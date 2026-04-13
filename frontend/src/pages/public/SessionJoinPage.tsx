import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  Typography,
  TextField,
  Button,
  CircularProgress,
  Alert,
  Container,
  Paper,
} from '@mui/material';
import LockIcon from '@mui/icons-material/Lock';
import VideoCallIcon from '@mui/icons-material/VideoCall';
import { sessionsApi } from '../../services/api';

const SessionJoinPage: React.FC = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const [otp, setOtp] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [attemptsRemaining, setAttemptsRemaining] = useState<number | null>(null);
  const [isResending, setIsResending] = useState(false);
  const [resendSuccess, setResendSuccess] = useState(false);
  const [email, setEmail] = useState('');

  const handleOtpChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value.replace(/\D/g, '').slice(0, 6);
    setOtp(value);
    setError(null);
  };

  const handleVerifyOtp = async () => {
    if (!sessionId || otp.length !== 6) {
      setError('Please enter a valid 6-digit OTP');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await sessionsApi.verifyOtp(sessionId, otp);
      
      if (response.data.success) {
        // Store access token in session storage
        sessionStorage.setItem('sessionAccessToken', response.data.access_token);
        sessionStorage.setItem('sessionId', sessionId);
        sessionStorage.setItem('tokenExpiresAt', response.data.expires_at);
        
        // Navigate to public KYC page
        navigate(`/join/${sessionId}/kyc`);
      }
    } catch (err: any) {
      const errorData = err?.response?.data;
      setError(errorData?.message || 'Failed to verify OTP. Please try again.');
      if (errorData?.attempts_remaining !== undefined) {
        setAttemptsRemaining(errorData.attempts_remaining);
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleResendOtp = async () => {
    if (!sessionId || !email) {
      setError('Please enter your email address');
      return;
    }

    setIsResending(true);
    setError(null);
    setResendSuccess(false);

    try {
      const response = await sessionsApi.resendOtp(sessionId, email);
      
      if (response.data.success) {
        setResendSuccess(true);
        setAttemptsRemaining(null);
        setTimeout(() => setResendSuccess(false), 5000);
      }
    } catch (err: any) {
      setError(err?.response?.data?.message || 'Failed to resend OTP');
    } finally {
      setIsResending(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && otp.length === 6) {
      handleVerifyOtp();
    }
  };

  return (
    <Box
      sx={{
        minHeight: '100vh',
        bgcolor: 'background.default',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        p: 2,
      }}
    >
      <Container maxWidth="sm">
        <Paper elevation={3} sx={{ overflow: 'hidden' }}>
          <Box sx={{ bgcolor: 'primary.main', color: 'white', p: 3, textAlign: 'center' }}>
            <VideoCallIcon sx={{ fontSize: 48, mb: 1 }} />
            <Typography variant="h5" fontWeight={600}>
              Video KYC Session
            </Typography>
            <Typography variant="body2" sx={{ mt: 1, opacity: 0.9 }}>
              Enter the OTP sent to your email to join
            </Typography>
          </Box>

          <CardContent sx={{ p: 4 }}>
            {error && (
              <Alert severity="error" sx={{ mb: 3 }}>
                {error}
                {attemptsRemaining !== null && attemptsRemaining > 0 && (
                  <Typography variant="caption" display="block">
                    {attemptsRemaining} attempts remaining
                  </Typography>
                )}
              </Alert>
            )}

            {resendSuccess && (
              <Alert severity="success" sx={{ mb: 3 }}>
                A new OTP has been sent to your email
              </Alert>
            )}

            <Box sx={{ textAlign: 'center', mb: 3 }}>
              <LockIcon color="action" sx={{ fontSize: 40, mb: 1 }} />
              <Typography variant="body1" color="text.secondary">
                Enter the 6-digit OTP from your email
              </Typography>
              <Typography variant="body2" color="primary" sx={{ mt: 1 }}>
                (Demo OTP: 123456)
              </Typography>
            </Box>

            <TextField
              fullWidth
              label="Enter OTP"
              value={otp}
              onChange={handleOtpChange}
              onKeyPress={handleKeyPress}
              placeholder="000000"
              inputProps={{
                maxLength: 6,
                style: { textAlign: 'center', fontSize: '24px', letterSpacing: '10px' },
              }}
              sx={{ mb: 3 }}
              autoFocus
            />

            <Button
              fullWidth
              variant="contained"
              size="large"
              onClick={handleVerifyOtp}
              disabled={isLoading || otp.length !== 6}
              sx={{ mb: 3 }}
            >
              {isLoading ? <CircularProgress size={24} /> : 'Verify & Join Session'}
            </Button>

            <Box sx={{ borderTop: 1, borderColor: 'divider', pt: 3 }}>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2, textAlign: 'center' }}>
                Didn't receive the OTP? Enter your email to resend.
              </Typography>

              <TextField
                fullWidth
                label="Your Email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                size="small"
                sx={{ mb: 2 }}
              />

              <Button
                fullWidth
                variant="outlined"
                onClick={handleResendOtp}
                disabled={isResending || !email}
              >
                {isResending ? <CircularProgress size={20} /> : 'Resend OTP'}
              </Button>
            </Box>
          </CardContent>
        </Paper>

        <Typography variant="body2" color="text.secondary" sx={{ mt: 3, textAlign: 'center' }}>
          Session ID: {sessionId}
        </Typography>
      </Container>
    </Box>
  );
};

export default SessionJoinPage;

