/**
 * Authentication state for the app.
 *
 * Loads any persisted tokens on startup, exposes the current user's profile
 * (via /me), and provides login/signup/logout. Screens read `status` to decide
 * whether to show the auth stack or the main tabs; `user` drives the profile and
 * the "email verification required" gating in the Post screen.
 */
import { useQueryClient } from '@tanstack/react-query';
import { createContext, useContext, useEffect, useMemo, useState } from 'react';

import { api, clearTokens, loadTokens, setTokens } from '../api/client';
import type { Profile, TokenPair } from '../api/types';

type Status = 'loading' | 'authed' | 'guest';

type SignupInput = {
  email: string;
  username: string;
  password: string;
  date_of_birth: string; // YYYY-MM-DD
  timezone: string;
  display_name: string;
  accept_legal: boolean;
};

type AuthContextValue = {
  status: Status;
  user: Profile | null;
  refreshUser: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  signup: (input: SignupInput) => Promise<void>;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<Status>('loading');
  const [user, setUser] = useState<Profile | null>(null);
  const queryClient = useQueryClient();

  const fetchMe = async () => {
    const me = await api.get<Profile>('/me');
    setUser(me);
    setStatus('authed');
  };

  useEffect(() => {
    (async () => {
      const hasToken = await loadTokens();
      if (!hasToken) {
        setStatus('guest');
        return;
      }
      try {
        await fetchMe();
      } catch {
        await clearTokens();
        setStatus('guest');
      }
    })();
  }, []);

  const login = async (email: string, password: string) => {
    // Backend login takes email/password as query params (OAuth2 tooling shape).
    const pair = await api.post<TokenPair>('/auth/login', undefined, { email, password });
    await setTokens(pair);
    await fetchMe();
  };

  const signup = async (input: SignupInput) => {
    const pair = await api.post<TokenPair>('/auth/signup', input);
    await setTokens(pair);
    await fetchMe();
  };

  const logout = async () => {
    await clearTokens();
    setUser(null);
    setStatus('guest');
    queryClient.clear();
  };

  const value = useMemo<AuthContextValue>(
    () => ({ status, user, refreshUser: fetchMe, login, signup, logout }),
    // The auth actions close over stable setters/api; only status+user change UI.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [status, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
