<template>
  <section class="mx-auto w-full max-w-3xl rounded-2xl border border-rose-200 bg-white/90 p-6 shadow-panel backdrop-blur">
    <p class="text-xs uppercase tracking-wide text-rose-700">404</p>
    <h2 class="mt-2 font-title text-2xl font-bold text-rose-800">页面不存在</h2>
    <p class="mt-2 text-sm text-slate-700">请从左侧菜单返回可用页面，或回到检测运行台继续操作。</p>
    <RouterLink
      to="/workflow/run"
      class="mt-4 inline-flex rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-brand-700"
    >
      返回检测运行台
    </RouterLink>
  </section>
</template>

<script setup>
import { RouterLink } from "vue-router";
</script>
