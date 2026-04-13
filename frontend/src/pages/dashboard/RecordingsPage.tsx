import React, { useEffect, useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  Paper,
  CircularProgress,
  IconButton,
  Tooltip,
  Chip,
  TextField,
} from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import DownloadIcon from '@mui/icons-material/Download';
import VerifiedIcon from '@mui/icons-material/Verified';
import { recordingApi } from '../../services/api';
import { Recording, RecordingStatus } from '../../types';

const statusColors: Record<string, 'default' | 'primary' | 'success' | 'error' | 'warning'> = {
  RECORDING: 'warning',
  PROCESSING: 'primary',
  COMPLETED: 'success',
  FAILED: 'error',
  ARCHIVED: 'default',
};

const RecordingsPage: React.FC = () => {
  const [recordings, setRecordings] = useState<Recording[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchRecordings();
  }, []);

  const fetchRecordings = async () => {
    setIsLoading(true);
    try {
      // Mock data for now - in production would call API
      setRecordings([]);
    } catch (error) {
      console.error('Failed to fetch recordings:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handlePlayRecording = (recording: Recording) => {
    const streamUrl = recordingApi.stream(recording.id);
    window.open(streamUrl, '_blank');
  };

  const handleVerifyHash = async (recording: Recording) => {
    try {
      const response = await recordingApi.verifyHash(recording.id);
      alert(response.data.is_valid ? 'Recording integrity verified!' : 'Hash verification failed!');
    } catch (error) {
      alert('Failed to verify recording hash');
    }
  };

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return 'N/A';
    const mb = bytes / (1024 * 1024);
    return `${mb.toFixed(2)} MB`;
  };

  const formatDuration = (seconds?: number) => {
    if (!seconds) return 'N/A';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <Box>
      <Box sx={{ mb: 3, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Typography variant="h4" sx={{ fontWeight: 600 }}>
          Session Recordings
        </Typography>
      </Box>

      <Card sx={{ mb: 3 }}>
        <CardContent sx={{ py: 2 }}>
          <TextField
            label="Search by Session Reference"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            size="small"
            sx={{ minWidth: 300 }}
          />
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          {isLoading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
              <CircularProgress />
            </Box>
          ) : (
            <>
              <TableContainer component={Paper} elevation={0}>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Session</TableCell>
                      <TableCell>Status</TableCell>
                      <TableCell>Duration</TableCell>
                      <TableCell>Size</TableCell>
                      <TableCell>Hash (SHA256)</TableCell>
                      <TableCell>Created</TableCell>
                      <TableCell align="right">Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {recordings.map((recording) => (
                      <TableRow key={recording.id} hover>
                        <TableCell>{recording.session}</TableCell>
                        <TableCell>
                          <Chip
                            label={recording.status}
                            color={statusColors[recording.status]}
                            size="small"
                          />
                        </TableCell>
                        <TableCell>{formatDuration(recording.duration_seconds)}</TableCell>
                        <TableCell>{formatFileSize(recording.file_size)}</TableCell>
                        <TableCell sx={{ fontFamily: 'monospace', fontSize: '0.75rem' }}>
                          {recording.file_hash_sha256?.substring(0, 16)}...
                        </TableCell>
                        <TableCell>{new Date(recording.created_at).toLocaleString()}</TableCell>
                        <TableCell align="right">
                          <Tooltip title="Play Recording">
                            <IconButton
                              size="small"
                              color="primary"
                              onClick={() => handlePlayRecording(recording)}
                              disabled={recording.status !== 'COMPLETED'}
                            >
                              <PlayArrowIcon />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Verify Hash">
                            <IconButton
                              size="small"
                              onClick={() => handleVerifyHash(recording)}
                              disabled={recording.status !== 'COMPLETED'}
                            >
                              <VerifiedIcon />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Download">
                            <IconButton size="small" disabled={recording.status !== 'COMPLETED'}>
                              <DownloadIcon />
                            </IconButton>
                          </Tooltip>
                        </TableCell>
                      </TableRow>
                    ))}
                    {recordings.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={7} align="center">
                          No recordings found
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
              <TablePagination
                component="div"
                count={recordings.length}
                page={page}
                onPageChange={(_, newPage) => setPage(newPage)}
                rowsPerPage={rowsPerPage}
                onRowsPerPageChange={(e) => {
                  setRowsPerPage(parseInt(e.target.value, 10));
                  setPage(0);
                }}
              />
            </>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default RecordingsPage;

