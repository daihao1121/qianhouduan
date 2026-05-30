<template>
  <main class="mx-auto min-h-screen w-full max-w-7xl px-1 pb-10 pt-1 sm:px-2 lg:px-3">
    <section class="mb-6">
      <p class="inline-flex rounded-full bg-brand-100 px-3 py-1 text-xs font-medium uppercase tracking-wide text-brand-800">
        工作流页面
      </p>
      <h1 class="mt-3 font-title text-3xl font-bold leading-tight text-brand-900 sm:text-4xl">
        结果与解释页
      </h1>
      <p class="mt-2 max-w-3xl text-sm text-slate-600 sm:text-base">
        集中展示结果图对比、可解释性分析与结果摘要，支持导出报告。
      </p>

      <div class="mt-3 flex flex-wrap items-center gap-2">
        <span class="rounded-full px-3 py-1 text-xs font-medium" :class="store.workflowBadgeClass">
          当前流程状态：{{ store.workflowStatusLabel }}
        </span>
        <button
          type="button"
          class="rounded-lg bg-brand-800 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-brand-900 disabled:cursor-not-allowed disabled:bg-slate-400"
          :disabled="!store.canExport"
          @click="store.downloadExportReport"
        >
          导出报告
        </button>
        <RouterLink
          to="/workflow/run"
          class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-300"
        >
          返回运行台
        </RouterLink>
      </div>
    </section>

    <section v-if="!store.hasResult" class="rounded-2xl border border-brand-100 bg-white/90 p-6 shadow-panel backdrop-blur">
      <p class="text-sm text-slate-700">当前尚无检测结果，请先在运行台上传图片并执行检测。</p>
      <RouterLink
        to="/workflow/run"
        class="mt-3 inline-flex rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-brand-700"
      >
        去运行台开始检测
      </RouterLink>
    </section>

    <template v-else>
      <section class="mt-6">
        <CompareWorkbench
          :original-url="store.previewUrl"
          :mask-url="store.maskUrl"
          :overlay-url="store.overlayUrl"
        />
      </section>

      <section class="mt-6">
        <ExplainabilityWorkbench
          :original-url="store.previewUrl"
          :mask-url="store.maskUrl"
          :explanation="store.explanation"
        />
      </section>

      <section class="mt-6">
        <ExplanationPanel :explanation="store.explanation" />
      </section>
    </template>
  </main>
</template>

<script setup>
import { RouterLink } from "vue-router";

import CompareWorkbench from "../components/compare/CompareWorkbench.vue";
import ExplainabilityWorkbench from "../components/explainability/ExplainabilityWorkbench.vue";
import ExplanationPanel from "../components/ExplanationPanel.vue";
import { useWorkflowRuntimeStore } from "../composables/useWorkflowRuntimeStore";

const store = useWorkflowRuntimeStore();
</script>
