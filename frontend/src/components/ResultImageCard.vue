<template>
  <article class="rounded-2xl border border-brand-100 bg-white/85 p-4 shadow-panel backdrop-blur">
    <h3 class="mb-3 font-title text-base font-semibold text-brand-900">{{ title }}</h3>

    <div class="overflow-hidden rounded-xl border border-brand-100 bg-slate-100/70">
      <img
        v-if="imageUrl"
        :src="imageUrl"
        :alt="title"
        class="h-72 w-full object-contain sm:h-80"
      />
      <div
        v-else
        class="flex h-72 w-full items-center justify-center px-4 text-center text-sm text-slate-500 sm:h-80"
      >
        {{ placeholder }}
      </div>
    </div>
  </article>
</template>

<script setup>
defineProps({
  title: {
    type: String,
    required: true,
  },
  imageUrl: {
    type: String,
    default: "",
  },
  placeholder: {
    type: String,
    default: "暂无图像。",
  },
});
</script>
