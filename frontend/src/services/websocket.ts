import { store } from '../store';

type MessageHandler = (data: unknown) => void;

interface WebSocketMessage {
  type: string;
  payload?: unknown;
  session_id?: string;
  sender_id?: string;
}

class WebSocketService {
  private socket: WebSocket | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
  private messageHandlers: Map<string, Set<MessageHandler>> = new Map();
  private sessionId: string | null = null;
  private role: 'customer' | 'officer' | null = null;

  connect(sessionId: string, role: 'customer' | 'officer'): Promise<void> {
    return new Promise((resolve, reject) => {
      this.sessionId = sessionId;
      this.role = role;
      
      const state = store.getState();
      const token = state.auth.accessToken;
      
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const host = window.location.host;
      const wsUrl = `${protocol}//${host}/ws/kyc/${sessionId}/?token=${token}`;

      this.socket = new WebSocket(wsUrl);

      this.socket.onopen = () => {
        console.log('WebSocket connected');
        this.reconnectAttempts = 0;
        
        // Send join message
        this.send({
          type: 'join',
          payload: { role },
          session_id: sessionId,
        });
        
        resolve();
      };

      this.socket.onclose = (event) => {
        console.log('WebSocket closed:', event.code, event.reason);
        this.handleReconnect();
      };

      this.socket.onerror = (error) => {
        console.error('WebSocket error:', error);
        reject(error);
      };

      this.socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.handleMessage(data);
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error);
        }
      };
    });
  }

  private handleMessage(data: WebSocketMessage) {
    const handlers = this.messageHandlers.get(data.type);
    if (handlers) {
      handlers.forEach((handler) => handler(data.payload));
    }

    // Also call 'all' handlers
    const allHandlers = this.messageHandlers.get('all');
    if (allHandlers) {
      allHandlers.forEach((handler) => handler(data));
    }
  }

  private handleReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error('Max reconnection attempts reached');
      return;
    }

    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);
    this.reconnectAttempts++;

    console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);

    this.reconnectTimeout = setTimeout(() => {
      if (this.sessionId && this.role) {
        this.connect(this.sessionId, this.role).catch(console.error);
      }
    }, delay);
  }

  subscribe(messageType: string, handler: MessageHandler): () => void {
    if (!this.messageHandlers.has(messageType)) {
      this.messageHandlers.set(messageType, new Set());
    }
    this.messageHandlers.get(messageType)!.add(handler);

    return () => {
      this.messageHandlers.get(messageType)?.delete(handler);
    };
  }

  send(message: WebSocketMessage) {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(message));
    } else {
      console.error('WebSocket is not connected');
    }
  }

  sendOffer(offer: RTCSessionDescriptionInit) {
    this.send({
      type: 'offer',
      payload: offer,
      session_id: this.sessionId || undefined,
    });
  }

  sendAnswer(answer: RTCSessionDescriptionInit) {
    this.send({
      type: 'answer',
      payload: answer,
      session_id: this.sessionId || undefined,
    });
  }

  sendIceCandidate(candidate: RTCIceCandidate) {
    this.send({
      type: 'ice_candidate',
      payload: candidate.toJSON(),
      session_id: this.sessionId || undefined,
    });
  }

  disconnect() {
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
    }
    
    if (this.socket) {
      this.send({ type: 'leave', session_id: this.sessionId || undefined });
      this.socket.close();
      this.socket = null;
    }
    
    this.sessionId = null;
    this.role = null;
    this.messageHandlers.clear();
  }

  isConnected(): boolean {
    return this.socket?.readyState === WebSocket.OPEN;
  }
}

export const wsService = new WebSocketService();
export default wsService;

