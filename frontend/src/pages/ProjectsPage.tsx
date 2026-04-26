import { useEffect, useState } from 'react';
import { Button, Card, Group, Loader, Modal, Stack, Table, TextInput, Title, MultiSelect, PasswordInput, Tabs } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { api } from '@/api/client';

type Project = {
  id: number;
  name: string;
  description?: string;
  github_token?: string;
};

type User = {
  id: number;
  username: string;
};

type Team = {
  id: number;
  name: string;
};

export function ProjectsPage() {
  const [items, setItems] = useState<Project[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(true);
  const [opened, { open, close }] = useDisclosure(false);
  const [editing, setEditing] = useState<Project | null>(null);
  const [form, setForm] = useState({
    name: '',
    description: '',
    github_token: '',
    user_ids: [] as number[],
    team_ids: [] as number[],
  });

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      const [projectsRes, usersRes, teamsRes] = await Promise.all([
        api.get<Project[]>('/api/projects/'),
        api.get<User[]>('/api/users/'),
        api.get<Team[]>('/api/teams/'),
      ]);
      setItems(projectsRes.data ?? []);
      setUsers(usersRes.data ?? []);
      setTeams(teamsRes.data ?? []);
    } finally {
      setLoading(false);
    }
  }

  function startCreate() {
    setEditing(null);
    setForm({ name: '', description: '', github_token: '', user_ids: [], team_ids: [] });
    open();
  }

  async function startEdit(p: Project) {
    setEditing(p);
    // Load full project data to get user_ids and team_ids
    try {
      const res = await api.get<Project & { users?: User[], teams?: Team[] }>(`/api/projects/${p.id}`);
      const project = res.data;
      setForm({
        name: project.name,
        description: project.description || '',
        github_token: '',
        user_ids: project.users?.map(u => u.id) || [],
        team_ids: project.teams?.map(t => t.id) || [],
      });
    } catch {
      setForm({
        name: p.name,
        description: p.description || '',
        github_token: '',
        user_ids: [],
        team_ids: [],
      });
    }
    open();
  }

  async function saveProject() {
    const payload = {
      ...form,
      github_token: form.github_token || undefined,
    };
    if (editing) {
      await api.put(`/api/projects/${editing.id}`, payload);
    } else {
      await api.post('/api/projects/', payload);
    }
    await loadData();
    close();
  }

  async function deleteProject(p: Project) {
    await api.delete(`/api/projects/${p.id}`);
    setItems(items.filter(x => x.id !== p.id));
  }

  return (
    <>
      <Title order={2} mb="md">Проекты</Title>
      <Group justify="space-between" mb="sm">
        <div />
        <Button onClick={startCreate}>Добавить</Button>
      </Group>
      <Card withBorder>
        {loading ? (
          <Loader />
        ) : (
          <Table highlightOnHover withTableBorder stickyHeader>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>ID</Table.Th>
                <Table.Th>Название</Table.Th>
                <Table.Th>Описание</Table.Th>
                <Table.Th></Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {items.map((p) => (
                <Table.Tr key={p.id}>
                  <Table.Td>{p.id}</Table.Td>
                  <Table.Td>{p.name}</Table.Td>
                  <Table.Td>{p.description || '-'}</Table.Td>
                  <Table.Td>
                    <Group gap="xs">
                      <Button size="compact-xs" variant="light" onClick={() => startEdit(p)}>Изменить</Button>
                      <Button size="compact-xs" variant="subtle" color="red" onClick={() => deleteProject(p)}>Удалить</Button>
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        )}
      </Card>

      <Modal opened={opened} onClose={close} title={editing ? 'Изменить проект' : 'Добавить проект'} size="lg">
        <Tabs defaultValue="basic">
          <Tabs.List>
            <Tabs.Tab value="basic">Основное</Tabs.Tab>
            <Tabs.Tab value="access">Права доступа</Tabs.Tab>
          </Tabs.List>

          <Tabs.Panel value="basic" pt="md">
            <Stack>
              <TextInput label="Название" value={form.name} onChange={(e) => setForm({ ...form, name: e.currentTarget.value })} required />
              <TextInput label="Описание" value={form.description} onChange={(e) => setForm({ ...form, description: e.currentTarget.value })} />
              <PasswordInput label="GitHub токен (для приватных репозиториев)" value={form.github_token} onChange={(e) => setForm({ ...form, github_token: e.currentTarget.value })} />
            </Stack>
          </Tabs.Panel>

          <Tabs.Panel value="access" pt="md">
            <Stack>
              <MultiSelect
                label="Пользователи"
                data={users.map(u => ({ value: u.id.toString(), label: u.username }))}
                value={form.user_ids.map(String)}
                onChange={(v) => setForm({ ...form, user_ids: v.map(Number) })}
                placeholder="Выберите пользователей"
                searchable
              />
              <MultiSelect
                label="Группы"
                data={teams.map(t => ({ value: t.id.toString(), label: t.name }))}
                value={form.team_ids.map(String)}
                onChange={(v) => setForm({ ...form, team_ids: v.map(Number) })}
                placeholder="Выберите группы"
                searchable
              />
            </Stack>
          </Tabs.Panel>
        </Tabs>

        <Group justify="flex-end" mt="md">
          <Button onClick={saveProject}>{editing ? 'Сохранить' : 'Создать'}</Button>
        </Group>
      </Modal>
    </>
  );
}


