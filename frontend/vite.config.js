/** Конфиг Vite: хосты для ngrok берутся из VITE_ALLOWED_HOSTS (через запятую). */
import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const extraHosts = (env.VITE_ALLOWED_HOSTS || '').split(',').map((h) => h.trim()).filter(Boolean);
  return {
    plugins: [react()],
    server: { allowedHosts: ['localhost', ...extraHosts] },
    preview: { allowedHosts: ['localhost', ...extraHosts] },
  };
});
