import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './app/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0f7ff',
          100: '#dcecff',
          500: '#1d6fe0',
          600: '#1a5fbf',
          700: '#164e9b',
          900: '#0c2d5e',
        },
      },
      fontFamily: {
        sans: ['system-ui', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['Menlo', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
};

export default config;
