import { useEffect, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Button, Container, Paper, PasswordInput, Stack, Text, TextInput, Title, Alert } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { login, me, getAuthStatus, bootstrap } from '@/api/auth';
import { useAuthStore } from '@/store/auth';

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation() as any;
  const from = location.state?.from?.pathname || '/';
  const { token, setToken, setUser } = useAuthStore();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [checkingStatus, setCheckingStatus] = useState(true);
  const [needsBootstrap, setNeedsBootstrap] = useState(false);

  useEffect(() => {
    if (token) navigate(from, { replace: true });
  }, [token, from, navigate]);

  useEffect(() => {
    (async () => {
      try {
        const status = await getAuthStatus();
        setNeedsBootstrap(status.needs_bootstrap);
      } catch (err) {
        // ignore
      } finally {
        setCheckingStatus(false);
      }
    })();
  }, []);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await login({ username, password });
      const token = res.access_token;
      setToken(token);
      const userInfo = await me(token);
      setUser(userInfo as any);
      navigate(from, { replace: true });
    } catch (err: any) {
      const msg = err?.response?.data?.detail || 'Ошибка авторизации';
      notifications.show({ color: 'red', title: 'Вход', message: msg });
    } finally {
      setLoading(false);
    }
  }

  async function handleBootstrap(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      await bootstrap({ username, email, password });
      notifications.show({ color: 'green', title: 'Успех', message: 'Первый пользователь создан. Выполняется вход...' });
      // Автоматически логинимся после bootstrap
      const res = await login({ username, password });
      const token = res.access_token;
      setToken(token);
      const userInfo = await me(token);
      setUser(userInfo as any);
      navigate(from, { replace: true });
    } catch (err: any) {
      const msg = err?.response?.data?.detail || 'Ошибка создания пользователя';
      notifications.show({ color: 'red', title: 'Ошибка', message: msg });
    } finally {
      setLoading(false);
    }
  }

  if (checkingStatus) {
    return (
      <Container size={420} my={60}>
        <Text ta="center">Загрузка...</Text>
      </Container>
    );
  }

  if (needsBootstrap) {
    return (
      <Container size={420} my={60}>
        <Title ta="center" mb="sm">Первичная настройка</Title>
        <Text ta="center" c="dimmed" size="sm" mb="md">Создайте первого администратора</Text>
        <Alert color="blue" mb="md">
          База данных пуста. Создайте первого суперпользователя для доступа к системе.
        </Alert>
        <Paper withBorder p="md" radius="md" component="form" onSubmit={handleBootstrap}>
          <Stack>
            <TextInput label="Имя пользователя" value={username} onChange={(e) => setUsername(e.currentTarget.value)} required autoFocus />
            <TextInput label="Email" type="email" value={email} onChange={(e) => setEmail(e.currentTarget.value)} required />
            <PasswordInput label="Пароль" value={password} onChange={(e) => setPassword(e.currentTarget.value)} required minLength={8} maxLength={128} description="8–128 символов" />
            <Button type="submit" loading={loading}>Создать администратора</Button>
          </Stack>
        </Paper>
      </Container>
    );
  }

  return (
    <Container size={420} my={60}>
      <Title ta="center" mb="sm">Вход в админку</Title>
      <Text ta="center" c="dimmed" size="sm" mb="md">Введите логин и пароль</Text>
      <Paper withBorder p="md" radius="md" component="form" onSubmit={handleLogin}>
        <Stack>
          <TextInput label="Имя пользователя" value={username} onChange={(e) => setUsername(e.currentTarget.value)} required autoFocus />
          <PasswordInput label="Пароль" value={password} onChange={(e) => setPassword(e.currentTarget.value)} required />
          <Button type="submit" loading={loading}>Войти</Button>
        </Stack>
      </Paper>
    </Container>
  );
}


