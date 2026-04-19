import axios, {
  AxiosInstance,
  AxiosRequestConfig,
  AxiosResponse,
  AxiosError,
  InternalAxiosRequestConfig,
} from "axios";

// ============================================
// Type Definitions
// ============================================

/**
 * API Response wrapper type
 */
export interface ApiResponse<T = unknown> {
  data: T;
  message?: string;
  status: "success" | "error";
  timestamp: string;
}

/**
 * API Error response type
 */
export interface ApiError {
  message: string;
  code?: string;
  details?: Record<string, string[]>;
  status: number;
}

/**
 * Pagination metadata type
 */
export interface PaginationMeta {
  page: number;
  per_page: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

/**
 * Paginated response type
 */
export interface PaginatedResponse<T> {
  items: T[];
  meta: PaginationMeta;
}

/**
 * Request config with optional typing
 */
export interface ApiRequestConfig extends AxiosRequestConfig {
  skipAuth?: boolean;
  skipErrorHandler?: boolean;
}

// ============================================
// API Configuration
// ============================================

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const DEFAULT_CONFIG: AxiosRequestConfig = {
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
  withCredentials: true,
};

// ============================================
// Axios Instance Creation
// ============================================

/**
 * Creates and configures an Axios instance for API requests
 */
function createApiInstance(): AxiosInstance {
  const instance = axios.create(DEFAULT_CONFIG);

  // Request interceptor
  instance.interceptors.request.use(
    (config: InternalAxiosRequestConfig) => {
      // Get auth token from localStorage
      const token = getAuthToken();

      // Add authorization header if token exists and not skipped
      const customConfig = config as InternalAxiosRequestConfig & {
        skipAuth?: boolean;
      };
      if (token && !customConfig.skipAuth) {
        config.headers.Authorization = `Bearer ${token}`;
      }

      // Add request timestamp for debugging
      config.headers["X-Request-Time"] = new Date().toISOString();

      // Add language preference
      const lang =
        typeof window !== "undefined"
          ? localStorage.getItem("synthai-language") || "en"
          : "en";
      config.headers["Accept-Language"] = lang;

      return config;
    },
    (error: AxiosError) => {
      return Promise.reject(error);
    }
  );

  // Response interceptor
  instance.interceptors.response.use(
    (response: AxiosResponse) => {
      // Log response in development
      if (process.env.NODE_ENV === "development") {
        console.log(`[API] ${response.config.method?.toUpperCase()} ${response.config.url}`, {
          status: response.status,
          data: response.data,
        });
      }
      return response;
    },
    async (error: AxiosError<ApiError>) => {
      const originalRequest = error.config as InternalAxiosRequestConfig & {
        skipErrorHandler?: boolean;
        _retry?: boolean;
      };

      // Skip error handling if configured
      if (originalRequest?.skipErrorHandler) {
        return Promise.reject(error);
      }

      // Handle 401 Unauthorized - Token expired
      if (error.response?.status === 401 && !originalRequest?._retry) {
        originalRequest._retry = true;

        try {
          // Attempt to refresh token
          const newToken = await refreshAuthToken();
          if (newToken && originalRequest) {
            originalRequest.headers.Authorization = `Bearer ${newToken}`;
            return instance(originalRequest);
          }
        } catch (refreshError) {
          // Token refresh failed, logout user
          clearAuthToken();
          if (typeof window !== "undefined") {
            window.location.href = "/auth/login?expired=true";
          }
          return Promise.reject(refreshError);
        }
      }

      // Handle 403 Forbidden
      if (error.response?.status === 403) {
        console.error("[API] Forbidden access:", error.response.data);
        // Could redirect to unauthorized page
      }

      // Handle 429 Rate Limited
      if (error.response?.status === 429) {
        const retryAfter = error.response.headers["retry-after"];
        console.warn(`[API] Rate limited. Retry after: ${retryAfter} seconds`);
      }

      // Handle 500+ Server errors
      if (error.response && error.response.status >= 500) {
        console.error("[API] Server error:", error.response.data);
      }

      // Log error in development
      if (process.env.NODE_ENV === "development") {
        console.error("[API Error]", {
          url: originalRequest?.url,
          method: originalRequest?.method,
          status: error.response?.status,
          data: error.response?.data,
          message: error.message,
        });
      }

      return Promise.reject(error);
    }
  );

  return instance;
}

// Create singleton instance
const api = createApiInstance();

// ============================================
// Token Management (re-exported from auth.ts)
// ============================================

function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("synthai-access-token");
}

function clearAuthToken(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem("synthai-access-token");
  localStorage.removeItem("synthai-refresh-token");
  localStorage.removeItem("synthai-user");
}

async function refreshAuthToken(): Promise<string | null> {
  if (typeof window === "undefined") return null;

  const refreshToken = localStorage.getItem("synthai-refresh-token");
  if (!refreshToken) return null;

  try {
    const response = await axios.post(`${API_BASE_URL}/api/v1/auth/refresh`, {
      refresh_token: refreshToken,
    });

    // Backend wraps token response in ResponseBase: { success, message, data: TokenResponse }
    const tokenData = response.data?.data ?? response.data;
    const { access_token, refresh_token } = tokenData;
    localStorage.setItem("synthai-access-token", access_token);
    localStorage.setItem("synthai-refresh-token", refresh_token);

    return access_token;
  } catch {
    return null;
  }
}

// ============================================
// HTTP Methods
// ============================================

/**
 * Performs a GET request
 */
export async function get<T = unknown>(
  url: string,
  config?: ApiRequestConfig
): Promise<T> {
  const response = await api.get<ApiResponse<T>>(url, config);
  return response.data.data;
}

/**
 * Performs a POST request
 */
export async function post<T = unknown>(
  url: string,
  data?: unknown,
  config?: ApiRequestConfig
): Promise<T> {
  const response = await api.post<ApiResponse<T>>(url, data, config);
  return response.data.data;
}

/**
 * Performs a PUT request
 */
export async function put<T = unknown>(
  url: string,
  data?: unknown,
  config?: ApiRequestConfig
): Promise<T> {
  const response = await api.put<ApiResponse<T>>(url, data, config);
  return response.data.data;
}

/**
 * Performs a PATCH request
 */
export async function patch<T = unknown>(
  url: string,
  data?: unknown,
  config?: ApiRequestConfig
): Promise<T> {
  const response = await api.patch<ApiResponse<T>>(url, data, config);
  return response.data.data;
}

/**
 * Performs a DELETE request
 */
export async function del<T = unknown>(
  url: string,
  config?: ApiRequestConfig
): Promise<T> {
  const response = await api.delete<ApiResponse<T>>(url, config);
  return response.data.data;
}

// ============================================
// Specialized Request Methods
// ============================================

/**
 * Performs a file upload request with progress tracking
 */
export async function uploadFile<T = unknown>(
  url: string,
  file: File,
  onProgress?: (progress: number) => void,
  config?: ApiRequestConfig
): Promise<T> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await api.post<ApiResponse<T>>(url, formData, {
    ...config,
    headers: {
      "Content-Type": "multipart/form-data",
      ...config?.headers,
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total
        );
        onProgress(progress);
      }
    },
  });

  return response.data.data;
}

/**
 * Performs a file download request
 */
export async function downloadFile(
  url: string,
  filename?: string,
  config?: ApiRequestConfig
): Promise<void> {
  const response = await api.get(url, {
    ...config,
    responseType: "blob",
  });

  const blob = new Blob([response.data]);
  const downloadUrl = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = downloadUrl;
  link.download = filename || "download";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(downloadUrl);
}

/**
 * Performs a paginated GET request
 */
export async function getPaginated<T = unknown>(
  url: string,
  page = 1,
  perPage = 20,
  config?: ApiRequestConfig
): Promise<PaginatedResponse<T>> {
  const params = new URLSearchParams({
    page: String(page),
    per_page: String(perPage),
  });

  const fullUrl = `${url}?${params.toString()}`;
  const response = await api.get<ApiResponse<PaginatedResponse<T>>>(fullUrl, config);
  return response.data.data;
}

// ============================================
// Error Handling
// ============================================

/**
 * Extracts error message from API error
 */
export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ApiError>;
    return (
      axiosError.response?.data?.message ||
      axiosError.message ||
      "An unexpected error occurred"
    );
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "An unexpected error occurred";
}

/**
 * Extracts validation errors from API error
 */
export function getValidationErrors(
  error: unknown
): Record<string, string[]> | undefined {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ApiError>;
    return axiosError.response?.data?.details;
  }
  return undefined;
}

/**
 * Checks if error is a network error
 */
export function isNetworkError(error: unknown): boolean {
  return axios.isAxiosError(error) && !error.response;
}

/**
 * Checks if error is an authentication error
 */
export function isAuthError(error: unknown): boolean {
  return axios.isAxiosError(error) && error.response?.status === 401;
}

// ============================================
// Request Cancellation
// ============================================

/**
 * Creates an abort controller for request cancellation
 */
export function createAbortController(): AbortController {
  return new AbortController();
}

/**
 * Creates a cancel token (legacy, prefer AbortController)
 */
export const CancelToken = axios.CancelToken;

/**
 * Checks if error is a cancellation error
 */
export function isCancel(error: unknown): boolean {
  return axios.isCancel(error);
}

// ============================================
// API Endpoints Helper
// ============================================

/**
 * API endpoint paths – SynthAI Pro
 */
export const endpoints = {
  auth: {
    login: "/api/v1/auth/login",
    register: "/api/v1/auth/register",
    logout: "/api/v1/auth/logout",
    refresh: "/api/v1/auth/refresh",
    me: "/api/v1/users/me",
  },
  users: {
    me: "/api/v1/users/me",
    update: "/api/v1/users/me",
    usage: "/api/v1/users/me/usage",
  },
  datasets: {
    list: "/api/v1/datasets",
    create: "/api/v1/datasets",
    get: (id: string) => `/api/v1/datasets/${id}`,
    update: (id: string) => `/api/v1/datasets/${id}`,
    delete: (id: string) => `/api/v1/datasets/${id}`,
    records: (id: string) => `/api/v1/datasets/${id}/records`,
  },
  generate: {
    start: "/api/v1/generate",
    history: "/api/v1/generate/history",
    quota: "/api/v1/generate/quota",
    job: (id: string) => `/api/v1/generate/jobs/${id}`,
  },
  review: {
    list: "/api/v1/review",
    get: (id: string) => `/api/v1/review/${id}`,
    update: (id: string) => `/api/v1/review/${id}`,
    approve: (id: string) => `/api/v1/review/${id}/approve`,
    reject: (id: string) => `/api/v1/review/${id}/reject`,
    stats: "/api/v1/review/stats/overview",
  },
  judge: {
    evaluate: "/api/v1/judge",
    compare: "/api/v1/judge/compare",
    batch: "/api/v1/judge/batch",
  },
  knowledge: {
    list: "/api/v1/knowledge",
    create: "/api/v1/knowledge",
    get: (id: string) => `/api/v1/knowledge/${id}`,
    delete: (id: string) => `/api/v1/knowledge/${id}`,
    search: "/api/v1/knowledge/search",
    upload: "/api/v1/knowledge/upload",
  },
  enhance: {
    prompt: "/api/v1/enhance-prompt",
  },
  export: {
    start: "/api/v1/export",
    status: (id: string) => `/api/v1/export/${id}`,
    download: (id: string) => `/api/v1/export/${id}/download`,
  },
  workspaces: {
    list: "/api/v1/workspaces",
  },
  apiKeys: {
    list: "/api/v1/api-keys",
    create: "/api/v1/api-keys",
    revoke: (id: string) => `/api/v1/api-keys/${id}`,
  },
  webhooks: {
    list: "/api/v1/webhooks",
    create: "/api/v1/webhooks",
    delete: (id: string) => `/api/v1/webhooks/${id}`,
  },
  analytics: {
    overview: "/api/v1/analytics/overview",
    generationHistory: (days: number) => `/api/v1/analytics/generation-history?days=${days}`,
    qualityDistribution: "/api/v1/analytics/quality-distribution",
    reviewStats: "/api/v1/analytics/review-stats",
  },
  notifications: {
    list: "/api/v1/notifications",
    unreadCount: "/api/v1/notifications/unread-count",
    markRead: (id: string) => `/api/v1/notifications/${id}/read`,
    markAllRead: "/api/v1/notifications/read-all",
    delete: (id: string) => `/api/v1/notifications/${id}`,
    clear: "/api/v1/notifications",
  },
} as const;

// ============================================
// Export instance (named + default for compatibility)
// ============================================

// Named export so hooks can do: import api, { endpoints } from '@/lib/api'
export { api };
export default api;
