import React, { useEffect, useState } from 'react';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  Button,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  CircularProgress,
} from '@mui/material';
import VideoCallIcon from '@mui/icons-material/VideoCall';
import PendingIcon from '@mui/icons-material/Pending';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CancelIcon from '@mui/icons-material/Cancel';
import { useNavigate } from 'react-router-dom';
import { useAppSelector, useAppDispatch } from '../../hooks';
import { fetchSessions } from '../../store/slices/sessionsSlice';
import { Session } from '../../types';

const statusColors: Record<string, 'default' | 'primary' | 'secondary' | 'success' | 'error' | 'warning' | 'info'> = {
  SCHEDULED: 'info',
  WAITING: 'warning',
  IN_PROGRESS: 'primary',
  VERIFICATION_PENDING: 'secondary',
  APPROVED: 'success',
  REJECTED: 'error',
  CANCELLED: 'default',
  EXPIRED: 'default',
};

interface StatCardProps {
  title: string;
  value: number;
  icon: React.ReactNode;
  color: string;
}

const StatCard: React.FC<StatCardProps> = ({ title, value, icon, color }) => (
  <Card>
    <CardContent>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Box>
          <Typography variant="body2" color="text.secondary" gutterBottom>
            {title}
          </Typography>
          <Typography variant="h4" sx={{ fontWeight: 600 }}>
            {value}
          </Typography>
        </Box>
        <Box
          sx={{
            width: 56,
            height: 56,
            borderRadius: 2,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            backgroundColor: `${color}20`,
            color: color,
          }}
        >
          {icon}
        </Box>
      </Box>
    </CardContent>
  </Card>
);

const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const dispatch = useAppDispatch();
  const { user } = useAppSelector((state) => state.auth);
  const { sessions, isLoading } = useAppSelector((state) => state.sessions);
  const [stats, setStats] = useState({ total: 0, pending: 0, approved: 0, rejected: 0 });

  console.log(user, 'the user object in the dashboard page');

  useEffect(() => {
    dispatch(fetchSessions({}));
  }, [dispatch]);

  useEffect(() => {
    if (sessions) {
      setStats({
        total: sessions.length,
        pending: sessions.filter((s) => ['WAITING', 'IN_PROGRESS', 'VERIFICATION_PENDING'].includes(s.status)).length,
        approved: sessions.filter((s) => s.status === 'APPROVED').length,
        rejected: sessions.filter((s) => s.status === 'REJECTED').length,
      });
    }
  }, [sessions]);

  const recentSessions = sessions ? sessions.slice(0, 5) : [];

  return (
    <Box>
      <Box sx={{ mb: 4, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Box>
          <Typography variant="h4" sx={{ fontWeight: 600 }}>
            Welcome, {user?.first_name}!
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Here's an overview of your Video KYC sessions
          </Typography>
        </Box>
        {['BANK_OFFICER', 'BANK_SUPERVISOR', 'ADMIN'].includes(user?.role || '') && (
          <Button variant="contained" startIcon={<VideoCallIcon />} onClick={() => navigate('/sessions')}>
            View Sessions
          </Button>
        )}
      </Box>

      {/* Stats Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard title="Total Sessions" value={stats.total} icon={<VideoCallIcon />} color="#1976d2" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard title="Pending" value={stats.pending} icon={<PendingIcon />} color="#ed6c02" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard title="Approved" value={stats.approved} icon={<CheckCircleIcon />} color="#2e7d32" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard title="Rejected" value={stats.rejected} icon={<CancelIcon />} color="#d32f2f" />
        </Grid>
      </Grid>

      {/* Recent Sessions Table */}
      <Card>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 2 }}>
            Recent Sessions
          </Typography>
          {isLoading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
              <CircularProgress />
            </Box>
          ) : (
            <TableContainer component={Paper} elevation={0}>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Reference</TableCell>
                    <TableCell>Customer</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Created</TableCell>
                    <TableCell align="right">Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {recentSessions.map((session: Session) => (
                    <TableRow key={session.id} hover>
                      <TableCell>{session.reference_number}</TableCell>
                      <TableCell>
                        {session.customer?.first_name} {session.customer?.last_name}
                      </TableCell>
                      <TableCell>
                        <Chip label={session.status.replace('_', ' ')} color={statusColors[session.status]} size="small" />
                      </TableCell>
                      <TableCell>{new Date(session.created_at).toLocaleDateString()}</TableCell>
                      <TableCell align="right">
                        <Button size="small" onClick={() => navigate(`/sessions/${session.id}`)}>
                          View
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                  {recentSessions.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={5} align="center">
                        No sessions found
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default DashboardPage;

