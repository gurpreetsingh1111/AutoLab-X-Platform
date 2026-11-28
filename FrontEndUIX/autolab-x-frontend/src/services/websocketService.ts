import { io, Socket } from "socket.io-client";

export interface WebSocketMessage<T = unknown> {
  type: string;
  payload: T;
  timestamp?: string;
  userId?: string;
  sessionId?: string;
}

type EventCallback<T = unknown> = (message: WebSocketMessage<T>) => void;

class WebSocketService {
  private socket: Socket | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 7;
  private listeners = new Map<string, EventCallback[]>();

  /**
   * Connect to WebSocket server
   */
  connect(): Socket {
    if (this.socket?.connected) {
      return this.socket;
    }

    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || "http://localhost:8000";

    this.socket = io(wsUrl, {
      transports: ["websocket"],
      autoConnect: true,
      reconnection: true,
      reconnectionAttempts: this.maxReconnectAttempts,
      reconnectionDelay: 2000,
      timeout: 10000,
      auth: {
        token: localStorage.getItem("accessToken"), // JWT support
      },
    });

    this.setupEventListeners();
    return this.socket;
  }

  private setupEventListeners() {
    if (!this.socket) return;

    this.socket.on("connect", () => {
      console.log("🟢 WebSocket Connected to AutoLab-X");
      this.reconnectAttempts = 0;
    });

    this.socket.on("disconnect", (reason) => {
      console.log("🔴 WebSocket Disconnected:", reason);
    });

    this.socket.on("connect_error", (error) => {
      this.reconnectAttempts++;
      console.error(`❌ WebSocket Connection Error (${this.reconnectAttempts}/${this.maxReconnectAttempts}):`, error.message);
    });

    // Global research events
    this.socket.on("experiment_update", (data) => {
      this.notifyListeners("experiment_update", data);
    });

    this.socket.on("agent_status", (data) => {
      this.notifyListeners("agent_status", data);
    });

    this.socket.on("knowledge_update", (data) => {
      this.notifyListeners("knowledge_update", data);
    });
  }

  private notifyListeners<T>(event: string, message: WebSocketMessage<T>) {
    const callbacks = this.listeners.get(event) || [];
    callbacks.forEach((cb) => cb(message));
  }

  /**
   * Disconnect WebSocket
   */
  disconnect(): void {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
      this.listeners.clear();
    }
  }

  /**
   * Send message to server
   */
  send<T>(event: string, payload: T): void {
    if (this.socket?.connected) {
      this.socket.emit(event, payload);
    } else {
      console.warn("WebSocket not connected. Message not sent.");
    }
  }

  /**
   * Subscribe to an event
   */
  subscribe<T>(event: string, callback: EventCallback<T>): () => void {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }

    this.listeners.get(event)!.push(callback as EventCallback);

    this.socket?.on(event, callback as EventCallback);

    // Return unsubscribe function
    return () => this.unsubscribe(event, callback);
  }

  /**
   * Unsubscribe from specific callback
   */
  unsubscribe<T>(event: string, callback: EventCallback<T>): void {
    this.socket?.off(event, callback as EventCallback);

    const callbacks = this.listeners.get(event);
    if (callbacks) {
      const filtered = callbacks.filter((cb) => cb !== callback);
      if (filtered.length === 0) {
        this.listeners.delete(event);
      } else {
        this.listeners.set(event, filtered);
      }
    }
  }

  /**
   * Check connection status
   */
  isConnected(): boolean {
    return this.socket?.connected ?? false;
  }

  /**
   * Get raw socket instance (use with caution)
   */
  getSocket(): Socket | null {
    return this.socket;
  }
}

// Singleton instance
const websocketService = new WebSocketService();
export default websocketService;