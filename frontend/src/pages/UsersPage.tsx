import { useEffect, useState } from 'react';
import { Badge, Button, Card, Group, Loader, Modal, Stack, Switch, Table, Text, TextInput, Title, PasswordInput } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { api } from '@/api/client';

type User = {
  id: number;
  username: string;
  is_active: boolean;
  is_superuser?: boolean;
};

export function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [opened, { open, close }] = useDisclosure(false);
  const [editing, setEditing] = useState<User | null>(null);
  const [form, setForm] = useState({ username: '', email: '', password: '', is_active: true, is_superuser: false });

  useEffect(() => {
    (async () => {
      try {
        const res = await api.get<User[]>('/api/users/');
        setUsers(res.data ?? []);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  function startCreate() {
    setEditing(null);
    setForm({ username: '', email: '', password: '', is_active: true, is_superuser: false });
    open();
  }

  function startEdit(u: User) {
    setEditing(u);
    setForm({ username: u.username, email: (u as any).email ?? '', password: '', is_active: u.is_active, is_superuser: !!u.is_superuser });
    open();
  }

  async function saveUser() {
    if (editing) {
      await api.put(`/api/users/${editing.id}`, {
        username: form.username,
        email: form.email,
        is_active: form.is_active,
        is_superuser: form.is_superuser,
        password: form.password || undefined,
      });
    } else {
      await api.post('/api/users/', {
        username: form.username,
        email: form.email,
        password: form.password,
      });
    }
    const res = await api.get<User[]>('/api/users/');
    setUsers(res.data ?? []);
    close();
  }

  async function deleteUser(u: User) {
    await api.delete(`/api/users/${u.id}`);
    setUsers(users.filter(x => x.id !== u.id));
  }

  return (
    <>
      <Title order={2} mb="md">Пользователи</Title>
      <Group justify="space-between" mb="sm">
        <div />
        <Button onClick={startCreate}>Добавить</Button>
      </Group>
      <Card withBorder>
        {loading ? (
          <Loader />)
          : (
          <Table highlightOnHover stickyHeader withTableBorder>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>ID</Table.Th>
                <Table.Th>Логин</Table.Th>
                <Table.Th>Статус</Table.Th>
                <Table.Th>Роль</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {users.map((u) => (
                <Table.Tr key={u.id}>
                  <Table.Td>{u.id}</Table.Td>
                  <Table.Td>{u.username}</Table.Td>
                  <Table.Td>
                    <Badge color={u.is_active ? 'teal' : 'gray'}>{u.is_active ? 'Активен' : 'Выключен'}</Badge>
                  </Table.Td>
                  <Table.Td>
                    <Group gap="xs">
                      {u.is_superuser && <Badge color="violet">admin</Badge>}
                    </Group>
                  </Table.Td>
                <Table.Td>
                  <Group gap="xs">
                    <Button size="compact-xs" variant="light" onClick={() => startEdit(u)}>Изменить</Button>
                    <Button size="compact-xs" variant="subtle" color="red" onClick={() => deleteUser(u)}>Удалить</Button>
                  </Group>
                </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        )}
      </Card>

      <Modal opened={opened} onClose={close} title={editing ? 'Изменить пользователя' : 'Добавить пользователя'}>
        <Stack>
          <TextInput label="Логин" value={form.username} onChange={(e) => setForm({ ...form, username: e.currentTarget.value })} required />
          <TextInput label="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.currentTarget.value })} required />
          <PasswordInput label={editing ? 'Новый пароль (опционально)' : 'Пароль'} value={form.password} onChange={(e) => setForm({ ...form, password: e.currentTarget.value })} required={!editing} />
          <Group>
            <Switch label="Активен" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.currentTarget.checked })} />
            <Switch label="Суперпользователь" checked={form.is_superuser} onChange={(e) => setForm({ ...form, is_superuser: e.currentTarget.checked })} />
          </Group>
          <Group justify="flex-end">
            <Button onClick={saveUser}>{editing ? 'Сохранить' : 'Создать'}</Button>
          </Group>
        </Stack>
      </Modal>
    </>
  );
}


