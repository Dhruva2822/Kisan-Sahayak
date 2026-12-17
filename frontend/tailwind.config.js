/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        agri: {
          green: '#15803D',
          dark: '#14532D',
          light: '#DCFCE7',
          brown: '#92400E',
          bg: '#F8FAF5',
          text: '#1F2937',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Noto Sans Telugu', 'system-ui', 'sans-serif'],
        telugu: ['Noto Sans Telugu', 'Inter', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
