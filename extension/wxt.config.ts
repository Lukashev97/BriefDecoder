import { defineConfig } from "wxt";

// Конфиг WXT: React-модуль + манифест MV3.
// host_permissions нужен, чтобы popup мог обращаться к локальному бэкенду.
export default defineConfig({
  modules: ["@wxt-dev/module-react"],
  manifest: {
    name: "AI Brief Decoder Lite",
    description: "Разбор клиентского брифа в структурированный результат",
    permissions: ["storage"],
    host_permissions: ["http://localhost:8000/*", "http://127.0.0.1:8000/*"],
  },
});
