<template>
  <main class="mx-auto min-h-screen w-full max-w-7xl px-1 pb-10 pt-1 sm:px-2 lg:px-3">
    <section class="mb-6 rounded-2xl border border-brand-100 bg-white/85 p-5 shadow-panel backdrop-blur">
      <h1 class="font-title text-2xl font-bold text-brand-900">批量任务页</h1>
      <p class="mt-2 text-sm text-slate-600">
        多图排队、并发调度、失败重试与批量导出集中在本页管理。
      </p>
    </section>

    <BatchTaskManager />
  </main>
</template>

<script setup>
import BatchTaskManager from "../components/BatchTaskManager.vue";
</script>
