/**
 * File: vite.config.ts
 * Công dụng: Cấu hình bundler Vite cho React + TypeScript.
 * Phạm vi sử dụng: Build & dev server Frontend (AWS Amplify Hosting).
 */

import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
});
