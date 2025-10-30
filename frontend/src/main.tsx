import React from 'react';
import ReactDOM from 'react-dom/client';
import { DirectionProvider, MantineProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import {theme} from "./theme/theme";

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
      <DirectionProvider>
    <MantineProvider defaultColorScheme="dark" theme={theme}>
      <Notifications position="top-right" />
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </MantineProvider>
      </DirectionProvider>
  </React.StrictMode>
);


