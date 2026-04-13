import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  Box,
  Typography,
  Button,
  CircularProgress,
  IconButton,
} from '@mui/material';
import CameraAltIcon from '@mui/icons-material/CameraAlt';
import FlipCameraIosIcon from '@mui/icons-material/FlipCameraIos';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import { useAppDispatch } from '../../hooks';
import { addNotification } from '../../store/slices/uiSlice';

interface DocumentCaptureOverlayProps {
  onCapture: (blob: Blob, base64: string) => void;
  documentType: 'PAN' | 'AADHAAR';
  onClose?: () => void;
}

const DocumentCaptureOverlay: React.FC<DocumentCaptureOverlayProps> = ({
  onCapture,
  documentType,
  onClose,
}) => {
  const dispatch = useAppDispatch();
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  
  const [isCameraReady, setIsCameraReady] = useState(false);
  const [isCapturing, setIsCapturing] = useState(false);
  const [isAligned, setIsAligned] = useState(false);
  const [showGuide, setShowGuide] = useState(true);
  const [facingMode, setFacingMode] = useState<'user' | 'environment'>('environment');
  const [autoCaptureEnabled, setAutoCaptureEnabled] = useState(false);
  
  // Initialize camera
  useEffect(() => {
    initializeCamera();
    
    return () => {
      stopCamera();
    };
  }, [facingMode]);
  
  const initializeCamera = async () => {
    try {
      stopCamera();
      
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1920 },
          height: { ideal: 1080 },
          facingMode: facingMode,
        },
        audio: false,
      });
      
      streamRef.current = stream;
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.onloadedmetadata = () => {
          setIsCameraReady(true);
        };
      }
    } catch (error) {
      console.error('Camera initialization error:', error);
      dispatch(addNotification({
        type: 'error',
        message: 'Failed to access camera. Please ensure camera permissions are granted.',
        duration: 5000,
      }));
    }
  };
  
  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  };
  
  const toggleCamera = () => {
    setFacingMode((prev) => (prev === 'user' ? 'environment' : 'user'));
  };
  
  // Document alignment detection using edge detection
  const detectDocumentAlignment = useCallback(() => {
    if (!videoRef.current || !canvasRef.current || !isCameraReady) return;
    
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    
    if (!ctx || video.readyState < 2) return;
    
    // Set canvas size to match video
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    
    // Draw current video frame
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    
    // Get image data for analysis
    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const data = imageData.data;
    
    // Calculate the center region (where the document should be)
    const centerX = canvas.width / 2;
    const centerY = canvas.height / 2;
    const squareSize = Math.min(canvas.width, canvas.height) * 0.6;
    const halfSquare = squareSize / 2;
    
    // Define the square region (center of the frame)
    const left = Math.floor(centerX - halfSquare);
    const top = Math.floor(centerY - halfSquare);
    const right = Math.floor(centerX + halfSquare);
    const bottom = Math.floor(centerY + halfSquare);
    
    // Analyze the center region for document-like characteristics
    // A document typically has:
    // 1. High contrast edges (text, borders)
    // 2. More white/light pixels (paper)
    // 3. Defined rectangular shape
    
    let edgePixels = 0;
    let lightPixels = 0;
    let totalPixels = 0;
    
    // Sample pixels in the center region (skip border for edge detection)
    const sampleStep = 4; // Sample every 4th pixel for performance
    
    for (let y = top + 10; y < bottom - 10; y += sampleStep) {
      for (let x = left + 10; x < right - 10; x += sampleStep) {
        const idx = (y * canvas.width + x) * 4;
        
        const r = data[idx];
        const g = data[idx + 1];
        const b = data[idx + 2];
        
        // Calculate brightness
        const brightness = (r + g + b) / 3;
        
        // Count light pixels (document is usually white/light)
        if (brightness > 150) {
          lightPixels++;
        }
        
        // Simple edge detection (compare with right neighbor)
        if (x + sampleStep < right - 10) {
          const nextIdx = (y * canvas.width + (x + sampleStep)) * 4;
          const nextR = data[nextIdx];
          const nextG = data[nextIdx + 1];
          const nextB = data[nextIdx + 2];
          const nextBrightness = (nextR + nextG + nextB) / 3;
          
          // High contrast indicates edges (text, borders)
          if (Math.abs(brightness - nextBrightness) > 50) {
            edgePixels++;
          }
        }
        
        totalPixels++;
      }
    }
    
    // Calculate ratios
    const lightRatio = lightPixels / totalPixels;
    const edgeRatio = edgePixels / totalPixels;
    
    // Document is aligned when:
    // 1. There's a good amount of light pixels (white paper)
    // 2. There are enough edges (text/content on document)
    // The ideal ratios may need tuning based on testing
    
    // More lenient detection for better UX
    const aligned = lightRatio > 0.3 && edgeRatio > 0.05 && lightRatio < 0.9;
    
    setIsAligned(aligned);
    
    // Auto-capture when aligned
    if (autoCaptureEnabled && aligned && !isCapturing) {
      // Add a small delay to ensure stable alignment
      setTimeout(() => {
        if (isAligned && !isCapturing) {
          handleCapture();
        }
      }, 500);
    }
  }, [isCameraReady, autoCaptureEnabled, isCapturing, isAligned]);
  
  // Run alignment detection periodically
  useEffect(() => {
    if (!isCameraReady) return;
    
    const interval = setInterval(() => {
      if (autoCaptureEnabled && !isCapturing) {
        detectDocumentAlignment();
      }
    }, 200);
    
    return () => clearInterval(interval);
  }, [isCameraReady, autoCaptureEnabled, isCapturing, detectDocumentAlignment]);
  
  const handleCapture = useCallback(() => {
    if (!videoRef.current || isCapturing) return;
    
    setIsCapturing(true);
    
    const video = videoRef.current;
    
    if (video.readyState < 2) {
      setIsCapturing(false);
      dispatch(addNotification({
        type: 'error',
        message: 'Video not ready',
        duration: 3000,
      }));
      return;
    }
    
    // Create canvas for capture
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 1920;
    canvas.height = video.videoHeight || 1080;
    const ctx = canvas.getContext('2d');
    
    if (!ctx) {
      setIsCapturing(false);
      dispatch(addNotification({
        type: 'error',
        message: 'Could not capture image',
        duration: 3000,
      }));
      return;
    }
    
    // Draw video frame (not mirrored for document capture)
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    
    // Convert to blob and base64
    canvas.toBlob((blob) => {
      if (blob) {
        // Create base64 for preview
        const reader = new FileReader();
        reader.onloadend = () => {
          const base64 = reader.result as string;
          onCapture(blob, base64);
          setIsCapturing(false);
        };
        reader.readAsDataURL(blob);
      } else {
        setIsCapturing(false);
        dispatch(addNotification({
          type: 'error',
          message: 'Could not process capture',
          duration: 3000,
        }));
      }
    }, 'image/jpeg', 0.9);
  }, [onCapture, isCapturing, dispatch]);
  
  return (
    <Box
      sx={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        bgcolor: 'rgba(0, 0, 0, 0.95)',
        zIndex: 9999,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      {/* Header */}
      <Box
        sx={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          p: 2,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          zIndex: 10,
        }}
      >
        <Typography variant="h6" sx={{ color: '#fff' }}>
          Capture {documentType === 'PAN' ? 'PAN Card' : 'Aadhaar Card'}
        </Typography>
        {onClose && (
          <Button
            variant="outlined"
            onClick={onClose}
            sx={{ color: '#fff', borderColor: '#fff' }}
          >
            Cancel
          </Button>
        )}
      </Box>
      
      {/* Video Container */}
      <Box
        sx={{
          position: 'relative',
          width: '90%',
          maxWidth: 800,
          aspectRatio: '16/9',
          bgcolor: '#000',
          borderRadius: 2,
          overflow: 'hidden',
        }}
      >
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
          }}
        />
        
        {/* Hidden canvas for processing */}
        <canvas ref={canvasRef} style={{ display: 'none' }} />
        
        {/* Square Guide Overlay */}
        {showGuide && (
          <Box
            sx={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              width: '70%',
              maxWidth: 400,
              pt: '62.5%', // 1.6:1 aspect ratio = 1/1.6 = 0.625, so padding-top: 62.5%
              border: `4px solid ${isAligned ? '#4caf50' : '#fff'}`,
              borderRadius: 2,
              boxShadow: isAligned
                ? '0 0 30px rgba(76, 175, 80, 0.6)'
                : '0 0 20px rgba(255, 255, 255, 0.3)',
              transition: 'all 0.3s ease',
              pointerEvents: 'none',
            }}
          >
            {/* Corner markers - positioned inside to avoid overflow clipping */}
            <Box
              sx={{
                position: 'absolute',
                top: 0,
                left: 0,
                width: 30,
                height: 30,
                borderTop: `6px solid ${isAligned ? '#4caf50' : '#fff'}`,
                borderLeft: `6px solid ${isAligned ? '#4caf50' : '#fff'}`,
                borderTopLeftRadius: 8,
              }}
            />
            <Box
              sx={{
                position: 'absolute',
                top: 0,
                right: 0,
                width: 30,
                height: 30,
                borderTop: `6px solid ${isAligned ? '#4caf50' : '#fff'}`,
                borderRight: `6px solid ${isAligned ? '#4caf50' : '#fff'}`,
                borderTopRightRadius: 8,
              }}
            />
            <Box
              sx={{
                position: 'absolute',
                bottom: 0,
                left: 0,
                width: 30,
                height: 30,
                borderBottom: `6px solid ${isAligned ? '#4caf50' : '#fff'}`,
                borderLeft: `6px solid ${isAligned ? '#4caf50' : '#fff'}`,
                borderBottomLeftRadius: 8,
              }}
            />
            <Box
              sx={{
                position: 'absolute',
                bottom: 0,
                right: 0,
                width: 30,
                height: 30,
                borderBottom: `6px solid ${isAligned ? '#4caf50' : '#fff'}`,
                borderRight: `6px solid ${isAligned ? '#4caf50' : '#fff'}`,
                borderBottomRightRadius: 8,
              }}
            />
          </Box>
        )}
        
        {/* Alignment Status */}
        <Box
          sx={{
            position: 'absolute',
            bottom: 20,
            left: '50%',
            transform: 'translateX(-50%)',
            display: 'flex',
            alignItems: 'center',
            gap: 1,
            bgcolor: isAligned ? 'rgba(76, 175, 80, 0.9)' : 'rgba(0, 0, 0, 0.7)',
            px: 2,
            py: 1,
            borderRadius: 2,
            transition: 'all 0.3s ease',
          }}
        >
          {isAligned ? (
            <>
              <CheckCircleIcon sx={{ color: '#fff', fontSize: 20 }} />
              <Typography variant="body2" sx={{ color: '#fff', fontWeight: 500 }}>
                Document Detected - Capturing...
              </Typography>
            </>
          ) : (
            <Typography variant="body2" sx={{ color: '#fff' }}>
              Place your {documentType === 'PAN' ? 'PAN card' : 'Aadhaar card'} within the square
            </Typography>
          )}
        </Box>
        
        {/* Loading indicator */}
        {!isCameraReady && (
          <Box
            sx={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 2,
            }}
          >
            <CircularProgress sx={{ color: '#fff' }} />
            <Typography sx={{ color: '#fff' }}>Initializing camera...</Typography>
          </Box>
        )}
        
        {/* Capturing indicator */}
        {isCapturing && (
          <Box
            sx={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 2,
              bgcolor: 'rgba(0, 0, 0, 0.7)',
              p: 4,
              borderRadius: 2,
            }}
          >
            <CircularProgress sx={{ color: '#fff' }} />
            <Typography sx={{ color: '#fff' }}>Processing capture...</Typography>
          </Box>
        )}
      </Box>
      
      {/* Controls */}
      <Box
        sx={{
          mt: 3,
          display: 'flex',
          gap: 2,
        }}
      >
        <IconButton
          onClick={toggleCamera}
          sx={{
            bgcolor: 'rgba(255, 255, 255, 0.2)',
            color: '#fff',
            '&:hover': { bgcolor: 'rgba(255, 255, 255, 0.3)' },
          }}
        >
          <FlipCameraIosIcon />
        </IconButton>
        
        <Button
          variant="contained"
          size="large"
          startIcon={isCapturing ? <CircularProgress size={20} color="inherit" /> : <CameraAltIcon />}
          onClick={handleCapture}
          disabled={!isCameraReady || isCapturing}
          sx={{
            px: 4,
            py: 1.5,
            bgcolor: isAligned ? '#4caf50' : '#1976d2',
            '&:hover': {
              bgcolor: isAligned ? '#43a047' : '#1565c0',
            },
            '&:disabled': {
              bgcolor: 'rgba(255, 255, 255, 0.3)',
            },
          }}
        >
          {isCapturing ? 'Capturing...' : 'Capture Now'}
        </Button>
        
        <IconButton
          onClick={() => setAutoCaptureEnabled(!autoCaptureEnabled)}
          sx={{
            bgcolor: autoCaptureEnabled ? 'rgba(76, 175, 80, 0.3)' : 'rgba(255, 255, 255, 0.2)',
            color: '#fff',
            border: autoCaptureEnabled ? '2px solid #4caf50' : '2px solid transparent',
            '&:hover': { bgcolor: 'rgba(255, 255, 255, 0.3)' },
          }}
          title={autoCaptureEnabled ? 'Auto-capture enabled' : 'Auto-capture disabled'}
        >
          <CameraAltIcon />
        </IconButton>
      </Box>
      
      {/* Auto-capture toggle info */}
      <Typography variant="body2" sx={{ color: 'rgba(255, 255, 255, 0.7)', mt: 2 }}>
        {autoCaptureEnabled 
          ? 'Auto-capture is ON - Image will be captured automatically when document is aligned'
          : 'Auto-capture is OFF - Tap the Capture button when ready'}
      </Typography>
    </Box>
  );
};

export default DocumentCaptureOverlay;
