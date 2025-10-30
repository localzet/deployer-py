import { useEffect, useState } from 'react';
import { Card, Group, Loader, SimpleGrid, Text, Title } from '@mantine/core';
import { api } from '@/api/client';

type Health = { status: string };

export function DashboardPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const res = await api.get<Health>('/api/health/');
        setHealth(res.data);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  return (
    <>
      <Title order={2} mb="md">Дашборд</Title>
      {loading ? (
        <Loader />
      ) : (
        <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
          <Card withBorder>
            <Group justify="space-between">
              <Text fw={600}>Состояние API</Text>
              <Text c={health?.status === 'ok' ? 'teal' : 'red'}>{health?.status ?? 'unknown'}</Text>
            </Group>
          </Card>
        </SimpleGrid>
      )}
    </>
  );
}


