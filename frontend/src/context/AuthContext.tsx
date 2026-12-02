import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../lib/api";
import { supabase } from "../lib/supabase";
import type {
  AuthMeResponse,
  InstallationInfo,
  NotificationItem,
  Repository,
  SyncStatus,
  UserProfile,
} from "../types/github";

interface DateFilter {
  preset: "7d" | "30d" | "90d" | "1y" | "all" | "custom";
  startDate?: string;
  endDate?: string;
}

interface AuthContextValue {
  loading: boolean;
  authenticated: boolean;
  githubConfigured: boolean;
  user: UserProfile | null;
  installations: InstallationInfo[];
  syncStatus: SyncStatus | null;
  repositories: Repository[];
  notifications: NotificationItem[];
  selectedRepoId: string;
  setSelectedRepoId: (id: string) => void;
  dateFilter: DateFilter;
  setDateFilter: (f: DateFilter) => void;
  realtimeConnected: boolean;
  lastRealtimeTick: number;
  refreshAuth: () => Promise<void>;
  refreshNotifications: () => Promise<void>;
  triggerSync: (incremental?: boolean) => Promise<void>;
  disconnect: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [loading, setLoading] = useState(true);
  const [authData, setAuthData] = useState<AuthMeResponse | null>(null);
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [selectedRepoId, setSelectedRepoId] = useState<string>("");
  const [dateFilter, setDateFilter] = useState<DateFilter>({ preset: "all" });
  const [realtimeConnected, setRealtimeConnected] = useState(false);
  const [lastRealtimeTick, setLastRealtimeTick] = useState(0);

  const refreshNotifications = useCallback(async () => {
    try {
      const items = await api.getNotifications();
      setNotifications(items);
    } catch {
      // ignore if unauthenticated
    }
  }, []);

  const refreshAuth = useCallback(async () => {
    try {
      const me = await api.getMe();
      setAuthData(me);
      if (me.authenticated) {
        const [repos, notifs] = await Promise.all([
          api.getRepositories().catch(() => []),
          api.getNotifications().catch(() => []),
        ]);
        setRepositories(repos);
        setNotifications(notifs);
      } else {
        setRepositories([]);
        setNotifications([]);
      }
    } catch {
      setAuthData({ authenticated: false, github_configured: false, installations: [] });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAuth();
  }, [refreshAuth]);

  // Poll sync status while syncing
  useEffect(() => {
    if (!authData?.authenticated || authData.sync_status?.state !== "syncing") return;
    const timer = setInterval(() => {
      refreshAuth();
    }, 3000);
    return () => clearInterval(timer);
  }, [authData?.authenticated, authData?.sync_status?.state, refreshAuth]);

  // Supabase Realtime subscription for live webhook updates
  useEffect(() => {
    const sb = supabase;
    if (!sb || !authData?.authenticated || !authData.user?.id) {
      setRealtimeConnected(false);
      return;
    }

    const userId = authData.user.id;
    const channel = sb
      .channel(`gitpulse-user-${userId}`)
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "activity_events", filter: `user_id=eq.${userId}` },
        () => {
          setLastRealtimeTick(Date.now());
        }
      )
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "notifications", filter: `user_id=eq.${userId}` },
        () => {
          refreshNotifications();
          setLastRealtimeTick(Date.now());
        }
      )
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "sync_status", filter: `user_id=eq.${userId}` },
        () => {
          refreshAuth();
        }
      )
      .subscribe((status) => {
        setRealtimeConnected(status === "SUBSCRIBED");
      });

    return () => {
      sb.removeChannel(channel);
      setRealtimeConnected(false);
    };
  }, [authData?.authenticated, authData?.user?.id, refreshAuth, refreshNotifications]);

  const triggerSync = async (incremental = true) => {
    await api.triggerSync(incremental);
    await refreshAuth();
  };

  const disconnect = async () => {
    await api.disconnectGitHub();
    setAuthData(null);
    setRepositories([]);
    setNotifications([]);
    window.location.href = "/";
  };

  const logout = async () => {
    await api.logout();
    setAuthData(null);
    setRepositories([]);
    setNotifications([]);
    window.location.href = "/";
  };

  return (
    <AuthContext.Provider
      value={{
        loading,
        authenticated: Boolean(authData?.authenticated),
        githubConfigured: Boolean(authData?.github_configured),
        user: authData?.user ?? null,
        installations: authData?.installations ?? [],
        syncStatus: authData?.sync_status ?? null,
        repositories,
        notifications,
        selectedRepoId,
        setSelectedRepoId,
        dateFilter,
        setDateFilter,
        realtimeConnected,
        lastRealtimeTick,
        refreshAuth,
        refreshNotifications,
        triggerSync,
        disconnect,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
