import { computed, reactive } from "vue";

const TOKEN_KEY = "zong.auth.token";
const USER_KEY = "zong.auth.user";

function safeParseUser(raw) {
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

const state = reactive({
  token: localStorage.getItem(TOKEN_KEY) || "",
  userInfo: safeParseUser(localStorage.getItem(USER_KEY)),
  notice: "",
});

function setAuth(token, userInfo) {
  state.token = token || "";
  state.userInfo = userInfo || null;

  if (state.token) {
    localStorage.setItem(TOKEN_KEY, state.token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }

  if (state.userInfo) {
    localStorage.setItem(USER_KEY, JSON.stringify(state.userInfo));
  } else {
    localStorage.removeItem(USER_KEY);
  }
}

function clearAuth() {
  setAuth("", null);
}

function setNotice(message) {
  state.notice = message || "";
}

const isLoggedIn = computed(() => Boolean(state.token && state.userInfo));
const isAdmin = computed(() => {
  const roleCode = state.userInfo?.role_code;
  const roleLabel = state.userInfo?.role;
  return roleCode === "admin" || roleLabel === "管理员";
});

export function useAuthStore() {
  return {
    state,
    isLoggedIn,
    isAdmin,
    setAuth,
    clearAuth,
    setNotice,
  };
}
