<template>
  <section class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-panel backdrop-blur">
    <header class="mb-4 flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="font-title text-lg font-semibold text-brand-900">批量检测与任务管理</h2>
        <p class="mt-1 text-sm text-slate-600">多图排队、并发调度、失败重试、取消控制与结果导出。</p>
      </div>

      <div class="flex flex-wrap gap-2">
        <span class="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">等待 {{ manager.statusCount.value.waiting }}</span>
        <span class="rounded-full bg-amber-100 px-3 py-1 text-xs font-medium text-amber-800">处理中 {{ manager.statusCount.value.processing }}</span>
        <span class="rounded-full bg-emerald-100 px-3 py-1 text-xs font-medium text-emerald-800">成功 {{ manager.statusCount.value.success }}</span>
        <span class="rounded-full bg-rose-100 px-3 py-1 text-xs font-medium text-rose-800">失败 {{ manager.statusCount.value.failed }}</span>
        <span class="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">取消 {{ manager.statusCount.value.canceled }}</span>
      </div>
    </header>

    <input
      ref="inputRef"
      type="file"
      class="hidden"
      accept="image/*"
      multiple
      @change="onSelectFiles"
    />

    <div class="mb-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-7">
      <button
        type="button"
        class="rounded-xl bg-brand-600 px-3 py-2 text-sm font-semibold text-white transition hover:bg-brand-700"
        @click="openFileDialog"
      >
        添加图片
      </button>

      <label class="flex items-center gap-2 rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm text-slate-700 lg:col-span-2">
        并发数
        <input
          :value="manager.state.concurrency"
          type="number"
          min="1"
          max="6"
          class="w-16 rounded border border-brand-100 px-2 py-1 text-sm"
          @change="onConcurrencyChange"
        />
      </label>

      <label class="flex items-center gap-2 rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm text-slate-700 lg:col-span-2">
        <input
          :checked="manager.state.autoStart"
          type="checkbox"
          class="h-4 w-4 accent-brand-600"
          @change="manager.setAutoStart($event.target.checked)"
        />
        自动调度新任务
      </label>

      <button
        type="button"
        class="rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm font-semibold text-slate-700 transition hover:border-brand-300"
        :disabled="!manager.canStartQueue.value"
        @click="manager.startQueue"
      >
        启动队列
      </button>

      <button
        type="button"
        class="rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-sm font-semibold text-amber-800 transition hover:bg-amber-100"
        :disabled="!manager.hasTasks.value"
        @click="manager.cancelAll"
      >
        全部取消
      </button>
    </div>

    <div class="mb-4 grid gap-2 sm:grid-cols-4">
      <button
        type="button"
        class="rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-brand-300"
        :disabled="!manager.hasTasks.value"
        @click="manager.exportCsv"
      >
        导出 CSV
      </button>
      <button
        type="button"
        class="rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-brand-300"
        :disabled="!manager.hasTasks.value"
        @click="manager.exportJson"
      >
        导出 JSON
      </button>
      <button
        type="button"
        class="rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-brand-300"
        :disabled="!manager.hasTasks.value"
        @click="manager.clearCompletedTasks"
      >
        清理已完成任务
      </button>
      <button
        type="button"
        class="rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-brand-300"
        :disabled="manager.state.history.length === 0"
        @click="manager.clearHistory"
      >
        清空历史
      </button>
    </div>

    <div class="overflow-hidden rounded-xl border border-brand-100">
      <table v-if="manager.state.tasks.length > 0" class="min-w-full divide-y divide-brand-100 text-sm">
        <thead class="bg-brand-50/60 text-xs uppercase tracking-wide text-brand-700">
          <tr>
            <th class="px-3 py-2 text-left">任务</th>
            <th class="px-3 py-2 text-left">状态</th>
            <th class="px-3 py-2 text-left">进度</th>
            <th class="px-3 py-2 text-left">耗时</th>
            <th class="px-3 py-2 text-left">结果摘要</th>
            <th class="px-3 py-2 text-left">操作</th>
          </tr>
        </thead>

        <tbody class="divide-y divide-brand-100 bg-white">
          <tr v-for="task in manager.state.tasks" :key="task.id">
            <td class="px-3 py-2 align-top">
              <button
                v-if="canOpenResult(task)"
                type="button"
                class="font-medium text-brand-700 underline-offset-2 transition hover:text-brand-900 hover:underline"
                @click="openTaskResult(task)"
              >
                {{ task.fileName }}
              </button>
              <p v-else class="font-medium text-slate-800">{{ task.fileName }}</p>
              <p class="mt-1 text-xs text-slate-500">创建于 {{ formatDateTime(task.createdAt) }}</p>
            </td>

            <td class="px-3 py-2 align-top">
              <span class="inline-flex rounded-full px-2 py-0.5 text-xs font-medium" :class="statusClass(task.status)">
                {{ statusLabel(task.status) }}
              </span>
              <p v-if="task.errorMessage" class="mt-1 max-w-xs text-xs text-rose-600">{{ task.errorMessage }}</p>
            </td>

            <td class="px-3 py-2 align-top">
              <div class="h-2 w-28 overflow-hidden rounded-full bg-brand-100">
                <div class="h-full rounded-full bg-brand-500 transition-all" :style="{ width: `${task.progress}%` }"></div>
              </div>
              <p class="mt-1 text-xs text-slate-600">{{ task.progress }}%</p>
            </td>

            <td class="px-3 py-2 align-top text-xs text-slate-700">
              {{ formatDuration(task.durationMs) }}
            </td>

            <td class="px-3 py-2 align-top text-xs text-slate-700">
              {{ task.resultSummary || "--" }}
            </td>

            <td class="px-3 py-2 align-top">
              <div class="flex flex-wrap gap-1">
                <button
                  type="button"
                  class="rounded-md border border-brand-100 bg-white px-2 py-1 text-xs text-slate-700 transition hover:border-brand-300"
                  :disabled="!canOpenResult(task)"
                  @click="openTaskResult(task)"
                >
                  打开结果
                </button>
                <button
                  type="button"
                  class="rounded-md border border-brand-100 bg-white px-2 py-1 text-xs text-slate-700 transition hover:border-brand-300"
                  :disabled="task.status === 'processing'"
                  @click="manager.retryTask(task.id)"
                >
                  重试
                </button>
                <button
                  type="button"
                  class="rounded-md border border-amber-300 bg-amber-50 px-2 py-1 text-xs text-amber-800 transition hover:bg-amber-100"
                  :disabled="task.status !== 'waiting' && task.status !== 'processing'"
                  @click="manager.cancelTask(task.id)"
                >
                  取消
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-else class="flex min-h-40 items-center justify-center bg-slate-50 px-4 text-sm text-slate-500">
        暂无批量任务。点击“添加图片”可一次加入多张图进行排队检测。
      </div>
    </div>

    <section class="mt-5 rounded-xl border border-brand-100 bg-brand-50/30 p-4">
      <header class="mb-2 flex items-center justify-between gap-2">
        <h3 class="font-title text-base font-semibold text-brand-900">任务历史</h3>
        <span class="text-xs text-brand-700">最近 {{ manager.state.history.length }} 条</span>
      </header>

      <ul v-if="manager.state.history.length > 0" class="max-h-64 space-y-2 overflow-auto">
        <li
          v-for="item in manager.state.history"
          :key="item.id"
          class="rounded-lg border border-brand-100 bg-white px-3 py-2"
        >
          <div class="flex flex-wrap items-center justify-between gap-2">
            <p class="text-sm font-medium text-slate-800">{{ item.fileName }}</p>
            <span class="inline-flex rounded-full px-2 py-0.5 text-xs font-medium" :class="statusClass(item.status)">
              {{ statusLabel(item.status) }}
            </span>
          </div>

          <p class="mt-1 text-xs text-slate-600">时间：{{ formatDateTime(item.startedAt) }} -> {{ formatDateTime(item.endedAt) }}</p>
          <p class="mt-1 text-xs text-slate-600">参数：endpoint={{ item.params.endpoint }}, concurrency={{ item.params.concurrency }}</p>
          <p class="mt-1 text-xs text-slate-600">耗时：{{ formatDuration(item.durationMs) }}</p>
          <p class="mt-1 text-xs text-slate-700">摘要：{{ item.summary || "--" }}</p>
        </li>
      </ul>

      <div v-else class="rounded-lg bg-white px-4 py-6 text-center text-sm text-slate-500">
        暂无历史记录。
      </div>
    </section>
  </section>
</template>

<script setup>
import { onBeforeUnmount, ref } from "vue";
import { useRouter } from "vue-router";

import { useBatchTaskManager } from "../composables/useBatchTaskManager";
import { useWorkflowRuntimeStore } from "../composables/useWorkflowRuntimeStore";

const manager = useBatchTaskManager();
const router = useRouter();
const workflowStore = useWorkflowRuntimeStore();
const inputRef = ref(null);

function openFileDialog() {
  inputRef.value?.click();
}

function onSelectFiles(event) {
  const files = event.target.files;
  if (files && files.length > 0) {
    manager.enqueueFiles(files);
  }
  event.target.value = "";
}

function onConcurrencyChange(event) {
  manager.setConcurrency(Number(event.target.value));
}

function statusLabel(status) {
  if (status === "waiting") return "等待";
  if (status === "processing") return "处理中";
  if (status === "success") return "成功";
  if (status === "failed") return "失败";
  if (status === "canceled") return "取消";
  return status;
}

function statusClass(status) {
  if (status === "waiting") return "bg-slate-100 text-slate-700";
  if (status === "processing") return "bg-amber-100 text-amber-800";
  if (status === "success") return "bg-emerald-100 text-emerald-800";
  if (status === "failed") return "bg-rose-100 text-rose-800";
  if (status === "canceled") return "bg-slate-200 text-slate-700";
  return "bg-slate-100 text-slate-700";
}

function formatDateTime(value) {
  if (!value) return "--";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "--";
  return date.toLocaleString("zh-CN", { hour12: false });
}

function formatDuration(ms) {
  const value = Number(ms || 0);
  if (!Number.isFinite(value) || value <= 0) return "--";
  if (value < 1000) return `${value} ms`;
  return `${(value / 1000).toFixed(2)} s`;
}

function canOpenResult(task) {
  return task.status === "success" && !!task.result;
}

function openTaskResult(task) {
  if (!canOpenResult(task)) return;

  workflowStore.loadResultFromBatchTask({
    file: manager.getTaskFile(task.id),
    fileName: task.fileName,
    originalUrl: task.result?.originalUrl || "",
    maskUrl: task.result?.maskUrl || "",
    overlayUrl: task.result?.overlayUrl || "",
    explanation: task.result?.explanation || null,
  });

  void router.push("/workflow/result");
}

onBeforeUnmount(() => {
  manager.dispose();
});
</script>
