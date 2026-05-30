<template>
  <section class="space-y-5">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="font-title text-2xl font-bold text-brand-900">用户检测历史</h1>
        <p class="mt-2 text-sm text-slate-600">
          用户：{{ userInfo ? userInfo.username : "-" }}
          <span v-if="userInfo">（角色：{{ userInfo.role }}）</span>
        </p>
      </div>
      <button
        type="button"
        class="rounded-lg border border-brand-200 bg-white px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-50"
        @click="goBack"
      >
        返回用户管理
      </button>
    </header>

    <p v-if="loading" class="text-sm text-slate-500">正在加载检测历史...</p>

    <p v-else-if="errorText" class="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2 text-sm text-rose-700">
      {{ errorText }}
    </p>

    <section
      v-else-if="!records.length"
      class="rounded-2xl border border-brand-100 bg-white/90 p-8 text-center text-sm text-slate-500 shadow-sm"
    >
      暂无检测记录
    </section>

    <section v-else class="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      <article
        v-for="record in records"
        :key="record.id"
        class="overflow-hidden rounded-2xl border border-brand-100 bg-white/90 shadow-sm"
      >
        <div class="aspect-[4/3] bg-slate-100">
          <img
            v-if="!imageLoadFailed[record.id]"
            :src="record.image_url"
            :alt="record.input_filename || `record-${record.id}`"
            class="h-full w-full object-cover"
            loading="lazy"
            @error="markImageFailed(record.id)"
          />
          <div
            v-else
            class="flex h-full w-full items-center justify-center px-3 text-center text-xs text-slate-500"
          >
            图片加载失败
          </div>
        </div>

        <div class="space-y-1 p-3">
          <p class="line-clamp-1 text-sm font-semibold text-brand-900">{{ record.input_filename || "未命名图片" }}</p>
          <p class="text-xs text-slate-600">检测时间：{{ formatTime(record.detected_at) }}</p>
          <a
            :href="record.image_url"
            target="_blank"
            rel="noopener"
            class="inline-block text-xs text-brand-700 hover:text-brand-900"
          >
            预览原图
          </a>
        </div>
      </article>
    </section>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { getUserHistoryApi } from "../api/admin";

const route = useRoute();
const router = useRouter();

const loading = ref(false);
const errorText = ref("");
const userInfo = ref(null);
const records = ref([]);
const imageLoadFailed = reactive({});

function formatTime(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString();
}

function markImageFailed(recordId) {
  imageLoadFailed[recordId] = true;
}

function goBack() {
  router.push("/admin");
}

async function loadHistory() {
  loading.value = true;
  errorText.value = "";
  try {
    const data = await getUserHistoryApi(route.params.userId);
    userInfo.value = data?.user || null;
    records.value = Array.isArray(data?.records) ? data.records : [];
    for (const record of records.value) {
      imageLoadFailed[record.id] = false;
    }
  } catch (error) {
    const status = error?.response?.status;
    const detail = error?.response?.data?.detail;
    if (status === 404) {
      errorText.value = typeof detail === "string" ? detail : "用户不存在。";
    } else if (status === 403) {
      errorText.value = "你没有权限访问该用户历史。";
    } else {
      errorText.value = "历史记录加载失败，请稍后重试。";
    }
  } finally {
    loading.value = false;
  }
}

onMounted(async () => {
  await loadHistory();
});
</script>
