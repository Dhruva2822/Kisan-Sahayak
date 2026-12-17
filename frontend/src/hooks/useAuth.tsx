import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';

export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  phone?: string | null;
  state?: string | null;
  district?: string | null;
  preferred_language: 'en' | 'te';
  created_at: string;
  preferences?: {
    language: 'en' | 'te';
    default_area_unit: string;
    weather_lat?: number | null;
    weather_lon?: number | null;
    location_name?: string | null;
    offline_cache_enabled: boolean;
  } | null;
}

interface AuthContextValue {
  user: UserProfile | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: Record<string, unknown>) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('agrisense_token'));
  const [user, setUser] = useState<UserProfile | null>(() => {
    const cached = localStorage.getItem('agrisense_user');
    return cached ? (JSON.parse(cached) as UserProfile) : null;
  });
  const [loading, setLoading] = useState<boolean>(Boolean(token));

  const persistSession = (accessToken: string, profile: UserProfile) => {
    localStorage.setItem('agrisense_token', accessToken);
    localStorage.setItem('agrisense_user', JSON.stringify(profile));
    setToken(accessToken);
    setUser(profile);
  };

  const refreshUser = async () => {
    const activeToken = localStorage.getItem('agrisense_token');
    if (!activeToken) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<UserProfile>('/auth/me');
      setUser(res.data);
      localStorage.setItem('agrisense_user', JSON.stringify(res.data));
    } catch {
      if (!navigator.onLine) {
        // Keep cached profile offline
      } else {
        localStorage.removeItem('agrisense_token');
        localStorage.removeItem('agrisense_user');
        setToken(null);
        setUser(null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await api.post<{ access_token: string; user: UserProfile }>('/auth/login', {
      email,
      password,
    });
    persistSession(res.data.access_token, res.data.user);
  };

  const register = async (payload: Record<string, unknown>) => {
    const res = await api.post<{ access_token: string; user: UserProfile }>(
      '/auth/register',
      payload
    );
    persistSession(res.data.access_token, res.data.user);
  };

  const logout = () => {
    localStorage.removeItem('agrisense_token');
    localStorage.removeItem('agrisense_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{ user, token, loading, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
