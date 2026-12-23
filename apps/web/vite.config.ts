import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  // Relative base so the built bundle works when FastAPI mounts dist at /app/
  // and when opened by a plain static file server.
  base: "./",
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://127.0.0.1:8000", changeOrigin: true }
    }
  }
});
