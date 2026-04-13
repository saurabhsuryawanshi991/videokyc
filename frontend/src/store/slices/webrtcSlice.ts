import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface WebRTCState {
  localStream: MediaStream | null;
  remoteStream: MediaStream | null;
  isConnected: boolean;
  isConnecting: boolean;
  isMuted: boolean;
  isVideoOff: boolean;
  isRecording: boolean;
  error: string | null;
  connectionState: RTCPeerConnectionState | null;
  iceConnectionState: RTCIceConnectionState | null;
}

const initialState: WebRTCState = {
  localStream: null,
  remoteStream: null,
  isConnected: false,
  isConnecting: false,
  isMuted: false,
  isVideoOff: false,
  isRecording: false,
  error: null,
  connectionState: null,
  iceConnectionState: null,
};

const webrtcSlice = createSlice({
  name: 'webrtc',
  initialState,
  reducers: {
    setLocalStream: (state, action: PayloadAction<MediaStream | null>) => {
      state.localStream = action.payload;
    },
    setRemoteStream: (state, action: PayloadAction<MediaStream | null>) => {
      state.remoteStream = action.payload;
    },
    setConnecting: (state, action: PayloadAction<boolean>) => {
      state.isConnecting = action.payload;
    },
    setConnected: (state, action: PayloadAction<boolean>) => {
      state.isConnected = action.payload;
      state.isConnecting = false;
    },
    setMuted: (state, action: PayloadAction<boolean>) => {
      state.isMuted = action.payload;
    },
    setVideoOff: (state, action: PayloadAction<boolean>) => {
      state.isVideoOff = action.payload;
    },
    setRecording: (state, action: PayloadAction<boolean>) => {
      state.isRecording = action.payload;
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload;
    },
    setConnectionState: (
      state,
      action: PayloadAction<RTCPeerConnectionState | null>
    ) => {
      state.connectionState = action.payload;
    },
    setIceConnectionState: (
      state,
      action: PayloadAction<RTCIceConnectionState | null>
    ) => {
      state.iceConnectionState = action.payload;
    },
    resetWebRTC: (state) => {
      state.localStream = null;
      state.remoteStream = null;
      state.isConnected = false;
      state.isConnecting = false;
      state.isMuted = false;
      state.isVideoOff = false;
      state.isRecording = false;
      state.error = null;
      state.connectionState = null;
      state.iceConnectionState = null;
    },
  },
});

export const {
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
} = webrtcSlice.actions;

export default webrtcSlice.reducer;

