/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        // Deep ocean navy
        ocean: {
          50: "#eef4f8",
          100: "#d1e0eb",
          200: "#a3c0d6",
          300: "#6f9bbd",
          400: "#467ba6",
          500: "#2d5e88",
          600: "#1f476a",
          700: "#163553",
          800: "#0f253c",
          900: "#0a1a2c",
          950: "#050e1a",
        },
        // Sea-glass teal
        seaglass: {
          50: "#effaf6",
          100: "#d6f3e6",
          200: "#aee7d2",
          300: "#7fd6b9",
          400: "#4dbf9d",
          500: "#2aa384",
          600: "#1d836b",
          700: "#176856",
          800: "#125344",
          900: "#0d3d33",
        },
        // Sand white
        sand: {
          50: "#fdfcf8",
          100: "#f8f4ea",
          200: "#efe7d1",
          300: "#e2d5b1",
        },
        // Coral accent
        coral: {
          400: "#ff8a72",
          500: "#ff6b50",
          600: "#e64f34",
        },
      },
      fontFamily: {
        mono: [
          "JetBrains Mono",
          "Menlo",
          "Monaco",
          "Consolas",
          "monospace",
        ],
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
      },
      keyframes: {
        "pulse-soft": {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.55" },
        },
        "blink-cursor": {
          "0%, 50%": { opacity: "1" },
          "50.01%, 100%": { opacity: "0" },
        },
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(4px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "pulse-soft": "pulse-soft 2s ease-in-out infinite",
        "blink-cursor": "blink-cursor 1s steps(1) infinite",
        "fade-up": "fade-up 0.25s ease-out both",
      },
    },
  },
  plugins: [],
};
