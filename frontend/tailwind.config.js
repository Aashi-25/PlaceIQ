/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Geist"', "system-ui", "-apple-system", "sans-serif"],
        display: ['"Geist"', '"Space Grotesk"', "system-ui", "sans-serif"],
        mono: ['"Geist Mono"', "ui-monospace", "monospace"],
        serif: ['"Playfair Display"', "Georgia", "serif"],
      },
      colors: {
        skin: {
          DEFAULT: "#FAF6F0",
          elevated: "#FFFDF9",
          tinted: "#F3ECE1",
          border: "#E7DFD3",
        },
        forest: {
          DEFAULT: "#1B4332",
          hover: "#143325",
          soft: "#E7F0EA",
          border: "#BBD4C3",
        },
        accent: {
          50: "#ecfdf5",
          100: "#d1fae5",
          200: "#a7f3d0",
          300: "#6ee7b7",
          400: "#34d399",
          500: "#10b981",
          600: "#059669",
          700: "#047857",
          800: "#065f46",
          900: "#1B4332",
          950: "#0f291e",
        },
      },
    },
  },
  plugins: [],
};
