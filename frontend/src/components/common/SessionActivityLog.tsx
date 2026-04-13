import React from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
} from '@mui/material';
import {
  VideoCall as VideoCallIcon,
  CameraAlt as CameraAltIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Fingerprint as FingerprintIcon,
  Mic as MicIcon,
  PlayArrow as PlayArrowIcon,
  Stop as StopIcon,
  StopCircle as StopCircleIcon,
  ThumbUp as ThumbUpIcon,
  ThumbDown as ThumbDownIcon,
  Description as DescriptionIcon,
  Person as PersonIcon,
} from '@mui/icons-material';
import { SessionActionLog } from '../../types';

// Action type to icon and color mapping
const getActionConfig = (action: string) => {
  const configMap: Record<string, { icon: React.ReactNode; color: string; label: string }> = {
    SESSION_STARTED: { icon: <PersonIcon />, color: 'primary', label: 'Session Started' },
    SESSION_ENDED: { icon: <PersonIcon />, color: 'default', label: 'Session Ended' },
    CALL_STARTED: { icon: <VideoCallIcon />, color: 'success', label: 'Video Call Started' },
    CALL_ENDED: { icon: <StopIcon />, color: 'error', label: 'Video Call Ended' },
    CONSENT_GIVEN: { icon: <CheckCircleIcon />, color: 'success', label: 'Consent Given' },
    ID_DOCUMENT_UPLOADED: { icon: <DescriptionIcon />, color: 'info', label: 'ID Document Uploaded' },
    ID_VERIFIED: { icon: <CheckCircleIcon />, color: 'success', label: 'ID Verified' },
    PAN_CAPTURED: { icon: <DescriptionIcon />, color: 'info', label: 'PAN Captured' },
    FACE_CAPTURED: { icon: <CameraAltIcon />, color: 'info', label: 'Face Captured' },
    FACE_MATCHED: { icon: <FingerprintIcon />, color: 'success', label: 'Face Matched' },
    PAN_FACE_MATCHED: { icon: <FingerprintIcon />, color: 'success', label: 'PAN-Face Matched' },
    PHRASE_GENERATED: { icon: <MicIcon />, color: 'info', label: 'Phrase Generated' },
    PHRASE_VERIFIED: { icon: <CheckCircleIcon />, color: 'success', label: 'Phrase Verified' },
    MOVEMENT_TRIGGERED: { icon: <PlayArrowIcon />, color: 'warning', label: 'Movement Triggered' },
    MOVEMENT_VERIFIED: { icon: <CheckCircleIcon />, color: 'success', label: 'Movement Verified' },
    PHOTO_CAPTURED: { icon: <CameraAltIcon />, color: 'info', label: 'Photo Captured' },
    RECORDING_STARTED: { icon: <VideoCallIcon />, color: 'warning', label: 'Recording Started' },
    RECORDING_STOPPED: { icon: <StopCircleIcon />, color: 'warning', label: 'Recording Stopped' },
    RECORDING_CAPTURED: { icon: <VideoCallIcon />, color: 'success', label: 'Recording Captured' },
    KYC_APPROVED: { icon: <ThumbUpIcon />, color: 'success', label: 'KYC Approved' },
    KYC_REJECTED: { icon: <ThumbDownIcon />, color: 'error', label: 'KYC Rejected' },
  };

  return configMap[action] || { icon: <ErrorIcon />, color: 'default', label: action };
};

// Extract match score from description or metadata
const extractMatchScore = (description: string, metadata?: Record<string, unknown>): number | null => {
  // Try to extract from description
  const scoreMatch = description.match(/Score:\s*([\d.]+)%/);
  if (scoreMatch) {
    return parseFloat(scoreMatch[1]);
  }
  
  // Try to extract from metadata
  if (metadata) {
    if (metadata.match_score !== undefined) {
      const rawScore = metadata.match_score;
      // If score > 1, it's already in percentage format (e.g., 12.44 for 12.44%), so don't multiply
      // If score <= 1, it's a decimal (e.g., 0.1244 for 12.44%), so multiply by 100
      return typeof rawScore === 'number' ? (rawScore > 1 ? rawScore : rawScore * 100) : null;
    }
    if (metadata.face_match_score !== undefined) {
      const rawScore = metadata.face_match_score;
      // If score > 1, it's already in percentage format (e.g., 12.44 for 12.44%), so don't multiply
      // If score <= 1, it's a decimal (e.g., 0.1244 for 12.44%), so multiply by 100
      return typeof rawScore === 'number' ? (rawScore > 1 ? rawScore : rawScore * 100) : null;
    }
  }
  
  return null;
};

interface SessionActivityLogProps {
  logs: SessionActionLog[];
  isLoading?: boolean;
  faceMatchScore?: number | null;
}

const SessionActivityLog: React.FC<SessionActivityLogProps> = ({ 
  logs, 
  isLoading = false,
  faceMatchScore 
}) => {
  // Debug logging
  
  // Ensure logs is always an array
  const logsArray = Array.isArray(logs) ? logs : [];
  
  // Find the latest match score from logs (prefer PAN_FACE_MATCHED, then FACE_MATCHED)
  const getLatestMatchScore = (): number | null => {
    if (!logsArray || logsArray.length === 0) return null;
    
    // Filter for face match related logs and get the most recent one
    const faceMatchLogs = logsArray
      .filter(log => log.action === 'PAN_FACE_MATCHED' || log.action === 'FACE_MATCHED')
      .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
    
    if (faceMatchLogs.length > 0) {
      const latestLog = faceMatchLogs[0];
      const score = extractMatchScore(latestLog.description, latestLog.metadata);
      if (score !== null) return score;
    }
    
    return null;
  };
  
  // Use the latest match score from logs if faceMatchScore prop is not provided or is older
  const latestLogMatchScore = getLatestMatchScore();
  const displayMatchScore = faceMatchScore !== undefined && faceMatchScore !== null ? faceMatchScore : latestLogMatchScore;
  
  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (logsArray.length === 0) {
    return (
      <Card>
        <CardContent>
          <Typography color="text.secondary" align="center">
            No activity logs available for this session.
          </Typography>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 2 }}>
          Session Activity Timeline
        </Typography>
        
        {/* Match Score Summary - show latest match score from logs or prop */}
        {displayMatchScore !== null && (
          <Box sx={{ mb: 3, p: 2, bgcolor: 'background.default', borderRadius: 1 }}>
            <Typography variant="subtitle2" color="text.secondary">
              Face Match Score
            </Typography>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Typography 
                variant="h4" 
                sx={{ 
                  color: displayMatchScore >= 80 ? 'success.main' : displayMatchScore >= 50 ? 'warning.main' : 'error.main'
                }}
              >
                {displayMatchScore.toFixed(1)}%
              </Typography>
              <Chip 
                label={displayMatchScore >= 80 ? 'Match' : displayMatchScore >= 50 ? 'Review' : 'No Match'} 
                color={displayMatchScore >= 80 ? 'success' : displayMatchScore >= 50 ? 'warning' : 'error'}
                size="small"
              />
            </Box>
          </Box>
        )}
        
        <Box sx={{ position: 'relative', ml: 2 }}>
          {/* Timeline line */}
          <Box
            sx={{
              position: 'absolute',
              left: '15px',
              top: 0,
              bottom: 0,
              width: '2px',
              bgcolor: 'divider',
            }}
          />
          
          {logsArray.map((log, index) => {
            const config = getActionConfig(log.action);
            const matchScore = extractMatchScore(log.description, log.metadata);
            
            return (
              <Box 
                key={log.id} 
                sx={{ 
                  display: 'flex', 
                  gap: 2, 
                  mb: index < logs.length - 1 ? 2 : 0,
                  position: 'relative',
                }}
              >
                {/* Timeline dot */}
                <Box
                  sx={{
                    width: 32,
                    height: 32,
                    borderRadius: '50%',
                    bgcolor: `${config.color}.main`,
                    color: 'white',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0,
                    zIndex: 1,
                    '& svg': { fontSize: 18 },
                  }}
                >
                  {config.icon}
                </Box>
                
                {/* Content */}
                <Box sx={{ flex: 1, pb: index < logs.length - 1 ? 2 : 0 }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                    <Typography variant="subtitle2">
                      {config.label}
                    </Typography>
                    {matchScore !== null && (
                      <Chip 
                        label={`${matchScore.toFixed(1)}%`}
                        size="small"
                        color={matchScore >= 80 ? 'success' : matchScore >= 50 ? 'warning' : 'error'}
                        variant="outlined"
                      />
                    )}
                  </Box>
                  <Typography variant="body2" color="text.secondary">
                    {log.description}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {new Date(log.created_at).toLocaleString()}
                  </Typography>
                  
                  {/* Show metadata details if available */}
                  {log.metadata && Object.keys(log.metadata).length > 0 && (
                    <Box sx={{ mt: 0.5 }}>
                      {Object.entries(log.metadata).map(([key, value]) => {
                        if (key === 'match_score' || key === 'face_match_score') return null; // Already shown as chip
                        return (
                          <Typography key={key} variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                            {key}: {String(value)}
                          </Typography>
                        );
                      })}
                    </Box>
                  )}
                </Box>
              </Box>
            );
          })}
        </Box>
      </CardContent>
    </Card>
  );
};

export default SessionActivityLog;
