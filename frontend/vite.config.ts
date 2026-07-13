import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';
import fs from 'fs';

export default defineConfig({
  plugins: [react()],
  base: '/kycvideocall/',  
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
      '@components': path.resolve(__dirname, './src/components'),
      '@pages': path.resolve(__dirname, './src/pages'),
      '@services': path.resolve(__dirname, './src/services'),
      '@store': path.resolve(__dirname, './src/store'),
      '@hooks': path.resolve(__dirname, './src/hooks'),
      '@utils': path.resolve(__dirname, './src/utils'),
      '@types': path.resolve(__dirname, './src/types'),
    },
  },

  server: {
    host: '0.0.0.0',
    port: 3000,

    https: {
      key: fs.readFileSync(path.resolve(__dirname, 'cert/key.pem')),
      cert: fs.readFileSync(path.resolve(__dirname, 'cert/cert.pem')),
    },

    proxy: {
       '/kycvideocall/api': {
        target: 'https://localhost:9000',
        changeOrigin: true,
        secure: false,
      },

      '/kycvideocall/ws': {
        target: 'wss://localhost:9000',
        ws: true,
        secure: false,
        configure: (proxy) => {
          proxy.on('error', (err) => {
            if ('code' in err && err.code === 'ECONNRESET') {
              console.log(
                'WebSocket proxy: Connection reset - backend may be unavailable'
              );
            }
          });

          proxy.on('close', () => {
            console.log('WebSocket proxy: Connection closed');
          });
        },
      },
    },
  },

  build: {
    outDir: 'dist',
    sourcemap: true,
  },
});