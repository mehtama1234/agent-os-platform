import { defineConfig } from "vite";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  plugins: [tailwind()],
  server: {
    host: "127.0.0.1",
    proxy: { "/v1": process.env.AGENT_API_URL || "http://127.0.0.1:8000" },
  },
});
