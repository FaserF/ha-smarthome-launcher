import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { brotliCompressSync, gzipSync } from "node:zlib";
import { defineConfig, type Plugin } from "vite";

function compressAssets(): Plugin {
  return {
    name: "compress-assets",
    apply: "build",
    writeBundle(options, bundle) {
      const outDir = options.dir ?? "";
      for (const [fileName, output] of Object.entries(bundle)) {
        if (!fileName.endsWith(".js") || output.type !== "chunk") continue;
        const buf = Buffer.from(output.code, "utf8");
        const target = join(outDir, fileName);
        writeFileSync(`${target}.gz`, gzipSync(buf));
        writeFileSync(`${target}.br`, brotliCompressSync(buf));
      }
    },
  };
}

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
  plugins: [compressAssets()],
});
