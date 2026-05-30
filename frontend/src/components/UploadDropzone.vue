<template>
  <section class="rounded-2xl border border-brand-100 bg-white/85 p-5 shadow-panel backdrop-blur">
    <header class="mb-4 flex items-center justify-between gap-2">
      <h2 class="font-title text-lg font-semibold text-brand-900">图片上传</h2>
      <span class="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">
        点击或拖拽
      </span>
    </header>

    <label
      class="relative flex min-h-48 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-6 text-center transition"
      :class="[
        isDragActive
          ? 'border-brand-500 bg-brand-50/70'
          : 'border-brand-200 bg-brand-50/30 hover:border-brand-400 hover:bg-brand-50/60',
      ]"
      @dragover.prevent="onDragOver"
      @dragleave.prevent="onDragLeave"
      @drop.prevent="onDrop"
    >
      <input
        ref="fileInputRef"
        class="hidden"
        type="file"
        accept="image/*"
        @change="onInputChange"
      />

      <div class="space-y-2">
        <p class="font-title text-xl font-semibold text-brand-800">将图片拖拽到这里</p>
        <p class="text-sm text-brand-700">或点击选择 JPG/PNG/WebP 图片</p>
      </div>

      <button
        type="button"
        class="mt-4 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-700"
        @click.prevent="openFilePicker"
      >
        选择图片
      </button>
    </label>

    <p v-if="errorMessage" class="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-600">
      {{ errorMessage }}
    </p>
  </section>
</template>

<script setup>
import { ref } from "vue";

const emit = defineEmits(["file-selected"]);

const isDragActive = ref(false);
const errorMessage = ref("");
const fileInputRef = ref(null);

function openFilePicker() {
  fileInputRef.value?.click();
}

function onDragOver() {
  isDragActive.value = true;
}

function onDragLeave() {
  isDragActive.value = false;
}

function onDrop(event) {
  isDragActive.value = false;
  const files = event.dataTransfer?.files;
  if (!files || files.length === 0) return;
  consumeFile(files[0]);
}

function onInputChange(event) {
  const file = event.target.files?.[0];
  if (!file) return;
  consumeFile(file);
  event.target.value = "";
}

function consumeFile(file) {
  if (!file.type.startsWith("image/")) {
    errorMessage.value = "文件格式不受支持，请上传图片文件。";
    return;
  }

  errorMessage.value = "";
  emit("file-selected", file);
}
</script>
