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
} from '@mui/material';
import MicIcon from '@mui/icons-material/Mic';
import MicOffIcon from '@mui/icons-material/MicOff';
import VideocamIcon from '@mui/icons-material/Videocam';
import VideocamOffIcon from '@mui/icons-material/VideocamOff';
import CallEndIcon from '@mui/icons-material/CallEnd';
import { authApi, sessionsApi, verificationApi } from '../../services/api';
import { getIPAddress } from '../../utils/ipUtils';
import VideoPanel from '../../components/kyc/VideoPanel';
import ConsentForm from '../../components/kyc/ConsentForm';
import DocumentUpload from '../../components/kyc/DocumentUpload';
import PhraseVerification from '../../components/kyc/PhraseVerification';
import { addNotification } from '../../store/slices/uiSlice';
import { useAppDispatch, useAppSelector } from '../../hooks';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
} from '@mui/material';
import { stepIndexMap } from '@/utils/stepConfig';
import { stepCameraMap } from '../../utils/stepConfig';
import { Session } from '../../types';

const steps = ['Consent', 'Photo Capture', 'PAN Capture', 'Face Match', 'Movement Challenges', 'Phrase Verification'];

const PublicKYCPage: React.FC = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const dispatch = useAppDispatch();
  const [activeStep, setActiveStep] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [localStream, setLocalStream] = useState<MediaStream | null>(null);
  const [remoteStream, setRemoteStream] = useState<MediaStream | null>(null);
  const [isMuted, setIsMuted] = useState(false);
  const [isVideoOff, setIsVideoOff] = useState(false);
  const [isCallActive, setIsCallActive] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [consentGiven, setConsentGiven] = useState(false);
  const [wsConnection, setWsConnection] = useState<WebSocket | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const localStreamRef = useRef<MediaStream | null>(null);
  const [movementInstruction, setMovementInstruction] = useState<string | null>(null);
  const [movementId, setMovementId] = useState<string | null>(null);
  const localVideoRef = useRef<HTMLVideoElement>(null);
  const remoteVideoRef = useRef<HTMLVideoElement>(null);
  const peerConnectionRef = useRef<RTCPeerConnection | null>(null);
  const pendingCandidatesRef = useRef<RTCIceCandidateInit[]>([]);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const recordedChunksRef = useRef<Blob[]>([]);
  const [showPANGuide, setShowPANGuide] = useState(false);
  const lastQualityUpdateRef = useRef<number>(0);
  const [currentPhrase, setCurrentPhrase] = useState<string | null>(null);
  const [phraseExpiresAt, setPhraseExpiresAt] = useState<string | null>(null);
  const [openMobileDialog, setOpenMobileDialog] = useState(false);
  const [mobileNumber, setMobileNumber] = useState('');

  // Get access token from session storage
  const accessToken = sessionStorage.getItem('sessionAccessToken');
  const storedSessionId = sessionStorage.getItem('sessionId');

  // Initialize step based on session data when available
  // useEffect(() => {
  //   if (session) {
  //     setConsentGiven(session.consent_given || false);
  //     let step = 0;
  //     if (session.consent_given) step = 1;
  //     if (session.photo_captured) step = 2;
  //     if (session.id_verified) step = 3;
  //     if (session.face_matched) step = 4;
  //     if (session.movement_verified) step = 5;
  //     if (session.phrase_verified) step = 6;
  //     // Cap at steps.length - 1 = 5
  //     setActiveStep(Math.min(step, steps.length - 1));
  //   }
  // }, [session]);

  useEffect(() => {
    if (!session) return;

    setConsentGiven(session.consent_given || false);

    console.log(session.current_step, session, 'this is the current steps and session value');
    
    // 🔥 NEW LOGIC (uses backend step)
    if (session.current_step) {
      setActiveStep(stepIndexMap[session.current_step] ?? 0);
    }
  }, [session]);

  // Validate access token on mount
  useEffect(() => {
    if (!accessToken || storedSessionId !== sessionId) {
      navigate(`/join/${sessionId}`);
      return;
    }

    // Check token expiration
    const expiresAt = sessionStorage.getItem('tokenExpiresAt');
    if (expiresAt && new Date(expiresAt) < new Date()) {
      sessionStorage.removeItem('sessionAccessToken');
      sessionStorage.removeItem('sessionId');
      sessionStorage.removeItem('tokenExpiresAt');
      navigate(`/join/${sessionId}`);
      return;
    }

    return () => {
      cleanup();
    };
  }, [sessionId, accessToken, navigate]);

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

  // Load session data on mount
  useEffect(() => {
    if (!sessionId || !accessToken) return;

    const loadSession = async () => {
      try {
        const response = await sessionsApi.getPublicSession(sessionId, accessToken);
        if (response.data.success) {
          setSession(response.data.session);
          setIsLoading(false);
        }
      } catch (err) {
        console.error('Failed to load session:', err);
        setError('Session not found or access denied');
      }
    };

    loadSession();
  }, [sessionId, accessToken]);

  const initializeWebSocket = () => {
    if (wsRef.current) return;
    
    // Use wss:// when page is loaded over HTTPS, ws:// otherwise
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    // Connect with access token as query param
    const wsUrl = `${protocol}//${window.location.host}/kycvideocall/ws/kyc/${sessionId}/?token=${accessToken}`;
    
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('WebSocket connected');
      ws.send(JSON.stringify({ type: 'join', role: 'customer', token: accessToken }));
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      console.log('Received WebSocket message:', data);
      handleWebRTCMessage(data, ws);
    };

    ws.onerror = (error) => console.error('WebSocket error:', error);
    ws.onclose = () => console.log('WebSocket closed');

    setWsConnection(ws);
  };

  // Initialize WebSocket when session is loaded
  useEffect(() => {
    if (session && !wsRef.current) {
      initializeWebSocket();
    }
  }, [session]);

  // Initialize media after permissions are granted from consent form

  // Initialize media after permissions are granted from consent form
  const handlePermissionsGranted = async (camera: boolean, microphone: boolean, location: boolean) => {
    if (camera && microphone) {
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
      } catch (err) {
        console.error('Failed to initialize media after consent:', err);
      }
    }
  };

  const handleWebRTCMessage = async (data: { type: string; instruction?: string; payload?: unknown }, ws: WebSocket) => {
    
    const pc = peerConnectionRef.current;

    console.log('Received WebRTC message datatype:', data.type);

    if (data.type === 'offer') {

      console.log(pc, localStreamRef.current, 'this current is not wwbehehhhh')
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
          setRemoteStream(event.streams[0]);
          if (remoteVideoRef.current) {
            remoteVideoRef.current.srcObject = event.streams[0];
          }
          setIsCallActive(true);
        };

        newPc.onicecandidate = (event) => {

          console.log(event.candidate, 'this candidate is been called');

          if (event.candidate) {
            wsRef.current?.send(JSON.stringify({ type: 'ice_candidate', payload: event.candidate }));
          }
        };

        newPc.onconnectionstatechange = () => {
          console.log('Public Customer: Connection state:', newPc.connectionState);
        };

        peerConnectionRef.current = newPc;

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
        console.log('Public Customer: Created answer, sending to officer');
        ws.send(JSON.stringify({ type: 'answer', payload: answer }));
      }
    } else if (data.type === 'ice_candidate') {
      if (pc && pc.remoteDescription) {
        console.log(data.payload, 'Public Customer: Adding ICE candidate');
        await pc.addIceCandidate(new RTCIceCandidate(data.payload as RTCIceCandidateInit));
      } else {
        console.log(data.payload, 'Public Customer: Queuing ICE candidate');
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
        console.warn('Public Customer: Ignoring answer in state:', pc.signalingState);
      }
    } else if (data.type === 'pan_capture_guide') {
      setShowPANGuide(!!(data as any).show);
    } else if (data.type === 'movement_reset') {
      // Reset movement challenge when officer resets it
      setMovementInstruction(null);
      setMovementId(null);
      dispatch(addNotification({ type: 'info', message: 'Challenge reset by officer', duration: 3000 }));
    } else if (data.type === 'recording_status') {
      // Handle recording status updates from officer
      const status = (data as any).status;
      console.log('Recording status update:', status);
      if (status === 'started') {
        // Officer started recording - update UI but don't start local recording
        dispatch(addNotification({ type: 'info', message: 'Recording started by officer', duration: 3000 }));
      } else if (status === 'stopped') {
        // Officer stopped recording - this usually means KYC is complete
        dispatch(addNotification({ type: 'info', message: 'Recording stopped. KYC verification complete.', duration: 5000 }));
      }
    } else if (data.type === 'phrase_display') {
      // Handle phrase display from officer
      const phrase = (data as any).phrase || '';
      const expiresAt = (data as any).expires_at || '';
      setCurrentPhrase(phrase);
      setPhraseExpiresAt(expiresAt);
      dispatch(addNotification({
        type: 'info',
        message: `New Phrase: ${phrase}`,
        duration: 8000
      }));
    } else if (data.type === 'phrase_reset') {
      // Reset phrase when officer resets it
      setCurrentPhrase(null);
      setPhraseExpiresAt(null);
      dispatch(addNotification({ type: 'info', message: 'Phrase reset by officer', duration: 3000 }));
    } else if (data.type === 'phrase_confirmed') {
      // Officer confirmed phrase verification - update status
      const verified = (data as any).verified;
      if (verified) {
        dispatch(addNotification({ 
          type: 'success', 
          message: '✅ Phrase verification confirmed by bank officer', 
          duration: 5000 
        }));
        setCurrentPhrase(null);
        setPhraseExpiresAt(null);
      }
    } else if (data.type === 'consent_given') {
      // Officer captured photo - refresh session status
      dispatch(addNotification({ 
        type: 'success', 
        message: 'Photo captured by bank officer', 
        duration: 5000 
      }));
      // Refresh session data to get updated verification status
      setSession((prev: any) => ({
        ...prev,
        consent_given: true,

        // 🔥 ADD THIS
        current_step: "PHOTO",
      }));
    } else if (data.type == 'photo_captured') {
      // Officer captured photo - refresh session status
      console.log('inside photo captured function')
      dispatch(addNotification({ 
        type: 'success', 
        message: 'Photo captured by bank officer', 
        duration: 5000 
      }));
      // Refresh session data to get updated verification status
      setSession((prev: any) => ({
        ...prev,
        photo_captured: true,

        // 🔥 ADD THIS
        current_step: "PAN",
      }));
    } else if (data.type === 'id_verified') {
      // Officer verified ID document
      dispatch(addNotification({ 
        type: 'success', 
        message: 'ID Document verified by bank officer', 
        duration: 5000 
      }));
      setSession((prev: any) => ({
        ...prev,
        id_verified: true,
        current_step: "FACE",
      }));
    } else if (data.type === 'face_matched') {
      // Officer completed face match
      const matched = (data as any).matched;
      dispatch(addNotification({ 
        type: matched ? 'success' : 'warning', 
        message: matched ? 'Face matched by bank officer' : 'Face match failed', 
        duration: 5000 
      }));
      
      setSession((prev: any) => ({
        ...prev,
        face_matched: matched,
        current_step: "MOVEMENT",
      }));
    } else if (data.type === 'movement_verified') {
      // Officer verified movement challenge

      console.log('why is function called so many times', data.type);

      dispatch(addNotification({ 
        type: 'success', 
        message: 'Movement verified by bank officer', 
        duration: 5000 
      }));
      
      setSession((prev: any) => ({
        ...prev,
        movement_verified: true,
        current_step: "PHRASE",
      }));
    } else if (data.type === 'verification_complete') {
      // Officer completed all verifications
      dispatch(addNotification({ 
        type: 'success', 
        message: 'All verifications complete! KYC approved.', 
        duration: 5000 
      }));
      
      setSession((prev: any) => ({
        ...prev,
        phrase_verified: true,
        current_step: "COMPLETED",
      }));
    }
    else if (data.type === 'SESSION_STEP_UPDATED') {
      
      const step = (data as any).session?.current_step;

      console.log(step, 'this is the step received from backend via websocket');      

      setSession((prev: any) => ({
        ...prev,
        current_step: step,
      }));
    }
  };

  const handleQualityUpdate = (quality: { brightness: number; blurScore: number }) => {
    const now = Date.now();

    if (now - lastQualityUpdateRef.current < 500) return;
    lastQualityUpdateRef.current = now;

    const { brightness, blurScore } = quality;
    const brightnessPercent = Math.round((brightness / 255) * 100);

    const normalizeBlur = (score: number) => {
      if (score <= 0) return 0;
      
      if (score < 500) {
        return (score / 500) * 30;
      } else if (score < 600) {
        return 30 + ((score - 500) / 100) * 40;
      } else if (score < 700) {
        return 70 + ((score - 600) / 100) * 5;
      } else if (score < 800) {
        return 75 + ((score - 700) / 100) * 20;
      } else {
        return Math.min(100, 95 + ((score - 800) / 200) * 5);
      }
    };

    let blurPercent = Math.round(normalizeBlur(blurScore));

    const isTooDark = brightness < 60;
    const isTooBright = brightness > 235;
    const isBlurry = blurPercent < 40;

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "image_quality_update",
          brightness: brightnessPercent,
          blur_score: blurPercent,
          is_too_dark: isTooDark,
          is_too_bright: isTooBright,
          is_blurry: isBlurry,
        })
      );
    }
  };

  const handleConfirmChallenge = async () => {
    if (sessionId && movementId && accessToken) {
      try {
        await verificationApi.verifyMovementPublic(movementId, true, accessToken);

        // Notify officer via WebSocket that movement is verified
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
          wsRef.current.send(JSON.stringify({
            type: 'movement_verified',
            movement_id: movementId
          }));
        }

        dispatch(addNotification({ type: 'success', message: 'Challenge verified', duration: 3000 }));
        setMovementInstruction(null);
        setMovementId(null);
      } catch (error) {
        dispatch(addNotification({ type: 'error', message: 'Failed to verify challenge', duration: 5000 }));
      }
    }
  };

   const changeMobileNumber = async (newPhone: string) => {
     if (!sessionId || !accessToken) return;

     try {
       await authApi.changeMobileNumber(newPhone, accessToken);
    } catch (error) {
      console.error('Failed to change mobile number:', error);
    } finally {
      // runs always (success or failure)
      console.log('Change mobile number request completed');
    }
  };

  const handleConsentSubmit = async () => {
    if (sessionId && accessToken) {
      try {
        const consentText = [
          'I agree to participate in this Video KYC verification process.',
          'I consent to the recording of this video session for compliance purposes.',
          'I authorize the bank to capture and verify my identity documents.',
          'I understand that my geo-location and IP address will be recorded.',
          'I confirm that the information provided is true and accurate.',
          'I understand this recording will be retained for a minimum of 10 years as per RBI guidelines.',
        ].join(' ');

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
          ipAddress = await getIPAddress() || undefined;
        } catch (ipError) {
          console.warn('Failed to get IP address:', ipError);
        }

        await sessionsApi.publicConsent(sessionId, accessToken, true, consentText, latitude, longitude, ipAddress);
      
        // Fetch fresh session data from backend to get actual consent value
        const response = await sessionsApi.getPublicSession(sessionId, accessToken);
        if (response.data.success) {
          const updatedSession = response.data.session;
          setSession(updatedSession);
          // Use actual value from backend
          setConsentGiven(updatedSession.consent_given || false);
          
        }
        
        // Move to next step after consent is confirmed by backend
        setActiveStep(1);
      } catch (err: any) {
        setError('Failed to record consent. Please try again.');
      }
    }
  };

  const handleDocumentUploadComplete = () => setActiveStep(2);

  const handleFaceVerificationComplete = async () => {
    if (!accessToken) {
      dispatch(addNotification({ type: 'error', message: 'Access token not available', duration: 5000 }));
      return;
    }

    try {
      const response = await verificationApi.panFaceMatchPublic(accessToken);

      if (response.data.success) {
        dispatch(addNotification({
          type: response.data.face_matched ? 'success' : 'warning',
          message: response.data.face_matched ? 'Face matched successfully!' : 'Face match failed. Please try again.',
          duration: 5000
        }));
        // Move to phrase verification step
        setActiveStep(3);
      } else {
        dispatch(addNotification({
          type: 'error',
          message: response.data.message || 'Face verification failed',
          duration: 5000
        }));
      }
    } catch (error: any) {
      const errorMessage = error?.response?.data?.message || 'Face verification failed';
      dispatch(addNotification({ type: 'error', message: errorMessage, duration: 5000 }));
    }
  };

  const handlePhraseComplete = () => setActiveStep(4);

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
          console.log(event.candidate, 'Public Customer: Sending ICE candidate');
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

  const handleEndCall = () => {
    // Stop recording if active
    if (isRecording && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
    }
    cleanup();
    sessionStorage.removeItem('sessionAccessToken');
    sessionStorage.removeItem('sessionId');
    sessionStorage.removeItem('tokenExpiresAt');
    navigate('/');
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
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '120vh' }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh', p: 2 }}>
        <Alert severity="error">{error}</Alert>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '110vh', bgcolor: 'grey.100', p: 2 }}>
      <Card sx={{ mb: 2, height: 130 }}>
        <CardContent>

          {/* Header row */}
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              mb: 2
            }}
          >
            <Typography sx={{ height: 20 }}>
              Video KYC Verification
            </Typography>

            {/* <Button
              onClick={() => setOpenMobileDialog(true)}
              size="small"
              variant="outlined"
            >
              Change Mobile
            </Button> */}
          </Box>

          {/* Stepper */}
          <Stepper activeStep={activeStep} alternativeLabel>
            {steps.map((label) => (
              <Step key={label}>
                <StepLabel>{label}</StepLabel>
              </Step>
            ))}
          </Stepper>

        </CardContent>
      </Card>

      <Dialog open={openMobileDialog} onClose={() => setOpenMobileDialog(false)}>
        <DialogTitle>Change Mobile Number</DialogTitle>

        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Mobile Number"
            type="tel"
            fullWidth
            value={mobileNumber}
            onChange={(e) => setMobileNumber(e.target.value)}
          />
        </DialogContent>

        <DialogActions>
          <Button onClick={() => setOpenMobileDialog(false)}>
            Cancel
          </Button>

          <Button
            variant="contained"
            onClick={() => {
              changeMobileNumber(mobileNumber);
              setOpenMobileDialog(false);
            }}
          >
            Submit
          </Button>
        </DialogActions>
      </Dialog>

      <Grid container  sx={{ minHeight: '110vh' }}>
        <Grid item xs={12} md={9}>
          {/* Movement Instruction Alert */}
          {movementInstruction && (
            <Alert severity="info" sx={{ mb: 2 }} onClose={() => setMovementInstruction(null)}>
              <Typography variant="subtitle1" fontWeight="bold">
                Movement Challenge
              </Typography>
              <Typography variant="body1">
                Please perform: <strong>{movementInstruction}</strong>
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
            isCallActive={isCallActive}
            onToggleMute={toggleMute}
            onToggleVideo={toggleVideo}
            onEndCall={handleEndCall}
            showFaceGuide={true}
            faceDetectionTarget="local"
            challengeName={movementInstruction || undefined}
            onConfirmChallenge={handleConfirmChallenge}
            onQualityUpdate={handleQualityUpdate}
            showPANCaptureGuide={showPANGuide}
          />
        </Grid>
        <Grid item xs={12} md={3} >
          <Card sx={{ height: '110vh' }}>
            <CardContent sx={{ height: '100%', overflowY: 'auto' }}>
              {(
                <ConsentForm
                  consentGiven={consentGiven}
                  onConsentChange={setConsentGiven}
                  onSubmit={handleConsentSubmit}
                  onPermissionsGranted={handlePermissionsGranted}
                />
              )}

              {activeStep === 1 && (
                <Box sx={{ textAlign: 'center', mt: 2 }}>
                  {isCallActive ? (
                    <>
                      <Typography variant="h6" sx={{ mb: 2 }}>
                        Call in Progress
                      </Typography>
                      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                        Your verification is being completed with the bank officer via video call.
                      </Typography>
                      <Alert severity="success">
                        Connected to bank officer. Please proceed with the verification process.
                      </Alert>
                      
                      {/* Real-time verification status from officer */}
                      <Box sx={{ mt: 3, textAlign: 'left' }}>
                        <Typography variant="subtitle2" sx={{ mb: 1 }}>
                          Verification Status
                        </Typography>
                        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                          <Typography variant="body2" color={session?.consent_given ? 'success.main' : 'text.secondary'}>
                            {session?.consent_given ? '✓' : '○'} Customer Consent
                          </Typography>
                          <Typography variant="body2" color={session?.photo_captured ? 'success.main' : 'text.secondary'}>
                            {session?.photo_captured ? '✓' : '○'} Photo Capture
                          </Typography>
                          <Typography variant="body2" color={session?.id_verified ? 'success.main' : 'text.secondary'}>
                            {session?.id_verified ? '✓' : '○'} ID Document Verified
                          </Typography>
                          <Typography variant="body2" color={session?.face_matched ? 'success.main' : 'text.secondary'}>
                            {session?.face_matched ? '✓' : '○'} Face Match
                          </Typography>
                          <Typography variant="body2" color={session?.movement_verified ? 'success.main' : 'text.secondary'}>
                            {session?.movement_verified ? '✓' : '○'} Movement Check
                          </Typography>
                          <Typography variant="body2" color={session?.phrase_verified ? 'success.main' : 'text.secondary'}>
                            {session?.phrase_verified ? '✓' : '○'} Phrase Verification
                          </Typography>
                        </Box>
                      </Box>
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
    </Box>
  );
};

export default PublicKYCPage;

