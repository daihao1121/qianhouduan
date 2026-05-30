<template>
  <div
    v-if="open"
    class="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
    @click="$emit('close')"
  ></div>

  <aside
    class="fixed inset-y-0 left-0 z-40 w-72 border-r border-brand-100 bg-white/95 px-4 py-5 shadow-xl backdrop-blur transition-transform duration-200 lg:translate-x-0"
    :class="open ? 'translate-x-0' : '-translate-x-full'"
    aria-label="主导航"
  >
    <div class="mb-6 flex items-start justify-between gap-3">
      <div>
        <p class="text-xs uppercase tracking-wide text-brand-700">Image Forensics</p>
        <h1 class="mt-1 font-title text-xl font-bold text-brand-900">图像伪造分割系统</h1>
        <p class="mt-1 text-xs text-slate-600">多页面工作台</p>
      </div>
      <button
        type="button"
        class="rounded-md border border-brand-100 px-2 py-1 text-xs text-slate-600 hover:bg-slate-100 lg:hidden"
        @click="$emit('close')"
      >
        关闭
      </button>
    </div>

    <nav class="space-y-2">
      <RouterLink
        v-for="item in menuItems"
        :key="item.to"
        :to="item.to"
        class="flex items-center rounded-xl border px-3 py-2 text-sm font-medium transition"
        :class="linkClass(item.to)"
        @click="$emit('navigate')"
      >
        <span>{{ item.label }}</span>
      </RouterLink>
    </nav>

    <div class="mt-6 rounded-xl border border-brand-100 bg-brand-50/70 p-3">
      <p class="text-xs text-slate-500">当前登录</p>
      <p class="mt-1 text-sm font-semibold text-brand-900">{{ authStore.state.userInfo?.username || "未登录" }}</p>
      <p class="mt-0.5 text-xs text-slate-600">角色：{{ authStore.state.userInfo?.role || "-" }}</p>
      <button
        v-if="authStore.isLoggedIn.value"
        type="button"
        class="mt-3 w-full rounded-lg border border-brand-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        @click="logout"
      >
        退出登录
      </button>
    </div>
  </aside>
</template>

<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import { useRouter } from "vue-router";

import { useAuthStore } from "../composables/useAuthStore";

defineProps({
  open: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["close", "navigate"]);

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();

const baseMenuItems = [
  { to: "/workflow/run", label: "检测运行台" },
  { to: "/workflow/result", label: "结果与解释" },
  { to: "/experiment", label: "参数实验" },
  { to: "/batch", label: "批量任务" },
];

const menuItems = computed(() => {
  if (authStore.isAdmin.value) {
    return [{ to: "/admin", label: "管理功能" }];
  }
  return baseMenuItems;
});

async function logout() {
  authStore.clearAuth();
  authStore.setNotice("你已退出登录。");
  await router.replace("/login");
}

function isActive(path) {
  if (path.startsWith("/workflow/") && route.path.startsWith("/workflow/")) {
    return route.path === path;
  }
  return route.path === path;
}

function linkClass(path) {
  if (isActive(path)) {
    return "border-brand-300 bg-brand-100 text-brand-900";
  }
  return "border-brand-100 bg-white text-slate-700 hover:border-brand-300 hover:bg-brand-50";
}
</script>

