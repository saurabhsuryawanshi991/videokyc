import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { sessionsApi } from '../../services/api';
import { Session, SessionActionLog } from '../../types';
import { KYCStep } from "../sessionWorkflow";

export type Step = "PAN" | "SELFIE" | "PHRASE" | "COMPLETED";

interface CustomerCheckResult {
  customer_exists: boolean;
  customer?: {
    id: string;
    email: string;
    first_name: string;
    last_name: string;
    phone?: string;
    is_kyc_complete: boolean;
    is_verified: boolean;
  };
  existing_sessions: Array<{
    id: string;
    status: string;
    scheduled_at: string | null;
    started_at: string | null;
    created_at: string;
    bank_officer: string | null;
  }>;
  has_active_sessions: boolean;
  message: string;
}

interface DLPCustomer {
  application_id: string;
  first_name: string;
  last_name: string;
  email: string;
  mobile: string;
  created_date: string | null;
}

interface SessionsState {
  sessions: Session[];
  currentSession: Session | null;
  customerCheck: CustomerCheckResult | null;
  dlpSearchResults: DLPCustomer[];
  actionLogs: SessionActionLog[];
  isLoading: boolean;
  isCheckingCustomer: boolean;
  isLoadingLogs: boolean;
  isImportingDLP: boolean;
  error: string | null;
  currentStep: KYCStep;
  pagination: {
    count: number;
    next: string | null;
    previous: string | null;
  };
}

const initialState: SessionsState = {
  sessions: [],
  currentSession: null,
  customerCheck: null,
  dlpSearchResults: [],
  actionLogs: [],
  isLoading: false,
  isCheckingCustomer: false,
  isLoadingLogs: false,
  isImportingDLP: false,
  error: null,
  currentStep: 'CONSENT',
  pagination: {
    count: 0,
    next: null,
    previous: null,
  },
};

export const fetchSessions = createAsyncThunk(
  'sessions/fetchSessions',
  async (params: Record<string, string> | undefined, { rejectWithValue }) => {
    console.log('Fetching sessions with params:', params); // Debug log
    try {
      console.log('Calling API to fetch sessions...'); // Debug log
      const response = await sessionsApi.list(params);
      console.log(response.data, 'Response from API'); // Debug log
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } } };
      return rejectWithValue(err.response?.data?.detail || 'Failed to fetch sessions');
    }
  }
);

export const fetchSession = createAsyncThunk(
  'sessions/fetchSession',
  async (id: string, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.get(id);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } } };
      return rejectWithValue(err.response?.data?.detail || 'Failed to fetch session');
    }
  }
);

export const createSession = createAsyncThunk(
  'sessions/createSession',
  async (data: { customer_id: string; scheduled_at?: string }, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.create(data);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: unknown } };
      return rejectWithValue(err.response?.data || 'Failed to create session');
    }
  }
);

export const adminCreateSession = createAsyncThunk(
  'sessions/adminCreateSession',
  async (
    data: {
      customer_email: string;
      customer_phone?: string;
      customer_first_name?: string;
      customer_last_name?: string;
      scheduled_at?: string;
      application_id?: string;
    },
    { rejectWithValue }
  ) => {
    try {
      const response = await sessionsApi.adminCreate(data);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: unknown } };
      return rejectWithValue(err.response?.data || 'Failed to create session');
    }
  }
);

export const checkCustomerSessions = createAsyncThunk(
  'sessions/checkCustomerSessions',
  async (email: string, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.checkCustomer(email);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } } };
      return rejectWithValue(err.response?.data?.detail || 'Failed to check customer sessions');
    }
  }
);

export const searchDLPCustomers = createAsyncThunk(
  'sessions/searchDLPCustomers',
  async ({ searchQuery, searchType }: { searchQuery: string; searchType: 'mobile' | 'email' }, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.searchDLPCustomers(searchQuery, searchType);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { message?: string } } };
      return rejectWithValue(err.response?.data?.message || 'Failed to search DLP customers');
    }
  }
);

export const bulkImportDLP = createAsyncThunk(
  'sessions/bulkImportDLP',
  async (
    arg: { email: string; assignto_ids?: number[] },
    { rejectWithValue }
  ) => {
    try {
      const response = await sessionsApi.bulkImportDLP(
        arg.email,
        arg.assignto_ids
      );

      return response.data;
    } catch (error: unknown) {
      const err = error as {
        response?: {
          data?: {
            message?: string;
          };
        };
      };

      return rejectWithValue(
        err.response?.data?.message ||
        'Failed to import DLP customers'
      );
    }
  }
);

export const startSession = createAsyncThunk(
  'sessions/startSession',
  async (id: string, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.start(id);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } } };
      return rejectWithValue(err.response?.data?.detail || 'Failed to start session');
    }
  }
);

export const endSession = createAsyncThunk(
  'sessions/endSession',
  async (id: string, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.end(id);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } } };
      return rejectWithValue(err.response?.data?.detail || 'Failed to end session');
    }
  }
);

export const approveSession = createAsyncThunk(
  'sessions/approveSession',
  async ({ id, notes }: { id: string; notes?: string }, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.approve(id, notes);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } } };
      return rejectWithValue(err.response?.data?.detail || 'Failed to approve session');
    }
  }
);

export const rejectSession = createAsyncThunk(
  'sessions/rejectSession',
  async ({ id, reason }: { id: string; reason: string }, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.reject(id, reason);
      return response.data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } } };
      return rejectWithValue(err.response?.data?.detail || 'Failed to reject session');
    }
  }
);

export const fetchActionLogs = createAsyncThunk(
  'sessions/fetchActionLogs',
  async (id: string, { rejectWithValue }) => {
    try {
      const response = await sessionsApi.getActionLogs(id);

      // Handle both paginated and non-paginated responses
      const data = response.data;

      if (Array.isArray(data)) {
        console.log(data, 'data in session slice')
        return data as SessionActionLog[];
      }

      // If paginated response with 'results' field
      if (data && typeof data === 'object' && 'results' in data) {
        console.log((data as { results: SessionActionLog[] }).results, 'data in session slice')
        return (data as { results: SessionActionLog[] }).results;
      }
      return [] as SessionActionLog[];
    } catch (error: unknown) {

      const err = error as { response?: { data?: { detail?: string } } };
      return rejectWithValue(err.response?.data?.detail || 'Failed to fetch action logs');
    }
  }
);

const sessionsSlice = createSlice({
  name: 'sessions',
  initialState,
  reducers: {
    setCurrentSession: (state, action: PayloadAction<Session | null>) => {
      state.currentSession = action.payload;
    },
    updateSession: (state, action: PayloadAction<Partial<Session> & { id: string }>) => {
      const index = state.sessions.findIndex((s) => s.id === action.payload.id);
      if (index !== -1) {
        state.sessions[index] = { ...state.sessions[index], ...action.payload };
      }
      if (state.currentSession?.id === action.payload.id) {
        state.currentSession = { ...state.currentSession, ...action.payload };
      }
    },
    clearError: (state) => {
      state.error = null;
    },
    clearCustomerCheck: (state) => {
      state.customerCheck = null;
    },
    clearDLPSearchResults: (state) => {
      state.dlpSearchResults = [];
    },
    setStep: (state, action: PayloadAction<KYCStep>) => {
      state.currentStep = action.payload;
    },
    resetStep: (state) => {
      state.currentStep = 'CONSENT';
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchSessions.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchSessions.fulfilled, (state, action) => {
        state.isLoading = false;
        state.sessions = action.payload.results;
        state.pagination = {
          count: action.payload.count,
          next: action.payload.next,
          previous: action.payload.previous,
        };
      })
      .addCase(fetchSessions.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      .addCase(fetchSession.fulfilled, (state, action) => {
        state.currentSession = action.payload;
        state.currentStep = action.payload.current_step;
      })
      .addCase(createSession.fulfilled, (state, action) => {
        state.sessions.unshift(action.payload);
        state.currentSession = action.payload;
        state.currentStep = action.payload.current_step;
      })
      .addCase(adminCreateSession.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(adminCreateSession.fulfilled, (state, action) => {
        state.isLoading = false;
        state.sessions.unshift(action.payload.session);
        state.currentSession = action.payload.session;
      })
      .addCase(adminCreateSession.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      .addCase(checkCustomerSessions.pending, (state) => {
        state.isCheckingCustomer = true;
        state.error = null;
      })
      .addCase(checkCustomerSessions.fulfilled, (state, action) => {
        state.isCheckingCustomer = false;
        state.customerCheck = action.payload;
      })
      .addCase(checkCustomerSessions.rejected, (state, action) => {
        state.isCheckingCustomer = false;
        state.error = action.payload as string;
      })
      .addCase(searchDLPCustomers.pending, (state) => {
        state.isCheckingCustomer = true;
        state.dlpSearchResults = [];
      })
      .addCase(searchDLPCustomers.fulfilled, (state, action) => {
        state.isCheckingCustomer = false;
        state.dlpSearchResults = action.payload.customers || [];
      })
      .addCase(searchDLPCustomers.rejected, (state, action) => {
        state.isCheckingCustomer = false;
        state.dlpSearchResults = [];
      })
      .addCase(bulkImportDLP.pending, (state) => {
        state.isImportingDLP = true;
        state.error = null;
      })
      .addCase(bulkImportDLP.fulfilled, (state, action) => {
        state.isImportingDLP = false;
      })
      .addCase(bulkImportDLP.rejected, (state, action) => {
        state.isImportingDLP = false;
        state.error = action.payload as string;
      })
      .addCase(startSession.fulfilled, (state, action) => {
        state.currentSession = action.payload;
      })
      .addCase(approveSession.fulfilled, (state, action) => {
        state.currentSession = action.payload;
      })
      .addCase(rejectSession.fulfilled, (state, action) => {
        state.currentSession = action.payload;
      })
      .addCase(fetchActionLogs.pending, (state) => {
        state.isLoadingLogs = true;
        state.error = null;
      })
      .addCase(fetchActionLogs.fulfilled, (state, action) => {
        state.isLoadingLogs = false;
        state.actionLogs = action.payload;
      })
      .addCase(fetchActionLogs.rejected, (state, action) => {
        state.isLoadingLogs = false;
        state.error = action.payload as string;
      });
  },
});

export const { setStep, resetStep, setCurrentSession, updateSession, clearError, clearCustomerCheck, clearDLPSearchResults } = sessionsSlice.actions;
export default sessionsSlice.reducer;

