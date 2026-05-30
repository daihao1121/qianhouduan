/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{vue,js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        title: ["Space Grotesk", "sans-serif"],
        body: ["Noto Sans SC", "sans-serif"],
      },
      boxShadow: {
        panel: "0 20px 45px -25px rgba(13, 75, 64, 0.35)",
      },
      colors: {
        brand: {
          50: "#ecfffa",
          100: "#d2fff3",
          200: "#a4ffe6",
          300: "#62f3d2",
          400: "#2ed8ba",
          500: "#10b89d",
          600: "#0a8d78",
          700: "#0a6f61",
          800: "#0d574d",
          900: "#0f4a43"
        }
      }
    },
  },
  plugins: [],
};
