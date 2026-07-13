import axios, { AxiosError, AxiosRequestConfig, InternalAxiosRequestConfig } from 'axios';

const API_BASE_URL = '/kycvideocall/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

const refreshApi = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});


// Function to get store - lazy loaded to avoid circular dependency
let getStore: (() => any) | null = null;

export const setStoreReference = (storeGetter: () => any) => {
  getStore = storeGetter;
};

// Request interceptor to add auth token
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    if (getStore) {
      const state = getStore().getState();
      const token = state.auth.accessToken;

      if (token && config.headers) {
        config.headers.Authorization = `Bearer ${token}`;
      }
    }

    // Add geo-location header if available
    if (navigator.geolocation) {
      const geoData = sessionStorage.getItem('userGeoLocation');
      if (geoData && config.headers) {
        config.headers['X-Geo-Location'] = geoData;
      }
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor to handle token refresh
api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as AxiosRequestConfig & { _retry?: boolean };

    if (error.response?.status === 401 && !originalRequest._retry && getStore) {
      originalRequest._retry = true;

      const state = getStore().getState();
      const refreshToken = state.auth.refreshToken;

      if (refreshToken) {
        try {
          const response = await refreshApi.post(`/auth/token/refresh/`, {
            refresh: refreshToken,
          });

          console.log(response.data, 'the response data from the token refresh endpoint');

          const { access } = response.data;

          // Dynamically import to avoid circular dependency
          const { setTokens, logout } = await import('../store/slices/authSlice');
          getStore().dispatch(setTokens({ accessToken: access, refreshToken }));

          if (originalRequest.headers) {
            originalRequest.headers.Authorization = `Bearer ${access}`;
          }

          return api(originalRequest);
        } catch (refreshError) {
          // Dynamically import to avoid circular dependency
          const { logout } = await import('../store/slices/authSlice');
          getStore().dispatch(logout());
          window.location.href = '/login';
          return Promise.reject(refreshError);
        }
      }
    }

    return Promise.reject(error);
  }
);

export default api;

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/token/', { email, password }),

  register: (data: {
    email: string;
    password: string;
    password_confirm: string;
    first_name: string;
    last_name: string;
    phone?: string;
    date_of_birth: string;
    role: string;
  }) => api.post('/users/register/', data),

  refreshToken: (refresh: string) =>
    api.post('/auth/token/refresh/', { refresh }),

  changeMobileNumber: (newPhone: string, accessToken: string) =>
    api.post('/users/change-mobile/', { new_phone: newPhone }, { headers: { 'X-Session-Token': accessToken } }),

  verifyToken: (token: string) =>
    api.post('/auth/token/verify/', { token }),

  getProfile: () => api.get('/users/profile/'),

  updateProfile: (data: Partial<{
    first_name: string;
    last_name: string;
    phone_number: string;
  }>) => api.patch('/users/profile/', data),
};

// Sessions API
export const sessionsApi = {
  list: (params?: Record<string, string>) => {
    console.log('api seision sdhdhfururu with params:', params);
    return api.get('/sessions/', { params });
  },

  get: (id: string) => api.get(`/sessions/${id}/`),

  create: (data: { customer_id: string; scheduled_at?: string }) =>
    api.post('/sessions/', data),

  adminCreate: (data: {
    customer_email: string;
    customer_phone?: string;
    customer_first_name?: string;
    customer_last_name?: string;
    scheduled_at?: string;
  }) => api.post('/sessions/admin/create/', data),

  checkCustomer: (email: string) =>
    api.post('/sessions/check-customer/', { email }),

  searchDLPCustomers: (searchQuery: string, searchType: 'mobile' | 'email' = 'email') =>
    api.post('/sessions/search-dlp/', { search_query: searchQuery, search_type: searchType }),

  bulkImportDLP: (email: string, assignto_ids?: number[]) =>
    api.post('/sessions/import-dlp/', { email, assignto_ids }),

  update: (id: string, data: Partial<{ status: string }>) =>
    api.patch(`/sessions/${id}/`, data),

  // Update specific session fields (like recording_captured)
  updateFields: (id: string, data: { recording_captured?: boolean; photo_captured?: boolean }) =>
    api.patch(`/sessions/${id}/`, data),

  start: (id: string) => api.post(`/sessions/${id}/start/`),

  end: (id: string) => api.post(`/sessions/${id}/end/`),

  approve: (id: string, notes?: string) =>
    api.post(`/sessions/${id}/decision/`, { decision: 'APPROVED', reason: notes }),

  reject: (id: string, reason: string) =>
    api.post(`/sessions/${id}/decision/`, { decision: 'REJECTED', reason }),

  consent: (id: string, consent_given: boolean, consent_text: string, latitude?: number, longitude?: number, ip_address?: string) =>
    api.post(`/sessions/${id}/consent/`, { consent_given, consent_text, latitude, longitude, ip_address }),

  // Public OTP-based endpoints (no auth required)
  verifyOtp: (id: string, otp_code: string) =>
    api.post(`/sessions/${id}/verify-otp/`, { otp_code }),

  resendOtp: (id: string, email: string) =>
    api.post(`/sessions/${id}/resend-otp/`, { email }),

  getPublicSession: (id: string, accessToken: string) =>
    api.get(`/sessions/${id}/public/`, {
      headers: { 'X-Session-Token': accessToken }
    }),

  publicConsent: (id: string, accessToken: string, consent_given: boolean, consent_text: string, latitude?: number, longitude?: number, ip_address?: string) =>
    api.post(`/sessions/${id}/public/consent/`,
      { consent_given, consent_text, latitude, longitude, ip_address, access_token: accessToken },
      { headers: { 'X-Session-Token': accessToken } }
    ),

  getActionLogs: (id: string) =>
    api.get(`/sessions/${id}/logs/`),

  createActionLog: (id: string, action: string, description?: string, metadata?: Record<string, unknown>) =>
    api.post(`/sessions/${id}/log/`, { action, description, metadata }),
};

// Verification API
export const verificationApi = {
  generatePhrase: (session_id: string) =>
    api.post('/verification/phrase/generate/', { session_id }),

  verifyPhrase: (session_id: string, spoken_text: string) =>
    api.post('/verification/phrase/verify/', { session_id, spoken_text }),

  confirmPhrase: (phrase_id: string) =>
    api.post('/verification/phrase/confirm/', { phrase_id }),

  triggerMovement: (session_id: string, movement_type?: string) =>
    api.post('/verification/movement/trigger/', {
      session_id,
      movement_type,
      random_movement: !movement_type
    }),

  verifyMovement: (movement_id: string, detected: boolean, confidence_score: number = 1.0) =>
    api.post('/verification/movement/verify/', { movement_id, detected, confidence_score }),

  verifyMovementPublic: (movement_id: string, detected: boolean, accessToken: string, confidence_score: number = 1.0) =>
    api.post('/verification/movement/verify/',
      { movement_id, detected, confidence_score, access_token: accessToken },
      { headers: { 'X-Session-Token': accessToken } }
    ),

  uploadId: (session_id: string, file: File, id_type: string) => {
    const formData = new FormData();
    formData.append('session_id', session_id);
    formData.append('document_image', file);
    formData.append('id_type', id_type);
    return api.post('/verification/id/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  uploadIdPublic: (accessToken: string, file: File, id_type: string) => {
    const formData = new FormData();
    formData.append('document_image', file);
    formData.append('id_type', id_type);
    formData.append('access_token', accessToken);
    return api.post('/verification/id/upload/public/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        'X-Session-Token': accessToken,
      },
    });
  },

  matchFace: (session_id: string, file: File) => {
    const formData = new FormData();
    formData.append('session_id', session_id);
    formData.append('live_capture', file);
    return api.post('/verification/face/match/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  capturePhoto: (session_id: string, file: File) => {
    const formData = new FormData();
    formData.append('session_id', session_id);
    formData.append('photo', file);
    return api.post('/verification/photo/capture/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  getSummary: (session_id: string) =>
    api.get(`/verification/summary/${session_id}/`),

  // PAN Face Match (public)
  panFaceMatchPublic: (accessToken: string) =>
    api.post('/verification/face/pan/match/public/', 
      {},
      { headers: { 'X-Session-Token': accessToken } }
    ),

  // Get ID documents for a session (for bank users)
  getSessionIDDocuments: (session_id: string) =>
    api.get(`/verification/id/session/${session_id}/`),

  // Upload PAN capture (photo of customer with ID)
  uploadPANCapture: (session_id: string, file: File) => {
    const formData = new FormData();
    formData.append('session_id', session_id);
    formData.append('photo', file);
    return api.post('/verification/id/pan-capture/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // Upload recording capture (video of entire session)
  uploadRecordingCapture: (session_id: string, file: File) => {
    const formData = new FormData();
    formData.append('session_id', session_id);
    formData.append('recording_file', file);
    return api.post('/verification/id/recording-capture/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // PAN Extract and Match - extracts PAN data and matches with selfie
  panExtractAndMatch: (session_id: string) =>
      api.post('/verification/face/pan/extract-and-match/', { session_id }),


  // Download document from DMS
  downloadDmsDocument: (dmsId: string) => {
    return api.get(`/verification/dms/download/${dmsId}`, {
      responseType: 'blob'
    });
  },
};

// Transcript API
export const transcriptApi = {
  generate: (session_id: string, model_size: string = 'small', language: string = 'en') =>
    api.post('/transcript/generate/', {
      session_id,
      model_size,
      language
    }),

  getStatus: (transcript_id: string) =>
    api.get(`/transcript/${transcript_id}/status/`),

  getDetails: (transcript_id: string) =>
    api.get(`/transcript/${transcript_id}/`),

  getSegments: (transcript_id: string) =>
    api.get(`/transcript/${transcript_id}/segments/`),

  download: (transcript_id: string) => {
    // Returns a blob for download
    return api.get(`/transcript/${transcript_id}/download/`, {
      responseType: 'blob' as const,
    });
  },

  list: (session_id: string) =>
    api.get(`/transcript/session/${session_id}/`),
};

// Recording API
export const recordingApi = {
  upload: (session_id: string, file: Blob) => {
    const formData = new FormData();
    formData.append('session_id', session_id);
    // Use WebM format with proper extension
    const fileName = `recording_${new Date().toISOString().replace(/[:.]/g, '-')}.webm`;
    formData.append('recording_file', file, fileName);
    return api.post('/recording/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  uploadAudio: (session_id: string, file: Blob) => {
    const formData = new FormData();
    formData.append('session_id', session_id);
    // Use webm format for audio
    const fileName = `audio_${new Date().toISOString().replace(/[:.]/g, '-')}.webm`;
    formData.append('audio_file', file, fileName);
    return api.post('/recording/audio/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  uploadChunk: (data: {
    session_id: string;
    recording_id?: string;
    chunk_number: number;
    total_chunks: number;
    chunk_file: Blob;
    is_last_chunk: boolean;
  }) => {
    const formData = new FormData();
    Object.entries(data).forEach(([key, value]) => {
      formData.append(key, value instanceof Blob ? value : String(value));
    });
    return api.post('/recording/chunk/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  list: (session_id: string) =>
    api.get(`/recording/session/${session_id}/`),

  stream: (recording_id: string) =>
    `${API_BASE_URL}/recording/${recording_id}/stream/`,

  verifyHash: (recording_id: string) =>
    api.post('/recording/hash/verify/', { recording_id }),
};

// Risk API
export const riskApi = {
  assess: (session_id: string) =>
    api.post('/risk/assess/', { session_id }),

  getAssessment: (id: string) =>
    api.get(`/risk/assessment/${id}/`),

  list: (params?: Record<string, string>) =>
    api.get('/risk/assessments/', { params }),
};

