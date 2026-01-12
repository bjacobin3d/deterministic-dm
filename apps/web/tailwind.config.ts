import type { Config } from "tailwindcss";

export default {
  content: [
    "./components/**/*.{js,vue,ts}",
    "./layouts/**/*.vue",
    "./pages/**/*.vue",
    "./plugins/**/*.{js,ts}",
    "./app.vue",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        // Deep ocean-inspired dark theme
        abyss: {
          950: "#030508",
          900: "#0a1014",
          800: "#111a20",
          700: "#1a262f",
          600: "#243340",
          500: "#324556",
        },
        // Muted teal for mystery
        echo: {
          500: "#2dd4bf",
          400: "#5eead4",
          300: "#99f6e4",
          200: "#ccfbf1",
        },
        // Amber for warnings and highlights
        signal: {
          500: "#f59e0b",
          400: "#fbbf24",
          300: "#fcd34d",
        },
        // Rust for danger and rejections
        static: {
          500: "#ef4444",
          400: "#f87171",
        },
        // Soft white for text
        drift: {
          100: "#f1f5f9",
          200: "#e2e8f0",
          300: "#cbd5e1",
          400: "#94a3b8",
        },
      },
      fontFamily: {
        serif: ['"Crimson Pro"', "Georgia", "serif"],
        mono: ['"IBM Plex Mono"', "Consolas", "monospace"],
      },
      backgroundImage: {
        "grain": "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 400 400' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E\")",
      },
      animation: {
        "pulse-slow": "pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "fade-in": "fadeIn 0.5s ease-out forwards",
        "slide-up": "slideUp 0.3s ease-out forwards",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
    },
  },
  plugins: [],
} satisfies Config;
