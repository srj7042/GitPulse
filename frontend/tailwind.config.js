/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#09090B",
        sidebar: "#101012",
        card: "#141417",
        border: "#27272A",
        textPrimary: "#FAFAFA",
        textSecondary: "#A1A1AA",
        success: "#22C55E",
        danger: "#EF4444",
        warning: "#F59E0B",
        accent: "#8B5CF6",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};
