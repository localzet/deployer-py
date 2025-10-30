import { api } from './client';

export type LoginRequest = { username: string; password: string };
export type TokenResponse = { access_token: string; token_type: string };
export type AuthStatus = { needs_bootstrap: boolean };
export type BootstrapRequest = { username: string; email: string; password: string };
export type UserResponse = { id: number; username: string; email: string; is_active: boolean; is_superuser: boolean };

export async function login(data: LoginRequest): Promise<TokenResponse> {
  const res = await api.post<TokenResponse>('/api/auth/login', data);
  return res.data;
}

export async function me<T = any>(token?: string): Promise<T> {
  const config = token ? { headers: { Authorization: `Bearer ${token}` } } : {};
  const res = await api.get<T>('/api/auth/me', config);
  return res.data;
}

export async function getAuthStatus(): Promise<AuthStatus> {
  const res = await api.get<AuthStatus>('/api/auth/status');
  return res.data;
}

export async function bootstrap(data: BootstrapRequest): Promise<UserResponse> {
  const res = await api.post<UserResponse>('/api/auth/bootstrap', data);
  return res.data;
}


