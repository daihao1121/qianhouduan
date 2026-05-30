<template>
  <section class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-panel backdrop-blur">
    <header class="mb-3 flex items-center justify-between gap-3">
      <h2 class="font-title text-lg font-semibold text-brand-900">结果可解释性模块</h2>
      <span class="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">交互可视化</span>
    </header>

    <p class="mb-4 text-sm text-slate-600">
      支持阈值调节、热力图叠加、图层开关与局部放大镜，便于快速定位可疑区域。
    </p>

    <ExplainabilityControls
      :threshold="threshold"
      :heatmap-opacity="heatmapOpacity"
      :layers="layers"
      @update:threshold="threshold = $event"
      @update:heatmap-opacity="heatmapOpacity = $event"
      @toggle-layer="toggleLayer"
    />

    <div class="mt-4 grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
      <div>
        <div
          ref="viewportRef"
          class="relative overflow-hidden rounded-xl border border-brand-100 bg-slate-950/90"
        >
          <canvas ref="mainCanvasRef" class="block h-auto" :style="mainCanvasStyle"></canvas>

          <div
            v-if="ready"
            class="absolute cursor-move border-2 border-amber-300 bg-transparent shadow-[0_0_0_9999px_rgba(2,6,23,0.22)]"
            :style="magnifierBoxStyle"
            @pointerdown.prevent="startDrag"
          ></div>

          <div v-if="!ready" class="flex h-72 items-center justify-center text-sm text-slate-300 sm:h-96">
            {{ loadingText }}
          </div>
        </div>
      </div>

      <div class="space-y-4">
        <article class="rounded-xl border border-brand-100 bg-brand-50/30 p-3">
          <h3 class="font-title text-base font-semibold text-brand-900">局部放大镜</h3>
          <p class="mt-1 text-xs text-slate-600">拖动画布上的框选区域，实时查看局部放大结果。</p>

          <div class="mt-3 mx-auto w-full max-w-72 overflow-hidden rounded-lg border border-brand-100 bg-slate-900/90">
            <canvas ref="magnifierCanvasRef" class="block aspect-square w-full"></canvas>
          </div>
        </article>

        <ExplainabilityMetrics :metrics="metrics" />
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";

import ExplainabilityControls from "./ExplainabilityControls.vue";
import ExplainabilityMetrics from "./ExplainabilityMetrics.vue";

const props = defineProps({
  originalUrl: {
    type: String,
    default: "",
  },
  maskUrl: {
    type: String,
    default: "",
  },
  explanation: {
    type: [Object, String, null],
    default: null,
  },
});

const threshold = ref(128);
const heatmapOpacity = ref(55);
const ready = ref(false);
const loadingText = ref("请先执行检测以加载可解释视图。");

const layers = reactive({
  original: true,
  mask: true,
  heatmap: true,
});

const metrics = reactive({
  forgeryProbability: 0,
  confidence: 0,
  areaRatio: 0,
});

const viewportRef = ref(null);
const mainCanvasRef = ref(null);
const magnifierCanvasRef = ref(null);

const MAGNIFIER_BASE_SIZE_PX = 180;
const MAGNIFIER_BOX_SCALE = 0.42;
const magnifierSize = Math.round(MAGNIFIER_BASE_SIZE_PX * MAGNIFIER_BOX_SCALE);
const magnifierPosition = reactive({ x: 120, y: 120 });

const canvasView = reactive({
  offsetLeft: 0,
  offsetTop: 0,
  displayWidth: 1,
  displayHeight: 1,
  scaleX: 1,
  scaleY: 1,
});

const source = reactive({
  width: 0,
  height: 0,
  originalBitmap: null,
  maskIntensity: null,
  heatmapPixels: null,
  maskCanvas: null,
  heatmapCanvas: null,
  maskPixelsBuffer: null,
  maskImageData: null,
  renderQueued: false,
  dragActive: false,
  pointerOffsetX: 0,
  pointerOffsetY: 0,
  resizeTimer: null,
  loadToken: 0,
});

const parsedExplanation = computed(() => parseExplanation(props.explanation));

const mainCanvasStyle = computed(() => {
  if (!source.width || !source.height) return {};
  return {
    width: `${source.width}px`,
    height: `${source.height}px`,
  };
});

const magnifierBoxStyle = computed(() => {
  const safeScaleX = Math.max(canvasView.scaleX, 0.0001);
  const safeScaleY = Math.max(canvasView.scaleY, 0.0001);
  const halfSourceW = (magnifierSize * safeScaleX) / 2;
  const halfSourceH = (magnifierSize * safeScaleY) / 2;

  const leftInCanvas = (magnifierPosition.x - halfSourceW) / safeScaleX;
  const topInCanvas = (magnifierPosition.y - halfSourceH) / safeScaleY;

  return {
    width: `${magnifierSize}px`,
    height: `${magnifierSize}px`,
    left: `${canvasView.offsetLeft + leftInCanvas}px`,
    top: `${canvasView.offsetTop + topInCanvas}px`,
  };
});

function parseExplanation(raw) {
  if (!raw) return null;
  if (typeof raw === "string") {
    try {
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : null;
    } catch {
      return null;
    }
  }
  return typeof raw === "object" ? raw : null;
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function syncCanvasViewMetrics() {
  const canvas = mainCanvasRef.value;
  const viewport = viewportRef.value;
  if (!canvas || !viewport || !source.width || !source.height) return false;

  const canvasRect = canvas.getBoundingClientRect();
  const viewportRect = viewport.getBoundingClientRect();
  if (!canvasRect.width || !canvasRect.height) return false;

  canvasView.offsetLeft = canvasRect.left - viewportRect.left;
  canvasView.offsetTop = canvasRect.top - viewportRect.top;
  canvasView.displayWidth = canvasRect.width;
  canvasView.displayHeight = canvasRect.height;
  canvasView.scaleX = source.width / canvasRect.width;
  canvasView.scaleY = source.height / canvasRect.height;
  return true;
}

function clampMagnifierPosition() {
  const halfSourceW = (magnifierSize * Math.max(canvasView.scaleX, 0.0001)) / 2;
  const halfSourceH = (magnifierSize * Math.max(canvasView.scaleY, 0.0001)) / 2;

  magnifierPosition.x = clamp(
    magnifierPosition.x,
    halfSourceW,
    Math.max(halfSourceW, source.width - halfSourceW),
  );
  magnifierPosition.y = clamp(
    magnifierPosition.y,
    halfSourceH,
    Math.max(halfSourceH, source.height - halfSourceH),
  );
}

function toggleLayer(layerName) {
  if (!(layerName in layers)) return;
  layers[layerName] = !layers[layerName];
  queueRender();
}

function applyMetricsFromExplanation() {
  const explanationObj = parsedExplanation.value;
  const conf = Number(explanationObj?.max_confidence);
  if (Number.isFinite(conf)) {
    metrics.confidence = clamp(conf * 100, 0, 100);
  }
}

async function loadBitmapFromUrl(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`图像加载失败: ${response.status}`);
  }

  const blob = await response.blob();
  return createImageBitmap(blob);
}

function ensureLayerCanvases(width, height) {
  if (!source.maskCanvas) {
    source.maskCanvas = document.createElement("canvas");
  }
  if (!source.heatmapCanvas) {
    source.heatmapCanvas = document.createElement("canvas");
  }

  source.maskCanvas.width = width;
  source.maskCanvas.height = height;
  source.heatmapCanvas.width = width;
  source.heatmapCanvas.height = height;

  const expectedSize = width * height * 4;
  if (!source.maskPixelsBuffer || source.maskPixelsBuffer.length !== expectedSize) {
    source.maskPixelsBuffer = new Uint8ClampedArray(expectedSize);
    source.maskImageData = new ImageData(source.maskPixelsBuffer, width, height);
  }
}

function normalizeViewportSize(originalBitmap) {
  const maxWidth = Math.min(960, viewportRef.value?.clientWidth || originalBitmap.width);
  const scale = clamp(maxWidth / originalBitmap.width, 0.15, 1);
  const width = Math.max(1, Math.round(originalBitmap.width * scale));
  const height = Math.max(1, Math.round(originalBitmap.height * scale));
  return { width, height };
}

function buildMaskAndHeatmap(maskBitmap, width, height) {
  const helper = document.createElement("canvas");
  helper.width = width;
  helper.height = height;
  const helperCtx = helper.getContext("2d", { willReadFrequently: true });

  helperCtx.clearRect(0, 0, width, height);
  helperCtx.drawImage(maskBitmap, 0, 0, width, height);

  const imageData = helperCtx.getImageData(0, 0, width, height);
  const raw = imageData.data;
  const intensity = new Uint8Array(width * height);
  const heatmapPixels = new Uint8ClampedArray(width * height * 4);

  for (let i = 0, p = 0; i < intensity.length; i += 1, p += 4) {
    const v = raw[p];
    intensity[i] = v;

    const t = v / 255;
    let r = 24;
    let g = 88;
    let b = 214;

    if (t <= 0.25) {
      const ratio = t / 0.25;
      r = Math.round(24 + (40 - 24) * ratio);
      g = Math.round(88 + (170 - 88) * ratio);
      b = Math.round(214 + (255 - 214) * ratio);
    } else if (t <= 0.5) {
      const ratio = (t - 0.25) / 0.25;
      r = Math.round(40 + (32 - 40) * ratio);
      g = Math.round(170 + (220 - 170) * ratio);
      b = Math.round(255 + (120 - 255) * ratio);
    } else if (t <= 0.75) {
      const ratio = (t - 0.5) / 0.25;
      r = Math.round(32 + (252 - 32) * ratio);
      g = Math.round(220 + (193 - 220) * ratio);
      b = Math.round(120 + (73 - 120) * ratio);
    } else {
      const ratio = (t - 0.75) / 0.25;
      r = Math.round(252 + (220 - 252) * ratio);
      g = Math.round(193 + (50 - 193) * ratio);
      b = Math.round(73 + (47 - 73) * ratio);
    }

    heatmapPixels[p] = r;
    heatmapPixels[p + 1] = g;
    heatmapPixels[p + 2] = b;
    heatmapPixels[p + 3] = 255;
  }

  return { intensity, heatmapPixels };
}

function queueRender() {
  if (!ready.value || source.renderQueued) return;
  source.renderQueued = true;

  window.requestAnimationFrame(() => {
    source.renderQueued = false;
    renderMainCanvas();
  });
}

function renderMaskLayer(width, height) {
  const ctx = source.maskCanvas.getContext("2d", { willReadFrequently: true });
  const pixels = source.maskPixelsBuffer;
  const thresholdValue = threshold.value;

  let activeCount = 0;
  let probabilitySum = 0;

  for (let i = 0, p = 0; i < source.maskIntensity.length; i += 1, p += 4) {
    const v = source.maskIntensity[i];
    if (v >= thresholdValue) {
      pixels[p] = 255;
      pixels[p + 1] = 255;
      pixels[p + 2] = 255;
      pixels[p + 3] = 210;
      activeCount += 1;
      probabilitySum += v / 255;
    } else {
      pixels[p] = 0;
      pixels[p + 1] = 0;
      pixels[p + 2] = 0;
      pixels[p + 3] = 0;
    }
  }

  ctx.putImageData(source.maskImageData, 0, 0);

  const total = width * height;
  metrics.areaRatio = total > 0 ? (activeCount / total) * 100 : 0;
  metrics.forgeryProbability = total > 0 ? (probabilitySum / total) * 100 : 0;

  const explanationObj = parsedExplanation.value;
  const meanConfidence = Number(explanationObj?.mean_confidence);
  const maxConfidence = Number(explanationObj?.max_confidence);
  if (Number.isFinite(meanConfidence)) {
    metrics.confidence = clamp(meanConfidence * 100, 0, 100);
  } else if (Number.isFinite(maxConfidence)) {
    metrics.confidence = clamp(maxConfidence * 100, 0, 100);
  } else if (total > 0) {
    metrics.confidence = clamp((probabilitySum / Math.max(activeCount, 1)) * 100, 0, 100);
  } else {
    metrics.confidence = 0;
  }
}

function renderMainCanvas() {
  const canvas = mainCanvasRef.value;
  if (!canvas || !source.originalBitmap || !source.maskIntensity) return;

  const width = source.width;
  const height = source.height;
  const ctx = canvas.getContext("2d", { alpha: true });

  canvas.width = width;
  canvas.height = height;

  ctx.clearRect(0, 0, width, height);

  if (layers.original) {
    ctx.drawImage(source.originalBitmap, 0, 0, width, height);
  }

  renderMaskLayer(width, height);

  if (layers.heatmap) {
    ctx.save();
    ctx.globalAlpha = clamp(heatmapOpacity.value / 100, 0, 1);
    ctx.drawImage(source.heatmapCanvas, 0, 0, width, height);
    ctx.restore();
  }

  if (layers.mask) {
    ctx.drawImage(source.maskCanvas, 0, 0, width, height);
  }

  syncCanvasViewMetrics();
  clampMagnifierPosition();
  renderMagnifier();
}

function renderMagnifier() {
  const srcCanvas = mainCanvasRef.value;
  const magnifierCanvas = magnifierCanvasRef.value;
  if (!srcCanvas || !magnifierCanvas || !ready.value) return;
  if (!syncCanvasViewMetrics()) return;

  clampMagnifierPosition();

  const ctx = magnifierCanvas.getContext("2d");
  const outSide = magnifierCanvas.clientWidth || magnifierCanvas.clientHeight || 224;
  const outW = outSide;
  const outH = outSide;
  const dpr = Math.max(1, window.devicePixelRatio || 1);

  magnifierCanvas.width = Math.max(1, Math.round(outW * dpr));
  magnifierCanvas.height = Math.max(1, Math.round(outH * dpr));
  magnifierCanvas.style.width = `${outW}px`;
  magnifierCanvas.style.height = `${outH}px`;

  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const sampleW = Math.max(1, Math.round(magnifierSize * canvasView.scaleX));
  const sampleH = Math.max(1, Math.round(magnifierSize * canvasView.scaleY));
  const sx = clamp(Math.round(magnifierPosition.x - sampleW / 2), 0, Math.max(0, source.width - sampleW));
  const sy = clamp(Math.round(magnifierPosition.y - sampleH / 2), 0, Math.max(0, source.height - sampleH));

  ctx.clearRect(0, 0, outW, outH);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(srcCanvas, sx, sy, sampleW, sampleH, 0, 0, outW, outH);

  ctx.strokeStyle = "rgba(250, 204, 21, 0.9)";
  ctx.lineWidth = 2;
  ctx.strokeRect(0, 0, outW, outH);
}

function updateMagnifierFromEvent(event) {
  const canvas = mainCanvasRef.value;
  if (!canvas || !syncCanvasViewMetrics()) return;

  const canvasRect = canvas.getBoundingClientRect();
  const maxLeft = Math.max(0, canvasRect.width - magnifierSize);
  const maxTop = Math.max(0, canvasRect.height - magnifierSize);
  const left = clamp(event.clientX - canvasRect.left - source.pointerOffsetX, 0, maxLeft);
  const top = clamp(event.clientY - canvasRect.top - source.pointerOffsetY, 0, maxTop);

  const halfSourceW = (magnifierSize * canvasView.scaleX) / 2;
  const halfSourceH = (magnifierSize * canvasView.scaleY) / 2;

  magnifierPosition.x = left * canvasView.scaleX + halfSourceW;
  magnifierPosition.y = top * canvasView.scaleY + halfSourceH;
  clampMagnifierPosition();
  queueRender();
}

function startDrag(event) {
  const canvas = mainCanvasRef.value;
  if (!canvas || !syncCanvasViewMetrics()) return;

  const canvasRect = canvas.getBoundingClientRect();

  source.dragActive = true;

  const halfSourceW = (magnifierSize * canvasView.scaleX) / 2;
  const halfSourceH = (magnifierSize * canvasView.scaleY) / 2;
  const currentLeft = (magnifierPosition.x - halfSourceW) / canvasView.scaleX;
  const currentTop = (magnifierPosition.y - halfSourceH) / canvasView.scaleY;
  source.pointerOffsetX = event.clientX - canvasRect.left - currentLeft;
  source.pointerOffsetY = event.clientY - canvasRect.top - currentTop;

  window.addEventListener("pointermove", onPointerMove, { passive: true });
  window.addEventListener("pointerup", stopDrag, { passive: true });
  window.addEventListener("pointercancel", stopDrag, { passive: true });
}

function onPointerMove(event) {
  if (!source.dragActive) return;
  updateMagnifierFromEvent(event);
}

function stopDrag() {
  source.dragActive = false;
  window.removeEventListener("pointermove", onPointerMove);
  window.removeEventListener("pointerup", stopDrag);
  window.removeEventListener("pointercancel", stopDrag);
}

function resetState() {
  source.originalBitmap?.close?.();
  ready.value = false;
  source.width = 0;
  source.height = 0;
  source.originalBitmap = null;
  source.maskIntensity = null;
  source.heatmapPixels = null;
  source.maskPixelsBuffer = null;
  source.maskImageData = null;
  metrics.forgeryProbability = 0;
  metrics.confidence = 0;
  metrics.areaRatio = 0;
}

async function loadAssets() {
  if (!props.originalUrl || !props.maskUrl) {
    resetState();
    loadingText.value = "请先执行检测以加载可解释视图。";
    return;
  }

  loadingText.value = "正在加载解释视图资源...";
  const token = source.loadToken + 1;
  source.loadToken = token;

  try {
    const previousRatioX = source.width > 0 ? magnifierPosition.x / source.width : 0.5;
    const previousRatioY = source.height > 0 ? magnifierPosition.y / source.height : 0.5;

    const [originalBitmap, maskBitmap] = await Promise.all([
      loadBitmapFromUrl(props.originalUrl),
      loadBitmapFromUrl(props.maskUrl),
    ]);

    if (token !== source.loadToken) {
      originalBitmap.close?.();
      maskBitmap.close?.();
      return;
    }

    source.originalBitmap?.close?.();

    const normalized = normalizeViewportSize(originalBitmap);
    source.width = normalized.width;
    source.height = normalized.height;
    source.originalBitmap = originalBitmap;

    ensureLayerCanvases(source.width, source.height);

    const built = buildMaskAndHeatmap(maskBitmap, source.width, source.height);
    source.maskIntensity = built.intensity;
    source.heatmapPixels = built.heatmapPixels;
    maskBitmap.close?.();

    const heatmapCtx = source.heatmapCanvas.getContext("2d");
    heatmapCtx.putImageData(new ImageData(source.heatmapPixels, source.width, source.height), 0, 0);

    magnifierPosition.x = Math.round(source.width * clamp(previousRatioX, 0, 1));
    magnifierPosition.y = Math.round(source.height * clamp(previousRatioY, 0, 1));

    applyMetricsFromExplanation();
    ready.value = true;
    queueRender();
  } catch (error) {
    resetState();
    loadingText.value = `解释视图加载失败：${error?.message || "未知错误"}`;
  }
}

function handleResize() {
  if (!ready.value) return;

  if (source.resizeTimer) {
    window.clearTimeout(source.resizeTimer);
  }

  source.resizeTimer = window.setTimeout(() => {
    source.resizeTimer = null;
    loadAssets();
  }, 160);
}

watch(
  () => [props.originalUrl, props.maskUrl],
  () => {
    loadAssets();
  },
  { immediate: true },
);

watch(
  () => [threshold.value, heatmapOpacity.value, layers.original, layers.mask, layers.heatmap],
  () => {
    queueRender();
  },
);

watch(
  () => props.explanation,
  () => {
    applyMetricsFromExplanation();
    queueRender();
  },
  { deep: true },
);

onMounted(() => {
  window.addEventListener("resize", handleResize, { passive: true });
});

onBeforeUnmount(() => {
  stopDrag();
  window.removeEventListener("resize", handleResize);
  if (source.resizeTimer) {
    window.clearTimeout(source.resizeTimer);
    source.resizeTimer = null;
  }
  source.originalBitmap?.close?.();
});
</script>
