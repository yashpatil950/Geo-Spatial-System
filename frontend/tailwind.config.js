/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      colors: {
        ink: {
          950: "#06080d",
          900: "#0a0d14",
          800: "#10141c",
          700: "#171c26",
          600: "#1f2533",
          500: "#2a3142",
          400: "#3b4458",
        },
        accent: {
          cyan:   "#22d3ee",
          violet: "#a78bfa",
          amber:  "#fbbf24",
          rose:   "#fb7185",
          green:  "#34d399",
        },
        risk: {
          low:     "#22d3ee",
          med:     "#fbbf24",
          high:    "#fb7185",
          extreme: "#f43f5e",
        },
      },
      backgroundImage: {
        "grid-fade":
          "radial-gradient(circle at 50% 50%, rgba(34,211,238,0.06), rgba(0,0,0,0) 70%)",
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(34,211,238,0.25), 0 8px 32px rgba(34,211,238,0.10)",
      },
    },
  },
  plugins: [],
};
