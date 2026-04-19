'use client';

import { useState, useEffect, useCallback } from 'react';
import { useMutation } from '@tanstack/react-query';
import api, { endpoints, getApiErrorMessage } from '@/lib/api';
import type { User, LoginRequest, RegisterRequest, TokenResponse } from '@/types';

function getStoredUser(): User | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = localStorage.getItem('synthai-user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function storeTokens(tokens: TokenResponse) {
  localStorage.setItem('synthai-access-token', tokens.access_token);
  localStorage.setItem('synthai-refresh-token', tokens.refresh_token);
}

function storeUser(user: User) {
  localStorage.setItem('synthai-user', JSON.stringify(user));
}

function clearStorage() {
  localStorage.removeItem('synthai-access-token');
  localStorage.removeItem('synthai-refresh-token');
  localStorage.removeItem('synthai-user');
}

export function useAuth() {
  const [user, setUser] = useState<User | null>(getStoredUser);
  const [isLoading, setIsLoading] = useState(false);

  // Login
  const loginMutation = useMutation({
    mutationFn: async (credentials: LoginRequest): Promise<TokenResponse> => {
      // FastAPI OAuth2 uses form data for token endpoint
      const formData = new FormData();
      formData.append('username', credentials.email);
      formData.append('password', credentials.password);
      const res = await api.post(endpoints.auth.login, formData, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      });
      // Backend returns ResponseBase: { success, message, data: TokenResponse }
      return res.data?.data ?? res.data;
    },
    onSuccess: async (tokens: TokenResponse) => {
      storeTokens(tokens);
      // Fetch user profile from /users/me (not /auth/me)
      try {
        const res = await api.get(endpoints.users.me);
        const userData: User = res.data?.data ?? res.data;
        storeUser(userData);
        setUser(userData);
      } catch {
        // ignore profile error, tokens are still valid
      }
    },
  });

  // Register - auto-generate username from email prefix
  const registerMutation = useMutation({
    mutationFn: async (data: RegisterRequest) => {
      const username = data.email
        .split('@')[0]
        .replace(/[^a-z0-9_]/gi, '_')
        .toLowerCase()
        .slice(0, 50) || 'user';
      const res = await api.post(endpoints.auth.register, { ...data, username });
      return res.data?.data ?? res.data;
    },
  });

  // Logout
  const logout = useCallback(() => {
    api.post(endpoints.auth.logout).catch(() => {});
    clearStorage();
    setUser(null);
    window.location.href = '/auth';
  }, []);

  // Refresh user from API
  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem('synthai-access-token');
    if (!token) return;
    setIsLoading(true);
    try {
      const res = await api.get(endpoints.users.me);
      const userData: User = res.data?.data ?? res.data;
      storeUser(userData);
      setUser(userData);
    } catch {
      // Token invalid
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!user) {
      const token = localStorage.getItem('synthai-access-token');
      if (token) refreshUser();
    }
  }, [user, refreshUser]);

  return {
    user,
    isAuthenticated: !!user,
    isLoading,
    login: loginMutation.mutateAsync,
    loginError: loginMutation.error ? getApiErrorMessage(loginMutation.error) : null,
    isLoginPending: loginMutation.isPending,
    register: registerMutation.mutateAsync,
    registerError: registerMutation.error ? getApiErrorMessage(registerMutation.error) : null,
    isRegisterPending: registerMutation.isPending,
    logout,
    refreshUser,
  };
}
