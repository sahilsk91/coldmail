/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    darkMode: 'class',
    theme: {
        extend: {
            colors: {
                // Instantly.ai inspired color scheme
                primary: {
                    50: '#f0f4ff',
                    100: '#e0e9ff',
                    200: '#c7d6fe',
                    300: '#a4b8fc',
                    400: '#8093f8',
                    500: '#636ef1',
                    600: '#4f4ce5',
                    700: '#423dca',
                    800: '#3734a3',
                    900: '#323281',
                    950: '#1e1d4b',
                },
                dark: {
                    50: '#f6f6f9',
                    100: '#ededf1',
                    200: '#d7d7e0',
                    300: '#b4b4c5',
                    400: '#8b8ba5',
                    500: '#6d6d8a',
                    600: '#575772',
                    700: '#47475d',
                    800: '#3d3d4f',
                    900: '#1a1a2e',
                    950: '#0f0f1a',
                },
                accent: {
                    blue: '#3b82f6',
                    purple: '#8b5cf6',
                    pink: '#ec4899',
                    green: '#10b981',
                    orange: '#f59e0b',
                    red: '#ef4444',
                }
            },
            fontFamily: {
                sans: ['Inter', 'system-ui', 'sans-serif'],
            },
            backgroundImage: {
                'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
                'gradient-conic': 'conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))',
                'glass': 'linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0.05) 100%)',
            },
            boxShadow: {
                'glow': '0 0 20px rgba(99, 110, 241, 0.3)',
                'glow-lg': '0 0 40px rgba(99, 110, 241, 0.4)',
                'inner-glow': 'inset 0 1px 1px rgba(255,255,255,0.1)',
            },
            animation: {
                'shimmer': 'shimmer 2s linear infinite',
                'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
                'float': 'float 6s ease-in-out infinite',
            },
            keyframes: {
                shimmer: {
                    '0%': { backgroundPosition: '-200% 0' },
                    '100%': { backgroundPosition: '200% 0' },
                },
                float: {
                    '0%, 100%': { transform: 'translateY(0)' },
                    '50%': { transform: 'translateY(-10px)' },
                }
            },
            backdropBlur: {
                xs: '2px',
            }
        },
    },
    plugins: [],
}
