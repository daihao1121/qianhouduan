<template>
  <section class="space-y-5">
    <header>
      <h1 class="font-title text-2xl font-bold text-brand-900">管理功能</h1>
      <p class="mt-2 text-sm text-slate-600">管理用户状态与密码。操作失败时会显示明确原因。</p>
    </header>

    <p v-if="globalError" class="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2 text-sm text-rose-700">
      {{ globalError }}
    </p>

    <p v-if="successText" class="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm text-emerald-700">
      {{ successText }}
    </p>

    <section class="rounded-2xl border border-brand-100 bg-white/90 p-4 shadow-sm">
      <div class="mb-3 flex items-center justify-between">
        <h2 class="font-title text-lg font-semibold text-brand-900">用户管理</h2>
        <button
          type="button"
          class="rounded-lg border border-brand-200 bg-white px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-50"
          :disabled="loadingUsers"
          @click="loadUsers"
        >
          刷新
        </button>
      </div>

      <p v-if="loadingUsers" class="text-sm text-slate-500">正在加载用户列表...</p>
      <p v-else-if="!users.length" class="text-sm text-slate-500">暂无用户数据。</p>

      <div v-else class="space-y-3">
        <article
          v-for="user in users"
          :key="user.id"
          class="rounded-xl border border-brand-100 bg-brand-50/40 p-3"
        >
          <div class="flex items-start justify-between gap-3">
            <div>
              <p class="text-sm font-semibold text-brand-900">{{ user.username }}</p>
              <p class="mt-0.5 text-xs text-slate-600">
                ID: {{ user.id }} | 角色: {{ user.role }} | status: {{ user.status }}
              </p>
              <p class="mt-0.5 text-xs text-slate-600">密码: {{ user.password }}</p>
            </div>
            <span
              class="rounded-full px-2 py-0.5 text-xs font-medium"
              :class="user.status === 'active' ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'"
            >
              {{ user.status === "active" ? "已启用" : "已禁用" }}
            </span>
          </div>

          <div class="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              class="rounded-lg border border-brand-200 bg-white px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-50"
              @click="goUserHistory(user)"
            >
              查看检测历史
            </button>

            <button
              type="button"
              class="rounded-lg border border-brand-200 bg-white px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
              :disabled="Boolean(userLoading[user.id])"
              @click="toggleUserStatus(user)"
            >
              {{ user.status === "active" ? "禁用用户" : "启用用户" }}
            </button>

            <button
              type="button"
              class="rounded-lg border border-brand-200 bg-white px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
              :disabled="Boolean(userLoading[user.id])"
              @click="resetPassword(user)"
            >
              重置密码
            </button>

            <button
              type="button"
              class="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs text-rose-700 hover:bg-rose-100 disabled:cursor-not-allowed disabled:opacity-60"
              :disabled="Boolean(userLoading[user.id]) || cannotDeleteUser(user)"
              @click="deleteUser(user)"
            >
              删除
            </button>
          </div>
        </article>
      </div>
    </section>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";

import {
  deleteUserApi,
  listUsersApi,
  resetUserPasswordApi,
  updateUserStatusApi,
} from "../api/admin";
import { useAuthStore } from "../composables/useAuthStore";

const router = useRouter();
const authStore = useAuthStore();
const users = ref([]);

const loadingUsers = ref(false);

const userLoading = reactive({});

const globalError = ref("");
const successText = ref("");

const PROTECTED_ADMIN_USERNAMES = ["admin"];

function formatApiError(error, fallback) {
  const status = error?.response?.status;
  const detail = error?.response?.data?.detail;

  if (status === 401) return "登录已失效，请重新登录后再操作。";
  if (status === 403) return "你没有管理权限，无法执行该操作。";
  if (status === 404) return typeof detail === "string" ? detail : "目标记录不存在。";
  if (status === 400 || status === 422) return typeof detail === "string" ? detail : "请求参数不正确。";
  return typeof detail === "string" ? detail : fallback;
}

async function loadUsers() {
  loadingUsers.value = true;
  globalError.value = "";
  try {
    const data = await listUsersApi();
    users.value = Array.isArray(data?.users) ? data.users : [];
  } catch (error) {
    globalError.value = formatApiError(error, "加载用户列表失败，请稍后重试。");
  } finally {
    loadingUsers.value = false;
  }
}

async function toggleUserStatus(user) {
  userLoading[user.id] = true;
  globalError.value = "";
  successText.value = "";
  const nextStatus = user.status === "active" ? "disabled" : "active";

  try {
    await updateUserStatusApi(user.id, nextStatus);
    await loadUsers();
  } catch (error) {
    globalError.value = formatApiError(error, "更新用户状态失败。");
  } finally {
    userLoading[user.id] = false;
  }
}

async function resetPassword(user) {
  const nextPassword = window.prompt(`请输入 ${user.username} 的新密码`, "123456");
  if (nextPassword === null) return;

  userLoading[user.id] = true;
  globalError.value = "";
  successText.value = "";
  try {
    await resetUserPasswordApi(user.id, nextPassword);
    successText.value = `用户 ${user.username} 密码重置成功。`;
  } catch (error) {
    globalError.value = formatApiError(error, "重置密码失败。");
  } finally {
    userLoading[user.id] = false;
  }
}

function cannotDeleteUser(user) {
  const currentId = authStore.state.userInfo?.id;
  if (currentId && user.id === currentId) {
    return true;
  }

  if (user.role_code === "admin" && PROTECTED_ADMIN_USERNAMES.includes(user.username)) {
    return true;
  }

  return false;
}

async function deleteUser(user) {
  if (cannotDeleteUser(user)) {
    globalError.value = "该账号受保护，无法删除。";
    successText.value = "";
    return;
  }

  const confirmed = window.confirm("确认删除该用户吗？删除后不可恢复。");
  if (!confirmed) {
    return;
  }

  userLoading[user.id] = true;
  globalError.value = "";
  successText.value = "";
  try {
    await deleteUserApi(user.id);
    users.value = users.value.filter((item) => item.id !== user.id);
    successText.value = `用户 ${user.username} 删除成功。`;
  } catch (error) {
    globalError.value = formatApiError(error, "删除用户失败。");
  } finally {
    userLoading[user.id] = false;
  }
}

function goUserHistory(user) {
  router.push(`/admin/user-history/${user.id}`);
}

onMounted(async () => {
  await loadUsers();
});
</script>
