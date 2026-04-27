/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: {
          50:  '#FAFBFD',
          100: '#F4F6FA',
          200: '#E8ECF3',
        },
        ink: {
          900: '#0F1B36',
          800: '#1A2238',
          700: '#374560',
          600: '#5B6885',
          500: '#7C8AAB',
          400: '#9CA8C2',
          300: '#C5CDDD',
        },
        brand: {
          50:  '#F4F7FE',
          100: '#E6EDFD',
          200: '#C7D5FB',
          300: '#A5C4FA',
          400: '#7C9AFE',
          500: '#5B7CFA',
          600: '#3F5DD8',
          700: '#2A45B0',
          900: '#0F1B36',
        },
        accent: {
          violet:  '#A855F7',
          violet2: '#C084FC',
          cyan:    '#06B6D4',
        },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      animation: {
        'rise':         'rise 0.45s cubic-bezier(0.22,1,0.36,1)',
        'step-in':      'step-in 0.4s cubic-bezier(0.22,1,0.36,1)',
        'spin-slow':    'spin 4s linear infinite',
        'glow':         'glow 3s ease-in-out infinite',
        'pulse-ring':   'pulse-ring 2s infinite',
        'tool-blink':   'tool-blink 1s ease-in-out infinite',
        'bounce-dot':   'bounce-dot 1.2s ease-in-out infinite',
        'blink':        'blink 1s steps(2) infinite',
        'float-a':      'float-a 18s ease-in-out infinite',
        'float-b':      'float-b 22s ease-in-out -7s infinite',
        'float-c':      'float-c 26s ease-in-out -13s infinite',
      },
      keyframes: {
        'rise':       { '0%': { opacity: '0', transform: 'translateY(12px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
        'step-in':    { '0%': { opacity: '0', transform: 'translateX(-8px)' }, '100%': { opacity: '1', transform: 'translateX(0)' } },
        'glow':       { '0%,100%': { opacity: '0.4' }, '50%': { opacity: '0.65' } },
        'pulse-ring': { '0%': { boxShadow: '0 0 0 0 rgba(29,158,117,0.55)' }, '70%': { boxShadow: '0 0 0 8px rgba(29,158,117,0)' }, '100%': { boxShadow: '0 0 0 0 rgba(29,158,117,0)' } },
        'tool-blink': { '0%,100%': { opacity: '0.4' }, '50%': { opacity: '1' } },
        'bounce-dot': { '0%,80%,100%': { transform: 'translateY(0)', opacity: '0.4' }, '40%': { transform: 'translateY(-5px)', opacity: '1' } },
        'blink':      { '0%,50%': { opacity: '1' }, '51%,100%': { opacity: '0' } },
        'float-a':    { '0%,100%': { transform: 'translate(0,0) scale(1)' }, '33%': { transform: 'translate(40px,-30px) scale(1.08)' }, '66%': { transform: 'translate(-30px,40px) scale(0.95)' } },
        'float-b':    { '0%,100%': { transform: 'translate(0,0) scale(1)' }, '33%': { transform: 'translate(-30px,30px) scale(1.05)' }, '66%': { transform: 'translate(40px,-20px) scale(0.97)' } },
        'float-c':    { '0%,100%': { transform: 'translate(0,0) scale(1)' }, '50%': { transform: 'translate(20px,30px) scale(1.1)' } },
      },
      backgroundImage: {
        'brand-gradient':   'linear-gradient(135deg, #5B7CFA 0%, #A855F7 100%)',
        'brand-gradient-3': 'linear-gradient(135deg, #5B7CFA 0%, #A855F7 50%, #06B6D4 100%)',
      },
      boxShadow: {
        'brand-sm': '0 4px 14px -4px rgba(91,124,250,0.45)',
        'brand-md': '0 6px 18px -6px rgba(91,124,250,0.5)',
        'brand-lg': '0 14px 40px -10px rgba(91,124,250,0.5)',
        'glow-ring': '0 0 0 3px rgba(91,124,250,0.12)',
      },
    },
  },
  plugins: [],
}
