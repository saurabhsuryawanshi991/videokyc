import { Routes, Route, Navigate } from 'react-router-dom';
import { useAppSelector } from './hooks';

// Layouts
import MainLayout from './components/layouts/MainLayout';
import AuthLayout from './components/layouts/AuthLayout';

// Auth Pages
import LoginPage from './pages/auth/LoginPage';
import RegisterPage from './pages/auth/RegisterPage';

// Dashboard Pages
import DashboardPage from './pages/dashboard/DashboardPage';
import SessionsPage from './pages/dashboard/SessionsPage';
import SessionDetailPage from './pages/dashboard/SessionDetailPage';
import RecordingsPage from './pages/dashboard/RecordingsPage';
import AuditPage from './pages/dashboard/AuditPage';

// KYC Pages
import CustomerKYCPage from './pages/kyc/CustomerKYCPage';
import OfficerKYCPage from './pages/kyc/OfficerKYCPage';

// Public Pages (OTP-based access)
import SessionJoinPage from './pages/public/SessionJoinPage';
import PublicKYCPage from './pages/public/PublicKYCPage';

// Components
import NotificationContainer from './components/common/NotificationContainer';

interface ProtectedRouteProps {
  children: React.ReactNode;
  allowedRoles?: string[];
}

const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ children, allowedRoles }) => {
  const { isAuthenticated, user } = useAppSelector((state) => state.auth);

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && user && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
};

const PublicRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated } = useAppSelector((state) => state.auth);

  console.log(isAuthenticated, 'the authentication status in the public route');
  
  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
};

function App() {
  return (
    <>
      <NotificationContainer />
      <Routes>
        {/* Public Routes */}
        <Route
          path="/login"
          element={
            <PublicRoute>
              <AuthLayout>
                <LoginPage />
              </AuthLayout>
            </PublicRoute>
          }
        />
        <Route
          path="/register"
          element={
            <PublicRoute>
              <AuthLayout>
                <RegisterPage />
              </AuthLayout>
            </PublicRoute>
          }
        />

        {/* Public OTP-based Session Join Routes */}
        <Route path="/join/:sessionId" element={<SessionJoinPage />} />
        <Route path="/join/:sessionId/kyc" element={<PublicKYCPage />} />

        {/* Protected Routes */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <MainLayout>
                <DashboardPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/sessions"
          element={
            <ProtectedRoute allowedRoles={['BANK_OFFICER', 'BANK_SUPERVISOR', 'ADMIN']}>
              <MainLayout>
                <SessionsPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/sessions/:id"
          element={
            <ProtectedRoute>
              <MainLayout>
                <SessionDetailPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/recordings"
          element={
            <ProtectedRoute allowedRoles={['BANK_SUPERVISOR', 'ADMIN']}>
              <MainLayout>
                <RecordingsPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/audit"
          element={
            <ProtectedRoute allowedRoles={['ADMIN']}>
              <MainLayout>
                <AuditPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        {/* KYC Routes */}
        <Route
          path="/kyc/customer/:sessionId"
          element={
            <ProtectedRoute allowedRoles={['CUSTOMER']}>
              <CustomerKYCPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/kyc/officer/:sessionId"
          element={
            <ProtectedRoute allowedRoles={['BANK_OFFICER', 'BANK_SUPERVISOR', 'ADMIN']}>
              <OfficerKYCPage />
            </ProtectedRoute>
          }
        />

        {/* Default Redirect */}
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </>
  );
}

export default App;

