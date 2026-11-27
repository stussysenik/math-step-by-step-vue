import { createRouter, createWebHistory } from "vue-router";
import SolverView from "./views/SolverView.vue";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/solve" },
    { path: "/solve", name: "solve", component: SolverView },
    {
      path: "/reader",
      name: "reader",
      component: () => import("./views/ReaderView.vue"),
    },
    {
      path: "/library",
      name: "library",
      component: () => import("./views/LibraryView.vue"),
    },
    {
      path: "/study",
      name: "study",
      component: () => import("./views/StudyView.vue"),
    },
  ],
});
