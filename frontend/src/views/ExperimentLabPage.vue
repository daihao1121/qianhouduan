<template>
  <main class="mx-auto min-h-screen w-full max-w-7xl px-1 pb-10 pt-1 sm:px-2 lg:px-3">
    <section class="mb-6 rounded-2xl border border-brand-100 bg-white/85 p-5 shadow-panel backdrop-blur">
      <h1 class="font-title text-2xl font-bold text-brand-900">参数实验页</h1>
      <p class="mt-2 text-sm text-slate-600">
        维护参数模板与实验记录，并可直接触发检测。
      </p>

      <div class="mt-3 flex flex-wrap items-center gap-2 text-xs">
        <span class="rounded-full bg-brand-50 px-3 py-1 text-brand-700">
          当前文件：{{ store.selectedFile ? store.selectedFile.name : "未选择" }}
        </span>
        <RouterLink
          to="/workflow/run"
          class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 font-medium text-slate-700 transition hover:border-brand-300"
        >
          去运行台选择图片
        </RouterLink>
        <RouterLink
          to="/workflow/result"
          class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 font-medium text-slate-700 transition hover:border-brand-300"
        >
          去结果页
        </RouterLink>
      </div>
    </section>

    <ExperimentPanel
      :run-active="store.loading"
      :run-progress-visible="runProgressVisible"
      :run-status="store.workflowState"
      :run-status-label="store.workflowStatusLabel"
      @run-detect="onRunDetect"
    />
  </main>
</template>

<script setup>
import { ref } from "vue";
import { RouterLink } from "vue-router";

import ExperimentPanel from "../components/experiment/ExperimentPanel.vue";
import { useWorkflowRuntimeStore } from "../composables/useWorkflowRuntimeStore";

const store = useWorkflowRuntimeStore();
const runProgressVisible = ref(false);

function onRunDetect() {
  runProgressVisible.value = true;
  void store.handleDetect();
}
</script>
