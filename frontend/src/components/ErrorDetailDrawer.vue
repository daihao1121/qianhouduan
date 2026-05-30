<template>
  <Transition name="drawer-fade">
    <div v-if="open" class="fixed inset-0 z-30">
      <div class="absolute inset-0 bg-slate-900/35" @click="$emit('close')"></div>

      <aside
        class="absolute right-0 top-0 h-full w-full max-w-lg overflow-auto border-l border-brand-100 bg-white p-5 shadow-2xl"
        role="dialog"
        aria-modal="true"
      >
        <header class="mb-4 flex items-start justify-between gap-3">
          <div>
            <h3 class="font-title text-lg font-semibold text-brand-900">错误详情</h3>
            <p class="mt-1 text-sm text-slate-600">统一异常面板，用于定位流程失败原因。</p>
          </div>
          <button
            type="button"
            class="rounded-md border border-slate-200 px-2 py-1 text-xs text-slate-600 hover:bg-slate-100"
            @click="$emit('close')"
          >
            关闭
          </button>
        </header>

        <div class="space-y-3">
          <div class="rounded-lg border border-brand-100 bg-brand-50/60 px-3 py-2">
            <p class="text-xs tracking-wide text-brand-700">发生步骤</p>
            <p class="mt-1 text-sm text-slate-700">{{ errorData.step || "未知" }}</p>
          </div>

          <div class="rounded-lg border border-brand-100 bg-brand-50/60 px-3 py-2">
            <p class="text-xs tracking-wide text-brand-700">时间</p>
            <p class="mt-1 text-sm text-slate-700">{{ formatTime(errorData.timestamp) }}</p>
          </div>

          <div class="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2">
            <p class="text-xs tracking-wide text-rose-700">错误摘要</p>
            <p class="mt-1 text-sm text-rose-800">{{ errorData.message || "无" }}</p>
          </div>

          <div class="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
            <p class="text-xs tracking-wide text-slate-600">错误细节</p>
            <pre class="mt-1 whitespace-pre-wrap break-words text-xs text-slate-700">{{ errorData.detail || "无" }}</pre>
          </div>
        </div>
      </aside>
    </div>
  </Transition>
</template>

<script setup>
const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
  errorData: {
    type: Object,
    default: () => ({}),
  },
});

defineEmits(["close"]);

function formatTime(value) {
  if (!value) return "--";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "--";
  return date.toLocaleString("zh-CN", { hour12: false });
}
</script>

<style scoped>
.drawer-fade-enter-active,
.drawer-fade-leave-active {
  transition: opacity 0.2s ease;
}

.drawer-fade-enter-from,
.drawer-fade-leave-to {
  opacity: 0;
}
</style>
