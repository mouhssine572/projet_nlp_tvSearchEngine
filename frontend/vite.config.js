import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Routes de l'API FastAPI, redirigées vers le serveur Python pendant le développement
const API_ROUTES = ["/series-names", "/search", "/recommend", "/rate", "/rated-series", "/images"];
const API_URL = process.env.VITE_API_URL || "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: Object.fromEntries(API_ROUTES.map((route) => [route, API_URL])),
  },
});
