import { createApp } from "vue";
import App from "./App.vue";
import { router } from "./router.ts";
import "design-system/tokens.css";
import "./theme.css";

createApp(App).use(router).mount("#app");
