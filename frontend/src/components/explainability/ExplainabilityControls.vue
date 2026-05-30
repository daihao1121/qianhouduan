<template>
  <section class="rounded-2xl border border-brand-100 bg-white/90 p-4 shadow-panel backdrop-blur">
    <header class="mb-3">
      <h3 class="font-title text-base font-semibold text-brand-900">可解释参数</h3>
    </header>

    <div class="grid gap-4 lg:grid-cols-2">
      <div>
        <div class="mb-2 flex items-center justify-between gap-2">
          <label for="threshold" class="text-sm font-medium text-slate-700">可疑区域判定线</label>
          <span class="rounded-md bg-brand-50 px-2 py-0.5 text-xs text-brand-700">{{ threshold }}</span>
        </div>
        <input
          id="threshold"
          :value="threshold"
          type="range"
          min="0"
          max="255"
          step="1"
          class="w-full accent-brand-600"
          @input="$emit('update:threshold', Number($event.target.value))"
        />
      </div>

      <div>
        <div class="mb-2 flex items-center justify-between gap-2">
          <label for="opacity" class="text-sm font-medium text-slate-700">热力图透明度</label>
          <span class="rounded-md bg-brand-50 px-2 py-0.5 text-xs text-brand-700">{{ heatmapOpacity }}%</span>
        </div>
        <input
          id="opacity"
          :value="heatmapOpacity"
          type="range"
          min="0"
          max="100"
          step="1"
          class="w-full accent-brand-600"
          @input="$emit('update:heatmap-opacity', Number($event.target.value))"
        />
      </div>
    </div>

    <div class="mt-4 flex flex-wrap gap-2">
      <button
        type="button"
        class="rounded-lg border px-3 py-1.5 text-xs font-medium transition"
        :class="layers.original ? 'border-brand-500 bg-brand-100 text-brand-800' : 'border-brand-100 bg-white text-slate-700 hover:border-brand-300'"
        @click="$emit('toggle-layer', 'original')"
      >
        原图
      </button>

      <button
        type="button"
        class="rounded-lg border px-3 py-1.5 text-xs font-medium transition"
        :class="layers.mask ? 'border-brand-500 bg-brand-100 text-brand-800' : 'border-brand-100 bg-white text-slate-700 hover:border-brand-300'"
        @click="$emit('toggle-layer', 'mask')"
      >
        掩码
      </button>

      <button
        type="button"
        class="rounded-lg border px-3 py-1.5 text-xs font-medium transition"
        :class="layers.heatmap ? 'border-brand-500 bg-brand-100 text-brand-800' : 'border-brand-100 bg-white text-slate-700 hover:border-brand-300'"
        @click="$emit('toggle-layer', 'heatmap')"
      >
        热力图
      </button>
    </div>
  </section>
</template>

<script setup>
defineProps({
  threshold: {
    type: Number,
    default: 128,
  },
  heatmapOpacity: {
    type: Number,
    default: 55,
  },
  layers: {
    type: Object,
    default: () => ({
      original: true,
      mask: true,
      heatmap: true,
    }),
  },
});

defineEmits(["update:threshold", "update:heatmap-opacity", "toggle-layer"]);
</script>
