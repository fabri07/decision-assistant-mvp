export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  darkMode: 'class', // Enable class-based dark mode
  theme: {
    extend: {
      colors: {
        // Harmonious soft palette (replaces harsh cyan/blue)
        brand: {
          50: '#f0f9ff',
          100: '#e0f2fe',
          200: '#bae6fd',
          300: '#7dd3fc',
          400: '#38bdf8',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
          800: '#075985',
          900: '#0c4a6e',
        },
        // Soft accent (warm sage green)
        accent: {
          50: '#f0fdf4',
          100: '#dcfce7',
          200: '#bbf7d0',
          300: '#86efac',
          400: '#4ade80',
          500: '#22c55e',
          600: '#16a34a',
        },
        // Surface colors for light/dark themes
        surface: {
          light: '#ffffff',
          'light-secondary': '#f8fafc',
          'light-tertiary': '#f1f5f9',
          dark: '#0f172a',
          'dark-secondary': '#1e293b',
          'dark-tertiary': '#334155',
        },
        // Subtle text colors
        text: {
          primary: '#0f172a',
          secondary: '#475569',
          muted: '#94a3b8',
          'primary-dark': '#f8fafc',
          'secondary-dark': '#cbd5e1',
          'muted-dark': '#64748b',
        },
        // Soft borders
        border: {
          light: '#e2e8f0',
          dark: '#334155',
        },
        // Decision priority colors (kept but softened)
        priority: {
          high: '#ef4444',
          'high-soft': '#fecaca',
          medium: '#f59e0b',
          'medium-soft': '#fde68a',
          low: '#22c55e',
          'low-soft': '#bbf7d0',
        },
        // Category colors for quick access buttons
        category: {
          caja: '#3b82f6',
          stock: '#8b5cf6',
          precios: '#f59e0b',
          operacion: '#22c55e',
          ventas: '#ec4899',
          costos: '#ef4444',
        }
      },
      fontFamily: {
        sans: ['Plus Jakarta Sans', 'Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        'soft': '0 1px 3px rgba(0, 0, 0, 0.1), 0 1px 2px rgba(0, 0, 0, 0.06)',
        'soft-md': '0 4px 6px rgba(0, 0, 0, 0.07), 0 2px 4px rgba(0, 0, 0, 0.06)',
        'soft-lg': '0 10px 15px rgba(0, 0, 0, 0.1), 0 4px 6px rgba(0, 0, 0, 0.05)',
        'inner-soft': 'inset 0 2px 4px rgba(0, 0, 0, 0.06)',
        'brand': '0 0 0 3px rgba(14, 165, 233, 0.15)',
        'brand-focus': '0 0 0 3px rgba(14, 165, 233, 0.3)',
      },
      animation: {
        'slide-up': 'slide-up 0.2s ease-out',
        'fade-in': 'fade-in 0.2s ease-out',
        'slide-in-right': 'slide-in-right 0.2s ease-out',
        'slide-in-left': 'slide-in-left 0.2s ease-out',
        'pulse-soft': 'pulse-soft 2s ease-in-out infinite',
        'expand': 'expand 0.3s ease-out',
      },
      keyframes: {
        'slide-up': {
          '0%': { transform: 'translateY(8px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        'fade-in': {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        'slide-in-right': {
          '0%': { transform: 'translateX(16px)', opacity: '0' },
          '100%': { transform: 'translateX(0)', opacity: '1' },
        },
        'slide-in-left': {
          '0%': { transform: 'translateX(-16px)', opacity: '0' },
          '100%': { transform: 'translateX(0)', opacity: '1' },
        },
        'pulse-soft': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.7' },
        },
        'expand': {
          '0%': { transform: 'scale(0.95)', opacity: '0' },
          '100%': { transform: 'scale(1)', opacity: '1' },
        },
      },
      borderRadius: {
        'xl': '1rem',
        '2xl': '1.25rem',
      },
      transitionDuration: {
        '250': '250ms',
      }
    },
  },
  plugins: [],
};