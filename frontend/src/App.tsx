import '@mantine/core/styles.css'
import '@mantine/dates/styles.css'
import '@mantine/notifications/styles.css'

import { Navigate, Route, Routes } from 'react-router-dom';
import { AppShellLayout } from '@/components/AppShellLayout';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { LoginPage } from '@/pages/LoginPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { UsersPage } from '@/pages/UsersPage';
import { ProjectsPage } from '@/pages/ProjectsPage';
import { BuildsPage } from '@/pages/BuildsPage';
import { SettingsPage } from '@/pages/SettingsPage';
import { ContainersPage } from '@/pages/ContainersPage';
import { ContainerPipelinesPage } from '@/pages/ContainerPipelinesPage';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppShellLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="users" element={<UsersPage />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="containers" element={<ContainersPage />} />
        <Route path="containers/:containerId/pipelines" element={<ContainerPipelinesPage />} />
        <Route path="builds" element={<BuildsPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}


