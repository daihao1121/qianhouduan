<template>
  <Transition name="toast-fade">
    <div
      v-if="show"
      class="fixed right-4 top-4 z-40 w-[min(92vw,22rem)] rounded-xl border border-rose-200 bg-white p-4 shadow-xl"
      role="alert"
      aria-live="assertive"
    >
      <div class="mb-2 flex items-start justify-between gap-3">
        <div>
          <p class="text-sm font-semibold text-rose-700">{{ title || "操作失败" }}</p>
          <p class="mt-1 text-sm text-slate-700">{{ message }}</p>
        </div>
        <button
          type="button"
          class="rounded-md border border-slate-200 px-2 py-1 text-xs text-slate-600 hover:bg-slate-100"
          @click="$emit('close')"
        >
          关闭
        </button>
      </div>

      <button
        type="button"
        class="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-rose-700"
        @click="$emit('view-detail')"
      >
        查看错误详情
      </button>
    </div>
  </Transition>
</template>

<script setup>
defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  title: {
    type: String,
    default: "",
  },
  message: {
    type: String,
    default: "",
  },
});

defineEmits(["close", "view-detail"]);
</script>

<style scoped>
.toast-fade-enter-active,
.toast-fade-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.toast-fade-enter-from,
.toast-fade-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
</style>
