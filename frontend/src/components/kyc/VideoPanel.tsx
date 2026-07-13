import React, { useState, useEffect, useRef} from 'react';
import { Box, Card, CardContent, IconButton, Tooltip, Typography, Button, CircularProgress } from '@mui/material';
import { useFaceDetection } from '../../hooks/useFaceDetection';
import PanOverlay from "../common/PanOverlay";
import MicIcon from '@mui/icons-material/Mic';
import MicOffIcon from '@mui/icons-material/MicOff';
import VideocamIcon from '@mui/icons-material/Videocam';
import VideocamOffIcon from '@mui/icons-material/VideocamOff';
import CallEndIcon from '@mui/icons-material/CallEnd';
import CallIcon from '@mui/icons-material/Call';
import FiberManualRecordIcon from '@mui/icons-material/FiberManualRecord';
import StopCircleIcon from '@mui/icons-material/StopCircle';
import SwapHorizIcon from '@mui/icons-material/SwapHoriz';
import FitScreenIcon from '@mui/icons-material/FitScreen';
import VisibilityIcon from '@mui/icons-material/Visibility';
import CenterFocusStrongIcon from '@mui/icons-material/CenterFocusStrong';
import CameraAltIcon from '@mui/icons-material/CameraAlt';
import AspectRatioIcon from '@mui/icons-material/AspectRatio';
import CloseIcon from '@mui/icons-material/Close';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';

interface VideoPanelProps {
  localVideoRef: React.RefObject<HTMLVideoElement>;
  remoteVideoRef: React.RefObject<HTMLVideoElement>;
  isMuted: boolean;
  isVideoOff: boolean;
  isRecording?: boolean;
  isCallActive?: boolean;
  showControls?: boolean; // If true, shows all control buttons (for officer). If false, shows limited controls (for customer)
  onToggleMute: () => void;
  onToggleVideo: () => void;
  onStartCall?: () => void;
  onEndCall: () => void;
  onToggleRecording?: () => void;
  showFaceGuide?: boolean;
  faceDetectionTarget?: 'local' | 'remote';
  challengeName?: string;
  onConfirmChallenge?: () => void;
  onToggleFaceGuide?: () => void;
  onCapturePicture?: (blob: Blob) => void;
  onQualityUpdate?: (quality: { brightness: number, blurScore: number }) => void;
  // PAN Capture Guide props
  showPANCaptureGuide?: boolean;
  isPANAligned?: boolean;
  onPANCapture?: () => void;
  // Remote name prop
  remoteName?: string;
}

const VideoPanel: React.FC<VideoPanelProps> = ({
  localVideoRef,
  remoteVideoRef,
  isMuted,
  isVideoOff,
  isRecording,
  isCallActive,
  showControls = false,
  onToggleMute,
  onToggleVideo,
  onStartCall,
  onEndCall,
  onToggleRecording,
  showFaceGuide = true,
  faceDetectionTarget = 'local',
  challengeName,
  onConfirmChallenge,
  onToggleFaceGuide,
  onCapturePicture,
  onQualityUpdate,
  // PAN Capture Guide props
  showPANCaptureGuide = false,
  isPANAligned = false,
  onPANCapture,
  // Remote name prop
  remoteName,
}) => {
  const [isLocalMain, setIsLocalMain] = useState(false);
  const [pipSize, setPipSize] = useState<'standard' | 'large' | 'hidden'>('standard');
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [pendingBlob, setPendingBlob] = useState<Blob | null>(null);
  const [isSavingPhoto, setIsSavingPhoto] = useState(false);

  // Disable face guide when PAN capture guide is shown
  const effectiveShowFaceGuide = showPANCaptureGuide ? false : showFaceGuide;

  // AI Face Detection Integration
  useEffect(() => {
    setIsLocalMain(faceDetectionTarget === 'remote');
  }, [faceDetectionTarget]);

  const videoRef = faceDetectionTarget === 'local' ? localVideoRef : remoteVideoRef
  const {
    isAligned,
    isBlinking,
    isLookingLeft,
    isLookingRight,
    isLookingUp,
    isLookingDown,
    isSmiling,
    modelsLoaded,
    error,
    isTooDark,
    isTooBright,
    isBlurry,
    brightness,
    blurScore,
    canvasRef, // new: optional canvas for drawing landmarks
  } = useFaceDetection(videoRef, effectiveShowFaceGuide)

  // Track if current challenge has been validated
  const [challengeValidated, setChallengeValidated] = useState(false);
  const prevChallengeRef = useRef<string | undefined>();

  // Reset validation state when challenge changes
  useEffect(() => {
    if (challengeName !== prevChallengeRef.current) {
      setChallengeValidated(false);
      prevChallengeRef.current = challengeName;
    }
  }, [challengeName]);

  // Wrap onConfirmChallenge to track validation
  const handleChallengeConfirm = () => {
    if (!challengeValidated && onConfirmChallenge) {
      setChallengeValidated(true);
      onConfirmChallenge();
    }
  };

  // Debug logging

  // Auto-validate challenges
  useEffect(() => {
    // Don't validate if already validated or no challenge
    if (challengeValidated || !onConfirmChallenge || !challengeName) {
      return;
    }

    // Skip if models not loaded
    if (!modelsLoaded) {
      return;
    }

    const challenge = challengeName.toUpperCase();
    let validated = false;

    // Check for the specific movement - don't require alignment for challenges
    if (challenge.includes('BLINK') && isBlinking) {
      validated = true;
    }
    else if (challenge.includes('LEFT') && isLookingLeft) {
      validated = true;
    }
    else if (challenge.includes('RIGHT') && isLookingRight) {
      validated = true;
    }
    else if (challenge.includes('HEAD_UP') && isLookingUp) {
      validated = true;
    }
    else if (challenge.includes('HEAD_DOWN') && isLookingDown) {
      validated = true;
    }
    else if (challenge.includes('SMILE') && isSmiling) {
      validated = true;
    }

    if (validated) {
      handleChallengeConfirm();
    }
  }, [challengeName, isAligned, isBlinking, isLookingLeft, isLookingRight, isLookingUp, isLookingDown, isSmiling, onConfirmChallenge, showFaceGuide, challengeValidated]);

  // Report quality metrics to parent
  useEffect(() => {
    if (effectiveShowFaceGuide && onQualityUpdate && modelsLoaded) {
      onQualityUpdate({ brightness, blurScore });
    }
  }, [brightness, blurScore, effectiveShowFaceGuide, onQualityUpdate, modelsLoaded]);

  const togglePipSize = () => {
    if (pipSize === 'standard') setPipSize('large');
    else if (pipSize === 'large') setPipSize('hidden');
    else setPipSize('standard');
  };

  const getPipDimensions = () => {
    switch (pipSize) {
      case 'large':
        return { width: 320, height: 240 };
      case 'hidden':
        return { width: 0, height: 0, opacity: 0 };
      default:
        return { width: 160, height: 120 };
    }
  };

  const handleCapture = () => {
    if (!onCapturePicture) return;
    const targetVideo = faceDetectionTarget === 'local' ? localVideoRef.current : remoteVideoRef.current;
    if (!targetVideo) {
      console.error('Capture failed: No video element');
      return;
    }

    if (targetVideo.readyState < 2) {
      console.error('Capture failed: Video not ready');
      return;
    }

    const canvas = document.createElement('canvas');
    canvas.width = targetVideo.videoWidth || 1280;
    canvas.height = targetVideo.videoHeight || 720;
    const ctx = canvas.getContext('2d');
    if (!ctx) {
      console.error('Capture failed: Could not get canvas context');
      return;
    }

    if (faceDetectionTarget === 'local') {
      ctx.translate(canvas.width, 0);
      ctx.scale(-1, 1);
    }

    ctx.drawImage(targetVideo, 0, 0, canvas.width, canvas.height);

    let cropCenterX, cropCenterY, cropRadiusX, cropRadiusY;
    
    if (showPANCaptureGuide) {
      cropCenterX = canvas.width * 0.5;
      cropCenterY = canvas.height * 0.6;
      cropRadiusX = canvas.width * 0.28;
      cropRadiusY = canvas.height * 0.32;
    } else {
      cropCenterX = canvas.width * 0.5;
      cropCenterY = canvas.height * 0.42;
      cropRadiusX = canvas.width * 0.28;
      cropRadiusY = canvas.height * 0.38;
    }

    const croppedCanvas = document.createElement('canvas');
    const padding = 60;
    croppedCanvas.width = cropRadiusX * 2 + padding * 2;
    croppedCanvas.height = cropRadiusY * 2 + padding * 2;
    const croppedCtx = croppedCanvas.getContext('2d');
    
    if (croppedCtx) {
      croppedCtx.clearRect(0, 0, croppedCanvas.width, croppedCanvas.height);
      
      croppedCtx.save();
      croppedCtx.beginPath();
      croppedCtx.ellipse(
        cropRadiusX + padding,
        cropRadiusY + padding,
        cropRadiusX,
        cropRadiusY,
        0,
        0,
        2 * Math.PI
      );
      croppedCtx.clip();
      
      const sourceX = cropCenterX - cropRadiusX;
      const sourceY = cropCenterY - cropRadiusY;
      
      croppedCtx.drawImage(
        canvas,
        sourceX - padding,
        sourceY - padding,
        cropRadiusX * 2 + padding * 2,
        cropRadiusY * 2 + padding * 2,
        0,
        0,
        croppedCanvas.width,
        croppedCanvas.height
      );
      
      croppedCtx.restore();

      croppedCanvas.toBlob((blob) => {
        if (blob) {
          setPendingBlob(blob);
          const dataUrl = croppedCanvas.toDataURL('image/jpeg', 0.9);
          setCapturedImage(dataUrl);
        } else {
          console.error('Capture failed: Could not create blob');
        }
      }, 'image/jpeg', 0.9);
    } else {
      canvas.toBlob((blob) => {
        if (blob) {
          setPendingBlob(blob);
          const dataUrl = canvas.toDataURL('image/jpeg', 0.9);
          setCapturedImage(dataUrl);
        } else {
          console.error('Capture failed: Could not create blob');
        }
      }, 'image/jpeg', 0.9);
    }
  };

  const pipDim = getPipDimensions();

  // Determine border color based on challenge validation state
  const getBorderColor = () => {
    if (challengeValidated) return '#4caf50'; // Green when validated
    if (challengeName && modelsLoaded) {
      // Show which gesture is being detected
      const challenge = challengeName.toUpperCase();
      if (challenge.includes('BLINK') && isBlinking) return '#4caf50';
      if (challenge.includes('LEFT') && isLookingLeft) return '#4caf50';
      if (challenge.includes('RIGHT') && isLookingRight) return '#4caf50';
      if (challenge.includes('HEAD_UP') && isLookingUp) return '#4caf50';
      if (challenge.includes('HEAD_DOWN') && isLookingDown) return '#4caf50';
      if (challenge.includes('SMILE') && isSmiling) return '#4caf50';
      return '#ff9800'; // Orange when actively detecting
    }
    return 'transparent';
  };

  // Get current detected movement for display
  const getCurrentMovement = () => {
    if (challengeValidated) return '✓ Verified!';
    if (!challengeName || !modelsLoaded) return null;
    
    const challenge = challengeName.toUpperCase();
    if (challenge.includes('BLINK') && isBlinking) return 'Blink Detected!';
    if (challenge.includes('LEFT') && isLookingLeft) return 'Head Left Detected!';
    if (challenge.includes('RIGHT') && isLookingRight) return 'Head Right Detected!';
    if (challenge.includes('HEAD_UP') && isLookingUp) return 'Head Up Detected!';
    if (challenge.includes('HEAD_DOWN') && isLookingDown) return 'Head Down Detected!';
    if (challenge.includes('SMILE') && isSmiling) return 'Smile Detected!';
    
    // Show hint for what to do
    if (challenge.includes('BLINK')) return '👁️ Blink your eyes';
    if (challenge.includes('LEFT')) return '← Turn head left';
    if (challenge.includes('RIGHT')) return '→ Turn head right';
    if (challenge.includes('HEAD_UP')) return '↑ Look up';
    if (challenge.includes('HEAD_DOWN')) return '↓ Look down';
    if (challenge.includes('SMILE')) return '😊 Smile for the camera';
    return null;
  };

  const currentMovement = getCurrentMovement();

  return (
    <Card sx={{ 
      height: { xs: '50vh', sm: '60vh', md: '70%', lg: '70%' }, 
      minHeight: '300px',
      maxHeight: '800px',
      bgcolor: '#1a1a1a',
      width: '100%'
    }}>
      <CardContent sx={{ p: 0, height: '100%', position: 'relative' }}>
        {/* Captured Image Preview Overlay */}
        {capturedImage && (
          <Box
            sx={{
              position: 'absolute',
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              bgcolor: 'rgba(0,0,0,0.95)',
              zIndex: 100,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              p: 2,
            }}
          >
            <Typography
              variant="h6"
              sx={{ color: '#fff', mb: 2, fontWeight: 'bold' }}
            >
              {isSavingPhoto ? 'Saving Selfie...' : 'Captured Image Preview'}
            </Typography>
            {isSavingPhoto && (
              <Box sx={{ mb: 2 }}>
                <CircularProgress size={40} />
              </Box>
            )}
            <Box
              sx={{
                position: 'relative',
                maxWidth: '80%',
                maxHeight: '70%',
                borderRadius: 2,
                overflow: 'hidden',
                border: '3px solid #4caf50',
                boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
              }}
            >
              <img
                src={capturedImage}
                alt="Captured"
                style={{
                  width: '100%',
                  height: 'auto',
                  maxHeight: '60vh',
                  objectFit: 'contain',
                  display: 'block',
                }}
              />
            </Box>
            <Box sx={{ display: 'flex', gap: 2, mt: 3 }}>
              <Button
                variant="contained"
                color="error"
                disabled={isSavingPhoto}
                startIcon={<CloseIcon />}
                onClick={() => {
                  setCapturedImage(null);
                  setPendingBlob(null);
                }}
                sx={{ px: 4, py: 1.5, fontWeight: 'bold' }}
              >
                Retake
              </Button>
              <Button
                variant="contained"
                color="success"
                disabled={isSavingPhoto}
                onClick={async () => {
                  if (pendingBlob && onCapturePicture) {
                    setIsSavingPhoto(true);
                    try {
                      await onCapturePicture(pendingBlob);
                    } finally {
                      setIsSavingPhoto(false);
                      setCapturedImage(null);
                      setPendingBlob(null);
                    }
                  } else {
                    setCapturedImage(null);
                    setPendingBlob(null);
                  }
                }}
                sx={{ px: 4, py: 1.5, fontWeight: 'bold' }}
              >
                {isSavingPhoto ? 'Saving...' : 'Use Photo'}
              </Button>
            </Box>
          </Box>
        )}

        {/* Recording indicator */}
        {isRecording && (
          <Box
            sx={{
              position: 'absolute',
              top: 16,
              left: 16,
              zIndex: 10,
              display: 'flex',
              alignItems: 'center',
              bgcolor: 'rgba(0,0,0,0.6)',
              borderRadius: 1,
              px: 1,
              py: 0.5,
            }}
          >
            <FiberManualRecordIcon sx={{ color: 'error.main', fontSize: 16, mr: 0.5 }} />
            <Typography variant="caption" sx={{ color: '#fff' }}>
              Recording
            </Typography>
          </Box>
        )}

        {/* Video Container Area */}
        <Box
          sx={{
            width: '100%',
            height: 'calc(100% - 50px)',
            bgcolor: '#000',
            position: 'relative',
            overflow: 'hidden',
            border: challengeName && modelsLoaded ? `2px solid ${getBorderColor()}` : '2px solid transparent',
            borderRadius: 1,
            transition: 'border-color 0.3s ease'
          }}
        >
          {/* Movement Detection Status Overlay */}
          {currentMovement && (
            <Box
              sx={{
                position: 'absolute',
                top: '20%',
                left: '20%',
                transform: 'translate(-50%, -50%)',
                bgcolor: challengeValidated ? 'rgba(76, 175, 80, 0.9)' : 'rgba(255, 152, 0, 0.85)',
                color: '#fff',
                px: 3,
                py: 1.5,
                borderRadius: 2,
                zIndex: 20,
                fontSize: '15px',
                fontWeight: 'bold',
                textAlign: 'center',
                boxShadow: '0 4px 20px rgba(0,0,0,0.4)',
                animation: challengeValidated ? 'pulse 1s infinite' : 'none',
                '@keyframes pulse': {
                  '0%': { transform: 'translate(-50%, -50%) scale(1)' },
                  '50%': { transform: 'translate(-50%, -50%) scale(1.05)' },
                  '100%': { transform: 'translate(-50%, -50%) scale(1)' }
                }
              }}
            >
              {currentMovement}
            </Box>
          )}
          {/* Outer Remote Video Box */}
          <Box
            sx={{
              position: 'absolute',
              transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
              ...(isLocalMain
                ? {
                  top: 16,
                  right: 16,
                  width: pipDim.width,
                  height: pipDim.height,
                  opacity: pipSize === 'hidden' ? 0 : 1,
                  pointerEvents: pipSize === 'hidden' ? 'none' : 'auto',
                  zIndex: 20,
                  borderRadius: 2,
                  overflow: 'hidden',
                  border: '2px solid rgba(255,255,255,0.3)',
                  boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
                  '&:hover .pip-controls': { opacity: 1 },
                }
                : {
                  top: 0,
                  left: 0,
                  width: '100%',
                  height: '100%',
                  zIndex: 1,
                }),
            }}
          >
            {/* Video */}

            <video
              ref={localVideoRef}
              autoPlay
              muted
              playsInline
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                transform: 'scaleX(-1)', // Local mirror applies here too ideally
              }}
            />

            {/* Render PAN Outline on LOCAL video if we are the customer */}
            {faceDetectionTarget === 'local' && isCallActive && (
              <PanOverlay visible={showPANCaptureGuide} />
            )}

            {/* Canvas overlay for landmarks */}
            {faceDetectionTarget === 'local' && effectiveShowFaceGuide && (
              <canvas
                ref={canvasRef}
                style={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  width: '100%',
                  height: '100%',
                  pointerEvents: 'none', // ensures clicks go through
                  zIndex: 15,            // above video but below controls if needed
                  transform: 'scaleX(-1)', // Match local video mirror
                }}
              />
            )}

            {/* Label */}
            <Typography
              variant="caption"
              sx={{
                position: 'absolute',
                bottom: 8,
                left: 8,
                color: '#fff',
                bgcolor: 'rgba(0,0,0,0.5)',
                px: 1,
                borderRadius: 0.5,
                zIndex: 5,
              }}
            >
              You
            </Typography>

            {/* PiP Controls */}
            {isLocalMain && (
              <Box
                className="pip-controls"
                sx={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  right: 0,
                  bottom: 0,
                  bgcolor: 'rgba(0,0,0,0.3)',
                  backdropFilter: 'blur(2px)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 1,
                  opacity: 0,
                  transition: 'all 0.3s ease',
                }}
              >
                <IconButton size="small" onClick={() => setIsLocalMain(false)} sx={{ color: '#fff' }}>
                  <SwapHorizIcon />
                </IconButton>
                <IconButton size="small" onClick={togglePipSize} sx={{ color: '#fff' }}>
                  <AspectRatioIcon />
                </IconButton>
              </Box>
            )}
          </Box>

          {/* Outer Local Video Box */}
          <Box
            sx={{
              position: 'absolute',
              transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
              ...(!isLocalMain
                ? {
                  // Local is PiP
                  top: 16,
                  right: 16,
                  width: pipDim.width,
                  height: pipDim.height,
                  opacity: pipSize === 'hidden' ? 0 : 1,
                  pointerEvents: pipSize === 'hidden' ? 'none' : 'auto',
                  zIndex: 20,
                  borderRadius: 2,
                  overflow: 'hidden',
                  border: '2px solid rgba(1, 1, 1, 0.3)',
                  boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
                  '&:hover .pip-controls': { opacity: 1 },
                }
                : {
                  // Local is Main
                  top: 0,
                  left: 0,
                  width: '100%',
                  height: '100%',
                  zIndex: 1,
                }),
            }}
          >

            <video
              ref={remoteVideoRef}
              autoPlay
              playsInline
              style={{
                width: '100%',
                height: '100%',
                objectFit: !isLocalMain ? 'cover' : 'contain',
                transform: 'scaleX(1)', // Remote video is NOT mirrored typically, wait the old code had scaleX(-1) here for some reason, let's keep original
              }}
            />

            {/* Render PAN Outline on REMOTE video if we are the officer */}
            {faceDetectionTarget === 'remote' && isCallActive && (
              <Box
                sx={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  right: 0,
                  bottom: 0,
                  zIndex: 15,
                  pointerEvents: 'none',
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                }}
              >
                
                <Box
                  sx={{
                      top: '20%',     
                      left: '0%',
                      zIndex: 20, 
                    }}
                  >
                    <PanOverlay visible={showPANCaptureGuide} />
                </Box>

                <svg
                  width="100%"
                  height="100%"
                  style={{ position: 'absolute', top: 0, left: 0 }}
                >
                  {!showPANCaptureGuide && (
                    <ellipse
                      cx="49%"
                      cy="50%"
                      rx="17%"
                      ry="20%"
                      fill="none"
                      stroke={
                        modelsLoaded
                          ? (isAligned && !isBlurry && !isTooDark && !isTooBright
                              ? '#4caf50'
                              : '#f44336')
                          : '#ff9800'
                      }
                      strokeWidth="4"
                      strokeDasharray={
                        !modelsLoaded ||
                        (isAligned && !isBlurry && !isTooDark && !isTooBright)
                          ? 'none'
                          : '10 5'
                      }
                    />
                  )}
                </svg>
                
                {!showPANCaptureGuide && isCallActive && (
                  <Box
                    sx={{
                      position: 'absolute',
                      bottom: '15%',
                      left: '50%',
                      transform: 'translateX(-50%)',
                      textAlign: 'center',
                      pointerEvents: 'none',
                      width: '100%',
                    }}
                  >
                    <Typography
                      variant="h6"
                      sx={{
                        color: '#fff',
                        textShadow: '0 2px 4px rgba(0,0,0,0.8)',
                        bgcolor: !modelsLoaded
                          ? 'rgba(255, 152, 0, 0.9)'
                          : (isAligned && !isBlurry && !isTooDark && !isTooBright)
                            ? 'rgba(76, 175, 80, 0.9)'
                            : 'rgba(244, 67, 54, 0.9)',
                        px: 3,
                        py: 1,
                        borderRadius: 2,
                        display: 'inline-block',
                        backdropFilter: 'blur(4px)',
                        border: '1px solid rgba(255,255,255,0.3)',
                        transition: 'all 0.3s ease',
                        fontSize: '1.1rem',
                        fontWeight: 'bold',
                      }}
                    >
                      {!modelsLoaded ? 'INITIALIZING AI...' :
                        isBlurry ? '❌ CAMERA LENS BLURRY' :
                          isTooDark ? '❌ MOVE TO BRIGHTER ROOM' :
                            isTooBright ? '❌ MOVE AWAY FROM BRIGHT LIGHT' :
                              isAligned ? '✅ FACE ALIGNED' :
                                '❌ ALIGN FACE IN CIRCLE'}
                    </Typography>

                    {!modelsLoaded && (
                      <CircularProgress size={20} sx={{ color: '#fff', mt: 1 }} />
                    )}
                  </Box>
                )}
              </Box>
            )}

            <Typography
              variant="caption"
              sx={{
                position: 'absolute',
                bottom: 8,
                left: 8,
                color: '#fff',
                bgcolor: 'rgba(0,0,0,0.5)',
                px: 1,
                borderRadius: 0.5,
                zIndex: 5,
              }}
            >
              {remoteName || 'remote'}
            </Typography>

            {/* PiP Controls Overlay (Only visible when as PiP) */}
            {!isLocalMain && (
              <Box
                className="pip-controls"
                sx={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  right: 0,
                  bottom: 0,
                  bgcolor: 'rgba(0,0,0,0.3)',
                  backdropFilter: 'blur(2px)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 1,
                  opacity: 0,
                  transition: 'all 0.3s ease',
                }}
              >
                <IconButton size="small" onClick={() => setIsLocalMain(true)} sx={{ color: '#fff' }}>
                  <SwapHorizIcon />
                </IconButton>
                <IconButton size="small" onClick={togglePipSize} sx={{ color: '#fff' }}>
                  <AspectRatioIcon />
                </IconButton>
              </Box>
            )}
          </Box>

          {/* Overlays (Face Guide, Challenges) should go here, on top of both videos */}
          <Box sx={{ position: 'absolute', top: 0, left: 0, right: 0, bottom: 80, zIndex: 15, pointerEvents: 'none' }}>
            {/* Swap button for Main View (Left side) */}
            {/* <Tooltip title="Swap Views">
              <IconButton
                onClick={() => setIsLocalMain(!isLocalMain)}
                sx={{
                  position: 'absolute',
                  top: 16,
                  left: 16,
                  bgcolor: 'rgba(0,0,0,0.6)',
                  color: '#fff',
                  pointerEvents: 'auto',
                  '&:hover': { bgcolor: 'rgba(255,255,255,0.2)' },
                  zIndex: 30,
                }}
              >
                <SwapHorizIcon />
              </IconButton>
            </Tooltip> */}

            {/* Face Guide Overlay - Always show if showFaceGuide is true (even before models load) */}
            {effectiveShowFaceGuide && isCallActive && faceDetectionTarget !== "remote" && !isLocalMain && (
              <Box
                sx={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  right: 0,
                  bottom: 0,
                  zIndex: 15,
                  pointerEvents: 'none',
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                }}
              >
                <svg width="100%" height="100%" style={{ position: 'absolute', top: 0, left: 0 }}>
                  <ellipse
                    cx="50%"
                    cy="60%"
                    rx="18%"
                    ry="50%"
                    fill="none"
                    stroke={modelsLoaded ? ((isAligned && !isBlurry && !isTooDark && !isTooBright) ? '#4caf50' : '#f44336') : '#ff9800'}
                    strokeWidth="4"
                    strokeDasharray={!modelsLoaded || (isAligned && !isBlurry && !isTooDark && !isTooBright) ? 'none' : '10 5'}
                  />
                </svg>

                <Box
                  sx={{
                    position: 'absolute',
                    bottom: '-15%',
                    left: '50%',
                    transform: 'translateX(-50%)',
                    textAlign: 'center',
                    pointerEvents: 'none',
                    width: '100%',
                  }}
                >
                  <Typography
                    variant="h6"
                    sx={{
                      color: '#fff',
                      textShadow: '0 2px 4px rgba(0,0,0,0.8)',
                      bgcolor: !modelsLoaded
                        ? 'rgba(255, 152, 0, 0.9)'
                        : (isAligned && !isBlurry && !isTooDark && !isTooBright)
                          ? 'rgba(76, 175, 80, 0.9)'
                          : 'rgba(244, 67, 54, 0.9)',
                      px: 3,
                      py: 1,
                      borderRadius: 2,
                      display: 'inline-block',
                      backdropFilter: 'blur(4px)',
                      border: '1px solid rgba(255,255,255,0.3)',
                      transition: 'all 0.3s ease',
                      fontSize: '1.1rem',
                      fontWeight: 'bold',
                    }}
                  >
                    {!modelsLoaded ? 'INITIALIZING AI...' :
                      isBlurry ? '❌ CAMERA LENS BLURRY' :
                        isTooDark ? '❌ MOVE TO BRIGHTER ROOM' :
                          isTooBright ? '❌ MOVE AWAY FROM BRIGHT LIGHT' :
                            isAligned ? '✅ FACE ALIGNED' :
                              '❌ ALIGN FACE IN CIRCLE'}
                  </Typography>

                  {!modelsLoaded && <CircularProgress size={20} sx={{ color: '#fff', mt: 1 }} />}
                </Box>
              </Box>
            )}

            {/* Challenge Instruction Overlay */}
            {challengeName && (
              <Box
                sx={{
                  position: 'absolute',
                  top: '10%',
                  left: '50%',
                  transform: 'translateX(-50%)',
                  zIndex: 16,
                  textAlign: 'center',
                  width: '80%',
                }}
              >
                <Typography
                  variant="h4"
                  sx={{
                    color: '#ff9800',
                    fontWeight: 'bold',
                    textShadow: '0 2px 8px rgba(0,0,0,1)',
                    mb: 2,
                  }}
                >
                  {challengeName.replace(/_/g, ' ')}
                </Typography>
                {/* {onConfirmChallenge && (
                  <Button
                    variant="contained"
                    color="warning"
                    size="large"
                    onClick={onConfirmChallenge}
                    sx={{
                      pointerEvents: 'auto',
                      boxShadow: '0 4px 20px rgba(0,0,0,0.5)',
                      fontWeight: 'bold',
                      px: 4,
                    }}
                  >
                    I'VE DONE IT
                  </Button>
                )} */}
              </Box>
            )}

          </Box>
        </Box>

        {/* Global Show PiP button if hidden */}
        {pipSize === 'hidden' && (
          <Tooltip title="Show Picture-in-Picture">
            <IconButton
              onClick={() => setPipSize('standard')}
              sx={{
                position: 'absolute',
                top: 16,
                right: 16,
                bgcolor: 'rgba(0,0,0,0.6)',
                color: '#fff',
                '&:hover': { bgcolor: 'rgba(255,255,255,0.2)' },
                zIndex: 30,
              }}
            >
              <VisibilityIcon />
            </IconButton>
          </Tooltip>
        )}

        {/* Controls - Show start call button if call is not active, otherwise show control buttons */}
        <Box
          sx={{
            height: 80,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 2,
            bgcolor: 'rgba(0,0,0,0.8)',
            // m: '20px'
          }}
        >
          {/* Officer controls - show all controls when showControls is true */}
          {showControls ? (
            <>
              {!isCallActive ? (
                <Tooltip title="Start call">
                  <Button
                    variant="contained"
                    color="success"
                    size="large"
                    onClick={onStartCall}
                    startIcon={<CallIcon />}
                    sx={{
                      px: 4,
                      py: 1.5,
                      fontSize: '1.1rem',
                      fontWeight: 600,
                      borderRadius: 2,
                    }}
                  >
                    Start Call
                  </Button>
                </Tooltip>
              ) : (
                <>
                  <Tooltip title={isMuted ? 'Unmute' : 'Mute'}>
                    <IconButton
                      onClick={onToggleMute}
                      sx={{
                        bgcolor: isMuted ? 'error.main' : 'grey.700',
                        color: '#fff',
                        '&:hover': { bgcolor: isMuted ? 'error.dark' : 'grey.600' },
                      }}
                    >
                      {isMuted ? <MicOffIcon /> : <MicIcon />}
                    </IconButton>
                  </Tooltip>

                  <Tooltip title={isVideoOff ? 'Turn on camera' : 'Turn off camera'}>
                    <IconButton
                      onClick={onToggleVideo}
                      sx={{
                        bgcolor: isVideoOff ? 'error.main' : 'grey.700',
                        color: '#fff',
                        '&:hover': { bgcolor: isVideoOff ? 'error.dark' : 'grey.600' },
                      }}
                    >
                      {isVideoOff ? <VideocamOffIcon /> : <VideocamIcon />}
                    </IconButton>
                  </Tooltip>

                  {/* {onToggleRecording && (
                    <Tooltip title={isRecording ? 'Stop recording' : 'Start recording'}>
                      <IconButton
                        onClick={onToggleRecording}
                        sx={{
                          bgcolor: isRecording ? 'error.main' : 'grey.700',
                          color: '#fff',
                          '&:hover': { bgcolor: isRecording ? 'error.dark' : 'grey.600' },
                        }}
                      >
                        {isRecording ? <StopCircleIcon /> : <FiberManualRecordIcon />}
                      </IconButton>
                    </Tooltip>
                  )} */}

                  {onToggleFaceGuide && (
                    <Tooltip title={effectiveShowFaceGuide ? 'Hide Face Guide' : 'Show Face Guide'}>
                      <IconButton
                        onClick={onToggleFaceGuide}
                        sx={{
                          bgcolor: effectiveShowFaceGuide ? 'primary.main' : 'grey.700',
                          color: '#fff',
                          '&:hover': { bgcolor: effectiveShowFaceGuide ? 'primary.dark' : 'grey.600' },
                        }}
                      >
                        <CenterFocusStrongIcon />
                      </IconButton>
                    </Tooltip>
                  )}

                  {onCapturePicture && (
                    <Tooltip title={isAligned ? 'Capture Image' : 'Capture Disabled'}>
                      <span> {/* Span needed because IconButton is disabled when !isAligned */}
                        <IconButton
                          onClick={handleCapture}
                          disabled={!isAligned}
                          sx={{
                            bgcolor: isAligned ? 'success.main' : 'grey.700',
                            color: '#fff',
                            '&:hover': { bgcolor: isAligned ? 'success.dark' : 'grey.600' },
                            '&.Mui-disabled': {
                              bgcolor: 'grey.800',
                              color: 'grey.500',
                            }
                          }}
                        >
                          <CameraAltIcon />
                        </IconButton>
                      </span>
                    </Tooltip>
                  )}

                  <Tooltip title="End call">
                    <IconButton
                      onClick={onEndCall}
                      sx={{
                        bgcolor: 'error.main',
                        color: '#fff',
                        '&:hover': { bgcolor: 'error.dark' },
                        ml: 2,
                      }}
                    >
                      <CallEndIcon />
                    </IconButton>
                  </Tooltip>
                </>
              )}
            </>
          ) : (
            /* Customer controls - only show mute, video toggle, and end call when call is active */
            <>
              {isCallActive && (
                <>
                  <Tooltip title={isMuted ? 'Unmute' : 'Mute'}>
                    <IconButton
                      onClick={onToggleMute}
                      sx={{
                        bgcolor: isMuted ? 'error.main' : 'grey.700',
                        color: '#fff',
                        '&:hover': { bgcolor: isMuted ? 'error.dark' : 'grey.600' },
                      }}
                    >
                      {isMuted ? <MicOffIcon /> : <MicIcon />}
                    </IconButton>
                  </Tooltip>

                  <Tooltip title={isVideoOff ? 'Turn on camera' : 'Turn off camera'}>
                    <IconButton
                      onClick={onToggleVideo}
                      sx={{
                        bgcolor: isVideoOff ? 'error.main' : 'grey.700',
                        color: '#fff',
                        '&:hover': { bgcolor: isVideoOff ? 'error.dark' : 'grey.600' },
                      }}
                    >
                      {isVideoOff ? <VideocamOffIcon /> : <VideocamIcon />}
                    </IconButton>
                  </Tooltip>

                  <Tooltip title="End call">
                    <IconButton
                      onClick={onEndCall}
                      sx={{
                        bgcolor: 'error.main',
                        color: '#fff',
                        '&:hover': { bgcolor: 'error.dark' },
                        ml: 2,
                      }}
                    >
                      <CallEndIcon />
                    </IconButton>
                  </Tooltip>
                </>
              )}
            </>
          )}
        </Box>
      </CardContent>
    </Card>
  );
};

export default VideoPanel;

