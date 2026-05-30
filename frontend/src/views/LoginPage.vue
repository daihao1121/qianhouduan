<template>
  <section class="mx-auto max-w-md rounded-3xl border border-brand-100 bg-white/90 p-6 shadow-sm sm:p-8">
    <div class="mb-6 text-center">
      <p class="text-xs uppercase tracking-wide text-brand-700">Image Forensics</p>
      <h1 class="mt-2 font-title text-2xl font-bold text-brand-900">账号登录</h1>
      <p class="mt-2 text-sm text-slate-600">登录后按身份进入对应工作界面。</p>
    </div>

    <div
      v-if="noticeText"
      class="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-800"
    >
      {{ noticeText }}
    </div>

    <form class="space-y-4" @submit.prevent="onSubmit">
      <label class="block">
        <span class="mb-1 block text-sm font-medium text-slate-700">用户名</span>
        <input
          v-model.trim="form.username"
          type="text"
          autocomplete="username"
          class="w-full rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm outline-none transition focus:border-brand-400"
          placeholder="请输入用户名"
          required
        />
      </label>

      <label class="block">
        <span class="mb-1 block text-sm font-medium text-slate-700">密码</span>
        <input
          v-model="form.password"
          type="password"
          autocomplete="current-password"
          class="w-full rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm outline-none transition focus:border-brand-400"
          placeholder="请输入密码"
          required
        />
      </label>

      <p v-if="errorText" class="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
        {{ errorText }}
      </p>

      <button
        type="submit"
        class="w-full rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-800 disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="submitting"
      >
        {{ submitting ? "登录中..." : "登录" }}
      </button>
    </form>

    <div class="mt-5 rounded-2xl border border-brand-100 bg-brand-50/60 px-4 py-3 text-sm text-slate-700">
      <p>没有账号？先创建用户后再登录。</p>
      <button
        type="button"
        class="mt-3 w-full rounded-xl border border-brand-200 bg-white px-4 py-2 text-sm font-semibold text-brand-800 transition hover:bg-brand-50"
        @click="goRegister"
      >
        去注册
      </button>
    </div>
  </section>
</template>

<script setup>
import { computed, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { loginApi } from "../api/auth";
import { useAuthStore } from "../composables/useAuthStore";

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();

const form = reactive({
  username: "",
  password: "",
});

const submitting = ref(false);
const errorText = ref("");

const noticeText = computed(() => {
  return route.query.reason === "forbidden"
    ? "当前账号无权访问该页面，请联系管理员。"
    : authStore.state.notice;
});

async function onSubmit() {
  errorText.value = "";
  submitting.value = true;
  try {
    const data = await loginApi(form.username, form.password);
    authStore.setAuth(data.token, data.userInfo);
    authStore.setNotice("");

    const defaultPath = data?.userInfo?.role_code === "admin" || data?.userInfo?.role === "管理员"
      ? "/admin"
      : "/workflow/run";
    const redirectPath = typeof route.query.redirect === "string" && route.query.redirect
      ? route.query.redirect
      : defaultPath;
    await router.replace(redirectPath);
  } catch (error) {
    const status = error?.response?.status;
    if (status === 401) {
      errorText.value = "用户名或密码错误，请重试。";
    } else if (status === 403) {
      errorText.value = "该账号已被禁用，暂时无法登录。";
    } else {
      errorText.value = "登录失败，请稍后重试。";
    }
  } finally {
    submitting.value = false;
  }
}

function goRegister() {
  router.push("/register");
}
</script>
