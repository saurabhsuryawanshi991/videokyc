import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Button,
  Card,
  CircularProgress,
  Alert,
} from '@mui/material';
import LocationOnIcon from '@mui/icons-material/LocationOn';
import LocationOffIcon from '@mui/icons-material/LocationOff';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import { useAppDispatch } from '../../hooks';
import { addNotification } from '../../store/slices/uiSlice';

interface DocumentUploadProps {
  onComplete: () => void;
}

const DocumentUpload: React.FC<DocumentUploadProps> = ({ onComplete }) => {
  const dispatch = useAppDispatch();
  const [isLoadingLocation, setIsLoadingLocation] = useState(true);
  const [locationEnabled, setLocationEnabled] = useState(false);
  const [locationError, setLocationError] = useState<string | null>(null);
  const [locationCaptured, setLocationCaptured] = useState(false);

  // Capture geo-location on component mount
  useEffect(() => {
    // Check if location was already captured in a previous step
    const existingLocation = sessionStorage.getItem('userGeoLocation');
    if (existingLocation) {
      try {
        const locationData = JSON.parse(existingLocation);
        if (locationData.latitude && locationData.longitude) {
          setLocationEnabled(true);
          setLocationCaptured(true);
          setIsLoadingLocation(false);
          return;
        }
      } catch (e) {
        // Invalid stored data, proceed to capture new location
      }
    }
    captureLocation();
  }, []);

  const captureLocation = () => {
    setIsLoadingLocation(true);
    setLocationError(null);

    if (!navigator.geolocation) {
      setLocationError('Geolocation is not supported by your browser');
      setLocationEnabled(false);
      setIsLoadingLocation(false);
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        // Round to 8 decimal places to match backend DecimalField constraints
        const locationData = {
          latitude: parseFloat(position.coords.latitude.toFixed(8)),
          longitude: parseFloat(position.coords.longitude.toFixed(8)),
          accuracy: position.coords.accuracy,
        };
        
        // Store location in session storage
        sessionStorage.setItem('userGeoLocation', JSON.stringify(locationData));
        setLocationEnabled(true);
        setLocationCaptured(true);
        setIsLoadingLocation(false);
      },
      (error) => {
        let errorMessage = 'Unable to retrieve your location';
        switch (error.code) {
          case error.PERMISSION_DENIED:
            errorMessage = 'Location access denied. Please enable location services to proceed.';
            break;
          case error.POSITION_UNAVAILABLE:
            errorMessage = 'Location information is unavailable.';
            break;
          case error.TIMEOUT:
            errorMessage = 'Location request timed out. Please try again.';
            break;
        }
        setLocationError(errorMessage);
        setLocationEnabled(false);
        setIsLoadingLocation(false);
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 0,
      }
    );
  };

  const handleProceed = () => {
    if (locationEnabled) {
      dispatch(addNotification({ type: 'success', message: 'Location captured successfully', duration: 3000 }));
      onComplete();
    }
  };

  const handleRetryLocation = () => {
    captureLocation();
  };

  return (
    <Box>
      <Typography variant="h6" sx={{ mb: 2 }}>
        Location Verification
      </Typography>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Please enable location services to verify your current position. This is required for the KYC verification process.
      </Typography>

      {/* Location Status Card */}
      <Card 
        variant="outlined" 
        sx={{ 
          mb: 3, 
          p: 3, 
          textAlign: 'center',
          borderColor: locationEnabled ? 'success.main' : locationError ? 'error.main' : 'grey.300',
          bgcolor: locationEnabled ? 'success.light' : locationError ? 'error.light' : 'grey.50',
        }}
      >
        {isLoadingLocation ? (
          <Box>
            <CircularProgress sx={{ mb: 2 }} />
            <Typography variant="body1">
              Detecting your location...
            </Typography>
          </Box>
        ) : locationEnabled ? (
          <Box>
            <CheckCircleIcon sx={{ fontSize: 48, color: 'success.main', mb: 1 }} />
            <Typography variant="h6" color="success.main" sx={{ mb: 1 }}>
              Location Enabled
            </Typography>
            <Typography variant="body2">
              Your location has been successfully captured.
            </Typography>
          </Box>
        ) : (
          <Box>
            <LocationOffIcon sx={{ fontSize: 48, color: 'error.main', mb: 1 }} />
            <Typography variant="h6" color="error.main" sx={{ mb: 1 }}>
              Location Required
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {locationError || 'Please enable location services to proceed with KYC verification.'}
            </Typography>
          </Box>
        )}
      </Card>

      {/* Error Message */}
      {locationError && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {locationError}
        </Alert>
      )}

      {/* Retry Button */}
      {locationError && (
        <Button
          variant="outlined"
          fullWidth
          startIcon={<LocationOnIcon />}
          onClick={handleRetryLocation}
          sx={{ mb: 2 }}
        >
          Retry Location Detection
        </Button>
      )}

      {/* Proceed Button */}
      <Button
        variant="contained"
        fullWidth
        onClick={handleProceed}
        disabled={!locationEnabled || isLoadingLocation}
        startIcon={isLoadingLocation ? <CircularProgress size={20} color="inherit" /> : <LocationOnIcon />}
        sx={{ 
          py: 1.5,
          bgcolor: locationEnabled ? 'primary.main' : 'grey.400',
        }}
      >
        {isLoadingLocation ? 'Detecting...' : locationEnabled ? 'Proceed with Verification' : 'Enable Location to Continue'}
      </Button>

      {/* Info Note */}
      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 2, textAlign: 'center' }}>
        Your location data will be securely stored and used for compliance purposes only.
      </Typography>
    </Box>
  );
};

export default DocumentUpload;

