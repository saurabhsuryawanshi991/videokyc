import React, { useEffect, useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Chip,
  TextField,
  MenuItem,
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
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Snackbar,
  Alert,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import RefreshIcon from '@mui/icons-material/Refresh';
import VideoCallIcon from '@mui/icons-material/VideoCall';
import VisibilityIcon from '@mui/icons-material/Visibility';
import SearchIcon from '@mui/icons-material/Search';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import CheckIcon from '@mui/icons-material/Check';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import WarningIcon from '@mui/icons-material/Warning';
import { useNavigate } from 'react-router-dom';
import { useAppSelector, useAppDispatch } from '../../hooks';
import { fetchSessions, adminCreateSession, checkCustomerSessions, searchDLPCustomers, clearCustomerCheck, clearDLPSearchResults } from '../../store/slices/sessionsSlice';
import { Session, SessionStatus } from '../../types';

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

const statusOptions: { value: string; label: string }[] = [
  { value: '', label: 'All Status' },
  { value: 'SCHEDULED', label: 'Scheduled' },
  { value: 'WAITING', label: 'Waiting' },
  { value: 'IN_PROGRESS', label: 'In Progress' },
  { value: 'VERIFICATION_PENDING', label: 'Verification Pending' },
  { value: 'APPROVED', label: 'Approved' },
  { value: 'REJECTED', label: 'Rejected' },
];

const SessionsPage: React.FC = () => {
  const navigate = useNavigate();
  const dispatch = useAppDispatch();
  const { sessions, isLoading, pagination, error, customerCheck, isCheckingCustomer, dlpSearchResults } = useAppSelector((state) => state.sessions);
  const { user } = useAppSelector((state) => state.auth);
  const [statusFilter, setStatusFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [openNewSessionDialog, setOpenNewSessionDialog] = useState(false);
  const [dlpSearchQuery, setDlpSearchQuery] = useState('');
  const [selectedDLPCustomer, setSelectedDLPCustomer] = useState<{
    first_name: string;
    last_name: string;
    email: string;
    mobile: string;
    application_id?: string;
  } | null>(null);
  const [formData, setFormData] = useState({
    customer_email: '',
    customer_phone: '',
    customer_first_name: '',
    customer_last_name: '',
    scheduled_at: '',
    application_id: '',
  });
  const [searchType, setSearchType] = useState<'mobile' | 'email'>('email');
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dlpSearchAttempted, setDlpSearchAttempted] = useState(false);
  const [snackbar, setSnackbar] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'error' | 'info';
  }>({
    open: false,
    message: '',
    severity: 'success',
  });
  const [copiedSessionId, setCopiedSessionId] = useState<string | null>(null);

  const handleCopyLink = (session: Session) => {
    const link = `${window.location.origin}/kycvideocall/join/${session.id}`;
    navigator.clipboard.writeText(link);
    setCopiedSessionId(session.id);
    setTimeout(() => setCopiedSessionId(null), 2000);
  };

  useEffect(() => {
    const params: Record<string, string> = {};
    if (statusFilter) params.status = statusFilter;
    if (searchQuery) params.search = searchQuery;
    params.page = String(page + 1);
    params.page_size = String(rowsPerPage);
    console.log('Fetching sessions with params:', params);
    dispatch(fetchSessions(params));
  }, [dispatch, statusFilter, page, rowsPerPage, searchQuery]);

  const handleRefresh = () => {
    const params: Record<string, string> = {};
    if (statusFilter) params.status = statusFilter;
    if (searchQuery) params.search = searchQuery;
    params.page = String(page + 1);
    params.page_size = String(rowsPerPage);
    console.log('Refreshing sessions with params:', params);
    dispatch(fetchSessions(params));
  };

  const handleJoinSession = (session: Session) => {
    if (user?.role === 'CUSTOMER') {
      navigate(`/kyc/customer/${session.id}`);
    } else {
      navigate(`/kyc/officer/${session.id}`);
    }
  };

  const handleNewSession = () => {
    setOpenNewSessionDialog(true);
    setDlpSearchAttempted(false);
    setFormData({
      customer_email: '',
      customer_phone: '',
      customer_first_name: '',
      customer_last_name: '',
      scheduled_at: '',
      application_id: ''
    });
    setFormErrors({});
    setDlpSearchQuery('');
    setSelectedDLPCustomer(null);
    setSearchType('email');
  };

  const handleCloseDialog = () => {
    setOpenNewSessionDialog(false);
    setDlpSearchAttempted(false);
    setFormData({
      customer_email: '',
      customer_phone: '',
      customer_first_name: '',
      customer_last_name: '',
      scheduled_at: '',
      application_id: ''
    });
    setFormErrors({});
    setDlpSearchQuery('');
    setSelectedDLPCustomer(null);
    setSearchType('email');
  };

  const handleFormChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    // Clear error for this field
    if (formErrors[name]) {
      setFormErrors((prev) => {
        const newErrors = { ...prev };
        delete newErrors[name];
        return newErrors;
      });
    }
    // Clear customer check when email changes
    if (name === 'customer_email') {
      // We don't clear it immediately to allow checking
    }
  };

  const handleCheckCustomer = async () => {
    if (!formData.customer_email) {
      setFormErrors({ customer_email: 'Email is required to check customer' });
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.customer_email)) {
      setFormErrors({ customer_email: 'Invalid email format' });
      return;
    }
    
    try {
      const result = await dispatch(checkCustomerSessions(formData.customer_email)).unwrap();
      // Populate form with customer data if customer exists and fields are empty
      if (result.customer_exists && result.customer) {
        setFormData(prev => ({
          ...prev,
          // Only populate if current values are empty to preserve manual edits
          customer_first_name: prev.customer_first_name || result.customer.first_name || '',
          customer_last_name: prev.customer_last_name || result.customer.last_name || '',
          customer_phone: prev.customer_phone || result.customer.phone || '',
        }));
      }
    } catch (err) {
      // Error is handled by the slice
    }
  };

  const handleDLPSearch = async () => {

    if (!dlpSearchQuery || dlpSearchQuery.length < 2) {
      setFormErrors({ ...formErrors, dlp_search: 'Enter at least 2 characters to search' });
      return;
    }
    setDlpSearchAttempted(true);
    
    try {
      await dispatch(searchDLPCustomers({ searchQuery: dlpSearchQuery, searchType })).unwrap();
    } catch (err) {
      // Error is handled by the slice
    }
  };

  const handleSelectDLPCustomer = (customer: {
    first_name: string;
    last_name: string;
    email: string;
    mobile: string;
    application_id?: string;
  }) => {
    // First reset the search attempt flag to prevent "no customer found" message
    setDlpSearchAttempted(false);
    // Then clear search results
    dispatch(clearDLPSearchResults());
    // Clear customer check
    dispatch(clearCustomerCheck());
    // Then set the selected customer and populate form
    setSelectedDLPCustomer(customer);
    setDlpSearchQuery('');
    setFormData(prev => ({
      ...prev,
      customer_first_name: customer.first_name,
      customer_last_name: customer.last_name,
      customer_email: customer.email,
      customer_phone: customer.mobile,
      application_id: customer.application_id || '',
    }));
  };

  const validateForm = () => {
    const errors: Record<string, string> = {};

    if (!formData.customer_email) {
      errors.customer_email = 'Email is required';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.customer_email)) {
      errors.customer_email = 'Invalid email format';
    }

    // Phone is optional but validate format if provided
    if (formData.customer_phone && !/^\+?[\d\s-()]+$/.test(formData.customer_phone)) {
      errors.customer_phone = 'Invalid phone format';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async () => {
    if (!validateForm()) {
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await dispatch(adminCreateSession(formData)).unwrap();

      // Show success message with email notification info
      let message = 'Session created successfully!';
      const emailSent = result.email_sent;
      const sessionUrl = `${window.location.origin}/kycvideocall/join/${result.session?.id}`;

      if (result.customer_created && result.temporary_password) {
        // New customer - show password and email info
        setTimeout(() => {
          alert(
            `✅ Session Created Successfully!\n\n` +
            `📧 Customer Email: ${formData.customer_email}\n` +
            `🔑 Temporary Password: ${result.temporary_password}\n` +
            `📤 Email Sent: ${emailSent ? 'Yes' : 'No'}\n\n` +
            `🔗 Session Join Link:\n${sessionUrl}\n\n` +
            `${emailSent
              ? '✉️ An email with OTP has been sent to the customer.'
              : '⚠️ Email could not be sent. Please share the link manually.'}`
          );
        }, 500);
        message = emailSent
          ? 'Session created! Email with OTP sent to customer.'
          : 'Session created! Please share the join link with customer.';
      } else {
        // Existing customer
        setTimeout(() => {
          alert(
            `✅ Session Created Successfully!\n\n` +
            `📧 Customer: ${formData.customer_email}\n` +
            `📤 Email Sent: ${emailSent ? 'Yes' : 'No'}\n\n` +
            `🔗 Session Join Link:\n${sessionUrl}\n\n` +
            `${emailSent
              ? '✉️ An email with OTP has been sent to the customer.'
              : '⚠️ Email could not be sent. Please share the link manually.'}`
          );
        }, 500);
        message = emailSent
          ? 'Session created! Email with OTP sent to customer.'
          : 'Session created! Please share the join link with customer.';
      }

      setSnackbar({
        open: true,
        message,
        severity: 'success',
      });

      // Close dialog
      handleCloseDialog();

      // Refresh sessions list
      const params: Record<string, string> = {};
      if (statusFilter) params.status = statusFilter;
      params.page = String(page + 1);
      params.page_size = String(rowsPerPage);
      dispatch(fetchSessions(params));
    } catch (err: any) {
      // Handle errors
      if (err && typeof err === 'object') {
        // Backend validation errors
        const backendErrors: Record<string, string> = {};
        Object.keys(err).forEach((key) => {
          if (Array.isArray(err[key])) {
            backendErrors[key] = err[key][0];
          } else {
            backendErrors[key] = String(err[key]);
          }
        });
        setFormErrors(backendErrors);

        // Show error snackbar if no field-specific errors
        if (Object.keys(backendErrors).length === 0) {
          setSnackbar({
            open: true,
            message: 'Failed to create session. Please try again.',
            severity: 'error',
          });
        }
      } else {
        setSnackbar({
          open: true,
          message: `Failed to create session: ${err || 'Unknown error'}`,
          severity: 'error',
        });
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Box>
      <Box sx={{ mb: 3, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Typography variant="h4" sx={{ fontWeight: 600 }}>
          KYC Sessions
        </Typography>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Tooltip title="Refresh">
            <IconButton onClick={handleRefresh}>
              <RefreshIcon />
            </IconButton>
          </Tooltip>
          {['ADMIN', 'BANK_SUPERVISOR', 'BANK_OFFICER'].includes(user?.role || '') && (
            <Button
              variant="contained"
              startIcon={<AddIcon />}
              onClick={handleNewSession}
            >
              New Session
            </Button>
          )}
        </Box>
      </Box>

      <Card sx={{ mb: 3 }}>
        <CardContent sx={{ py: 2 }}>
          <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
            <TextField
              select
              label="Status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              size="small"
              sx={{ minWidth: 180 }}
            >
              {statusOptions.map((option) => (
                <MenuItem key={option.value} value={option.value}>
                  {option.label}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label="Search"
              placeholder="Search by email, mobile, or reference number"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              size="small"
              sx={{ minWidth: 280 }}
              InputProps={{
                endAdornment: searchQuery ? (
                  <IconButton size="small" onClick={() => setSearchQuery('')}>
                    ✕
                  </IconButton>
                ) : null
              }}
            />
            <Button
              variant="outlined"
              onClick={handleRefresh}
              startIcon={<RefreshIcon />}
              size="small"
            >
              Refresh
            </Button>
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
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Reference</TableCell>
                      <TableCell>Customer</TableCell>
                      <TableCell>Customer Email</TableCell>
                      <TableCell>Customer Mobile</TableCell>
                      <TableCell>Officer</TableCell>
                      <TableCell>Status</TableCell>
                      <TableCell>Consent</TableCell>
                      <TableCell>Verifications</TableCell>
                      <TableCell>Created</TableCell>
                      <TableCell align="right">Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {sessions.map((session: Session) => (
                      <TableRow key={session.id} hover>
                        <TableCell>{session.reference_number}</TableCell>
                        <TableCell>
                          {session.customer?.full_name}
                        </TableCell>
                        <TableCell>
                          {session.customer?.email || '-'}
                        </TableCell>
                        <TableCell>
                          {session.customer?.phone || '-'}
                        </TableCell>
                        <TableCell>
                          {session.bank_officer
                            ? `${session.bank_officer.first_name} ${session.bank_officer.last_name}`
                            : '-'}
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={session.status.replace('_', ' ')}
                            color={statusColors[session.status]}
                            size="small"
                          />
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={session.consent_given ? 'Given' : 'Not Given'}
                            color={session.consent_given ? 'success' : 'error'}
                            size="small"
                            icon={session.consent_given ? <CheckCircleIcon /> : undefined}
                          />
                        </TableCell>
                        <TableCell>
                          <Box sx={{ display: 'flex', gap: 0.5 }}>
                            <Chip label="ID" size="small" color={session.id_verified ? 'success' : 'default'} variant="outlined" />
                            <Chip label="Face" size="small" color={session.face_matched ? 'success' : 'default'} variant="outlined" />
                            <Chip label="Phrase" size="small" color={session.phrase_verified ? 'success' : 'default'} variant="outlined" />
                          </Box>
                        </TableCell>
                        <TableCell>{new Date(session.created_at).toLocaleString()}</TableCell>
                        <TableCell align="right">
                          <Tooltip title="View Details">
                            <IconButton size="small" onClick={() => navigate(`/sessions/${session.id}`)}>
                              <VisibilityIcon />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title={copiedSessionId === session.id ? 'Copied!' : 'Copy Join Link'}>
                            <IconButton size="small" onClick={() => handleCopyLink(session)} color={copiedSessionId === session.id ? 'success' : 'default'}>
                              {copiedSessionId === session.id ? <CheckIcon /> : <ContentCopyIcon />}
                            </IconButton>
                          </Tooltip>
                          {['WAITING', 'IN_PROGRESS'].includes(session.status) && (
                            <Tooltip title={session.consent_given ? 'Join Session' : 'Cannot join: Customer consent required'}>
                              <span>
                                <IconButton 
                                  size="small" 
                                  color="primary" 
                                  onClick={() => handleJoinSession(session)}
                                  disabled={!session.consent_given}
                                >
                                  <VideoCallIcon />
                                </IconButton>
                              </span>
                            </Tooltip>
                          )}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
              <TablePagination
                component="div"
                count={pagination.count}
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

      {/* New Session Dialog */}
      <Dialog
        open={openNewSessionDialog}
        onClose={handleCloseDialog}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Create New KYC Session</DialogTitle>
        <DialogContent>
          <Box sx={{ pt: 2 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
              Enter customer details to create a new KYC session. If the customer doesn't exist,
              a new account will be created automatically.
            </Typography>

            {/* DLP Customer Search - Search by Mobile or Email */}
            <Box sx={{ mb: 2 }}>
              <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
                Search Customer from DLP Database:
              </Typography>
              <Box sx={{ display: 'flex', gap: 1, mb: 1 }}>
                <Button
                  variant={searchType === 'email' ? 'contained' : 'outlined'}
                  size="small"
                  onClick={() => setSearchType('email')}
                >
                  By Email
                </Button>
                <Button
                  variant={searchType === 'mobile' ? 'contained' : 'outlined'}
                  size="small"
                  onClick={() => setSearchType('mobile')}
                >
                  By Mobile
                </Button>
              </Box>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <TextField
                  fullWidth
                  size="small"
                  placeholder={searchType === 'email' ? 'Enter email to search...' : 'Enter mobile number to search...'}
                  value={dlpSearchQuery}
                  onChange={(e) => setDlpSearchQuery(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleDLPSearch()}
                  disabled={isCheckingCustomer}
                />
                <Button
                  variant="contained"
                  onClick={handleDLPSearch}
                  disabled={isCheckingCustomer || !dlpSearchQuery}
                >
                  Search
                </Button>
              </Box>
              
              {/* DLP Search Results */}
              {dlpSearchResults.length > 0 && (
                <Box sx={{ mt: 2, maxHeight: 200, overflowY: 'auto', border: 1, borderColor: 'divider', borderRadius: 1 }}>
                  {dlpSearchResults.map((customer) => (
                    <Box
                      key={customer.application_id}
                      onClick={() => handleSelectDLPCustomer(customer)}
                      sx={{
                        p: 1.5,
                        cursor: 'pointer',
                        borderBottom: 1,
                        borderColor: 'divider',
                        '&:hover': { bgcolor: 'action.hover' },
                      }}
                    >
                      <Typography variant="body2">
                        <strong>{customer.first_name} {customer.last_name}</strong>
                        {customer.application_id && (
                          <Chip label={`ID: ${customer.application_id}`} size="small" sx={{ ml: 1, height: 20 }} />
                        )}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        📧 {customer.email} | 📱 {customer.mobile}
                      </Typography>
                    </Box>
                  ))}
                </Box>
              )}
              
              {/* No Customer Found Message */}
              {dlpSearchAttempted && !selectedDLPCustomer && dlpSearchResults.length === 0 && !isCheckingCustomer && (
                <Box sx={{ mt: 2, p: 2, bgcolor: 'error.light', borderRadius: 1 }}>
                  <Typography variant="body2" color="error.contrastText">
                    No customer found for the given {searchType === 'email' ? 'email' : 'mobile number'}. Please check and try again.
                  </Typography>
                </Box>
              )}
              
              {selectedDLPCustomer && (
                <Typography variant="body2" color="success.main" sx={{ mt: 1 }}>
                  ✓ Selected: {selectedDLPCustomer.first_name} {selectedDLPCustomer.last_name} ({selectedDLPCustomer.email})
                </Typography>
              )}
            </Box>

            {/* Customer Check Results */}
            {customerCheck && (
              <Box sx={{ mb: 2, p: 2, bgcolor: customerCheck.has_active_sessions ? 'warning.light' : 'success.light', borderRadius: 1 }}>
                <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                  {customerCheck.message}
                </Typography>
                {customerCheck.customer_exists && (
                  <>
                    <Typography variant="body2" sx={{ mt: 1 }}>
                      <strong>Customer:</strong> {customerCheck.customer?.first_name} {customerCheck.customer?.last_name} ({customerCheck.customer?.email})
                    </Typography>
                    <Typography variant="body2">
                      <strong>KYC Status:</strong> {customerCheck.customer?.is_kyc_complete ? 'Completed' : 'Not Complete'}
                    </Typography>
                  </>
                )}
                {customerCheck.existing_sessions.length > 0 && (
                  <Box sx={{ mt: 2 }}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                      Existing Sessions:
                    </Typography>
                    {customerCheck.existing_sessions.map((session: any) => (
                      <Box key={session.id} sx={{ mt: 1, p: 1, bgcolor: 'background.paper', borderRadius: 1 }}>
                        <Typography variant="body2">
                          <strong>ID:</strong> {session.id.slice(0, 8)}... | <strong>Status:</strong> {session.status} | <strong>Created:</strong> {new Date(session.created_at).toLocaleDateString()}
                        </Typography>
                        {session.bank_officer && (
                          <Typography variant="body2">
                            <strong>Officer:</strong> {session.bank_officer.first_name} {session.bank_officer.last_name}
                          </Typography>
                        )}
                      </Box>
                    ))}
                  </Box>
                )}
              </Box>
            )}

            <TextField
              fullWidth
              required
              label="Customer Email"
              name="customer_email"
              type="email"
              value={formData.customer_email}
              onChange={handleFormChange}
              // onBlur={handleCheckCustomer}
              error={!!formErrors.customer_email}
              helperText={formErrors.customer_email || 'Required - Email for the session'}
              placeholder="customer@example.com"
              sx={{ mb: 2 }}
              disabled={isSubmitting}
            />

            {/* Customer Check Results - Only show when not selected from DLP */}
            {customerCheck && !selectedDLPCustomer && (
              <Box sx={{ mb: 2, p: 2, bgcolor: customerCheck.has_active_sessions ? 'warning.light' : 'success.light', borderRadius: 1 }}>
                <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                  {customerCheck.message}
                </Typography>
                {customerCheck.customer_exists && (
                  <>
                    <Typography variant="body2" sx={{ mt: 1 }}>
                      <strong>Customer:</strong> {customerCheck.customer?.first_name} {customerCheck.customer?.last_name} ({customerCheck.customer?.email})
                    </Typography>
                    <Typography variant="body2">
                      <strong>KYC Status:</strong> {customerCheck.customer?.is_kyc_complete ? 'Completed' : 'Not Complete'}
                    </Typography>
                  </>
                )}
                {customerCheck.existing_sessions.length > 0 && (
                  <Box sx={{ mt: 2 }}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                      Existing Sessions:
                    </Typography>
                    {customerCheck.existing_sessions.map((session: any) => (
                      <Box key={session.id} sx={{ mt: 1, p: 1, bgcolor: 'background.paper', borderRadius: 1 }}>
                        <Typography variant="body2">
                          <strong>ID:</strong> {session.id.slice(0, 8)}... | <strong>Status:</strong> {session.status} | <strong>Created:</strong> {new Date(session.created_at).toLocaleDateString()}
                        </Typography>
                        {session.bank_officer && (
                          <Typography variant="body2">
                            <strong>Officer:</strong> {session.bank_officer.first_name} {session.bank_officer.last_name}
                          </Typography>
                        )}
                      </Box>
                    ))}
                  </Box>
                )}
              </Box>
            )}

            <TextField
              fullWidth
              label="Customer Phone"
              name="customer_phone"
              type="tel"
              value={formData.customer_phone}
              onChange={handleFormChange}
              error={!!formErrors.customer_phone}
              helperText={formErrors.customer_phone || 'Optional'}
              placeholder="+91 9876543210"
              sx={{ mb: 2 }}
              disabled={isSubmitting}
            />

            <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
              <TextField
                fullWidth
                label="First Name"
                name="customer_first_name"
                value={formData.customer_first_name}
                onChange={handleFormChange}
                error={!!formErrors.customer_first_name}
                helperText={formErrors.customer_first_name || 'Required for new customers'}
                placeholder="John"
                disabled={isSubmitting}
              />

              <TextField
                fullWidth
                label="Last Name"
                name="customer_last_name"
                value={formData.customer_last_name}
                onChange={handleFormChange}
                error={!!formErrors.customer_last_name}
                helperText={formErrors.customer_last_name || 'Required for new customers'}
                placeholder="Doe"
                disabled={isSubmitting}
              />
            </Box>

            {/* Quick Schedule Options */}
            <Box sx={{ mb: 2 }}>
              <Typography variant="subtitle2" sx={{ mb: 1 }}>
                Quick Schedule:
              </Typography>
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                <Button
                  variant="outlined"
                  size="small"
                  onClick={() => {
                    const now = new Date();

                    // Add 10 minutes
                    now.setMinutes(now.getMinutes() + 10);

                    // Convert to IST and format as YYYY-MM-DDTHH:mm
                    const istString = new Intl.DateTimeFormat("en-CA", {
                      timeZone: "Asia/Kolkata",
                      year: "numeric",
                      month: "2-digit",
                      day: "2-digit",
                      hour: "2-digit",
                      minute: "2-digit",
                      hour12: false,
                    })
                      .format(now)
                      .replace(",", "")
                      .replace(" ", "T");

                    setFormData(prev => ({
                      ...prev,
                      scheduled_at: istString,
                    }));
                  }}
                  disabled={isSubmitting}
                >
                  10 Minutes
                </Button>
                <Button
                  variant="outlined"
                  size="small"
                  onClick={() => {
                    const now = new Date();

                    // Add 10 minutes
                    now.setMinutes(now.getMinutes() + 20);

                    // Convert to IST and format as YYYY-MM-DDTHH:mm
                    const istString = new Intl.DateTimeFormat("en-CA", {
                      timeZone: "Asia/Kolkata",
                      year: "numeric",
                      month: "2-digit",
                      day: "2-digit",
                      hour: "2-digit",
                      minute: "2-digit",
                      hour12: false,
                    })
                      .format(now)
                      .replace(",", "")
                      .replace(" ", "T");

                    setFormData(prev => ({
                      ...prev,
                      scheduled_at: istString,
                    }));
                  }}
                  disabled={isSubmitting}
                >
                  20 Minutes
                </Button>
                <Button
                  variant="outlined"
                  size="small"
                  onClick={() => {
                    const now = new Date();

                    // Add 10 minutes
                    now.setMinutes(now.getMinutes() + 30);

                    // Convert to IST and format as YYYY-MM-DDTHH:mm
                    const istString = new Intl.DateTimeFormat("en-CA", {
                      timeZone: "Asia/Kolkata",
                      year: "numeric",
                      month: "2-digit",
                      day: "2-digit",
                      hour: "2-digit",
                      minute: "2-digit",
                      hour12: false,
                    })
                      .format(now)
                      .replace(",", "")
                      .replace(" ", "T");

                    setFormData(prev => ({
                      ...prev,
                      scheduled_at: istString,
                    }));
                  }}
                  disabled={isSubmitting}
                >
                  30 Minutes
                </Button>
                {formData.scheduled_at && (
                  <Button
                    variant="text"
                    size="small"
                    color="error"
                    onClick={() => {
                      setFormData(prev => ({ ...prev, scheduled_at: '' }));
                    }}
                    disabled={isSubmitting}
                  >
                    Clear
                  </Button>
                )}
              </Box>
              {formData.scheduled_at && (
                <Typography variant="body2" color="primary" sx={{ mt: 1 }}>
                  Scheduled for: {new Date(formData.scheduled_at).toLocaleString()}
                </Typography>
              )}
            </Box>

            <TextField
              fullWidth
              label="Scheduled Date & Time"
              name="scheduled_at"
              type="datetime-local"
              value={formData.scheduled_at}
              onChange={handleFormChange}
              error={!!formErrors.scheduled_at}
              helperText={formErrors.scheduled_at || 'Optional - Leave empty for immediate scheduling'}
              InputLabelProps={{ shrink: true }}
              disabled={isSubmitting}
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseDialog} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={handleSubmit}
            disabled={isSubmitting}
          >
            {isSubmitting ? <CircularProgress size={24} color="inherit" /> : 'Create Session'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Success/Error Snackbar */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={() => setSnackbar({ ...snackbar, open: false })}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert
          onClose={() => setSnackbar({ ...snackbar, open: false })}
          severity={snackbar.severity}
          sx={{ width: '100%' }}
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default SessionsPage;

