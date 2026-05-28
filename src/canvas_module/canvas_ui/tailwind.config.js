/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        canvas: {
          bg: '#f8fafc',
          node: '#ffffff',
          'node-border': '#e2e8f0',
          accent: '#2563eb',
          'accent-dim': '#1d4ed8',
          text: '#0f172a',
          'text-dim': '#64748b',
        },
      },
    },
  },
  plugins: [],
}
