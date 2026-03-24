/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#050A14',
        surface: '#132238',
        surfaceAlt: '#1A2B45',
        line: 'rgba(255,255,255,0.16)',
        accent: '#1FD3FF',
        accentSoft: 'rgba(31,211,255,0.20)',
        textMain: '#E8F3FF',
        textMuted: '#A6B7CC',
        success: '#30E0A1',
        warning: '#F8C15A',
        danger: '#FF6F91',
      },
      boxShadow: {
        glow: '0 0 0 1px rgba(31,211,255,0.22), 0 24px 70px rgba(0,0,0,0.42)',
      },
      borderRadius: {
        xl2: '1.25rem',
      },
    },
  },
  plugins: [],
};
