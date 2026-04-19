import { jwtDecode } from "jwt-decode";

// ============================================
// Type Definitions
// ============================================

/**
 * User role types
 */
export type UserRole = "free" | "basic" | "pro" | "enterprise" | "admin";

/**
 * User subscription status
 */
export type SubscriptionStatus =
  | "active"
  | "inactive"
  | "pending"
  | "cancelled"
  | "expired";

/**
 * User data interface
 */
export interface User {
  id: string;
  email: string;
  username: string;
  display_name: string | null;
  avatar_url: string | null;
  role: UserRole;
  is_verified: boolean;
  subscription_status: SubscriptionStatus;
  subscription_expires_at: string | null;
  created_at: string;
  updated_at: string;
  preferences: UserPreferences;
}

/**
 * User preferences interface
 */
export interface UserPreferences {
  language: string;
  theme: "dark" | "light" | "system";
  notifications_enabled: boolean;
  email_notifications: boolean;
  auto_save: boolean;
  default_export_format: "mp3" | "wav" | "flac";
  default_bpm: number;
  default_key: string;
}

/**
 * JWT token payload interface
 */
export interface JwtPayload {
  sub: string; // User ID
  email: string;
  username: string;
  role: UserRole;
  iat: number; // Issued at
  exp: number; // Expiration
  jti: string; // Token ID
}

/**
 * Auth tokens interface
 */
export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

/**
 * Login credentials interface
 */
export interface LoginCredentials {
  email: string;
  password: string;
  remember_me?: boolean;
}

/**
 * Registration data interface
 */
export interface RegistrationData {
  email: string;
  username: string;
  password: string;
  display_name?: string;
  accept_terms: boolean;
}

/**
 * Password reset request interface
 */
export interface PasswordResetRequest {
  email: string;
}

/**
 * Password reset confirmation interface
 */
export interface PasswordResetConfirmation {
  token: string;
  new_password: string;
  confirm_password: string;
}

// ============================================
// Storage Keys
// ============================================

const STORAGE_KEYS = {
  ACCESS_TOKEN: "synthai-access-token",
  REFRESH_TOKEN: "synthai-refresh-token",
  USER: "synthai-user",
  PREFERENCES: "synthai-preferences",
  REMEMBER_ME: "synthai-remember-me",
  LAST_ACTIVITY: "synthai-last-activity",
} as const;

// ============================================
// Token Management
// ============================================

/**
 * Gets the access token from storage
 */
export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN);
}

/**
 * Gets the refresh token from storage
 */
export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(STORAGE_KEYS.REFRESH_TOKEN);
}

/**
 * Sets authentication tokens in storage
 */
export function setTokens(tokens: AuthTokens): void {
  if (typeof window === "undefined") return;

  localStorage.setItem(STORAGE_KEYS.ACCESS_TOKEN, tokens.access_token);
  localStorage.setItem(STORAGE_KEYS.REFRESH_TOKEN, tokens.refresh_token);

  // Update last activity
  updateLastActivity();
}

/**
 * Clears all authentication data from storage
 */
export function clearAuth(): void {
  if (typeof window === "undefined") return;

  localStorage.removeItem(STORAGE_KEYS.ACCESS_TOKEN);
  localStorage.removeItem(STORAGE_KEYS.REFRESH_TOKEN);
  localStorage.removeItem(STORAGE_KEYS.USER);
  localStorage.removeItem(STORAGE_KEYS.LAST_ACTIVITY);

  // Keep preferences but clear remember me
  localStorage.removeItem(STORAGE_KEYS.REMEMBER_ME);
}

// ============================================
// JWT Token Operations
// ============================================

/**
 * Decodes a JWT token
 */
export function decodeToken(token: string): JwtPayload | null {
  try {
    return jwtDecode<JwtPayload>(token);
  } catch {
    return null;
  }
}

/**
 * Checks if a token is expired
 */
export function isTokenExpired(token: string): boolean {
  const decoded = decodeToken(token);
  if (!decoded) return true;

  const currentTime = Math.floor(Date.now() / 1000);
  return decoded.exp < currentTime;
}

/**
 * Gets token expiration time in milliseconds
 */
export function getTokenExpiration(token: string): number | null {
  const decoded = decodeToken(token);
  if (!decoded) return null;

  return decoded.exp * 1000;
}

/**
 * Gets time until token expiration in seconds
 */
export function getTokenTimeRemaining(token: string): number {
  const decoded = decodeToken(token);
  if (!decoded) return 0;

  const currentTime = Math.floor(Date.now() / 1000);
  return Math.max(0, decoded.exp - currentTime);
}

/**
 * Checks if token will expire within specified minutes
 */
export function willTokenExpireSoon(
  token: string,
  minutes = 5
): boolean {
  const timeRemaining = getTokenTimeRemaining(token);
  return timeRemaining < minutes * 60;
}

// ============================================
// User Management
// ============================================

/**
 * Gets the current user from storage
 */
export function getCurrentUser(): User | null {
  if (typeof window === "undefined") return null;

  const userJson = localStorage.getItem(STORAGE_KEYS.USER);
  if (!userJson) return null;

  try {
    return JSON.parse(userJson) as User;
  } catch {
    return null;
  }
}

/**
 * Sets the current user in storage
 */
export function setCurrentUser(user: User): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(user));
}

/**
 * Updates current user data (partial update)
 */
export function updateCurrentUser(updates: Partial<User>): void {
  const currentUser = getCurrentUser();
  if (currentUser) {
    setCurrentUser({ ...currentUser, ...updates });
  }
}

/**
 * Checks if user has required role
 */
export function hasRole(requiredRole: UserRole | UserRole[]): boolean {
  const user = getCurrentUser();
  if (!user) return false;

  const roles = Array.isArray(requiredRole) ? requiredRole : [requiredRole];
  return roles.includes(user.role);
}

/**
 * Checks if user has active subscription
 */
export function hasActiveSubscription(): boolean {
  const user = getCurrentUser();
  if (!user) return false;

  return (
    user.subscription_status === "active" &&
    (!user.subscription_expires_at ||
      new Date(user.subscription_expires_at) > new Date())
  );
}

/**
 * Checks if user can access premium features
 */
export function canAccessPremium(): boolean {
  const user = getCurrentUser();
  if (!user) return false;

  return (
    user.role === "pro" ||
    user.role === "enterprise" ||
    user.role === "admin" ||
    hasActiveSubscription()
  );
}

// ============================================
// Authentication State
// ============================================

/**
 * Checks if user is authenticated
 */
export function isAuthenticated(): boolean {
  const token = getAccessToken();
  if (!token) return false;

  return !isTokenExpired(token);
}

/**
 * Checks if authentication is valid and not expiring soon
 */
export function isAuthValid(): boolean {
  const token = getAccessToken();
  if (!token) return false;

  return !isTokenExpired(token) && !willTokenExpireSoon(token, 2);
}

/**
 * Gets authentication state details
 */
export function getAuthState(): {
  isAuthenticated: boolean;
  isTokenValid: boolean;
  isExpiringSoon: boolean;
  user: User | null;
} {
  const token = getAccessToken();
  const user = getCurrentUser();

  if (!token) {
    return {
      isAuthenticated: false,
      isTokenValid: false,
      isExpiringSoon: false,
      user: null,
    };
  }

  const tokenExpired = isTokenExpired(token);
  const expiringSoon = willTokenExpireSoon(token, 5);

  return {
    isAuthenticated: !tokenExpired,
    isTokenValid: !tokenExpired && !expiringSoon,
    isExpiringSoon: expiringSoon,
    user,
  };
}

// ============================================
// Session Management
// ============================================

/**
 * Updates last activity timestamp
 */
export function updateLastActivity(): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(STORAGE_KEYS.LAST_ACTIVITY, Date.now().toString());
}

/**
 * Gets last activity timestamp
 */
export function getLastActivity(): number | null {
  if (typeof window === "undefined") return null;

  const timestamp = localStorage.getItem(STORAGE_KEYS.LAST_ACTIVITY);
  return timestamp ? parseInt(timestamp, 10) : null;
}

/**
 * Checks if session has expired due to inactivity
 */
export function isSessionExpired(maxInactiveMinutes = 30): boolean {
  const lastActivity = getLastActivity();
  if (!lastActivity) return true;

  const inactiveTime = Date.now() - lastActivity;
  return inactiveTime > maxInactiveMinutes * 60 * 1000;
}

/**
 * Sets remember me preference
 */
export function setRememberMe(remember: boolean): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(STORAGE_KEYS.REMEMBER_ME, String(remember));
}

/**
 * Gets remember me preference
 */
export function getRememberMe(): boolean {
  if (typeof window === "undefined") return false;
  return localStorage.getItem(STORAGE_KEYS.REMEMBER_ME) === "true";
}

// ============================================
// Preferences Management
// ============================================

const DEFAULT_PREFERENCES: UserPreferences = {
  language: "en",
  theme: "dark",
  notifications_enabled: true,
  email_notifications: true,
  auto_save: true,
  default_export_format: "mp3",
  default_bpm: 120,
  default_key: "C",
};

/**
 * Gets user preferences
 */
export function getPreferences(): UserPreferences {
  if (typeof window === "undefined") return DEFAULT_PREFERENCES;

  const prefsJson = localStorage.getItem(STORAGE_KEYS.PREFERENCES);
  if (!prefsJson) return DEFAULT_PREFERENCES;

  try {
    return { ...DEFAULT_PREFERENCES, ...JSON.parse(prefsJson) };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

/**
 * Sets user preferences
 */
export function setPreferences(preferences: Partial<UserPreferences>): void {
  if (typeof window === "undefined") return;

  const current = getPreferences();
  const updated = { ...current, ...preferences };
  localStorage.setItem(STORAGE_KEYS.PREFERENCES, JSON.stringify(updated));
}

/**
 * Resets preferences to defaults
 */
export function resetPreferences(): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(
    STORAGE_KEYS.PREFERENCES,
    JSON.stringify(DEFAULT_PREFERENCES)
  );
}

// ============================================
// Permission Helpers
// ============================================

/**
 * Role hierarchy for permission checking
 */
const ROLE_HIERARCHY: Record<UserRole, number> = {
  free: 1,
  basic: 2,
  pro: 3,
  enterprise: 4,
  admin: 5,
};

/**
 * Checks if user has minimum required role level
 */
export function hasMinimumRole(minRole: UserRole): boolean {
  const user = getCurrentUser();
  if (!user) return false;

  return ROLE_HIERARCHY[user.role] >= ROLE_HIERARCHY[minRole];
}

/**
 * Feature access map by role
 */
const FEATURE_ACCESS: Record<string, UserRole[]> = {
  basic_generation: ["free", "basic", "pro", "enterprise", "admin"],
  advanced_generation: ["pro", "enterprise", "admin"],
  stem_separation: ["pro", "enterprise", "admin"],
  unlimited_exports: ["pro", "enterprise", "admin"],
  high_quality_export: ["pro", "enterprise", "admin"],
  api_access: ["enterprise", "admin"],
  team_collaboration: ["enterprise", "admin"],
  priority_support: ["enterprise", "admin"],
  admin_panel: ["admin"],
};

/**
 * Checks if user can access a specific feature
 */
export function canAccessFeature(feature: string): boolean {
  const user = getCurrentUser();
  if (!user) return false;

  const allowedRoles = FEATURE_ACCESS[feature];
  if (!allowedRoles) return false;

  return allowedRoles.includes(user.role);
}

// ============================================
// Auth Event Handlers
// ============================================

type AuthEventType = "login" | "logout" | "token_refresh" | "session_expired";
type AuthEventHandler = () => void;

const authEventHandlers: Map<AuthEventType, Set<AuthEventHandler>> = new Map();

/**
 * Subscribes to auth events
 */
export function onAuthEvent(
  event: AuthEventType,
  handler: AuthEventHandler
): () => void {
  if (!authEventHandlers.has(event)) {
    authEventHandlers.set(event, new Set());
  }
  authEventHandlers.get(event)!.add(handler);

  // Return unsubscribe function
  return () => {
    authEventHandlers.get(event)?.delete(handler);
  };
}

/**
 * Emits an auth event
 */
export function emitAuthEvent(event: AuthEventType): void {
  authEventHandlers.get(event)?.forEach((handler) => handler());
}

// ============================================
// Initialization
// ============================================

/**
 * Initializes authentication state
 * Should be called on app startup
 */
export function initializeAuth(): void {
  if (typeof window === "undefined") return;

  // Check for existing session
  const token = getAccessToken();
  if (token) {
    if (isTokenExpired(token)) {
      // Token expired, clear auth
      clearAuth();
      emitAuthEvent("session_expired");
    } else if (willTokenExpireSoon(token)) {
      // Token expiring soon, trigger refresh
      emitAuthEvent("token_refresh");
    }
  }

  // Set up activity tracking
  const trackActivity = () => updateLastActivity();
  window.addEventListener("click", trackActivity);
  window.addEventListener("keydown", trackActivity);
  window.addEventListener("scroll", trackActivity);
  window.addEventListener("mousemove", trackActivity);
}

// ============================================
// Export default
// ============================================

export default {
  getAccessToken,
  getRefreshToken,
  setTokens,
  clearAuth,
  decodeToken,
  isTokenExpired,
  getTokenExpiration,
  getTokenTimeRemaining,
  willTokenExpireSoon,
  getCurrentUser,
  setCurrentUser,
  updateCurrentUser,
  hasRole,
  hasActiveSubscription,
  canAccessPremium,
  isAuthenticated,
  isAuthValid,
  getAuthState,
  updateLastActivity,
  getLastActivity,
  isSessionExpired,
  setRememberMe,
  getRememberMe,
  getPreferences,
  setPreferences,
  resetPreferences,
  hasMinimumRole,
  canAccessFeature,
  onAuthEvent,
  emitAuthEvent,
  initializeAuth,
};
