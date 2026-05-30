<template>
  <main class="mx-auto min-h-screen w-full max-w-7xl px-1 pb-10 pt-1 sm:px-2 lg:px-3">
    <section class="mb-6">
      <p class="inline-flex rounded-full bg-brand-100 px-3 py-1 text-xs font-medium uppercase tracking-wide text-brand-800">
        工作流页面
      </p>
      <h1 class="mt-3 font-title text-3xl font-bold leading-tight text-brand-900 sm:text-4xl">
        检测运行台
      </h1>
      <p class="mt-2 max-w-3xl text-sm text-slate-600 sm:text-base">
        在本页执行上传、预处理与检测。检测完成后可前往结果页查看对比与解释分析。
      </p>

      <div class="mt-3 flex flex-wrap gap-2">
        <RouterLink
          to="/workflow/result"
          class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-300"
        >
          前往结果页
        </RouterLink>
        <RouterLink
          to="/experiment"
          class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-300"
        >
          前往参数实验页
        </RouterLink>
      </div>
    </section>

    <section class="mb-6">
      <WorkflowStepper :steps="store.steps" :workflow-state="store.workflowState" :now-ts="nowTs" />
    </section>

    <section class="mb-6 grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
      <UploadDropzone @file-selected="store.onFileSelected" />

      <article class="rounded-2xl border border-brand-100 bg-white/85 p-5 shadow-panel backdrop-blur">
        <div class="flex items-center justify-between gap-3">
          <h2 class="font-title text-lg font-semibold text-brand-900">检测控制</h2>
          <span class="rounded-full px-3 py-1 text-xs font-medium" :class="store.workflowBadgeClass">
            {{ store.workflowStatusLabel }}
          </span>
        </div>
        <p class="mt-2 text-sm text-slate-600">
          选择图片后，点击下方按钮执行多步骤流程。流程运行中可取消，失败时可查看错误详情。
        </p>

        <div class="mt-4 grid gap-2 sm:grid-cols-3">
          <button
            class="rounded-xl px-4 py-3 text-sm font-semibold text-white transition"
            :class="store.canDetect ? 'bg-brand-600 hover:bg-brand-700' : 'cursor-not-allowed bg-slate-400'"
            :disabled="!store.canDetect"
            @click="store.handleDetect"
          >
            {{ store.loading ? "流程执行中..." : "开始检测流程" }}
          </button>

          <button
            class="rounded-xl px-4 py-3 text-sm font-semibold text-white transition"
            :class="store.canCancel ? 'bg-amber-600 hover:bg-amber-700' : 'cursor-not-allowed bg-slate-400'"
            :disabled="!store.canCancel"
            @click="store.handleCancel"
          >
            取消流程
          </button>

          <button
            class="rounded-xl px-4 py-3 text-sm font-semibold text-white transition"
            :class="store.canExport ? 'bg-brand-800 hover:bg-brand-900' : 'cursor-not-allowed bg-slate-400'"
            :disabled="!store.canExport"
            @click="store.downloadExportReport"
          >
            导出报告
          </button>
        </div>

        <div v-if="store.loading" class="mt-4 rounded-xl border border-brand-100 bg-brand-50/70 p-3">
          <div class="mb-2 flex items-center gap-2 text-sm text-brand-800">
            <span class="inline-block h-4 w-4 animate-spin rounded-full border-2 border-brand-600 border-t-transparent"></span>
            当前步骤：{{ store.activeStepTitle }}
          </div>

          <div class="h-2 w-full overflow-hidden rounded-full bg-brand-100">
            <div
              class="h-full rounded-full bg-brand-500 transition-all duration-300"
              :style="{ width: `${store.uploadProgress}%` }"
            ></div>
          </div>
          <p class="mt-1 text-right text-xs text-brand-700">上传进度：{{ store.uploadProgress }}%</p>
        </div>
      </article>
    </section>

    <section class="mb-6">
      <StepLogPanel :steps="store.steps" />
    </section>
  </main>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from "vue";
import { RouterLink } from "vue-router";

import StepLogPanel from "../components/StepLogPanel.vue";
import UploadDropzone from "../components/UploadDropzone.vue";
import WorkflowStepper from "../components/WorkflowStepper.vue";
import { useWorkflowRuntimeStore } from "../composables/useWorkflowRuntimeStore";

const store = useWorkflowRuntimeStore();
const nowTs = ref(Date.now());
let tickerTimer = null;

onMounted(() => {
  nowTs.value = Date.now();
  tickerTimer = window.setInterval(() => {
    nowTs.value = Date.now();
  }, 200);
});

onUnmounted(() => {
  if (tickerTimer) {
    window.clearInterval(tickerTimer);
    tickerTimer = null;
  }
});
</script>
