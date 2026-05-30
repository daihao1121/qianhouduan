<template>
  <section
    ref="containerRef"
    class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-panel backdrop-blur"
  >
    <header class="mb-3 flex items-center justify-between gap-3">
      <div>
        <h2 class="font-title text-lg font-semibold text-brand-900">对比分析台</h2>
        <p class="mt-1 text-sm text-slate-600">三栏联动视图，支持同步缩放、拖拽、十字光标和差异闪烁。</p>
      </div>
      <span class="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">
        {{ store.ready ? "已就绪" : "等待数据" }}
      </span>
    </header>

    <CompareToolbar @toggle-fullscreen="toggleFullscreen" />

    <div class="mt-4 grid grid-cols-1 gap-3 lg:grid-cols-3">
      <CompareViewport panel-key="original" title="原图" />
      <CompareViewport panel-key="mask" title="二值掩码" />
      <CompareViewport panel-key="overlay" title="多源分割" />
    </div>
  </section>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

import {
  createCompareWorkbenchStore,
  provideCompareWorkbenchStore,
} from "../../composables/useCompareWorkbenchStore";
import CompareToolbar from "./CompareToolbar.vue";
import CompareViewport from "./CompareViewport.vue";

const props = defineProps({
  originalUrl: {
    type: String,
    default: "",
  },
  maskUrl: {
    type: String,
    default: "",
  },
  overlayUrl: {
    type: String,
    default: "",
  },
});

const containerRef = ref(null);
const blinkTimer = ref(null);

const store = createCompareWorkbenchStore();
provideCompareWorkbenchStore(store);

watch(
  () => [props.originalUrl, props.maskUrl, props.overlayUrl],
  ([original, mask, overlay]) => {
    store.setUrls({
      original,
      mask,
      overlay,
    });
    store.refreshAssets();
  },
  { immediate: true },
);

watch(
  () => store.ui.blinkEnabled,
  (enabled) => {
    if (blinkTimer.value) {
      window.clearInterval(blinkTimer.value);
      blinkTimer.value = null;
    }

    if (!enabled) {
      store.ui.blinkPhase = 0;
      return;
    }

    blinkTimer.value = window.setInterval(() => {
      store.toggleBlinkPhase();
    }, 550);
  },
  { immediate: true },
);

function onFullscreenChange() {
  const isFullscreen = document.fullscreenElement === containerRef.value;
  store.setFullscreenState(isFullscreen);
}

async function toggleFullscreen() {
  const element = containerRef.value;
  if (!element) return;

  try {
    if (document.fullscreenElement === element) {
      await document.exitFullscreen();
      return;
    }

    await element.requestFullscreen();
  } catch {
    store.setFullscreenState(false);
  }
}

onMounted(() => {
  document.addEventListener("fullscreenchange", onFullscreenChange);
});

onBeforeUnmount(() => {
  document.removeEventListener("fullscreenchange", onFullscreenChange);

  if (blinkTimer.value) {
    window.clearInterval(blinkTimer.value);
    blinkTimer.value = null;
  }

  store.dispose();
});
</script>
