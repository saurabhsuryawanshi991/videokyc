import React, { useEffect, useState, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Stepper,
  Step,
  StepLabel,
  CircularProgress,
  Alert,
  Grid,
  Checkbox,
  FormControlLabel,
  Dialog,
  DialogContent,
  DialogActions,
} from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import MicIcon from '@mui/icons-material/Mic';
import MicOffIcon from '@mui/icons-material/MicOff';
import VideocamIcon from '@mui/icons-material/Videocam';
import VideocamOffIcon from '@mui/icons-material/VideocamOff';
import CallEndIcon from '@mui/icons-material/CallEnd';
import { useAppDispatch, useAppSelector } from '../../hooks';
import { fetchSession } from '../../store/slices/sessionsSlice';
import { addNotification } from '../../store/slices/uiSlice';
import { sessionsApi, verificationApi } from '../../services/api';
import { getIPAddress } from '../../utils/ipUtils';
import VideoPanel from '../../components/kyc/VideoPanel';
import ConsentForm from '../../components/kyc/ConsentForm';
import DocumentUpload from '../../components/kyc/DocumentUpload';
import PhraseVerification from '../../components/kyc/PhraseVerification';

const steps = ['Consent'];

const CustomerKYCPage: React.FC = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const dispatch = useAppDispatch();
  const { currentSession } = useAppSelector((state) => state.sessions);
  const accessToken = useAppSelector((state) => state.auth.accessToken);
  const [activeStep, setActiveStep] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [localStream, setLocalStream] = useState<MediaStream | null>(null);
  const [remoteStream, setRemoteStream] = useState<MediaStream | null>(null);
  const [isMuted, setIsMuted] = useState(false);
  const [isVideoOff, setIsVideoOff] = useState(false);
  const [isCallActive, setIsCallActive] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [consentGiven, setConsentGiven] = useState(false);
  const [wsConnection, setWsConnection] = useState<WebSocket | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const [photoPreviewOpen, setPhotoPreviewOpen] = useState(false);
  const [capturedPhotoUrl, setCapturedPhotoUrl] = useState<string | null>(null);
  const localStreamRef = useRef<MediaStream | null>(null);
  const [movementInstruction, setMovementInstruction] = useState<string | null>(null);
  const [movementId, setMovementId] = useState<string | null>(null);
  const [movementVerified, setMovementVerified] = useState(false);
  const [currentPhrase, setCurrentPhrase] = useState<string | null>(null);
  const [phraseExpiresAt, setPhraseExpiresAt] = useState<string | null>(null);
  const localVideoRef = useRef<HTMLVideoElement>(null);
  const remoteVideoRef = useRef<HTMLVideoElement>(null);
  const peerConnectionRef = useRef<RTCPeerConnection | null>(null);
  const pendingCandidatesRef = useRef<RTCIceCandidateInit[]>([]);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const recordedChunksRef = useRef<Blob[]>([]);
  const [showPANGuide, setShowPANGuide] = useState(false);
  const lastQualityUpdateRef = useRef<number>(0);

  // Connect remote video to remote stream when it becomes available
  useEffect(() => {
    if (remoteStream && remoteVideoRef.current) {
      remoteVideoRef.current.srcObject = remoteStream;
    }
  }, [remoteStream]);

  // Initialize consentGiven from session data when available
  useEffect(() => {
    if (currentSession?.consent_given) {
      setConsentGiven(true);
    }
  }, [currentSession]);

  useEffect(() => {
    if (sessionId) {
      dispatch(fetchSession(sessionId));
      // Don't initialize media here - will be done after consent with permissions
      initializeWebSocket();
      setIsLoading(false);
    }

    return () => {
      cleanup();
    };
  }, [sessionId, dispatch]);

  // Connect local video to local stream when it changes
  useEffect(() => {
    if (localStream && localVideoRef.current) {
      localVideoRef.current.srcObject = localStream;
    }
  }, [localStream]);

  // Connect remote video to remote stream when it changes
  useEffect(() => {
    if (remoteStream && remoteVideoRef.current) {
      remoteVideoRef.current.srcObject = remoteStream;
    }
  }, [remoteStream]);

  const initializeMedia = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 1280, height: 720, facingMode: 'user' },
        audio: { echoCancellation: true, noiseSuppression: true },
      });
      setLocalStream(stream);
      localStreamRef.current = stream;
      if (localVideoRef.current) {
        localVideoRef.current.srcObject = stream;
      }
      setIsLoading(false);
    } catch (error) {
      dispatch(addNotification({ type: 'error', message: 'Camera access denied', duration: 5000 }));
      setIsLoading(false);
    }
  };

  // Initialize media after permissions are granted from consent form
  const handlePermissionsGranted = async (camera: boolean, microphone: boolean, location: boolean) => {
    if (camera && microphone) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { width: 700, height: 720, facingMode: 'user' },
          audio: { echoCancellation: true, noiseSuppression: true },
        });
        setLocalStream(stream);
        localStreamRef.current = stream;
        if (localVideoRef.current) {
          localVideoRef.current.srcObject = stream;
        }
      } catch (err) {
        console.error('Failed to initialize media after consent:', err);
      }
    }
  };

  const initializeWebSocket = () => {
    // Use wss:// when page is loaded over HTTPS, ws:// otherwise
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    // Include JWT token for authentication
    const wsUrl = `${protocol}//${window.location.host}/kycvideocall/ws/kyc/${sessionId}/?token=${accessToken}`;
    console.log('WebSocket URL:', wsUrl);
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('WebSocket connected');
      ws.send(JSON.stringify({ type: 'join', role: 'customer' }));
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleWebRTCMessage(data, ws);
    };

    ws.onerror = (error) => console.error('WebSocket error:', error);
    ws.onclose = () => console.log('WebSocket closed');

    setWsConnection(ws);
  };

  const handleWebRTCMessage = async (data: { type: string; instruction?: string; payload?: unknown }, ws: WebSocket) => {
    const pc = peerConnectionRef.current;

    if (data.type === 'offer') {
      console.log('Customer: Received offer, creating peer connection');
      if (!pc && localStreamRef.current) {
        const currentStream = localStreamRef.current;
        const newPc = new RTCPeerConnection({
          iceServers: [
            { urls: 'stun:stun.l.google.com:19302' },
            { urls: 'stun:stun1.l.google.com:19302' },
          ],
        });

        currentStream.getTracks().forEach((track) => {
          newPc.addTrack(track, currentStream);
        });

        newPc.ontrack = (event) => {
          console.log('Customer: Received remote track', event.streams[0]);
          setRemoteStream(event.streams[0]);
          if (remoteVideoRef.current) {
            remoteVideoRef.current.srcObject = event.streams[0];
          }
          setIsCallActive(true);
        };

        newPc.onicecandidate = (event) => {
          if (event.candidate) {
            console.log('Customer: Sending ICE candidate');
            wsRef.current?.send(JSON.stringify({ type: 'ice_candidate', payload: event.candidate }));
          }
        };

        newPc.onconnectionstatechange = () => {
          console.log('Customer: Connection state:', newPc.connectionState);
        };

        peerConnectionRef.current = newPc;

        // Process the offer
        await newPc.setRemoteDescription(
          new RTCSessionDescription(data.payload as RTCSessionDescriptionInit)
        );
        // Flush queued ICE candidates
        for (const candidate of pendingCandidatesRef.current) {
          await newPc.addIceCandidate(new RTCIceCandidate(candidate));
        }
        pendingCandidatesRef.current = [];

        const answer = await newPc.createAnswer();
        await newPc.setLocalDescription(answer);
        console.log('Customer: Created answer, sending to officer');
        ws.send(JSON.stringify({ type: 'answer', payload: answer }));
      }
    } else if (data.type === 'ice_candidate') {
      if (pc && pc.remoteDescription) {
        console.log('Customer: Adding ICE candidate');
        await pc.addIceCandidate(new RTCIceCandidate(data.payload as RTCIceCandidateInit));
      } else {
        console.log('Customer: Queuing ICE candidate');
        pendingCandidatesRef.current.push(data.payload as RTCIceCandidateInit);
      }
    } else if (data.type === 'movement_instruction') {
      const instruction = (data as any).instruction || '';
      const mId = (data as any).movement_id || '';
      setMovementInstruction(instruction);
      setMovementId(mId);
      dispatch(addNotification({
        type: 'info',
        message: `New Challenge: ${instruction.replace(/_/g, ' ')}`,
        duration: 8000
      }));
    } else if (data.type === 'phrase_display') {
      const phrase = (data as any).phrase || '';
      const expiresAt = (data as any).expires_at || '';
      setCurrentPhrase(phrase);
      setPhraseExpiresAt(expiresAt);
      dispatch(addNotification({
        type: 'info',
        message: `New Phrase: ${phrase}`,
        duration: 8000
      }));
    } else if (data.type === 'answer' && pc) {
      if (pc.signalingState === 'have-local-offer') {
        await pc.setRemoteDescription(
          new RTCSessionDescription(data.payload as RTCSessionDescriptionInit)
        );
        for (const candidate of pendingCandidatesRef.current) {
          await pc.addIceCandidate(new RTCIceCandidate(candidate));
        }
        pendingCandidatesRef.current = [];
      } else {
        console.warn('Customer: Ignoring answer in state:', pc.signalingState);
      }
    } else if (data.type === 'pan_capture_guide') {
      setShowPANGuide(!!(data as any).show);
    } else if (data.type === 'movement_reset') {
      // Reset movement challenge when officer resets it
      setMovementInstruction(null);
      setMovementId(null);
      dispatch(addNotification({ type: 'info', message: 'Challenge reset by officer', duration: 3000 }));
    } else if (data.type === 'phrase_reset') {
      // Reset phrase challenge when officer resets it
      setCurrentPhrase(null);
      setPhraseExpiresAt(null);
      dispatch(addNotification({ type: 'info', message: 'Phrase challenge reset by officer', duration: 3000 }));
    }
  };

  const handleQualityUpdate = (quality: { brightness: number; blurScore: number }) => {
    const now = Date.now();
    // Throttle updates to every 500ms
    if (now - lastQualityUpdateRef.current < 500) return;
    lastQualityUpdateRef.current = now;

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: 'image_quality_update',
        brightness: Math.round((quality.brightness / 255) * 100), // convert to %
        blur_score: Math.round(Math.min(100, (quality.blurScore / 150) * 100)) // convert blur to % (150 is good threshold)
      }));
    }
  };

  const handleConsentSubmit = async () => {
    if (sessionId && consentGiven) {
      try {
        // Generate consent text from the consent points
        const consentText = [
          'I agree to participate in this Video KYC verification process.',
          'I consent to the recording of this video session for compliance purposes.',
          'I authorize the bank to capture and verify my identity documents.',
          'I understand that my geo-location and IP address will be recorded.',
          'I confirm that the information provided is true and accurate.',
          'I understand this recording will be retained for a minimum of 10 years as per RBI guidelines.',
        ].join(' ');

        // Get geo-location if available
        const geoLocation = sessionStorage.getItem('userGeoLocation');
        let latitude: number | undefined;
        let longitude: number | undefined;

        if (geoLocation) {
          const coords = JSON.parse(geoLocation);
          latitude = coords.latitude;
          longitude = coords.longitude;
        }

        // Get IP address using WebRTC
        let ipAddress: string | undefined;
        try {
          const ip = await getIPAddress();
          ipAddress = ip || undefined;
          console.log('Customer IP Address (WebRTC):', ipAddress);
        } catch (ipError) {
          console.warn('Failed to get IP address via WebRTC:', ipError);
        }

        console.log('Sending consent with IP:', ipAddress, 'lat:', latitude, 'lon:', longitude);
        await sessionsApi.consent(sessionId, true, consentText, latitude, longitude, ipAddress);
        // Skip Location, Face Verification, Phrase, and Review steps - go directly to video call
        setActiveStep(1);
        dispatch(addNotification({ type: 'success', message: 'Consent recorded', duration: 3000 }));
      } catch (error: any) {
        console.error('Consent error:', error);
        const errorMessage = error?.response?.data?.message || 'Failed to record consent';
        dispatch(addNotification({ type: 'error', message: errorMessage, duration: 5000 }));
      }
    }
  };

  const handleDocumentUploadComplete = () => {
    setActiveStep(2);
  };

  const handleFaceVerificationComplete = async () => {
    // Check if ID document has been uploaded first
    if (!localVideoRef.current) {
      dispatch(addNotification({ type: 'error', message: 'Camera not available', duration: 5000 }));
      return;
    }

    const video = localVideoRef.current;
    if (video.readyState < 2) {
      dispatch(addNotification({ type: 'error', message: 'Video not ready', duration: 5000 }));
      return;
    }

    // Create canvas and capture the frame
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
    const ctx = canvas.getContext('2d');

    if (!ctx) {
      dispatch(addNotification({ type: 'error', message: 'Could not capture image', duration: 5000 }));
      return;
    }

    // Draw video frame (mirrored for local video)
    ctx.translate(canvas.width, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(video, 0, 0);

    // Convert to blob and upload
    canvas.toBlob(async (blob) => {
      if (blob) {
        try {
          const file = new File([blob], `face_capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
          await verificationApi.matchFace(sessionId!, file);
          dispatch(addNotification({ type: 'success', message: 'Face captured and verified!', duration: 3000 }));
        } catch (error: any) {
          // Check if it's because ID wasn't uploaded yet
          const errorMsg = error?.response?.data?.error || error?.message || 'Failed to capture face';
          console.error('Face capture error:', errorMsg);

          // If no ID uploaded yet, still allow proceeding but warn user
          if (errorMsg.includes('ID verification') || errorMsg.includes('upload')) {
            dispatch(addNotification({
              type: 'warning',
              message: 'Note: Please ensure ID document is uploaded first. Still proceeding to phrase verification.',
              duration: 5000
            }));
          } else {
            dispatch(addNotification({ type: 'error', message: errorMsg, duration: 5000 }));
          }
        }
        // Always proceed to next step
        setActiveStep(3);
      }
    }, 'image/jpeg', 0.9);
  };

  const handlePhraseComplete = () => {
    setActiveStep(4);
  };

  const toggleMute = () => {
    if (localStream) {
      localStream.getAudioTracks().forEach((track) => {
        track.enabled = isMuted;
      });
      setIsMuted(!isMuted);
    }
  };

  const toggleVideo = () => {
    if (localStream) {
      localStream.getVideoTracks().forEach((track) => {
        track.enabled = isVideoOff;
      });
      setIsVideoOff(!isVideoOff);
    }
  };

  const handleStartCall = async () => {
    if (!localStream) {
      dispatch(addNotification({ type: 'error', message: 'Camera not initialized', duration: 5000 }));
      return;
    }

    try {
      // Create peer connection
      const pc = new RTCPeerConnection({
        iceServers: [
          { urls: 'stun:stun.l.google.com:19302' },
          { urls: 'stun:stun1.l.google.com:19302' },
        ],
      });

      // Add local tracks
      localStream.getTracks().forEach((track) => {
        pc.addTrack(track, localStream);
      });

      // Handle remote stream
      pc.ontrack = (event) => {
        setRemoteStream(event.streams[0]);
        if (remoteVideoRef.current) {
          remoteVideoRef.current.srcObject = event.streams[0];
        }
      };

      // Handle ICE candidates
      pc.onicecandidate = (event) => {
        if (event.candidate) {
          wsRef.current?.send(JSON.stringify({ type: 'ice_candidate', payload: event.candidate }));
        }
      };

      peerConnectionRef.current = pc;

      // Create offer
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);

      // Send offer to officer via WebSocket
      wsRef.current?.send(JSON.stringify({ type: 'offer', payload: offer }));

      setIsCallActive(true);
      dispatch(addNotification({ type: 'info', message: 'Connecting to officer...', duration: 3000 }));
    } catch (error) {
      console.error('Failed to start call:', error);
      dispatch(addNotification({ type: 'error', message: 'Failed to start call', duration: 5000 }));
    }
  };

  const toggleRecording = () => {
    if (isRecording) {
      // Stop recording
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.stop();
        setIsRecording(false);

        // Save the recorded video
        const blob = new Blob(recordedChunksRef.current, { type: 'video/webm' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `kyc-session-${sessionId}-${new Date().toISOString()}.webm`;
        a.click();
        URL.revokeObjectURL(url);
        recordedChunksRef.current = [];

        dispatch(addNotification({ type: 'success', message: 'Recording saved', duration: 3000 }));
      }
    } else {
      // Start recording - use a combined stream of local and remote if available
      const streamToRecord = remoteStream || localStream;
      if (streamToRecord) {
        recordedChunksRef.current = [];
        const mediaRecorder = new MediaRecorder(streamToRecord, { mimeType: 'video/webm;codecs=vp9' });

        mediaRecorder.ondataavailable = (event) => {
          if (event.data.size > 0) {
            recordedChunksRef.current.push(event.data);
          }
        };

        mediaRecorderRef.current = mediaRecorder;
        mediaRecorder.start(1000);
        setIsRecording(true);
        dispatch(addNotification({ type: 'info', message: 'Recording started', duration: 3000 }));
      } else {
        dispatch(addNotification({ type: 'error', message: 'No video stream available to record', duration: 5000 }));
      }
    }
  };

  const handleConfirmChallenge = useCallback(async () => {
    if (sessionId && movementId && !movementVerified) {
      try {
        await verificationApi.verifyMovement(movementId, true);

        // Notify officer via WebSocket that movement is verified
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
          wsRef.current.send(JSON.stringify({
            type: 'movement_verified',
            movement_id: movementId
          }));
        }

        // Mark as verified - show green state
        setMovementVerified(true);
        dispatch(addNotification({ type: 'success', message: 'Challenge verified!', duration: 3000 }));
        
        // Clear the challenge after a short delay to allow green state to be seen
        setTimeout(() => {
          setMovementInstruction(null);
          setMovementId(null);
          setMovementVerified(false);
        }, 2000);
      } catch (error) {
        dispatch(addNotification({ type: 'error', message: 'Failed to verify challenge', duration: 5000 }));
      }
    }
  }, [sessionId, movementId, movementVerified, dispatch]);

  const handleEndCall = () => {
    // Stop recording if active
    if (isRecording && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
    }
    cleanup();
    navigate('/dashboard');
  };

  const cleanup = () => {
    // Stop recording if active
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    localStream?.getTracks().forEach((track) => track.stop());
    peerConnectionRef.current?.close();
    wsRef.current?.close();
    setIsCallActive(false);
    setIsRecording(false);
  };

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh' }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'grey.100', p: 2 }}>
      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography variant="h5" sx={{ mb: 2 }}>
            Video KYC Verification
          </Typography>
          <Stepper activeStep={activeStep} alternativeLabel>
            {steps.map((label) => (
              <Step key={label}>
                <StepLabel>{label}</StepLabel>
              </Step>
            ))}
          </Stepper>
        </CardContent>
      </Card>

      <Grid container spacing={2}>
        <Grid item xs={12} md={8}>
          {/* Movement Instruction Alert */}
          {movementInstruction && (
            <Alert 
              severity={movementVerified ? "success" : "info"} 
              sx={{ mb: 2 }}
              icon={movementVerified ? <CheckCircleIcon /> : undefined}
            >
              <Typography variant="subtitle1" fontWeight="bold">
                {movementVerified ? '✓ Challenge Verified!' : 'Movement Challenge'}
              </Typography>
              <Typography variant="body1">
                {movementVerified 
                  ? `Great job! ${movementInstruction.replace(/_/g, ' ')} detected successfully`
                  : <>Please perform: <strong>{movementInstruction}</strong></>
                }
              </Typography>
            </Alert>
          )}
          {/* Phrase Challenge Display */}
          {currentPhrase && (
            <Alert 
              severity="info" 
              sx={{ mb: 2 }}
            >
              <Typography variant="subtitle1" fontWeight="bold">
                Phrase Challenge
              </Typography>
              <Typography variant="body1" sx={{ fontWeight: 'bold', fontSize: '1.1rem', mt: 1 }}>
                {currentPhrase}
              </Typography>
              {phraseExpiresAt && (
                <Typography variant="caption" color="text.secondary">
                  Expires at: {new Date(phraseExpiresAt).toLocaleTimeString()}
                </Typography>
              )}
            </Alert>
          )}
          <VideoPanel
            localVideoRef={localVideoRef}
            remoteVideoRef={remoteVideoRef}
            isMuted={isMuted}
            isVideoOff={isVideoOff}
            isRecording={isRecording}
            isCallActive={isCallActive}
            showControls={false}
            onToggleMute={toggleMute}
            onToggleVideo={toggleVideo}
            onEndCall={handleEndCall}
            showFaceGuide={true}
            faceDetectionTarget="local"
            challengeName={movementInstruction || undefined}
            onConfirmChallenge={handleConfirmChallenge}
            onQualityUpdate={handleQualityUpdate}
            showPANCaptureGuide={showPANGuide}
            remoteName={currentSession?.bank_officer ? `${currentSession.bank_officer.first_name} ${currentSession.bank_officer.last_name}` : 'Bank Officer'}
            onCapturePicture={async (blob: Blob) => {
              // Create preview URL
              const photoUrl = URL.createObjectURL(blob);
              setCapturedPhotoUrl(photoUrl);
              setPhotoPreviewOpen(true);
              
              // Handle capture from VideoPanel if needed
              const file = new File([blob], `face_capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
              try {
                await verificationApi.matchFace(sessionId!, file);
                dispatch(addNotification({ type: 'success', message: 'Face captured successfully', duration: 3000 }));
              } catch (error) {
                console.error('Face capture error:', error);
              }
            }}
          />
        </Grid>
        <Grid item xs={12} md={4}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              {activeStep === 0 && (
                <ConsentForm
                  consentGiven={consentGiven}
                  onConsentChange={setConsentGiven}
                  onSubmit={handleConsentSubmit}
                  onPermissionsGranted={handlePermissionsGranted}
                />
              )}
              {activeStep === 1 && (
                <Box sx={{ textAlign: 'center' }}>
                  {isCallActive ? (
                    <>
                      <Typography variant="h6" sx={{ mb: 2 }}>
                        Call in Progress
                      </Typography>
                      <Alert severity="success">
                        You are now connected with the bank officer. Your verification is in progress.
                      </Alert>
                    </>
                  ) : (
                    <>
                      <Typography variant="h6" sx={{ mb: 2 }}>
                        Ready to Connect
                      </Typography>
                      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                        Waiting for bank officer to join the video call...
                      </Typography>
                      <Alert severity="info">
                        Your verification will be completed with the bank officer via video call.
                      </Alert>
                    </>
                  )}
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Photo Preview Dialog */}
      <Dialog
        open={photoPreviewOpen}
        onClose={() => {
          setPhotoPreviewOpen(false);
          if (capturedPhotoUrl) {
            URL.revokeObjectURL(capturedPhotoUrl);
            setCapturedPhotoUrl(null);
          }
        }}
        maxWidth="sm"
        fullWidth
      >
        <DialogContent sx={{ textAlign: 'center', py: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', mb: 2 }}>
            <CheckCircleIcon sx={{ fontSize: 48, color: 'success.main', mr: 1 }} />
            <Typography variant="h6">Photo Captured Successfully!</Typography>
          </Box>
          {capturedPhotoUrl && (
            <Box
              component="img"
              src={capturedPhotoUrl}
              alt="Captured Photo"
              sx={{
                maxWidth: '100%',
                maxHeight: 300,
                borderRadius: 2,
                border: '2px solid success.main',
              }}
            />
          )}
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => {
              setPhotoPreviewOpen(false);
              if (capturedPhotoUrl) {
                URL.revokeObjectURL(capturedPhotoUrl);
                setCapturedPhotoUrl(null);
              }
            }}
            variant="contained"
            color="success"
          >
            OK
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default CustomerKYCPage;

