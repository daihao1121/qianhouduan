<template>
  <section class="rounded-2xl border border-brand-100 bg-white/90 p-4 shadow-panel backdrop-blur">
    <div class="flex flex-wrap items-center gap-2">
      <button
        type="button"
        class="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-brand-700"
        @click="zoomIn"
      >
        放大
      </button>

      <button
        type="button"
        class="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-brand-700"
        @click="zoomOut"
      >
        缩小
      </button>

      <button
        type="button"
        class="rounded-lg border px-3 py-1.5 text-xs font-medium transition"
        :class="store.ui.blinkEnabled ? 'border-amber-400 bg-amber-100 text-amber-800' : 'border-brand-100 bg-white text-slate-700 hover:border-brand-300'"
        @click="store.toggleBlink"
      >
        差异闪烁：{{ store.ui.blinkEnabled ? "开" : "关" }}
      </button>

      <button
        type="button"
        class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-300"
        @click="store.resetView"
      >
        重置视图
      </button>

      <button
        type="button"
        class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-300"
        @click="$emit('toggle-fullscreen')"
      >
        {{ store.ui.isFullscreen ? "退出全屏" : "全屏查看" }}
      </button>

      <span class="ml-auto rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">
        缩放：{{ scaleText }}
      </span>
    </div>
  </section>
</template>

<script setup>
import { computed } from "vue";

import { useCompareWorkbenchStore } from "../../composables/useCompareWorkbenchStore";

defineEmits(["toggle-fullscreen"]);

const store = useCompareWorkbenchStore();

const scaleText = computed(() => `${Math.round(store.view.scale * 100)}%`);

function zoomIn() {
  store.zoomByFactor(1.1);
}

function zoomOut() {
  store.zoomByFactor(1 / 1.1);
}
</script>
