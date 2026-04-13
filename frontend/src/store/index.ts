import { configureStore, combineReducers } from '@reduxjs/toolkit';
import {
  persistStore,
  persistReducer,
  FLUSH,
  REHYDRATE,
  PAUSE,
  PERSIST,
  PURGE,
  REGISTER,
} from 'redux-persist';
import storage from 'redux-persist/lib/storage';
import { setStoreReference } from '../services/api';
import authReducer from './slices/authSlice';
import sessionsReducer from './slices/sessionsSlice';
import uiReducer from './slices/uiSlice';
import webrtcReducer from './slices/webrtcSlice';

const rootReducer = combineReducers({
  auth: authReducer,
  sessions: sessionsReducer,
  ui: uiReducer,
  webrtc: webrtcReducer,
});

const persistConfig = {
  key: 'videokyc',
  version: 1,
  storage,
  whitelist: ['auth'], // Only persist auth state
};

const persistedReducer = persistReducer(persistConfig, rootReducer);

export const store = configureStore({
  reducer: persistedReducer,
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: [FLUSH, REHYDRATE, PAUSE, PERSIST, PURGE, REGISTER],
        ignoredActionPaths: ['webrtc.localStream', 'webrtc.remoteStream'],
        ignoredPaths: ['webrtc.localStream', 'webrtc.remoteStream'],
      },
    }),
  devTools: import.meta.env.DEV,
});

// Set store reference for API service to avoid circular dependency
setStoreReference(() => store);

export const persistor = persistStore(store);

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;

