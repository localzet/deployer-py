import { useEffect, useState } from 'react';
import { Badge, Button, Card, Group, Loader, Modal, Stack, Table, Text, TextInput, Title, Select, CopyButton, Tooltip, ActionIcon, MultiSelect, PasswordInput, Tabs } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { IconCheck, IconCopy } from '@tabler/icons-react';
import { api } from '@/api/client';
import { useNavigate } from 'react-router-dom';

type Container = {
  id: number;
  uuid: string;
  name: string;
  description?: string;
  project_id?: number;
  github_repo: string;
  github_branch: string;
  docker_image: string;
  portainer_webhook_url: string;
  webhook_url: string;
  created_at: string;
};

type Project = {
  id: number;
  name: string;
};

type User = {
  id: number;
  username: string;
};

type Team = {
  id: number;
  name: string;
};

export function ContainersPage() {
  const [items, setItems] = useState<Container[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(true);
  const [opened, { open, close }] = useDisclosure(false);
  const [editing, setEditing] = useState<Container | null>(null);
  const [form, setForm] = useState({
    name: '',
    description: '',
    project_id: null as number | null,
    github_repo: '',
    github_branch: '',
    github_token: '',
    docker_image: '',
    portainer_webhook_url: '',
    user_ids: [] as number[],
    team_ids: [] as number[],
  });
  const navigate = useNavigate();

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      const [containersRes, projectsRes, usersRes, teamsRes] = await Promise.all([
        api.get<Container[]>('/api/containers/'),
        api.get<Project[]>('/api/projects/'),
        api.get<User[]>('/api/users/'),
        api.get<Team[]>('/api/teams/'),
      ]);
      setItems(containersRes.data ?? []);
      setProjects(projectsRes.data ?? []);
      setUsers(usersRes.data ?? []);
      setTeams(teamsRes.data ?? []);
    } finally {
      setLoading(false);
    }
  }

  function startCreate() {
    setEditing(null);
    setForm({
      name: '',
      description: '',
      project_id: null,
      github_repo: '',
      github_branch: '',
      github_token: '',
      docker_image: '',
      portainer_webhook_url: '',
      user_ids: [],
      team_ids: [],
    });
    open();
  }

  async function startEdit(c: Container) {
    setEditing(c);
    // Load full container data to get user_ids and team_ids
    try {
      const res = await api.get<Container & { users?: User[], teams?: Team[] }>(`/api/containers/${c.id}`);
      const container = res.data;
      setForm({
        name: container.name,
        description: container.description || '',
        project_id: container.project_id || null,
        github_repo: container.github_repo,
        github_branch: container.github_branch,
        github_token: '',
        docker_image: container.docker_image,
        portainer_webhook_url: container.portainer_webhook_url,
        user_ids: container.users?.map(u => u.id) || [],
        team_ids: container.teams?.map(t => t.id) || [],
      });
    } catch {
      setForm({
        name: c.name,
        description: c.description || '',
        project_id: c.project_id || null,
        github_repo: c.github_repo,
        github_branch: c.github_branch,
        github_token: '',
        docker_image: c.docker_image,
        portainer_webhook_url: c.portainer_webhook_url,
        user_ids: [],
        team_ids: [],
      });
    }
    open();
  }

  async function saveContainer() {
    const payload = {
      ...form,
      github_token: form.github_token || undefined,
    };
    if (editing) {
      await api.put(`/api/containers/${editing.id}`, payload);
    } else {
      await api.post('/api/containers/', payload);
    }
    await loadData();
    close();
  }

  async function deleteContainer(c: Container) {
    await api.delete(`/api/containers/${c.id}`);
    setItems(items.filter(x => x.id !== c.id));
  }

  return (
    <>
      <Title order={2} mb="md">Контейнеры</Title>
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
                <Table.Th>Репозиторий</Table.Th>
                <Table.Th>Ветка</Table.Th>
                <Table.Th>Docker образ</Table.Th>
                <Table.Th>Webhook URL</Table.Th>
                <Table.Th></Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {items.map((c) => (
                <Table.Tr key={c.id}>
                  <Table.Td>{c.id}</Table.Td>
                  <Table.Td>{c.name}</Table.Td>
                  <Table.Td>{c.github_repo}</Table.Td>
                  <Table.Td>{c.github_branch}</Table.Td>
                  <Table.Td>{c.docker_image}</Table.Td>
                  <Table.Td>
                    <Group gap="xs">
                      <Text size="xs" style={{ maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {c.webhook_url}
                      </Text>
                      <CopyButton value={c.webhook_url} timeout={2000}>
                        {({ copied, copy }) => (
                          <Tooltip label={copied ? 'Скопировано' : 'Копировать'} withArrow position="right">
                            <ActionIcon color={copied ? 'teal' : 'gray'} variant="subtle" onClick={copy}>
                              {copied ? <IconCheck size={16} /> : <IconCopy size={16} />}
                            </ActionIcon>
                          </Tooltip>
                        )}
                      </CopyButton>
                    </Group>
                  </Table.Td>
                  <Table.Td>
                    <Group gap="xs">
                      <Button size="compact-xs" variant="light" onClick={() => navigate(`/containers/${c.id}/pipelines`)}>
                        Пайплайны
                      </Button>
                      <Button size="compact-xs" variant="light" onClick={() => startEdit(c)}>Изменить</Button>
                      <Button size="compact-xs" variant="subtle" color="red" onClick={() => deleteContainer(c)}>Удалить</Button>
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        )}
      </Card>

      <Modal opened={opened} onClose={close} title={editing ? 'Изменить контейнер' : 'Добавить контейнер'} size="lg">
        <Tabs defaultValue="basic">
          <Tabs.List>
            <Tabs.Tab value="basic">Основное</Tabs.Tab>
            <Tabs.Tab value="access">Права доступа</Tabs.Tab>
          </Tabs.List>

          <Tabs.Panel value="basic" pt="md">
            <Stack>
              <TextInput label="Название" value={form.name} onChange={(e) => setForm({ ...form, name: e.currentTarget.value })} required />
              <TextInput label="Описание" value={form.description} onChange={(e) => setForm({ ...form, description: e.currentTarget.value })} />
              <Select
                label="Проект"
                data={projects.map(p => ({ value: p.id.toString(), label: p.name }))}
                value={form.project_id?.toString() || null}
                onChange={(v) => setForm({ ...form, project_id: v ? parseInt(v) : null })}
                clearable
              />
              <TextInput label="GitHub репозиторий (owner/repo)" value={form.github_repo} onChange={(e) => setForm({ ...form, github_repo: e.currentTarget.value })} required />
              <TextInput label="Ветка" value={form.github_branch} onChange={(e) => setForm({ ...form, github_branch: e.currentTarget.value })} required />
              <PasswordInput label="GitHub токен (опционально, переопределяет токен проекта)" value={form.github_token} onChange={(e) => setForm({ ...form, github_token: e.currentTarget.value })} />
              <TextInput label="Docker образ" value={form.docker_image} onChange={(e) => setForm({ ...form, docker_image: e.currentTarget.value })} required />
              <TextInput label="Portainer Webhook URL" value={form.portainer_webhook_url} onChange={(e) => setForm({ ...form, portainer_webhook_url: e.currentTarget.value })} required />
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
          <Button onClick={saveContainer}>{editing ? 'Сохранить' : 'Создать'}</Button>
        </Group>
      </Modal>
    </>
  );
}

