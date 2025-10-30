import { useEffect, useState } from 'react';
import { Button, Card, PasswordInput, Stack, TextInput, Title, Group, Badge, NumberInput } from '@mantine/core';
import { fetchSettings, updateSettings, SettingsResponse } from '@/api/settings';
import { notifications } from '@mantine/notifications';

export function SettingsPage() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [data, setData] = useState<SettingsResponse | null>(null);

  const [appName, setAppName] = useState('');
  const [tgToken, setTgToken] = useState('');
  const [tgChatId, setTgChatId] = useState<string | ''>('');
  const [ghSecret, setGhSecret] = useState('');
  const [portainerUrl, setPortainerUrl] = useState('');
  const [portainerApiKey, setPortainerApiKey] = useState('');
  const [portainerEndpointId, setPortainerEndpointId] = useState<number | ''>('');

  useEffect(() => {
    (async () => {
      try {
        const s = await fetchSettings();
        setData(s);
        setAppName(s.app_name);
        setTgToken('');
        setTgChatId(s.telegram_default_chat_id ?? '');
        setGhSecret('');
        setPortainerUrl((s as any).portainer_url || '');
        setPortainerEndpointId((s as any).portainer_endpoint_id ?? '');
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function handleSave() {
    setSaving(true);
    try {
      const res = await updateSettings({
        app_name: appName,
        telegram_bot_token: tgToken || undefined,
        telegram_default_chat_id: tgChatId || null,
        github_webhook_secret: ghSecret || undefined,
        portainer_url: portainerUrl || undefined,
        portainer_api_key: portainerApiKey || undefined,
        portainer_endpoint_id: typeof portainerEndpointId === 'number' ? portainerEndpointId : undefined,
      });
      setData(res);
      setTgToken('');
      notifications.show({ color: 'green', title: 'Сохранено', message: 'Настройки обновлены' });
    } catch (e: any) {
      notifications.show({ color: 'red', title: 'Ошибка', message: e?.response?.data?.detail || 'Не удалось сохранить' });
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <Title order={2} mb="md">Настройки</Title>
      <Card withBorder>
        <Stack>
          <TextInput label="Имя приложения" value={appName} onChange={(e) => setAppName(e.currentTarget.value)} disabled={loading} />
          <Group gap="sm">
            <PasswordInput style={{ flex: 1 }} label="Telegram Bot Token" placeholder="введите новый токен, чтобы заменить" value={tgToken} onChange={(e) => setTgToken(e.currentTarget.value)} disabled={loading} />
            {data?.telegram_bot_token_set && <Badge color="teal">Токен установлен</Badge>}
          </Group>
          <TextInput label="Telegram Chat ID по умолчанию" value={tgChatId} onChange={(e) => setTgChatId(e.currentTarget.value)} disabled={loading} />
          <Group gap="sm">
            <PasswordInput style={{ flex: 1 }} label="GitHub Webhook Secret" placeholder="введите новый secret, чтобы заменить" value={ghSecret} onChange={(e) => setGhSecret(e.currentTarget.value)} disabled={loading} />
            {(data as any)?.github_webhook_secret_set && <Badge color="teal">Secret установлен</Badge>}
          </Group>
          <TextInput label="Portainer URL" value={portainerUrl} onChange={(e) => setPortainerUrl(e.currentTarget.value)} disabled={loading} />
          <PasswordInput label="Portainer API Key" value={portainerApiKey} onChange={(e) => setPortainerApiKey(e.currentTarget.value)} disabled={loading} />
          <NumberInput label="Portainer Endpoint ID" value={portainerEndpointId} onChange={setPortainerEndpointId} disabled={loading} />
          <Group justify="flex-end">
            <Button onClick={handleSave} loading={saving} disabled={loading}>Сохранить</Button>
          </Group>
        </Stack>
      </Card>
    </>
  );
}


