<template>
  <article class="rounded-2xl border border-brand-100 bg-white/90 p-3 shadow-panel backdrop-blur">
    <header class="mb-2 flex items-center justify-between gap-2">
      <h3 class="font-title text-sm font-semibold text-brand-900">{{ title }}</h3>
      <span
        v-if="blinkBadgeText"
        class="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-800"
      >
        {{ blinkBadgeText }}
      </span>
    </header>

    <div
      ref="viewportRef"
      class="relative overflow-hidden rounded-xl border border-brand-100 bg-slate-950/95"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerleave="onPointerLeave"
      @wheel.prevent="onWheel"
    >
      <canvas ref="canvasRef" class="block h-72 w-full sm:h-80"></canvas>

      <p v-if="showPlaceholder" class="absolute inset-0 flex items-center justify-center px-4 text-center text-xs text-slate-200">
        {{ placeholderText }}
      </p>
    </div>
  </article>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";

import { useCompareWorkbenchStore } from "../../composables/useCompareWorkbenchStore";

const props = defineProps({
  panelKey: {
    type: String,
    required: true,
  },
  title: {
    type: String,
    required: true,
  },
});

const store = useCompareWorkbenchStore();

const viewportRef = ref(null);
const canvasRef = ref(null);

const local = reactive({
  pointerDown: false,
  lastX: 0,
  lastY: 0,
  rafId: 0,
  resizeObserver: null,
});

const panelBitmap = computed(() => {
  if (props.panelKey === "overlay" && store.ui.blinkEnabled && store.ui.blinkPhase === 1) {
    return store.assets.bitmaps.mask || store.assets.bitmaps.overlay;
  }
  return store.assets.bitmaps[props.panelKey] || null;
});

const blinkBadgeText = computed(() => {
  if (props.panelKey !== "overlay" || !store.ui.blinkEnabled) return "";
  return store.ui.blinkPhase === 0 ? "闪烁: 分割" : "闪烁: 掩码";
});

const showPlaceholder = computed(() => !panelBitmap.value);

const placeholderText = computed(() => {
  if (store.assets.loading) return "加载中...";
  if (store.assets.error) return store.assets.error;
  return "等待图像结果。";
});

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function getPointerPoint(event) {
  const bounds = viewportRef.value?.getBoundingClientRect();
  if (!bounds) return { x: 0, y: 0, width: 0, height: 0 };
  return {
    x: event.clientX - bounds.left,
    y: event.clientY - bounds.top,
    width: bounds.width,
    height: bounds.height,
  };
}

function getImageRect(bitmap, viewportWidth, viewportHeight) {
  if (!bitmap || !viewportWidth || !viewportHeight) {
    return {
      x: 0,
      y: 0,
      width: 0,
      height: 0,
    };
  }

  const fitScale = Math.min(viewportWidth / bitmap.width, viewportHeight / bitmap.height);
  const width = bitmap.width * fitScale * store.view.scale;
  const height = bitmap.height * fitScale * store.view.scale;
  const x = (viewportWidth - width) / 2 + store.view.offsetX;
  const y = (viewportHeight - height) / 2 + store.view.offsetY;

  return { x, y, width, height };
}

function queueRender() {
  if (local.rafId) return;

  local.rafId = window.requestAnimationFrame(() => {
    local.rafId = 0;
    render();
  });
}

function render() {
  const canvas = canvasRef.value;
  const viewport = viewportRef.value;
  if (!canvas || !viewport) return;

  const bitmap = panelBitmap.value;

  const viewportWidth = viewport.clientWidth;
  const viewportHeight = viewport.clientHeight;
  const dpr = window.devicePixelRatio || 1;

  const targetWidth = Math.max(1, Math.round(viewportWidth * dpr));
  const targetHeight = Math.max(1, Math.round(viewportHeight * dpr));

  if (canvas.width !== targetWidth) {
    canvas.width = targetWidth;
  }
  if (canvas.height !== targetHeight) {
    canvas.height = targetHeight;
  }

  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, viewportWidth, viewportHeight);

  if (!bitmap) return;

  const rect = getImageRect(bitmap, viewportWidth, viewportHeight);
  ctx.drawImage(bitmap, rect.x, rect.y, rect.width, rect.height);

  if (store.crosshair.visible) {
    const cx = rect.x + store.crosshair.x * rect.width;
    const cy = rect.y + store.crosshair.y * rect.height;

    ctx.save();
    ctx.strokeStyle = "rgba(250, 204, 21, 0.9)";
    ctx.lineWidth = 1;

    ctx.beginPath();
    ctx.moveTo(0, cy);
    ctx.lineTo(viewportWidth, cy);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(cx, 0);
    ctx.lineTo(cx, viewportHeight);
    ctx.stroke();
    ctx.restore();
  }
}

function updateCrosshairFromPoint(point) {
  const bitmap = panelBitmap.value;
  if (!bitmap || !point.width || !point.height) {
    store.setCrosshair({ visible: false });
    return;
  }

  const rect = getImageRect(bitmap, point.width, point.height);
  const inside =
    point.x >= rect.x &&
    point.x <= rect.x + rect.width &&
    point.y >= rect.y &&
    point.y <= rect.y + rect.height;

  if (!inside) {
    store.setCrosshair({ visible: false });
    return;
  }

  const nx = (point.x - rect.x) / rect.width;
  const ny = (point.y - rect.y) / rect.height;
  store.setCrosshair({ visible: true, x: nx, y: ny });
}

function onPointerDown(event) {
  if (!panelBitmap.value) return;

  local.pointerDown = true;
  const point = getPointerPoint(event);
  local.lastX = point.x;
  local.lastY = point.y;

  event.currentTarget?.setPointerCapture?.(event.pointerId);
  window.addEventListener("pointerup", onGlobalPointerUp, { passive: true });
}

function onGlobalPointerUp() {
  local.pointerDown = false;
  window.removeEventListener("pointerup", onGlobalPointerUp);
}

function onPointerMove(event) {
  const point = getPointerPoint(event);

  if (local.pointerDown) {
    const dx = point.x - local.lastX;
    const dy = point.y - local.lastY;

    local.lastX = point.x;
    local.lastY = point.y;

    store.panBy(dx, dy);
    updateCrosshairFromPoint(point);
    return;
  }

  updateCrosshairFromPoint(point);
}

function onPointerLeave() {
  if (!local.pointerDown) {
    store.setCrosshair({ visible: false });
  }
}

function onWheel(event) {
  const bitmap = panelBitmap.value;
  if (!bitmap) return;

  const point = getPointerPoint(event);
  const rect = getImageRect(bitmap, point.width, point.height);

  let anchorX = 0.5;
  let anchorY = 0.5;

  if (rect.width > 1 && rect.height > 1) {
    anchorX = clamp((point.x - rect.x) / rect.width, 0, 1);
    anchorY = clamp((point.y - rect.y) / rect.height, 0, 1);
  }

  const factor = event.deltaY < 0 ? 1.1 : 1 / 1.1;

  store.zoomAtPoint({
    factor,
    anchorX,
    anchorY,
    viewportWidth: point.width,
    viewportHeight: point.height,
    imageWidth: bitmap.width,
    imageHeight: bitmap.height,
  });

  store.setCrosshair({ visible: true, x: anchorX, y: anchorY });
}

watch(
  () => [
    panelBitmap.value,
    store.view.scale,
    store.view.offsetX,
    store.view.offsetY,
    store.crosshair.visible,
    store.crosshair.x,
    store.crosshair.y,
    store.ui.blinkPhase,
    store.ui.blinkEnabled,
    store.assets.loading,
    store.assets.error,
  ],
  () => {
    queueRender();
  },
  { deep: false },
);

onMounted(() => {
  queueRender();

  if (window.ResizeObserver) {
    local.resizeObserver = new ResizeObserver(() => {
      queueRender();
    });
    if (viewportRef.value) {
      local.resizeObserver.observe(viewportRef.value);
    }
  } else {
    window.addEventListener("resize", queueRender, { passive: true });
  }
});

onBeforeUnmount(() => {
  if (local.rafId) {
    window.cancelAnimationFrame(local.rafId);
    local.rafId = 0;
  }

  window.removeEventListener("pointerup", onGlobalPointerUp);

  if (local.resizeObserver) {
    local.resizeObserver.disconnect();
    local.resizeObserver = null;
  } else {
    window.removeEventListener("resize", queueRender);
  }
});
</script>
