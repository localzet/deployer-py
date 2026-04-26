import { useEffect, useState } from 'react';
import { Badge, Button, Card, Group, Loader, Stack, Text, Title, Timeline, Accordion, Code, Paper, Box } from '@mantine/core';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '@/api/client';
import { IconCheck, IconX, IconClock } from '@tabler/icons-react';

type PipelineStage = {
  id: number;
  run_id: number;
  name: string;
  order: number;
  status: string;
  error_message?: string;
  log_output?: string;
  started_at?: string;
  completed_at?: string;
};

type PipelineRun = {
  id: number;
  container_id: number;
  status: string;
  branch?: string;
  commit_sha?: string;
  triggered_by?: string;
  created_at: string;
  completed_at?: string;
  stages: PipelineStage[];
};

type Container = {
  id: number;
  name: string;
};

function getStatusColor(status: string): string {
  switch (status) {
    case 'success':
      return 'green';
    case 'failed':
      return 'red';
    case 'running':
      return 'blue';
    case 'pending':
      return 'gray';
    default:
      return 'gray';
  }
}

function getStatusIcon(status: string) {
  switch (status) {
    case 'success':
      return <IconCheck size={16} />;
    case 'failed':
      return <IconX size={16} />;
    case 'running':
      return <Box style={{ display: 'inline-flex', alignItems: 'center' }}><Loader size={16} /></Box>;
    default:
      return <IconClock size={16} />;
  }
}

export function ContainerPipelinesPage() {
  const { containerId } = useParams<{ containerId: string }>();
  const navigate = useNavigate();
  const [container, setContainer] = useState<Container | null>(null);
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (containerId) {
      loadData();
    }
  }, [containerId]);

  async function loadData() {
    try {
      const [containerRes, runsRes] = await Promise.all([
        api.get<Container>(`/api/containers/${containerId}`),
        api.get<PipelineRun[]>(`/api/pipelines/container/${containerId}`),
      ]);
      setContainer(containerRes.data);
      setRuns(runsRes.data ?? []);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return <Loader />;
  }

  if (!container) {
    return <Text>Контейнер не найден</Text>;
  }

  return (
    <>
      <Group mb="md">
        <Button variant="subtle" onClick={() => navigate('/containers')}>← Назад к контейнерам</Button>
      </Group>
      <Title order={2} mb="md">Пайплайны: {container.name}</Title>
      
      <Card withBorder>
        {runs.length === 0 ? (
          <Text c="dimmed">Нет запусков пайплайнов</Text>
        ) : (
          <Accordion>
            {runs.map((run) => (
              <Accordion.Item key={run.id} value={run.id.toString()}>
                <Accordion.Control>
                  <Group justify="space-between" style={{ width: '100%' }}>
                    <Group>
                      <Badge color={getStatusColor(run.status)}>
                        {run.status}
                      </Badge>
                      <Text size="sm" c="dimmed">
                        {new Date(run.created_at).toLocaleString('ru-RU')}
                      </Text>
                      {run.branch && (
                        <Text size="sm" c="dimmed">
                          Ветка: {run.branch}
                        </Text>
                      )}
                      {run.commit_sha && (
                        <Text size="sm" c="dimmed" style={{ fontFamily: 'monospace' }}>
                          {run.commit_sha.substring(0, 7)}
                        </Text>
                      )}
                    </Group>
                  </Group>
                </Accordion.Control>
                <Accordion.Panel>
                  <Stack gap="md">
                    <Timeline active={runs.indexOf(run)} bulletSize={24} lineWidth={2}>
                      {run.stages.map((stage) => {
                        const isActive = stage.status === 'running';
                        const isCompleted = stage.status === 'success';
                        const isFailed = stage.status === 'failed';
                        
                        return (
                          <Timeline.Item
                            key={stage.id}
                            bullet={getStatusIcon(stage.status)}
                            title={stage.name}
                            color={getStatusColor(stage.status)}
                          >
                            <Text size="sm" c="dimmed">
                              {stage.started_at && `Начало: ${new Date(stage.started_at).toLocaleString('ru-RU')}`}
                              {stage.completed_at && ` | Завершение: ${new Date(stage.completed_at).toLocaleString('ru-RU')}`}
                            </Text>
                            
                            {isFailed && stage.error_message && (
                              <Paper p="sm" mt="xs" withBorder style={{ backgroundColor: '#fee' }}>
                                <Text size="sm" c="red" fw={500}>Ошибка:</Text>
                                <Code block mt="xs">{stage.error_message}</Code>
                              </Paper>
                            )}
                            
                            {stage.log_output && (
                              <Paper p="sm" mt="xs" withBorder>
                                <Text size="sm" fw={500} mb="xs">Лог:</Text>
                                <Code block style={{ maxHeight: 300, overflow: 'auto' }}>{stage.log_output}</Code>
                              </Paper>
                            )}
                          </Timeline.Item>
                        );
                      })}
                    </Timeline>
                  </Stack>
                </Accordion.Panel>
              </Accordion.Item>
            ))}
          </Accordion>
        )}
      </Card>
    </>
  );
}

