import { defineConfig } from "@kubb/core";
import { pluginOas } from "@kubb/plugin-oas";
import { pluginTs } from "@kubb/plugin-ts";
import { pluginZod } from "@kubb/plugin-zod";
import { pluginReactQuery } from "@kubb/plugin-react-query";
import { pluginClient } from "@kubb/plugin-client";

export default defineConfig({
  input: {
    type: "url",
    path: "http://localhost:8000/openapi.json",
  },
  output: {
    path: "./src/api/generated",
    clean: true,
  },
  plugins: [
    pluginOas(),
    pluginTs({
      output: { path: "types" },
    }),
    pluginZod({
      output: { path: "zod" },
    }),
    pluginClient({
      output: { path: "clients" },
      client: "fetch",
    }),
    pluginReactQuery({
      output: { path: "hooks" },
      client: { importPath: "@kubb/plugin-client/clients/fetch" },
    }),
  ],
});
