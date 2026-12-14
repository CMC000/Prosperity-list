import { defineConfig } from 'astro/config';

// GitHub Pages project site. Override with SITE_URL / BASE_PATH for a custom domain.
export default defineConfig({
  site: process.env.SITE_URL || 'https://cmc000.github.io',
  base: process.env.BASE_PATH ?? '/Prosperity-list',
  trailingSlash: 'always',
  vite: { server: { fs: { allow: ['..'] } } },
});
