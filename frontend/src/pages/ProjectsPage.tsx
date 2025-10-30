import { useEffect, useState } from 'react';
import { Button, Card, Group, Loader, Modal, Stack, Table, TextInput, Title } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { api } from '@/api/client';

type Project = {
  id: number;
  name: string;
  repo_full_name?: string;
  default_branch?: string;
};

export function ProjectsPage() {
  const [items, setItems] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [opened, { open, close }] = useDisclosure(false);
  const [editing, setEditing] = useState<Project | null>(null);
  const [form, setForm] = useState({ name: '', repo_full_name: '', default_branch: 'main', description: '' });

  useEffect(() => {
    (async () => {
      try {
        const res = await api.get<Project[]>('/api/projects/');
        setItems(res.data ?? []);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  function startCreate() {
    setEditing(null);
    setForm({ name: '', repo_full_name: '', default_branch: 'main', description: '' });
    open();
  }

  function startEdit(p: Project) {
    setEditing(p);
    setForm({ name: p.name, repo_full_name: p.repo_full_name || '', default_branch: p.default_branch || 'main', description: (p as any).description || '' });
    open();
  }

  async function saveProject() {
    if (editing) {
      await api.put(`/api/projects/${editing.id}`, form);
    } else {
      await api.post('/api/projects/', form);
    }
    const res = await api.get<Project[]>('/api/projects/');
    setItems(res.data ?? []);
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
                <Table.Th>Репозиторий</Table.Th>
                <Table.Th>Ветка</Table.Th>
                <Table.Th></Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {items.map((p) => (
                <Table.Tr key={p.id}>
                  <Table.Td>{p.id}</Table.Td>
                  <Table.Td>{p.name}</Table.Td>
                  <Table.Td>{p.repo_full_name ?? '-'}</Table.Td>
                  <Table.Td>{p.default_branch ?? '-'}</Table.Td>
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

      <Modal opened={opened} onClose={close} title={editing ? 'Изменить проект' : 'Добавить проект'}>
        <Stack>
          <TextInput label="Название" value={form.name} onChange={(e) => setForm({ ...form, name: e.currentTarget.value })} required />
          <TextInput label="Репозиторий (owner/repo)" value={form.repo_full_name} onChange={(e) => setForm({ ...form, repo_full_name: e.currentTarget.value })} required />
          <TextInput label="Ветка по умолчанию" value={form.default_branch} onChange={(e) => setForm({ ...form, default_branch: e.currentTarget.value })} />
          <TextInput label="Описание" value={form.description} onChange={(e) => setForm({ ...form, description: e.currentTarget.value })} />
          <Group justify="flex-end">
            <Button onClick={saveProject}>{editing ? 'Сохранить' : 'Создать'}</Button>
          </Group>
        </Stack>
      </Modal>
    </>
  );
}


