<template>
  <section class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-panel backdrop-blur">
    <header class="mb-3 flex items-center justify-between gap-3">
      <h2 class="font-title text-lg font-semibold text-brand-900">步骤日志</h2>
      <span class="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">
        {{ activeStep ? `当前：${activeStep.title}` : "暂无步骤" }}
      </span>
    </header>

    <div class="mb-3 flex flex-wrap gap-2">
      <button
        v-for="step in steps"
        :key="step.id"
        type="button"
        class="rounded-lg border px-3 py-1.5 text-xs font-medium transition"
        :class="activeStepId === step.id ? 'border-brand-500 bg-brand-100 text-brand-800' : 'border-brand-100 bg-white text-slate-700 hover:border-brand-300'"
        @click="activeStepId = step.id"
      >
        {{ step.title }} ({{ step.logs.length }})
      </button>
    </div>

    <div class="max-h-72 overflow-auto rounded-xl border border-brand-100 bg-slate-50/70 px-3 py-2">
      <ul v-if="activeStep && activeStep.logs.length > 0" class="space-y-2">
        <li
          v-for="entry in activeStep.logs"
          :key="entry.id"
          class="rounded-lg border border-slate-200 bg-white px-3 py-2"
        >
          <div class="mb-1 flex items-center justify-between gap-2">
            <span class="text-xs font-medium uppercase tracking-wide" :class="logTypeClass(entry.type)">
              {{ entry.type }}
            </span>
            <span class="text-xs text-slate-500">{{ formatTime(entry.ts) }}</span>
          </div>
          <p class="text-sm text-slate-700">{{ entry.message }}</p>
        </li>
      </ul>

      <p v-else class="py-6 text-center text-sm text-slate-500">
        当前步骤暂无日志。
      </p>
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from "vue";

const props = defineProps({
  steps: {
    type: Array,
    required: true,
  },
});

const activeStepId = ref(props.steps[0]?.id || "");

watch(
  () => props.steps,
  (list) => {
    if (!list.length) {
      activeStepId.value = "";
      return;
    }

    const hasCurrent = list.some((item) => item.id === activeStepId.value);
    if (!hasCurrent) {
      activeStepId.value = list[0].id;
      return;
    }

    const running = list.find((item) => item.status === "running");
    if (running) {
      activeStepId.value = running.id;
    }
  },
  { deep: true, immediate: true },
);

const activeStep = computed(() => props.steps.find((item) => item.id === activeStepId.value) || null);

function formatTime(isoString) {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "--";
  return date.toLocaleTimeString("zh-CN", { hour12: false });
}

function logTypeClass(type) {
  if (type === "error") return "text-rose-700";
  if (type === "success") return "text-emerald-700";
  if (type === "running") return "text-amber-700";
  return "text-brand-700";
}
</script>
