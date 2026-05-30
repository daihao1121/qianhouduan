<template>
  <section class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-panel backdrop-blur">
    <header class="mb-4 flex items-center justify-between gap-3">
      <h2 class="font-title text-lg font-semibold text-brand-900">流程进度</h2>
      <span class="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">
        全局状态：{{ statusLabel[workflowState] || workflowState }}
      </span>
    </header>

    <ol class="grid gap-3 md:grid-cols-5">
      <li
        v-for="(step, index) in steps"
        :key="step.id"
        class="relative rounded-xl border px-3 py-3"
        :class="stepCardClass(step, index)"
      >
        <div class="mb-2 flex items-center justify-between gap-2">
          <span class="text-xs font-medium uppercase tracking-wide" :class="statusTextClass(step.status)">
            {{ stepStatusLabel(step.status) }}
          </span>
          <span class="text-xs text-slate-500">{{ index + 1 }}/{{ steps.length }}</span>
        </div>

        <p class="font-title text-sm font-semibold text-brand-900">{{ step.title }}</p>
        <p class="mt-1 text-xs text-slate-600">耗时：{{ formatDuration(step.durationMs, step.status, step.startedAt) }}</p>
      </li>
    </ol>
  </section>
</template>

<script setup>
const props = defineProps({
  steps: {
    type: Array,
    required: true,
  },
  workflowState: {
    type: String,
    default: "idle",
  },
  nowTs: {
    type: Number,
    default: 0,
  },
});

const statusLabel = {
  idle: "未开始",
  running: "进行中",
  success: "成功",
  fail: "失败",
  cancel: "已取消",
};

function stepStatusLabel(status) {
  return statusLabel[status] || status;
}

function formatDuration(durationMs, status, startedAt) {
  if (status === "running" && startedAt) {
    const started = new Date(startedAt).getTime();
    if (!Number.isNaN(started)) {
      const elapsed = Math.max(0, props.nowTs - started);
      if (elapsed < 1000) return `${elapsed} ms`;
      return `${(elapsed / 1000).toFixed(2)} s`;
    }
  }

  if (durationMs == null || durationMs < 0) {
    return status === "running" ? "进行中" : "--";
  }

  if (durationMs < 1000) {
    return `${durationMs} ms`;
  }

  return `${(durationMs / 1000).toFixed(2)} s`;
}

function statusTextClass(status) {
  if (status === "success") return "text-emerald-700";
  if (status === "fail") return "text-rose-700";
  if (status === "running") return "text-amber-700";
  if (status === "cancel") return "text-slate-600";
  return "text-brand-700";
}

function stepCardClass(step, index) {
  const base = [];

  if (step.status === "success") {
    base.push("border-emerald-200 bg-emerald-50/70");
  } else if (step.status === "fail") {
    base.push("border-rose-200 bg-rose-50/80");
  } else if (step.status === "running") {
    base.push("border-amber-200 bg-amber-50/80");
  } else if (step.status === "cancel") {
    base.push("border-slate-200 bg-slate-50/90");
  } else {
    base.push("border-brand-100 bg-brand-50/40");
  }

  if (index > 0) {
    base.push("md:before:absolute md:before:-left-2 md:before:top-1/2 md:before:h-px md:before:w-2 md:before:-translate-y-1/2 md:before:bg-brand-200");
  }

  return base;
}
</script>
