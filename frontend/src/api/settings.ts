import { api } from '@/api/client';

export type SettingsResponse = {
  app_name: string;
  telegram_bot_token_set: boolean;
  telegram_default_chat_id: string | null;
};

export type SettingsUpdate = Partial<{
  app_name: string;
  telegram_bot_token: string;
  telegram_default_chat_id: string | null;
}>;

export async function fetchSettings(): Promise<SettingsResponse> {
  const res = await api.get<SettingsResponse>('/api/settings/');
  return res.data;
}

export async function updateSettings(data: SettingsUpdate): Promise<SettingsResponse> {
  const res = await api.put<SettingsResponse>('/api/settings/', data);
  return res.data;
}


