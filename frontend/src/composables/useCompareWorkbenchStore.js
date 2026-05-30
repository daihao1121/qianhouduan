import { computed, inject, provide, reactive } from "vue";

const CompareWorkbenchStoreKey = Symbol("CompareWorkbenchStore");

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

async function loadBitmap(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`图像加载失败: ${response.status}`);
  }

  const blob = await response.blob();
  return createImageBitmap(blob);
}

export function createCompareWorkbenchStore() {
  const urls = reactive({
    original: "",
    mask: "",
    overlay: "",
  });

  const assets = reactive({
    bitmaps: {
      original: null,
      mask: null,
      overlay: null,
    },
    loading: false,
    error: "",
    loadToken: 0,
  });

  const view = reactive({
    scale: 1,
    minScale: 0.5,
    maxScale: 8,
    offsetX: 0,
    offsetY: 0,
  });

  const crosshair = reactive({
    visible: false,
    x: 0.5,
    y: 0.5,
  });

  const ui = reactive({
    blinkEnabled: false,
    blinkPhase: 0,
    isFullscreen: false,
  });

  const ready = computed(() => !!assets.bitmaps.original && !!assets.bitmaps.mask && !!assets.bitmaps.overlay);

  function closeBitmap(bitmap) {
    bitmap?.close?.();
  }

  function clearBitmaps() {
    closeBitmap(assets.bitmaps.original);
    closeBitmap(assets.bitmaps.mask);
    closeBitmap(assets.bitmaps.overlay);
    assets.bitmaps.original = null;
    assets.bitmaps.mask = null;
    assets.bitmaps.overlay = null;
  }

  function setUrls(nextUrls) {
    urls.original = nextUrls.original || "";
    urls.mask = nextUrls.mask || "";
    urls.overlay = nextUrls.overlay || "";
  }

  async function refreshAssets() {
    if (!urls.original || !urls.mask || !urls.overlay) {
      assets.error = "请先完成检测，生成对比所需图像。";
      assets.loading = false;
      clearBitmaps();
      return;
    }

    assets.loading = true;
    assets.error = "";

    const currentToken = assets.loadToken + 1;
    assets.loadToken = currentToken;

    try {
      const [originalBitmap, maskBitmap, overlayBitmap] = await Promise.all([
        loadBitmap(urls.original),
        loadBitmap(urls.mask),
        loadBitmap(urls.overlay),
      ]);

      if (currentToken !== assets.loadToken) {
        closeBitmap(originalBitmap);
        closeBitmap(maskBitmap);
        closeBitmap(overlayBitmap);
        return;
      }

      clearBitmaps();
      assets.bitmaps.original = originalBitmap;
      assets.bitmaps.mask = maskBitmap;
      assets.bitmaps.overlay = overlayBitmap;
      assets.error = "";
    } catch (error) {
      assets.error = `资源加载失败：${error?.message || "未知错误"}`;
      clearBitmaps();
    } finally {
      if (currentToken === assets.loadToken) {
        assets.loading = false;
      }
    }
  }

  function resetView() {
    view.scale = 1;
    view.offsetX = 0;
    view.offsetY = 0;
    crosshair.visible = false;
    crosshair.x = 0.5;
    crosshair.y = 0.5;
  }

  function panBy(deltaX, deltaY) {
    view.offsetX += deltaX;
    view.offsetY += deltaY;
  }

  function setCrosshair(next) {
    crosshair.visible = !!next.visible;
    if (typeof next.x === "number") {
      crosshair.x = clamp(next.x, 0, 1);
    }
    if (typeof next.y === "number") {
      crosshair.y = clamp(next.y, 0, 1);
    }
  }

  function setBlinkEnabled(enabled) {
    ui.blinkEnabled = !!enabled;
    if (!ui.blinkEnabled) {
      ui.blinkPhase = 0;
    }
  }

  function toggleBlink() {
    setBlinkEnabled(!ui.blinkEnabled);
  }

  function toggleBlinkPhase() {
    ui.blinkPhase = ui.blinkPhase === 0 ? 1 : 0;
  }

  function setFullscreenState(isFullscreen) {
    ui.isFullscreen = !!isFullscreen;
  }

  function zoomByFactor(factor) {
    view.scale = clamp(view.scale * factor, view.minScale, view.maxScale);
  }

  function zoomAtPoint(payload) {
    const {
      factor,
      anchorX,
      anchorY,
      viewportWidth,
      viewportHeight,
      imageWidth,
      imageHeight,
    } = payload;

    if (!imageWidth || !imageHeight || !viewportWidth || !viewportHeight) return;

    const oldScale = view.scale;
    const nextScale = clamp(oldScale * factor, view.minScale, view.maxScale);
    if (Math.abs(nextScale - oldScale) < 0.0001) return;

    const baseScale = Math.min(viewportWidth / imageWidth, viewportHeight / imageHeight);

    const oldDrawW = imageWidth * baseScale * oldScale;
    const oldDrawH = imageHeight * baseScale * oldScale;
    const oldStartX = (viewportWidth - oldDrawW) / 2 + view.offsetX;
    const oldStartY = (viewportHeight - oldDrawH) / 2 + view.offsetY;

    const anchorCanvasX = oldStartX + anchorX * oldDrawW;
    const anchorCanvasY = oldStartY + anchorY * oldDrawH;

    const newDrawW = imageWidth * baseScale * nextScale;
    const newDrawH = imageHeight * baseScale * nextScale;

    view.offsetX = anchorCanvasX - (viewportWidth - newDrawW) / 2 - anchorX * newDrawW;
    view.offsetY = anchorCanvasY - (viewportHeight - newDrawH) / 2 - anchorY * newDrawH;
    view.scale = nextScale;
  }

  function dispose() {
    clearBitmaps();
  }

  return {
    urls,
    assets,
    view,
    crosshair,
    ui,
    ready,
    setUrls,
    refreshAssets,
    resetView,
    panBy,
    setCrosshair,
    setBlinkEnabled,
    toggleBlink,
    toggleBlinkPhase,
    setFullscreenState,
    zoomByFactor,
    zoomAtPoint,
    dispose,
  };
}

export function provideCompareWorkbenchStore(store) {
  provide(CompareWorkbenchStoreKey, store);
}

export function useCompareWorkbenchStore() {
  const store = inject(CompareWorkbenchStoreKey, null);
  if (!store) {
    throw new Error("CompareWorkbench store is not provided.");
  }
  return store;
}
