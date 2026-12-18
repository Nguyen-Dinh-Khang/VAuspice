/**
 * File: main.tsx
 * Công dụng: Entrypoint mount React App và nạp global styles.
 * Phạm vi sử dụng: Khởi chạy ứng dụng Vite.
 */

import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app/App';
import './styles/global.scss';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
