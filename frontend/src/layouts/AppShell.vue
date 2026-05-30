<template>
  <div class="min-h-screen bg-transparent">
    <header
      v-if="!isLoginPage"
      class="sticky top-0 z-20 border-b border-brand-100 bg-white/85 px-4 py-3 backdrop-blur lg:hidden"
    >
      <div class="flex items-center justify-between">
        <div>
          <p class="text-xs uppercase tracking-wide text-brand-700">Image Forensics</p>
          <p class="font-title text-base font-semibold text-brand-900">图像伪造分割系统</p>
        </div>
        <button
          type="button"
          class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-sm text-slate-700 hover:border-brand-300"
          @click="sidebarOpen = !sidebarOpen"
        >
          菜单
        </button>
      </div>
    </header>

    <SidebarNav
      v-if="!isLoginPage"
      :open="sidebarOpen"
      @close="sidebarOpen = false"
      @navigate="sidebarOpen = false"
    />

    <div
      v-if="showDeniedHint"
      class="mx-3 mt-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2 text-sm text-amber-800 sm:mx-5 lg:ml-80 lg:mr-8"
    >
      当前账号无权访问该功能，请切换管理员账号。
    </div>

    <main
      class="px-3 py-4 sm:px-5 sm:py-5"
      :class="isLoginPage ? 'mx-auto max-w-3xl pt-10 sm:pt-16' : 'lg:ml-72 lg:px-8 lg:py-6'"
    >
      <RouterView />
    </main>

    <ErrorToast
      v-if="!isLoginPage"
      :show="workflowStore.toastState.show"
      :title="workflowStore.toastState.title"
      :message="workflowStore.toastState.message"
      @close="workflowStore.toastState.show = false"
      @view-detail="workflowStore.openErrorDrawer"
    />

    <ErrorDetailDrawer
      v-if="!isLoginPage"
      :open="workflowStore.errorDrawerOpen"
      :error-data="workflowStore.errorDetail"
      @close="workflowStore.errorDrawerOpen = false"
    />
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from "vue";
import { RouterView, useRoute } from "vue-router";

import ErrorDetailDrawer from "../components/ErrorDetailDrawer.vue";
import ErrorToast from "../components/ErrorToast.vue";
import { createExperimentStore, provideExperimentStore } from "../composables/useExperimentStore";
import { useAuthStore } from "../composables/useAuthStore";
import { createWorkflowRuntimeStore, provideWorkflowRuntimeStore } from "../composables/useWorkflowRuntimeStore";
import SidebarNav from "./SidebarNav.vue";

const sidebarOpen = ref(false);
const route = useRoute();
const authStore = useAuthStore();
const experimentStore = createExperimentStore();
const workflowStore = reactive(createWorkflowRuntimeStore(experimentStore));

const isLoginPage = computed(() => route.path === "/login" || route.path === "/register");
const showDeniedHint = computed(() => route.query.reason === "forbidden");

provideExperimentStore(experimentStore);
provideWorkflowRuntimeStore(workflowStore);

watch(
  () => route.path,
  () => {
    sidebarOpen.value = false;
  },
);
</script>
