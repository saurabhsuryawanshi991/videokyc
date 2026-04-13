import React, { useState, useEffect } from 'react';
import { Box, Typography, Checkbox, FormControlLabel, Button, Paper, List, ListItem, ListItemIcon, ListItemText, Alert, CircularProgress } from '@mui/material';
import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutline';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import VideocamIcon from '@mui/icons-material/Videocam';
import VideocamOffIcon from '@mui/icons-material/VideocamOff';
import MicIcon from '@mui/icons-material/Mic';
import MicOffIcon from '@mui/icons-material/MicOff';
import LocationOnIcon from '@mui/icons-material/LocationOn';
import LocationOffIcon from '@mui/icons-material/LocationOff';

interface ConsentFormProps {
  consentGiven: boolean;
  onConsentChange: (value: boolean) => void;
  onSubmit: () => void;
  onPermissionsGranted?: (camera: boolean, microphone: boolean, location: boolean) => void;
}

interface PermissionStatus {
  camera: boolean | null;
  microphone: boolean | null;
  location: boolean | null;
}

const ConsentForm: React.FC<ConsentFormProps> = ({ consentGiven, onConsentChange, onSubmit, onPermissionsGranted }) => {
  const [isCheckingPermissions, setIsCheckingPermissions] = useState(true);
  const [permissions, setPermissions] = useState<PermissionStatus>({
    camera: null,
    microphone: null,
    location: null,
  });

  useEffect(() => {
    checkPermissions();
  }, []);

  const checkPermissions = async () => {
    setIsCheckingPermissions(true);
    const newPermissions: PermissionStatus = {
      camera: null,
      microphone: null,
      location: null,
    };

    // Check camera and microphone permissions
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: true,
      });
      newPermissions.camera = true;
      newPermissions.microphone = true;
      
      // Stop the tracks immediately after checking
      stream.getTracks().forEach(track => track.stop());
    } catch (err) {
      // Check specific permission errors
      const error = err as Error;
      if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
        newPermissions.camera = false;
        newPermissions.microphone = false;
      } else {
        // Device not found or other errors
        newPermissions.camera = false;
        newPermissions.microphone = false;
      }
    }

    // Check location permission using both getCurrentPosition and Permissions API
    if (navigator.geolocation) {
      try {
        // First check the permission status using the Permissions API
        let locationPermissionStatus: string = 'prompt';
        if (navigator.permissions) {
          try {
            const permissionStatus = await navigator.permissions.query({ name: 'geolocation' });
            locationPermissionStatus = permissionStatus.state;
            permissionStatus.addEventListener('change', () => {
              // Re-check permissions when status changes
              checkPermissions();
            });
          } catch (e) {
            // Permissions API not supported for geolocation
          }
        }

        // Try to get position - this will prompt if permission is 'prompt'
        await new Promise<void>((resolve) => {
          navigator.geolocation.getCurrentPosition(
            (position) => {
              newPermissions.location = true;
              // Store location
              sessionStorage.setItem(
                'userGeoLocation',
                JSON.stringify({
                  latitude: parseFloat(position.coords.latitude.toFixed(8)),
                  longitude: parseFloat(position.coords.longitude.toFixed(8)),
                  accuracy: position.coords.accuracy,
                })
              );
              resolve();
            },
            (error) => {
              // If permission was already denied, we can't prompt again
              if (error.code === error.PERMISSION_DENIED || locationPermissionStatus === 'denied') {
                newPermissions.location = false;
              } else if (error.code === error.POSITION_UNAVAILABLE) {
                newPermissions.location = false;
              } else if (error.code === error.TIMEOUT) {
                newPermissions.location = false;
              } else {
                newPermissions.location = false;
              }
              resolve();
            },
            { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
          );
        });
      } catch (err) {
        newPermissions.location = false;
      }
    } else {
      newPermissions.location = false;
    }

    setPermissions(newPermissions);
    setIsCheckingPermissions(false);

    // Notify parent about permissions status
    if (onPermissionsGranted) {
      onPermissionsGranted(
        newPermissions.camera === true,
        newPermissions.microphone === true,
        newPermissions.location === true
      );
    }
  };

  const allPermissionsGranted = permissions.camera && permissions.microphone && permissions.location;
  const canCheckConsent = allPermissionsGranted;

  const handleRetryPermissions = () => {
    checkPermissions();
  };

  const consentPoints = [
    'I agree to participate in this Video KYC verification process.',
    'I consent to the recording of this video session for compliance purposes.',
    'I authorize the bank to capture and verify my identity documents.',
    'I understand that my geo-location and IP address will be recorded.',
    'I confirm that the information provided is true and accurate.',
    'I understand this recording will be retained for a minimum of 10 years as per RBI guidelines.',
  ];

  const getPermissionIcon = (status: boolean | null) => {
    if (status === true) return <CheckCircleIcon color="success" />;
    if (status === false) return <VideocamOffIcon color="error" />;
    return <CircularProgress size={20} />;
  };

  return (
    <Box>
      <Typography variant="h6" sx={{ mb: 2 }}>
        Consent Required
      </Typography>
      
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Please grant the following permissions and read the terms to proceed with Video KYC verification:
      </Typography>

      {/* Permission Status Cards */}
      <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
        <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
          Permissions Required
        </Typography>
        
        {isCheckingPermissions ? (
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', py: 2 }}>
            <CircularProgress size={24} sx={{ mr: 1 }} />
            <Typography variant="body2">Checking permissions...</Typography>
          </Box>
        ) : (
          <>
            {/* Camera Permission */}
            <Box sx={{ display: 'flex', alignItems: 'center', mb: 1.5, p: 1, bgcolor: permissions.camera ? 'success.light' : 'error.light', borderRadius: 1 }}>
              {permissions.camera ? <VideocamIcon color="success" /> : <VideocamOffIcon color="error" />}
              <Typography variant="body2" sx={{ ml: 1, flex: 1 }}>
                Camera
              </Typography>
              {permissions.camera ? (
                <Typography variant="caption" color="success.main">Enabled</Typography>
              ) : (
                <Typography variant="caption" color="error.main">Required</Typography>
              )}
            </Box>

            {/* Microphone Permission */}
            <Box sx={{ display: 'flex', alignItems: 'center', mb: 1.5, p: 1, bgcolor: permissions.microphone ? 'success.light' : 'error.light', borderRadius: 1 }}>
              {permissions.microphone ? <MicIcon color="success" /> : <MicOffIcon color="error" />}
              <Typography variant="body2" sx={{ ml: 1, flex: 1 }}>
                Microphone
              </Typography>
              {permissions.microphone ? (
                <Typography variant="caption" color="success.main">Enabled</Typography>
              ) : (
                <Typography variant="caption" color="error.main">Required</Typography>
              )}
            </Box>

            {/* Location Permission */}
            <Box sx={{ display: 'flex', alignItems: 'center', mb: 1, p: 1, bgcolor: permissions.location ? 'success.light' : 'error.light', borderRadius: 1 }}>
              {permissions.location ? <LocationOnIcon color="success" /> : <LocationOffIcon color="error" />}
              <Typography variant="body2" sx={{ ml: 1, flex: 1 }}>
                Location
              </Typography>
              {permissions.location ? (
                <Typography variant="caption" color="success.main">Enabled</Typography>
              ) : (
                <Typography variant="caption" color="error.main">Required</Typography>
              )}
            </Box>
          </>
        )}

        {/* Retry Button */}
        {(!allPermissionsGranted && !isCheckingPermissions) && (
          <Button
            variant="outlined"
            size="small"
            fullWidth
            onClick={handleRetryPermissions}
            sx={{ mt: 1 }}
          >
            Retry Permissions
          </Button>
        )}
      </Paper>

      {/* Show alerts for denied permissions */}
      {permissions.camera === false && (
        <Alert severity="error" sx={{ mb: 1 }}>
          Camera permission denied. Please allow camera access in your browser settings.
        </Alert>
      )}
      {permissions.microphone === false && (
        <Alert severity="error" sx={{ mb: 1 }}>
          Microphone permission denied. Please allow microphone access in your browser settings.
        </Alert>
      )}
      {permissions.location === false && (
        <Alert severity="error" sx={{ mb: 1 }}>
          Location permission denied. If you previously denied, please reset it in browser settings (click the lock/icon in address bar) and refresh the page, then try again.
        </Alert>
      )}

      <Paper variant="outlined" sx={{ p: 2, mb: 2, maxHeight: 200, overflow: 'auto' }}>
        <List dense>
          {consentPoints.map((point, index) => (
            <ListItem key={index} sx={{ py: 0.5 }}>
              <ListItemIcon sx={{ minWidth: 32 }}>
                <CheckCircleOutlineIcon color="primary" fontSize="small" />
              </ListItemIcon>
              <ListItemText 
                primary={point} 
                primaryTypographyProps={{ variant: 'body2' }}
              />
            </ListItem>
          ))}
        </List>
      </Paper>

      <Paper 
        variant="outlined" 
        sx={{ 
          p: 2, 
          mb: 2, 
          bgcolor: 'warning.light', 
          border: '1px solid',
          borderColor: 'warning.main' 
        }}
      >
        <Typography variant="body2" fontWeight={500}>
          Important Notice:
        </Typography>
        <Typography variant="body2">
          This Video KYC session is being conducted in compliance with RBI V-CIP guidelines. 
          The entire session will be recorded and stored securely. False information may lead 
          to rejection of your application and legal action.
        </Typography>
      </Paper>

      <FormControlLabel
        control={
          <Checkbox
            checked={consentGiven}
            onChange={(e) => onConsentChange(e.target.checked)}
            color="primary"
            disabled={!canCheckConsent}
          />
        }
        label={
          <Typography variant="body2" color={canCheckConsent ? 'text.primary' : 'text.disabled'}>
            I have read and agree to all the above terms and consent to proceed with Video KYC verification.
          </Typography>
        }
      />

      {!canCheckConsent && !isCheckingPermissions && (
        <Typography variant="caption" color="error" sx={{ display: 'block', mb: 1 }}>
          * Please enable all permissions above to proceed
        </Typography>
      )}

      <Button
        variant="contained"
        fullWidth
        onClick={onSubmit}
        disabled={!consentGiven || !allPermissionsGranted || isCheckingPermissions}
        sx={{ mt: 2 }}
      >
        {isCheckingPermissions ? 'Checking Permissions...' : 'Give Consent & Proceed'}
      </Button>
    </Box>
  );
};

export default ConsentForm;

