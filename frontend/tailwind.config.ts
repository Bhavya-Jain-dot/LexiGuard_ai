import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: { ink: "#111827", navy: "#13233e", teal: "#0f766e", mist: "#f5f7fb" },
      boxShadow: { panel: "0 1px 2px rgba(15, 23, 42, .04), 0 10px 30px rgba(15, 23, 42, .05)" },
    },
  },
  plugins: [],
};
export default config;
