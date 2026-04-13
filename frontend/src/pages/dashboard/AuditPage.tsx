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
  TextField,
  MenuItem,
  Chip,
  IconButton,
  Tooltip,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import VerifiedUserIcon from '@mui/icons-material/VerifiedUser';
import api from '../../services/api';

interface AuditLog {
  id: string;
  action: string;
  user_email: string;
  ip_address: string;
  session_reference?: string;
  details: Record<string, unknown>;
  created_at: string;
  is_critical: boolean;
}

const actionTypes = [
  { value: '', label: 'All Actions' },
  { value: 'SESSION_CREATED', label: 'Session Created' },
  { value: 'SESSION_STARTED', label: 'Session Started' },
  { value: 'SESSION_ENDED', label: 'Session Ended' },
  { value: 'SESSION_APPROVED', label: 'Session Approved' },
  { value: 'SESSION_REJECTED', label: 'Session Rejected' },
  { value: 'VERIFICATION_COMPLETED', label: 'Verification Completed' },
  { value: 'RECORDING_STARTED', label: 'Recording Started' },
  { value: 'RECORDING_COMPLETED', label: 'Recording Completed' },
  { value: 'LOGIN', label: 'User Login' },
  { value: 'LOGOUT', label: 'User Logout' },
];

const AuditPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(25);
  const [actionFilter, setActionFilter] = useState('');
  const [dateFilter, setDateFilter] = useState('');

  useEffect(() => {
    fetchAuditLogs();
  }, [actionFilter, dateFilter, page, rowsPerPage]);

  const fetchAuditLogs = async () => {
    setIsLoading(true);
    try {
      const params: Record<string, string> = {
        page: String(page + 1),
        page_size: String(rowsPerPage),
      };
      if (actionFilter) params.action = actionFilter;
      if (dateFilter) params.date = dateFilter;

      const response = await api.get('/audit/logs/', { params });
      setLogs(response.data.results || []);
    } catch (error) {
      console.error('Failed to fetch audit logs:', error);
      setLogs([]);
    } finally {
      setIsLoading(false);
    }
  };

  const verifyChainIntegrity = async () => {
    try {
      const response = await api.post('/audit/verify-chain/');
      alert(
        response.data.is_valid
          ? 'Audit chain integrity verified!'
          : 'Chain integrity verification failed - possible tampering detected!'
      );
    } catch (error) {
      alert('Failed to verify chain integrity');
    }
  };

  return (
    <Box>
      <Box sx={{ mb: 3, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Box>
          <Typography variant="h4" sx={{ fontWeight: 600 }}>
            Audit Logs
          </Typography>
          <Typography variant="body2" color="text.secondary">
            RBI Compliance - Immutable audit trail for all KYC operations
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Tooltip title="Verify Chain Integrity">
            <IconButton color="primary" onClick={verifyChainIntegrity}>
              <VerifiedUserIcon />
            </IconButton>
          </Tooltip>
          <Tooltip title="Refresh">
            <IconButton onClick={fetchAuditLogs}>
              <RefreshIcon />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>

      <Card sx={{ mb: 3 }}>
        <CardContent sx={{ py: 2 }}>
          <Box sx={{ display: 'flex', gap: 2 }}>
            <TextField
              select
              label="Action Type"
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              size="small"
              sx={{ minWidth: 200 }}
            >
              {actionTypes.map((option) => (
                <MenuItem key={option.value} value={option.value}>
                  {option.label}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              type="date"
              label="Date"
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
              size="small"
              InputLabelProps={{ shrink: true }}
              sx={{ minWidth: 180 }}
            />
          </Box>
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
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Timestamp</TableCell>
                      <TableCell>Action</TableCell>
                      <TableCell>User</TableCell>
                      <TableCell>Session</TableCell>
                      <TableCell>IP Address</TableCell>
                      <TableCell>Critical</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {logs.map((log) => (
                      <TableRow key={log.id} hover sx={{ bgcolor: log.is_critical ? 'error.light' : 'inherit' }}>
                        <TableCell sx={{ fontFamily: 'monospace', fontSize: '0.75rem' }}>
                          {new Date(log.created_at).toLocaleString()}
                        </TableCell>
                        <TableCell>
                          <Chip label={log.action.replace('_', ' ')} size="small" variant="outlined" />
                        </TableCell>
                        <TableCell>{log.user_email || 'System'}</TableCell>
                        <TableCell>{log.session_reference || '-'}</TableCell>
                        <TableCell sx={{ fontFamily: 'monospace', fontSize: '0.75rem' }}>
                          {log.ip_address || '-'}
                        </TableCell>
                        <TableCell>
                          {log.is_critical && <Chip label="Critical" color="error" size="small" />}
                        </TableCell>
                      </TableRow>
                    ))}
                    {logs.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={6} align="center">
                          No audit logs found
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
              <TablePagination
                component="div"
                count={-1}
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

export default AuditPage;

