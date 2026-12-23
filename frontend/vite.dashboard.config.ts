import { defineConfig } from "vite";
import compression from "vite-plugin-compression";

export default defineConfig({
  esbuild: {
    tsconfigRaw: {
      compilerOptions: {
        experimentalDecorators: true,
        useDefineForClassFields: false,
      },
    },
  },
  build: {
    outDir: "../custom_components/smarthome_launcher/static/dashboard",
    emptyOutDir: true,
    target: "es2021",
    lib: {
      entry: "dashboard/src/index.ts",
      formats: ["es"],
      fileName: () => "smarthome-launcher-cards.js",
    },
    rollupOptions: { output: { chunkFileNames: "chunks/[name]-[hash].js" } },
  },
  plugins: [
    compression({ algorithm: "gzip", ext: ".gz" }),
    compression({ algorithm: "brotliCompress", ext: ".br" }),
  ],
});
