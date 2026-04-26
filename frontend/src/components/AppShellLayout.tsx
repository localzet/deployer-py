import { AppShell, Burger, Group, NavLink, ScrollArea, Text } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { IconGauge, IconUsers, IconPackage, IconSettings2, IconSettings, IconBox } from '@tabler/icons-react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuthStore } from '@/store/auth';

export function AppShellLayout() {
  const [opened, { toggle }] = useDisclosure();
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();

  return (
    <AppShell
      header={{ height: 56 }}
      navbar={{ width: 260, breakpoint: 'sm', collapsed: { mobile: !opened } }}
      padding="md"
    >
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Group>
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" />
            <Text fw={700}>Deployer Admin</Text>
          </Group>
          <Group>
            <Text size="sm" c="dimmed">
              {user ? user.username : ''}
            </Text>
            <Text size="sm" style={{ cursor: 'pointer' }} onClick={() => { logout(); navigate('/login'); }}>
              Выйти
            </Text>
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="sm">
        <AppShell.Section grow component={ScrollArea}>
          <NavLink
            component={Link}
            to="/"
            label="Дашборд"
            leftSection={<IconGauge size={18} />}
            active={location.pathname === '/'}
          />
          <NavLink
            component={Link}
            to="/users"
            label="Пользователи"
            leftSection={<IconUsers size={18} />}
            active={location.pathname.startsWith('/users')}
          />
          <NavLink
            component={Link}
            to="/projects"
            label="Проекты"
            leftSection={<IconPackage size={18} />}
            active={location.pathname.startsWith('/projects')}
          />
          <NavLink
            component={Link}
            to="/containers"
            label="Контейнеры"
            leftSection={<IconBox size={18} />}
            active={location.pathname.startsWith('/containers')}
          />
          <NavLink
            component={Link}
            to="/builds"
            label="Сборки"
            leftSection={<IconSettings2 size={18} />}
            active={location.pathname.startsWith('/builds')}
          />
          <NavLink
            component={Link}
            to="/settings"
            label="Настройки"
            leftSection={<IconSettings size={18} />}
            active={location.pathname.startsWith('/settings')}
          />
        </AppShell.Section>
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
}


