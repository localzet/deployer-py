import { useEffect, useState } from 'react';
import { Badge, Button, Card, Loader, Modal, Table, Text, Title } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { api } from '@/api/client';

type Build = {
  id: number;
  project_id?: number;
  status?: string;
  created_at?: string;
};

export function BuildsPage() {
  const [items, setItems] = useState<Build[]>([]);
  const [loading, setLoading] = useState(true);
  const [logOpen, { open, close }] = useDisclosure(false);
  const [logText, setLogText] = useState<string>('');

  useEffect(() => {
    (async () => {
      try {
        const res = await api.get<Build[]>('/api/builds/');
        setItems(res.data ?? []);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function openLog(id: number) {
    try {
      const res = await api.get(`/api/builds/${id}/log`);
      setLogText(typeof res.data === 'string' ? res.data : JSON.stringify(res.data, null, 2));
      open();
    } catch (e: any) {
      setLogText(e?.response?.data?.detail || 'Не удалось получить лог');
      open();
    }
  }

  return (
    <>
      <Title order={2} mb="md">Сборки</Title>
      <Card withBorder>
        {loading ? (
          <Loader />
        ) : (
          <Table highlightOnHover withTableBorder stickyHeader>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>ID</Table.Th>
                <Table.Th>Проект</Table.Th>
                <Table.Th>Статус</Table.Th>
                <Table.Th>Создано</Table.Th>
                <Table.Th></Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {items.map((b) => (
                <Table.Tr key={b.id}>
                  <Table.Td>{b.id}</Table.Td>
                  <Table.Td>{b.project_id ?? '-'}</Table.Td>
                  <Table.Td><Badge>{b.status ?? '-'}</Badge></Table.Td>
                  <Table.Td>{b.created_at ? new Date(b.created_at).toLocaleString() : '-'}</Table.Td>
                  <Table.Td><Button size="compact-xs" variant="light" onClick={() => openLog(b.id)}>Лог</Button></Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        )}
      </Card>

      <Modal opened={logOpen} onClose={close} title="Лог сборки" size="xl">
        <Text style={{ whiteSpace: 'pre-wrap', fontFamily: 'monospace' }}>{logText}</Text>
      </Modal>
    </>
  );
}


