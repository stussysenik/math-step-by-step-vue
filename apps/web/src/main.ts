import { createApp } from "vue";
import App from "./App.vue";
import { feature } from "./features.ts";
import { router } from "./router.ts";
import "design-system/tokens.css";
import "./theme.css";

createApp(App).use(router).directive("feature", feature).mount("#app");
