import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#4C51BF",
          foreground: "#FFFFFF"
        },
        neutral: {
          900: "#0F172A",
          700: "#334155",
          500: "#64748B",
          300: "#CBD5F5",
          100: "#F8FAFC"
        }
      }
    }
  },
  plugins: []
};

export default config;
