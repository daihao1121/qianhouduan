import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "../composables/useAuthStore";

const routes = [
  {
    path: "/login",
    name: "login",
    component: () => import("../views/LoginPage.vue"),
    meta: { requiresAuth: false },
  },
  {
    path: "/register",
    name: "register",
    component: () => import("../views/RegisterPage.vue"),
    meta: { requiresAuth: false },
  },
  {
    path: "/",
    redirect: "/workflow/run",
    meta: { requiresAuth: true },
  },
  {
    path: "/workflow/run",
    name: "workflow-run",
    component: () => import("../views/WorkflowRunPage.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/workflow/result",
    name: "workflow-result",
    component: () => import("../views/WorkflowResultPage.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/experiment",
    name: "experiment-lab",
    component: () => import("../views/ExperimentLabPage.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/batch",
    name: "batch-tasks",
    component: () => import("../views/BatchTasksPage.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/admin",
    name: "admin-console",
    component: () => import("../views/AdminConsolePage.vue"),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: "/admin/user-history/:userId",
    name: "admin-user-history",
    component: () => import("../views/AdminUserHistoryPage.vue"),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: "/:pathMatch(.*)*",
    name: "not-found",
    component: () => import("../views/NotFoundPage.vue"),
    meta: { requiresAuth: false },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 };
  },
});

router.beforeEach((to) => {
  const authStore = useAuthStore();
  const isLoggedIn = authStore.isLoggedIn.value;
  const isAdmin = authStore.isAdmin.value;

  if ((to.path === "/login" || to.path === "/register") && isLoggedIn) {
    return { path: isAdmin ? "/admin" : "/workflow/run" };
  }

  const requiresAuth = to.meta.requiresAuth !== false;
  if (requiresAuth && !isLoggedIn) {
    authStore.setNotice("请先登录后再继续操作。");
    return {
      path: "/login",
      query: { redirect: to.fullPath },
    };
  }

  if (isAdmin && !to.meta.requiresAdmin) {
    authStore.setNotice("管理员账号仅保留管理功能页面。");
    return { path: "/admin" };
  }

  if (to.meta.requiresAdmin && !isAdmin) {
    authStore.setNotice("当前账号无权访问管理功能。");
    return {
      path: "/login",
      query: { reason: "forbidden" },
    };
  }

  if (to.query.reason !== "forbidden" && authStore.state.notice) {
    authStore.setNotice("");
  }

  return true;
});

export default router;
