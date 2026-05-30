<template>
  <main class="mx-auto min-h-screen w-full max-w-7xl px-4 pb-12 pt-8 sm:px-6 lg:px-8">
    <section class="mb-6">
      <p class="inline-flex rounded-full bg-brand-100 px-3 py-1 text-xs font-medium uppercase tracking-wide text-brand-800">
        毕业设计项目
      </p>
      <h1 class="mt-3 font-title text-3xl font-bold leading-tight text-brand-900 sm:text-4xl">
        图像伪造分割工作台
      </h1>
      <p class="mt-2 max-w-3xl text-sm text-slate-600 sm:text-base">
        上传图片后，按步骤执行上传、预处理、检测、解释与导出，并集中查看结果与流程日志。
      </p>
    </section>

    <section class="mb-6">
      <WorkflowStepper :steps="steps" :workflow-state="workflowState" :now-ts="nowTs" />
    </section>

    <section class="mb-6 grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
      <UploadDropzone @file-selected="onFileSelected" />

      <article class="rounded-2xl border border-brand-100 bg-white/85 p-5 shadow-panel backdrop-blur">
        <div class="flex items-center justify-between gap-3">
          <h2 class="font-title text-lg font-semibold text-brand-900">检测控制</h2>
          <span class="rounded-full px-3 py-1 text-xs font-medium" :class="workflowBadgeClass">
            {{ workflowStatusLabel }}
          </span>
        </div>
        <p class="mt-2 text-sm text-slate-600">
          选择图片后，点击下方按钮执行多步骤流程。流程运行中可取消，失败时可查看错误抽屉详情。
        </p>

        <div class="mt-4 grid gap-2 sm:grid-cols-3">
          <button
            class="rounded-xl px-4 py-3 text-sm font-semibold text-white transition"
            :class="canDetect ? 'bg-brand-600 hover:bg-brand-700' : 'cursor-not-allowed bg-slate-400'"
            :disabled="!canDetect"
            @click="handleDetect"
          >
            {{ loading ? "流程执行中..." : "开始检测流程" }}
          </button>

          <button
            class="rounded-xl px-4 py-3 text-sm font-semibold text-white transition"
            :class="canCancel ? 'bg-amber-600 hover:bg-amber-700' : 'cursor-not-allowed bg-slate-400'"
            :disabled="!canCancel"
            @click="handleCancel"
          >
            取消流程
          </button>

          <button
            class="rounded-xl px-4 py-3 text-sm font-semibold text-white transition"
            :class="canExport ? 'bg-brand-800 hover:bg-brand-900' : 'cursor-not-allowed bg-slate-400'"
            :disabled="!canExport"
            @click="downloadExportReport"
          >
            导出报告
          </button>
        </div>

        <div v-if="loading" class="mt-4 rounded-xl border border-brand-100 bg-brand-50/70 p-3">
          <div class="mb-2 flex items-center gap-2 text-sm text-brand-800">
            <span class="inline-block h-4 w-4 animate-spin rounded-full border-2 border-brand-600 border-t-transparent"></span>
            当前步骤：{{ activeStepTitle }}
          </div>

          <div class="h-2 w-full overflow-hidden rounded-full bg-brand-100">
            <div
              class="h-full rounded-full bg-brand-500 transition-all duration-300"
              :style="{ width: `${uploadProgress}%` }"
            ></div>
          </div>
          <p class="mt-1 text-right text-xs text-brand-700">上传进度：{{ uploadProgress }}%</p>
        </div>
      </article>
    </section>

    <section class="mb-6">
      <StepLogPanel :steps="steps" />
    </section>

    <section class="mt-6">
      <BatchTaskManager />
    </section>

    <section class="mt-6">
      <ExperimentPanel
        @run-detect="handleDetect"
      />
    </section>

    <section class="mt-6">
      <CompareWorkbench
        :original-url="previewUrl"
        :mask-url="maskUrl"
        :overlay-url="overlayUrl"
      />
    </section>

    <section class="mt-6">
      <ExplainabilityWorkbench
        :original-url="previewUrl"
        :mask-url="maskUrl"
        :explanation="explanation"
      />
    </section>

    <section class="mt-6">
      <ExplanationPanel :explanation="explanation" />
    </section>

    <ErrorToast
      :show="toastState.show"
      :title="toastState.title"
      :message="toastState.message"
      @close="toastState.show = false"
      @view-detail="openErrorDrawer"
    />

    <ErrorDetailDrawer
      :open="errorDrawerOpen"
      :error-data="errorDetail"
      @close="errorDrawerOpen = false"
    />
  </main>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, onUnmounted, reactive, ref } from "vue";

import { detectForgery, toAbsoluteUrl } from "../api/detect";
import BatchTaskManager from "../components/BatchTaskManager.vue";
import CompareWorkbench from "../components/compare/CompareWorkbench.vue";
import ErrorDetailDrawer from "../components/ErrorDetailDrawer.vue";
import ErrorToast from "../components/ErrorToast.vue";
import ExperimentPanel from "../components/experiment/ExperimentPanel.vue";
import ExplainabilityWorkbench from "../components/explainability/ExplainabilityWorkbench.vue";
import ExplanationPanel from "../components/ExplanationPanel.vue";
import StepLogPanel from "../components/StepLogPanel.vue";
import UploadDropzone from "../components/UploadDropzone.vue";
import WorkflowStepper from "../components/WorkflowStepper.vue";
import { createExperimentStore, provideExperimentStore } from "../composables/useExperimentStore";

const STEP_DEFS = [
  { id: "upload", title: "上传" },
  { id: "preprocess", title: "预处理" },
  { id: "detect", title: "检测" },
  { id: "explain", title: "解释" },
  { id: "export", title: "导出" },
];

const WORKFLOW_LABELS = {
  idle: "待开始",
  running: "运行中",
  success: "已成功",
  fail: "已失败",
  cancel: "已取消",
};

const TOAST_AUTO_CLOSE_MS = 6000;
const experimentStore = createExperimentStore();
provideExperimentStore(experimentStore);

const selectedFile = ref(null);
const previewUrl = ref("");
const maskUrl = ref("");
const overlayUrl = ref("");
const explanation = ref(null);
const workflowState = ref("idle");
const steps = ref(createInitialSteps());
const uploadProgress = ref(0);
const abortController = ref(null);
const nowTs = ref(Date.now());
const exportPayload = ref(null);
const logSeed = ref(0);
const toastTimer = ref(null);
const tickerTimer = ref(null);
const errorDrawerOpen = ref(false);

const toastState = reactive({
  show: false,
  title: "",
  message: "",
});

const errorDetail = reactive({
  step: "",
  timestamp: "",
  message: "",
  detail: "",
});

const loading = computed(() => workflowState.value === "running");
const canCancel = computed(() => loading.value);
const canExport = computed(() => !!exportPayload.value);
const canDetect = computed(() => !!selectedFile.value && !loading.value);
const workflowStatusLabel = computed(() => WORKFLOW_LABELS[workflowState.value] || workflowState.value);

const workflowBadgeClass = computed(() => {
  if (workflowState.value === "success") return "bg-emerald-100 text-emerald-800";
  if (workflowState.value === "fail") return "bg-rose-100 text-rose-800";
  if (workflowState.value === "running") return "bg-amber-100 text-amber-800";
  if (workflowState.value === "cancel") return "bg-slate-100 text-slate-700";
  return "bg-brand-50 text-brand-700";
});

const activeStepTitle = computed(() => {
  const running = steps.value.find((item) => item.status === "running");
  return running ? running.title : "等待开始";
});

function extractExperimentMetrics(explanationObj) {
  const forgedRatio = Number(explanationObj?.forged_area_ratio);
  const maxConfidence = Number(explanationObj?.max_confidence);
  const sourceRegions = Number(explanationObj?.estimated_source_regions);

  return {
    forgedAreaRatio: Number.isFinite(forgedRatio) ? forgedRatio * 100 : 0,
    confidence: Number.isFinite(maxConfidence) ? maxConfidence * 100 : 0,
    sourceRegions: Number.isFinite(sourceRegions) ? sourceRegions : 0,
  };
}

function createInitialSteps() {
  return STEP_DEFS.map((step) => ({
    ...step,
    status: "idle",
    startedAt: "",
    endedAt: "",
    durationMs: null,
    logs: [],
  }));
}

function clearObjectUrl() {
  if (previewUrl.value && previewUrl.value.startsWith("blob:")) {
    URL.revokeObjectURL(previewUrl.value);
  }
}

function getStep(stepId) {
  return steps.value.find((item) => item.id === stepId) || null;
}

function addStepLog(stepId, type, message) {
  const step = getStep(stepId);
  if (!step) return;

  logSeed.value += 1;
  step.logs.push({
    id: `${stepId}-${logSeed.value}`,
    type,
    message,
    ts: new Date().toISOString(),
  });
}

function resetStepState(step, clearLogs = true) {
  step.status = "idle";
  step.startedAt = "";
  step.endedAt = "";
  step.durationMs = null;
  if (clearLogs) {
    step.logs = [];
  }
}

function resetForNewFile() {
  steps.value.forEach((step) => resetStepState(step, true));
  workflowState.value = "idle";
  uploadProgress.value = 0;
  exportPayload.value = null;
}

function resetForNewRun() {
  for (const step of steps.value) {
    if (step.id === "upload") {
      step.status = "success";
      continue;
    }
    resetStepState(step, true);
  }
  workflowState.value = "idle";
  uploadProgress.value = 0;
  exportPayload.value = null;
}

function startStep(stepId, message) {
  const step = getStep(stepId);
  if (!step) return;

  step.status = "running";
  step.startedAt = new Date().toISOString();
  step.endedAt = "";
  step.durationMs = null;
  addStepLog(stepId, "running", message);
}

function finishStep(stepId, status, message) {
  const step = getStep(stepId);
  if (!step) return;

  const now = new Date();
  const started = step.startedAt ? new Date(step.startedAt).getTime() : now.getTime();
  const ended = now.getTime();

  step.status = status;
  step.endedAt = now.toISOString();
  step.durationMs = Math.max(0, ended - started);

  if (message) {
    addStepLog(stepId, status, message);
  }
}

function markRemainingAsCancel(startStepId, reason) {
  const startIndex = steps.value.findIndex((item) => item.id === startStepId);
  if (startIndex < 0) return;

  const now = new Date().toISOString();
  for (let i = startIndex + 1; i < steps.value.length; i += 1) {
    const step = steps.value[i];
    if (step.status !== "idle") continue;

    step.status = "cancel";
    step.startedAt = now;
    step.endedAt = now;
    step.durationMs = 0;
    addStepLog(step.id, "cancel", reason);
  }
}

function clearErrorPresentation() {
  toastState.show = false;
  toastState.title = "";
  toastState.message = "";
  errorDrawerOpen.value = false;
  errorDetail.step = "";
  errorDetail.timestamp = "";
  errorDetail.message = "";
  errorDetail.detail = "";

  if (toastTimer.value) {
    window.clearTimeout(toastTimer.value);
    toastTimer.value = null;
  }
}

function openErrorDrawer() {
  errorDrawerOpen.value = true;
  toastState.show = false;
}

function showError(stepId, message, detail) {
  const step = getStep(stepId);

  toastState.title = "流程执行失败";
  toastState.message = message;
  toastState.show = true;

  errorDetail.step = step ? step.title : stepId;
  errorDetail.timestamp = new Date().toISOString();
  errorDetail.message = message;
  errorDetail.detail = detail;

  if (toastTimer.value) {
    window.clearTimeout(toastTimer.value);
  }
  toastTimer.value = window.setTimeout(() => {
    toastState.show = false;
    toastTimer.value = null;
  }, TOAST_AUTO_CLOSE_MS);
}

function parseError(error) {
  const detail = error?.response?.data?.detail;
  const message =
    (typeof detail === "string" && detail) ||
    error?.message ||
    "请求失败，请检查后端日志后重试。";

  let detailText = "";
  if (typeof detail === "string") {
    detailText = detail;
  } else if (detail) {
    detailText = JSON.stringify(detail, null, 2);
  } else if (error?.stack) {
    detailText = String(error.stack);
  } else {
    detailText = String(message);
  }

  return { message, detailText };
}

function isCanceledError(error) {
  return (
    error?.code === "ERR_CANCELED" ||
    error?.name === "CanceledError" ||
    String(error?.message || "").toLowerCase().includes("canceled")
  );
}

async function readImageMeta(file) {
  const objectUrl = URL.createObjectURL(file);

  try {
    const info = await new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve({ width: img.naturalWidth, height: img.naturalHeight });
      img.onerror = () => reject(new Error("图片解码失败，无法完成预处理。"));
      img.src = objectUrl;
    });
    return info;
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

function formatSize(sizeInBytes) {
  if (sizeInBytes < 1024) return `${sizeInBytes} B`;
  if (sizeInBytes < 1024 * 1024) return `${(sizeInBytes / 1024).toFixed(1)} KB`;
  return `${(sizeInBytes / (1024 * 1024)).toFixed(2)} MB`;
}

function onFileSelected(file) {
  clearObjectUrl();
  selectedFile.value = file;
  previewUrl.value = URL.createObjectURL(file);

  clearErrorPresentation();
  resetForNewFile();

  maskUrl.value = "";
  overlayUrl.value = "";
  explanation.value = null;

  startStep("upload", "文件上传步骤开始。");
  finishStep("upload", "success", `已接收文件：${file.name}（${formatSize(file.size)}）`);
}

async function handleDetect() {
  if (!selectedFile.value || loading.value) {
    return;
  }

  const validation = experimentStore.validateCurrentParams();
  if (!validation.valid) {
    showError(
      "preprocess",
      "参数校验失败，请先修正参数实验面板中的红色错误提示。",
      JSON.stringify(validation.errors, null, 2),
    );
    return;
  }

  const startedAt = Date.now();
  const paramsSnapshot = experimentStore.snapshotParams();
  const backendParams = experimentStore.toBackendParams(paramsSnapshot);

  clearErrorPresentation();
  resetForNewRun();

  workflowState.value = "running";
  addStepLog("upload", "info", "检测流程启动，文件已就绪。");

  try {
    startStep("preprocess", "开始读取图片尺寸与格式信息。");
    const meta = await readImageMeta(selectedFile.value);
    finishStep("preprocess", "success", `预处理完成：分辨率 ${meta.width}x${meta.height}。`);

    startStep("detect", "开始调用后端 /detect 接口。");
    abortController.value = new AbortController();

    let lastProgressLog = 0;
    const data = await detectForgery(selectedFile.value, (event) => {
      if (!event.total) return;

      const progress = Math.min(100, Math.round((event.loaded * 100) / event.total));
      uploadProgress.value = progress;

      if (progress === 100 || progress - lastProgressLog >= 25) {
        lastProgressLog = progress;
        addStepLog("detect", "running", `上传进度 ${progress}%。`);
      }
    }, {
      signal: abortController.value.signal,
      params: backendParams,
    });

    maskUrl.value = toAbsoluteUrl(data.mask_url);
    overlayUrl.value = toAbsoluteUrl(data.highlight_url);
    finishStep("detect", "success", "检测接口调用完成，结果图已生成。");

    startStep("explain", "开始整理解释性数据。");
    explanation.value = data.explanation || null;
    const summary = explanation.value?.summary ? String(explanation.value.summary) : "解释数据已完成解析。";
    finishStep("explain", "success", summary);

    startStep("export", "开始生成导出报告。");
    exportPayload.value = {
      generated_at: new Date().toISOString(),
      file_name: selectedFile.value.name,
      mask_url: maskUrl.value,
      highlight_url: overlayUrl.value,
      explanation: explanation.value,
      workflow: steps.value.map((step) => ({
        id: step.id,
        title: step.title,
        status: step.status,
        duration_ms: step.durationMs,
      })),
    };
    finishStep("export", "success", "导出报告已准备就绪，可点击导出。");

    uploadProgress.value = 100;
    workflowState.value = "success";

    experimentStore.addRecord({
      fileName: selectedFile.value.name,
      status: "success",
      durationMs: Date.now() - startedAt,
      params: paramsSnapshot,
      metrics: extractExperimentMetrics(data?.explanation),
      summary: data?.explanation?.summary || "实验运行成功。",
      errorMessage: "",
    });
  } catch (error) {
    if (isCanceledError(error)) {
      const runningStep = steps.value.find((item) => item.status === "running");
      const stepId = runningStep?.id || "detect";

      finishStep(stepId, "cancel", "用户取消流程。");
      markRemainingAsCancel(stepId, "流程已取消，后续步骤未执行。");
      workflowState.value = "cancel";

      experimentStore.addRecord({
        fileName: selectedFile.value?.name || "unknown",
        status: "canceled",
        durationMs: Date.now() - startedAt,
        params: paramsSnapshot,
        metrics: { forgedAreaRatio: 0, confidence: 0, sourceRegions: 0 },
        summary: "实验被用户取消。",
        errorMessage: "用户取消检测流程。",
      });
      return;
    }

    const runningStep = steps.value.find((item) => item.status === "running");
    const stepId = runningStep?.id || "detect";
    const parsed = parseError(error);

    finishStep(stepId, "fail", parsed.message);
    markRemainingAsCancel(stepId, "由于前置步骤失败，当前步骤未执行。");
    workflowState.value = "fail";
    showError(stepId, parsed.message, parsed.detailText);

    experimentStore.addRecord({
      fileName: selectedFile.value?.name || "unknown",
      status: "failed",
      durationMs: Date.now() - startedAt,
      params: paramsSnapshot,
      metrics: { forgedAreaRatio: 0, confidence: 0, sourceRegions: 0 },
      summary: "实验执行失败。",
      errorMessage: parsed.message,
    });
  } finally {
    abortController.value = null;
  }
}

function handleCancel() {
  if (!loading.value) return;

  const runningStep = steps.value.find((item) => item.status === "running");
  const stepId = runningStep?.id || "detect";
  addStepLog(stepId, "info", "收到取消请求，正在终止网络调用。");
  abortController.value?.abort();
}

function downloadExportReport() {
  if (!exportPayload.value) return;

  const blob = new Blob([JSON.stringify(exportPayload.value, null, 2)], {
    type: "application/json;charset=utf-8",
  });

  const downloadUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = downloadUrl;

  const safeName = selectedFile.value?.name?.replace(/\.[^.]+$/, "") || "detect-result";
  link.download = `${safeName}-report.json`;
  link.click();

  URL.revokeObjectURL(downloadUrl);
  addStepLog("export", "success", "已导出 JSON 报告文件。");
}

onMounted(() => {
  nowTs.value = Date.now();
  tickerTimer.value = window.setInterval(() => {
    nowTs.value = Date.now();
  }, 200);
});

onUnmounted(() => {
  if (toastTimer.value) {
    window.clearTimeout(toastTimer.value);
    toastTimer.value = null;
  }

  if (tickerTimer.value) {
    window.clearInterval(tickerTimer.value);
    tickerTimer.value = null;
  }
});

onBeforeUnmount(() => {
  abortController.value?.abort();
  clearObjectUrl();
});
</script>
