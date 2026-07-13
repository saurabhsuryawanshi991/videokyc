import { useCallback, useRef, useEffect } from 'react';
import { useAppDispatch, useAppSelector } from './useAppDispatch';
import {
  setLocalStream,
  setRemoteStream,
  setConnecting,
  setConnected,
  setMuted,
  setVideoOff,
  setRecording,
  setError,
  setConnectionState,
  setIceConnectionState,
  resetWebRTC,
} from '../store/slices/webrtcSlice';
import { addNotification } from '../store/slices/uiSlice';

const ICE_SERVERS = [
  { urls: 'stun:stun.l.google.com:19302' },
  { urls: 'stun:stun1.l.google.com:19302' },
];

interface UseWebRTCOptions {
  sessionId: string;
  onOffer?: (offer: RTCSessionDescriptionInit) => void;
  onAnswer?: (answer: RTCSessionDescriptionInit) => void;
  onIceCandidate?: (candidate: RTCIceCandidate) => void;
}

export const useWebRTC = ({ sessionId, onOffer, onAnswer, onIceCandidate }: UseWebRTCOptions) => {
  const dispatch = useAppDispatch();
  const webrtcState = useAppSelector((state) => state.webrtc);
  const peerConnectionRef = useRef<RTCPeerConnection | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const recordedChunksRef = useRef<Blob[]>([]);

  const initializeMedia = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 1280, height: 720, facingMode: 'user' },
        audio: { echoCancellation: true, noiseSuppression: true },
      });
      dispatch(setLocalStream(stream));
      return stream;
    } catch (err) {
      dispatch(setError('Failed to access camera/microphone'));
      dispatch(addNotification({ type: 'error', message: 'Camera access denied', duration: 5000 }));
      throw err;
    }
  }, [dispatch]);

  const createPeerConnection = useCallback(() => {
    const pc = new RTCPeerConnection({ iceServers: ICE_SERVERS });

    pc.onicecandidate = (event) => {
      if (event.candidate && onIceCandidate) {
        onIceCandidate(event.candidate);
      }
    };

    pc.ontrack = (event) => {
      dispatch(setRemoteStream(event.streams[0]));
    };

    pc.onconnectionstatechange = () => {
      dispatch(setConnectionState(pc.connectionState));
      if (pc.connectionState === 'connected') {
        dispatch(setConnected(true));
      } else if (pc.connectionState === 'failed' || pc.connectionState === 'disconnected') {
        dispatch(setConnected(false));
      }
    };

    pc.oniceconnectionstatechange = () => {
      dispatch(setIceConnectionState(pc.iceConnectionState));
    };

    peerConnectionRef.current = pc;
    return pc;
  }, [dispatch, onIceCandidate]);

  const createOffer = useCallback(async () => {
    dispatch(setConnecting(true));
    try {
      const stream = await initializeMedia();
      const pc = createPeerConnection();

      console.log(pc, stream, 'this is my peer connection and stream when creating offer');

      stream.getTracks().forEach((track) => pc.addTrack(track, stream));
      
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      
      if (onOffer) {
        onOffer(offer);
      }
      return offer;
    } catch (err) {
      dispatch(setConnecting(false));
      throw err;
    }
  }, [dispatch, initializeMedia, createPeerConnection, onOffer]);

  const handleOffer = useCallback(
    async (offer: RTCSessionDescriptionInit) => {
      dispatch(setConnecting(true));
      try {
        const stream = await initializeMedia();
        const pc = createPeerConnection();
        stream.getTracks().forEach((track) => pc.addTrack(track, stream));
        
        await pc.setRemoteDescription(new RTCSessionDescription(offer));
        const answer = await pc.createAnswer();
        await pc.setLocalDescription(answer);
        
        if (onAnswer) {
          onAnswer(answer);
        }
        return answer;
      } catch (err) {
        dispatch(setConnecting(false));
        throw err;
      }
    },
    [dispatch, initializeMedia, createPeerConnection, onAnswer]
  );

  const handleAnswer = useCallback(async (answer: RTCSessionDescriptionInit) => {
    const pc = peerConnectionRef.current;
    if (pc) {
      await pc.setRemoteDescription(new RTCSessionDescription(answer));
    }
  }, []);

  const handleIceCandidate = useCallback(async (candidate: RTCIceCandidateInit) => {
    const pc = peerConnectionRef.current;
    if (pc) {
      await pc.addIceCandidate(new RTCIceCandidate(candidate));
    }
  }, []);

  const toggleMute = useCallback(() => {
    const stream = webrtcState.localStream;
    if (stream) {
      stream.getAudioTracks().forEach((track) => {
        track.enabled = webrtcState.isMuted;
      });
      dispatch(setMuted(!webrtcState.isMuted));
    }
  }, [dispatch, webrtcState.localStream, webrtcState.isMuted]);

  const toggleVideo = useCallback(() => {
    const stream = webrtcState.localStream;
    if (stream) {
      stream.getVideoTracks().forEach((track) => {
        track.enabled = webrtcState.isVideoOff;
      });
      dispatch(setVideoOff(!webrtcState.isVideoOff));
    }
  }, [dispatch, webrtcState.localStream, webrtcState.isVideoOff]);

  const startRecording = useCallback(() => {
    const stream = webrtcState.localStream;
    if (stream) {
      recordedChunksRef.current = [];
      const mediaRecorder = new MediaRecorder(stream, { mimeType: 'video/webm;codecs=vp9' });
      
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          recordedChunksRef.current.push(event.data);
        }
      };
      
      mediaRecorderRef.current = mediaRecorder;
      mediaRecorder.start(1000);
      dispatch(setRecording(true));
    }
  }, [dispatch, webrtcState.localStream]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      dispatch(setRecording(false));
      return new Blob(recordedChunksRef.current, { type: 'video/webm' });
    }
    return null;
  }, [dispatch]);

  const cleanup = useCallback(() => {
    if (peerConnectionRef.current) {
      peerConnectionRef.current.close();
      peerConnectionRef.current = null;
    }
    if (webrtcState.localStream) {
      webrtcState.localStream.getTracks().forEach((track) => track.stop());
    }
    dispatch(resetWebRTC());
  }, [dispatch, webrtcState.localStream]);

  useEffect(() => {
    return () => {
      cleanup();
    };
  }, []);

  return {
    ...webrtcState,
    initializeMedia,
    createOffer,
    handleOffer,
    handleAnswer,
    handleIceCandidate,
    toggleMute,
    toggleVideo,
    startRecording,
    stopRecording,
    cleanup,
  };
};

