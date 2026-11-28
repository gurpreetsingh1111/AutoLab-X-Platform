"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import axios from "axios";
import api from "@/lib/axios";

export interface Notification {
  id: string;
  title: string;
  message: string;
  type: "info" | "success" | "warning" | "error";
  category: "agent" | "experiment" | "system" | "knowledge" | "security";
  read: boolean;
  createdAt: string;
}

export default function useNotifications() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /* ========================== FETCH NOTIFICATIONS ========================== */
  const fetchNotifications = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await api.get("/notifications/");
      setNotifications(response.data);
    } catch (err: unknown) {
      if (axios.isAxiosError(err)) {
        setError(err.response?.data?.message ?? "Failed to load notifications");
      } else {
        setError("Unexpected error occurred");
      }
      console.error("Failed to fetch notifications:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  /* ========================== MARK AS READ ========================== */
  const markAsRead = useCallback(async (id: string) => {
    try {
      await api.post(`/notifications/${id}/read/`);
      setNotifications((prev) =>
        prev.map((notif) =>
          notif.id === id ? { ...notif, read: true } : notif
        )
      );
    } catch (err: unknown) {
      console.error("Failed to mark notification as read:", err);
    }
  }, []);

  /* ========================== MARK ALL AS READ ========================== */
  const markAllAsRead = useCallback(async () => {
    try {
      await api.post("/notifications/read-all/");
      setNotifications((prev) => prev.map((notif) => ({ ...notif, read: true })));
    } catch (err: unknown) {
      console.error("Failed to mark all as read:", err);
    }
  }, []);

  /* ========================== DELETE NOTIFICATION ========================== */
  const deleteNotification = useCallback(async (id: string) => {
    try {
      await api.delete(`/notifications/${id}/`);
      setNotifications((prev) => prev.filter((notif) => notif.id !== id));
    } catch (err: unknown) {
      console.error("Failed to delete notification:", err);
    }
  }, []);

  /* ========================== CLEAR ALL ========================== */
  const clearNotifications = useCallback(async () => {
    try {
      await api.delete("/notifications/clear/");
      setNotifications([]);
    } catch (err: unknown) {
      console.error("Failed to clear notifications:", err);
    }
  }, []);

  /* ========================== AUTO REFRESH ========================== */
  useEffect(() => {
    fetchNotifications();

    const interval = setInterval(fetchNotifications, 10000); // 10 seconds

    return () => clearInterval(interval);
  }, [fetchNotifications]);

  /* ========================== DERIVED DATA ========================== */
  const unreadNotifications = useMemo(
    () => notifications.filter((n) => !n.read),
    [notifications]
  );

  const readNotifications = useMemo(
    () => notifications.filter((n) => n.read),
    [notifications]
  );

  const infoNotifications = useMemo(
    () => notifications.filter((n) => n.type === "info"),
    [notifications]
  );

  const warningNotifications = useMemo(
    () => notifications.filter((n) => n.type === "warning"),
    [notifications]
  );

  const errorNotifications = useMemo(
    () => notifications.filter((n) => n.type === "error"),
    [notifications]
  );

  const successNotifications = useMemo(
    () => notifications.filter((n) => n.type === "success"),
    [notifications]
  );

  const unreadCount = useMemo(() => unreadNotifications.length, [unreadNotifications]);
  const totalNotifications = useMemo(() => notifications.length, [notifications]);

  return {
    notifications,
    loading,
    error,

    refreshNotifications: fetchNotifications,
    markAsRead,
    markAllAsRead,
    deleteNotification,
    clearNotifications,

    unreadNotifications,
    readNotifications,
    infoNotifications,
    warningNotifications,
    errorNotifications,
    successNotifications,

    unreadCount,
    totalNotifications,
  };
}