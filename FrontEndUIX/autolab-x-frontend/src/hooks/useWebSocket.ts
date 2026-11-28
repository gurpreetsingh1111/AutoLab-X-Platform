"use client";

import { useEffect, useRef, useState, useCallback } from "react";

type MessageHandler<T = unknown> = (data: T) => void;

type WebSocketEvent = "connect" | "disconnect" | "error" | "message";

const WS_CONFIG = {
  MAX_RECONNECT_ATTEMPTS: 5,
  RECONNECT_DELAY: 3000,
  HEARTBEAT_INTERVAL: 25000,
  MAX_MESSAGES: 50,
} as const;

export default function useWebSocket() {
  const socketRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const heartbeatTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const [connected, setConnected] = useState(false);
  const [messages, setMessages] = useState<any[]>([]);
  const [reconnectAttempts, setReconnectAttempts] = useState(0);

  const url = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws/dashboard/";

  /* ========================== CONNECT ========================== */
  const connect = useCallback(() => {
    if (socketRef.current && 
        (socketRef.current.readyState === WebSocket.OPEN || 
         socketRef.current.readyState === WebSocket.CONNECTING)) {
      return;
    }

    if (process.env.NODE_ENV === "development") {
      console.log(`🔌 Connecting to WebSocket: ${url}`);
    }

    socketRef.current = new WebSocket(url);

    socketRef.current.onopen = () => {
      if (process.env.NODE_ENV === "development") {
        console.log("🟢 WebSocket Connected");
      }
      setConnected(true);
      setReconnectAttempts(0);
      startHeartbeat();
    };

    socketRef.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setMessages((prev) => [data, ...prev].slice(0, WS_CONFIG.MAX_MESSAGES));
      } catch (err) {
        console.error("❌ Invalid WebSocket message", err);
      }
    };

    socketRef.current.onerror = (error) => {
      console.error("⚠️ WebSocket Error", error);
    };

    socketRef.current.onclose = () => {
      if (process.env.NODE_ENV === "development") {
        console.warn("🔴 WebSocket Disconnected");
      }
      setConnected(false);
      handleReconnect();
    };
  }, [url]);

  /* ========================== HEARTBEAT ========================== */
  const startHeartbeat = () => {
    if (heartbeatTimerRef.current) clearInterval(heartbeatTimerRef.current);

    heartbeatTimerRef.current = setInterval(() => {
      if (socketRef.current?.readyState === WebSocket.OPEN) {
        socketRef.current.send(JSON.stringify({ type: "ping", timestamp: Date.now() }));
      }
    }, WS_CONFIG.HEARTBEAT_INTERVAL);
  };

  /* ========================== RECONNECT ========================== */
  const handleReconnect = useCallback(() => {
    if (reconnectAttempts >= WS_CONFIG.MAX_RECONNECT_ATTEMPTS) {
      console.error("❌ Max reconnect attempts reached");
      return;
    }

    const delay = WS_CONFIG.RECONNECT_DELAY * Math.pow(1.5, reconnectAttempts);

    reconnectTimerRef.current = setTimeout(() => {
      setReconnectAttempts(prev => prev + 1);
      connect();
    }, delay);
  }, [reconnectAttempts, connect]);

  /* ========================== SEND ========================== */
  const sendMessage = useCallback((data: unknown) => {
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify(data));
    } else if (process.env.NODE_ENV === "development") {
      console.warn("⚠️ Cannot send message: WebSocket not connected");
    }
  }, []);

  /* ========================== CLEANUP ========================== */
  useEffect(() => {
    connect();

    return () => {
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (heartbeatTimerRef.current) clearInterval(heartbeatTimerRef.current);
      socketRef.current?.close();
    };
  }, [connect]);

  return {
    connected,
    messages,
    sendMessage,
    reconnectAttempts,
  };
}