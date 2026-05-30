<template>
  <section>
    <article class="rounded-xl border border-brand-100 bg-brand-50/60 px-4 py-3">
      <p class="text-xs tracking-wide text-brand-700">区域面积占比</p>
      <p class="mt-1 font-title text-xl font-semibold text-brand-900">{{ formatPercent(metrics.areaRatio) }}</p>
    </article>
  </section>
</template>

<script setup>
defineProps({
  metrics: {
    type: Object,
    default: () => ({
      areaRatio: 0,
    }),
  },
});

function formatPercent(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "--";
  return `${n.toFixed(2)}%`;
}
</script>
