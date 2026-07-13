import { useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppDispatch, useAppSelector } from './useAppDispatch';
import { login, logout, register, fetchProfile, clearError } from '../store/slices/authSlice';
import { bulkImportDLP } from '../store/slices/sessionsSlice';
import { addNotification } from '../store/slices/uiSlice';

export const useAuth = () => {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const { user, isAuthenticated, isLoading, error, accessToken } = useAppSelector(
    (state) => state.auth
  );

   const handleLogin = useCallback(
     async (email: string, password: string) => {
       try {
         const result = await dispatch(login({ email, password })).unwrap();
         if (result) {
           await dispatch(fetchProfile());
           dispatch(
            bulkImportDLP({
              email,
                assignto_ids: undefined
              })
            );
           dispatch(
             addNotification({
               type: 'success',
               message: 'Login successful',
               duration: 3000,
             })
           );
           navigate('/dashboard');
         }
       } catch (err) {
         dispatch(
           addNotification({
             type: 'error',
             message: err as string || 'Login failed',
             duration: 5000,
           })
         );
       }
     },
     [dispatch, navigate]
   );

  const handleRegister = useCallback(
    async (data: {
      email: string;
      password: string;
      password_confirm: string;
      first_name: string;
      last_name: string;
      phone?: string;
      date_of_birth: string;
      role: string;
    }) => {
      try {
        await dispatch(register(data)).unwrap();
        dispatch(
          addNotification({
            type: 'success',
            message: 'Registration successful. You can now login.',
            duration: 5000,
          })
        );
        navigate('/login');
      } catch (err) {
        dispatch(
          addNotification({
            type: 'error',
            message: 'Registration failed',
            duration: 5000,
          })
        );
      }
    },
    [dispatch, navigate]
  );

  const handleLogout = useCallback(() => {
    dispatch(logout());
    dispatch(
      addNotification({
        type: 'info',
        message: 'You have been logged out',
        duration: 3000,
      })
    );
    navigate('/login');
  }, [dispatch, navigate]);

  const handleClearError = useCallback(() => {
    dispatch(clearError());
  }, [dispatch]);

  return {
    user,
    isAuthenticated,
    isLoading,
    error,
    accessToken,
    login: handleLogin,
    register: handleRegister,
    logout: handleLogout,
    clearError: handleClearError,
    fetchProfile: () => dispatch(fetchProfile()),
  };
};

