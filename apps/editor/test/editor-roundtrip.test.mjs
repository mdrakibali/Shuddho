import { after } from "node:test";
import { mkdir, rm } from "node:fs/promises";
import { fileURLToPath, pathToFileURL } from "node:url";
import { build } from "esbuild";

const output = fileURLToPath(new URL("../.test-dist/roundtrip.mjs", import.meta.url));
await mkdir(fileURLToPath(new URL("../.test-dist", import.meta.url)), { recursive: true });
await build({
  entryPoints: [fileURLToPath(new URL("./editor-roundtrip.cases.tsx", import.meta.url))],
  outfile: output, bundle: true, platform: "node", format: "esm", target: "node22",
  external: ["react", "react-dom/*", "react-test-renderer"],
  loader: { ".css": "empty", ".woff2": "dataurl" },
  define: {
    "import.meta.env.PROD": "false", "import.meta.env.DEV": "true",
    "import.meta.env.VITE_COWORKER_ENABLED": '"true"',
    "import.meta.env.VITE_SUPABASE_URL": '"https://identity.example.test"',
    "import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY": '"sb_publishable_editor_test"',
    "import.meta.env.VITE_COWORKER_API_BASE_URL": '"/backend"',
    "import.meta.env.VITE_COWORKER_APP_URL": '"/coworker"',
    "import.meta.env.VITE_API_BASE_URL": '"https://writing.example.test"',
    "import.meta.env.VITE_ENABLE_LOCAL_FALLBACK": '"false"',
  },
  plugins: [{ name: "test-auth-boundary", setup(plugin) {
    plugin.onResolve({ filter: /^@rukh\/auth$/ }, () => ({ path: "auth", namespace: "test-auth" }));
    plugin.onLoad({ filter: /.*/, namespace: "test-auth" }, () => ({
      contents: "export function getRukhAuthClient() { return globalThis.__writingTestAuth; }", loader: "js",
    }));
  } }],
});
await import(pathToFileURL(output).href);
after(async () => { await rm(fileURLToPath(new URL("../.test-dist", import.meta.url)), { recursive: true, force: true }); });
