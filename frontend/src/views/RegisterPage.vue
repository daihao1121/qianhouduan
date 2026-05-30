<template>
  <section class="mx-auto max-w-md rounded-3xl border border-brand-100 bg-white/90 p-6 shadow-sm sm:p-8">
    <div class="mb-6 text-center">
      <p class="text-xs uppercase tracking-wide text-brand-700">Image Forensics</p>
      <h1 class="mt-2 font-title text-2xl font-bold text-brand-900">用户注册</h1>
      <p class="mt-2 text-sm text-slate-600">创建账号后可返回登录页继续使用系统。</p>
    </div>

    <form class="space-y-4" @submit.prevent="onRegister">
      <label class="block">
        <span class="mb-1 block text-sm font-medium text-slate-700">用户名</span>
        <input
          v-model.trim="form.username"
          type="text"
          autocomplete="username"
          class="w-full rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm outline-none transition focus:border-brand-400"
          placeholder="请输入新用户名"
          required
        />
      </label>

      <label class="block">
        <span class="mb-1 block text-sm font-medium text-slate-700">密码</span>
        <input
          v-model="form.password"
          type="password"
          autocomplete="new-password"
          class="w-full rounded-xl border border-brand-100 bg-white px-3 py-2 text-sm outline-none transition focus:border-brand-400"
          placeholder="请输入新密码"
          required
        />
      </label>

      <p
        v-if="message"
        class="rounded-xl border px-3 py-2 text-sm"
        :class="registerOk ? 'border-emerald-200 bg-emerald-50 text-emerald-700' : 'border-rose-200 bg-rose-50 text-rose-700'"
      >
        {{ message }}
      </p>

      <button
        type="submit"
        class="w-full rounded-xl border border-brand-200 bg-white px-4 py-2.5 text-sm font-semibold text-brand-800 transition hover:bg-brand-50 disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="registering"
      >
        {{ registering ? "注册中..." : "注册" }}
      </button>

      <button
        type="button"
        class="w-full rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-800"
        @click="goLogin"
      >
        返回登录
      </button>
    </form>
  </section>
</template>

<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { registerApi } from "../api/auth";

const router = useRouter();

const form = reactive({
  username: "",
  password: "",
});

const registering = ref(false);
const message = ref("");
const registerOk = ref(false);

async function onRegister() {
  message.value = "";
  registerOk.value = false;
  registering.value = true;
  try {
    await registerApi(form.username, form.password);
    registerOk.value = true;
    message.value = "注册成功，请返回登录。";
    form.username = "";
    form.password = "";
  } catch (error) {
    const status = error?.response?.status;
    if (status === 409) {
      message.value = "用户名已存在，请更换后重试。";
    } else if (status === 422) {
      message.value = "用户名和密码不能为空。";
    } else {
      message.value = "注册失败，请稍后重试。";
    }
  } finally {
    registering.value = false;
  }
}

function goLogin() {
  router.push("/login");
}
</script>
