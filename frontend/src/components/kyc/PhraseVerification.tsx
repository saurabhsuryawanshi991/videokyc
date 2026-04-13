import React, { useState, useEffect, useRef } from 'react';
import { Box, Typography, Button, Card, CardContent, CircularProgress, Alert, IconButton } from '@mui/material';
import MicIcon from '@mui/icons-material/Mic';
import StopIcon from '@mui/icons-material/Stop';
import RefreshIcon from '@mui/icons-material/Refresh';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import { verificationApi } from '../../services/api';
import { useAppDispatch } from '../../hooks';
import { addNotification } from '../../store/slices/uiSlice';

interface PhraseVerificationProps {
  sessionId: string;
  onComplete: () => void;
}

const PhraseVerification: React.FC<PhraseVerificationProps> = ({ sessionId, onComplete }) => {
  const dispatch = useAppDispatch();
  const [phrase, setPhrase] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [isRecording, setIsRecording] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [verificationResult, setVerificationResult] = useState<{
    success: boolean;
    message: string;
  } | null>(null);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);

  useEffect(() => {
    generatePhrase();
  }, [sessionId]);

  const generatePhrase = async () => {
    setIsLoading(true);
    setVerificationResult(null);
    try {
      const response = await verificationApi.generatePhrase(sessionId);
      setPhrase(response.data.phrase);
    } catch (error) {
      dispatch(addNotification({ type: 'error', message: 'Failed to generate phrase', duration: 5000 }));
    } finally {
      setIsLoading(false);
    }
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        setAudioBlob(audioBlob);
        stream.getTracks().forEach((track) => track.stop());
      };

      mediaRecorder.start();
      setIsRecording(true);
    } catch (error) {
      dispatch(addNotification({ type: 'error', message: 'Microphone access denied', duration: 5000 }));
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
    }
  };

  const verifyPhrase = async () => {
    if (!audioBlob) return;

    setIsVerifying(true);
    try {
      // In production, would send audio to speech-to-text API
      // For now, simulate verification
      const response = await verificationApi.verifyPhrase(sessionId, phrase);
      
      if (response.data.is_verified) {
        setVerificationResult({ success: true, message: 'Phrase verified successfully!' });
        dispatch(addNotification({ type: 'success', message: 'Phrase verified', duration: 3000 }));
        setTimeout(() => {
          onComplete();
        }, 2000);
      } else {
        setVerificationResult({ 
          success: false, 
          message: 'Phrase did not match. Please try again.' 
        });
      }
    } catch (error) {
      setVerificationResult({ success: false, message: 'Verification failed. Please try again.' });
      dispatch(addNotification({ type: 'error', message: 'Verification failed', duration: 5000 }));
    } finally {
      setIsVerifying(false);
    }
  };

  return (
    <Box>
      <Typography variant="h6" sx={{ mb: 2 }}>
        Phrase Verification
      </Typography>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Please read the following phrase clearly while being recorded:
      </Typography>

      {isLoading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
          <CircularProgress />
        </Box>
      ) : (
        <>
          <Card variant="outlined" sx={{ mb: 3, bgcolor: 'primary.light', p: 2 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Typography variant="h6" sx={{ color: 'primary.contrastText', fontWeight: 500 }}>
                "{phrase}"
              </Typography>
              <IconButton size="small" onClick={generatePhrase} sx={{ color: 'primary.contrastText' }}>
                <RefreshIcon />
              </IconButton>
            </Box>
          </Card>

          <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', mb: 3 }}>
            {!isRecording ? (
              <Button
                variant="contained"
                color="primary"
                size="large"
                startIcon={<MicIcon />}
                onClick={startRecording}
                disabled={isVerifying}
                sx={{ borderRadius: '50px', px: 4 }}
              >
                Start Recording
              </Button>
            ) : (
              <Button
                variant="contained"
                color="error"
                size="large"
                startIcon={<StopIcon />}
                onClick={stopRecording}
                sx={{ borderRadius: '50px', px: 4 }}
              >
                Stop Recording
              </Button>
            )}

            {isRecording && (
              <Typography variant="caption" color="error" sx={{ mt: 1, display: 'flex', alignItems: 'center' }}>
                <Box
                  component="span"
                  sx={{
                    width: 8,
                    height: 8,
                    bgcolor: 'error.main',
                    borderRadius: '50%',
                    mr: 1,
                    animation: 'pulse 1s infinite',
                    '@keyframes pulse': {
                      '0%': { opacity: 1 },
                      '50%': { opacity: 0.5 },
                      '100%': { opacity: 1 },
                    },
                  }}
                />
                Recording...
              </Typography>
            )}
          </Box>

          {audioBlob && !isRecording && (
            <Button
              variant="contained"
              fullWidth
              onClick={verifyPhrase}
              disabled={isVerifying}
              startIcon={isVerifying ? <CircularProgress size={20} color="inherit" /> : <CheckCircleIcon />}
            >
              {isVerifying ? 'Verifying...' : 'Verify Phrase'}
            </Button>
          )}

          {verificationResult && (
            <Alert severity={verificationResult.success ? 'success' : 'error'} sx={{ mt: 2 }}>
              {verificationResult.message}
            </Alert>
          )}
        </>
      )}
    </Box>
  );
};

export default PhraseVerification;

