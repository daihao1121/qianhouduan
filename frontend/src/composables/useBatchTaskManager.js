import { computed, reactive } from "vue";

import { detectForgery, toAbsoluteUrl } from "../api/detect";

const STORAGE_KEY = "zong.batch.task.manager.v1";
const MAX_HISTORY_SIZE = 300;

/**
 * @typedef {"waiting" | "processing" | "success" | "failed" | "canceled"} BatchTaskStatus
 */

/**
 * @typedef {Object} BatchTaskParams
 * @property {string} endpoint
 * @property {number} concurrency
 */

/**
 * @typedef {Object} BatchTaskResult
 * @property {string} originalUrl
 * @property {string} maskUrl
 * @property {string} overlayUrl
 * @property {Object | string | null} explanation
 */

/**
 * @typedef {Object} BatchTask
 * @property {string} id
 * @property {string} fileName
 * @property {number} fileSize
 * @property {string} fileType
 * @property {string} createdAt
 * @property {string} updatedAt
 * @property {string} startedAt
 * @property {string} endedAt
 * @property {number} durationMs
 * @property {BatchTaskStatus} status
 * @property {number} progress
 * @property {number} attempt
 * @property {BatchTaskParams} params
 * @property {BatchTaskResult | null} result
 * @property {string} resultSummary
 * @property {string} errorMessage
 */

/**
 * @typedef {Object} BatchTaskHistoryItem
 * @property {string} id
 * @property {string} taskId
 * @property {string} fileName
 * @property {BatchTaskStatus} status
 * @property {string} startedAt
 * @property {string} endedAt
 * @property {number} durationMs
 * @property {BatchTaskParams} params
 * @property {string} summary
 */

/**
 * @typedef {Object} BatchTaskManagerState
 * @property {BatchTask[]} tasks
 * @property {BatchTaskHistoryItem[]} history
 * @property {number} concurrency
 * @property {boolean} autoStart
 */

function nowIso() {
  return new Date().toISOString();
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function createTaskId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `task-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function formatDurationMs(startedAt, endedAt) {
  if (!startedAt || !endedAt) return 0;
  const start = new Date(startedAt).getTime();
  const end = new Date(endedAt).getTime();
  if (Number.isNaN(start) || Number.isNaN(end)) return 0;
  return Math.max(0, end - start);
}

function isCanceledError(error) {
  return (
    error?.code === "ERR_CANCELED" ||
    error?.name === "CanceledError" ||
    String(error?.message || "").toLowerCase().includes("canceled")
  );
}

function parseErrorMessage(error) {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string" && detail) return detail;
  if (detail) return JSON.stringify(detail);
  if (error?.message) return String(error.message);
  return "任务执行失败。";
}

function serializeTask(task) {
  return {
    id: task.id,
    fileName: task.fileName,
    fileSize: task.fileSize,
    fileType: task.fileType,
    createdAt: task.createdAt,
    updatedAt: task.updatedAt,
    startedAt: task.startedAt,
    endedAt: task.endedAt,
    durationMs: task.durationMs,
    status: task.status,
    progress: task.progress,
    attempt: task.attempt,
    params: task.params,
    result: task.result,
    resultSummary: task.resultSummary,
    errorMessage: task.errorMessage,
  };
}

function serializeState(state) {
  return {
    tasks: state.tasks.map(serializeTask),
    history: state.history,
    concurrency: state.concurrency,
    autoStart: state.autoStart,
  };
}

function parseSummaryFromData(data) {
  const explanation = data?.explanation;
  const forgedRatio = Number(explanation?.forged_area_ratio);
  const sourceCount = Number(explanation?.estimated_source_regions);

  const ratioText = Number.isFinite(forgedRatio) ? `${(forgedRatio * 100).toFixed(2)}%` : "--";
  const sourceText = Number.isFinite(sourceCount) ? `${Math.round(sourceCount)} 个` : "--";

  return `伪造区域占比 ${ratioText}，估计来源 ${sourceText}`;
}

function resolveTaskOriginalUrl(task, file) {
  const persisted = String(task?.result?.originalUrl || "");
  if (persisted) return persisted;
  if (!(file instanceof File)) return "";
  if (typeof URL === "undefined" || typeof URL.createObjectURL !== "function") return "";
  return URL.createObjectURL(file);
}

function escapeCsv(value) {
  const str = value == null ? "" : String(value);
  if (/[,\n"]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function useBatchTaskManager() {
  /** @type {BatchTaskManagerState} */
  const state = reactive({
    tasks: [],
    history: [],
    concurrency: 2,
    autoStart: true,
  });

  const fileByTaskId = new Map();
  const abortByTaskId = new Map();
  const progressPersistCheckpoint = new Map();

  let scheduleRequested = false;

  function persistState() {
    if (typeof window === "undefined") return;

    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(serializeState(state)));
    } catch {
      // Ignore storage failures (quota/private mode).
    }
  }

  function loadPersistedState() {
    if (typeof window === "undefined") return;

    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return;

      const parsed = JSON.parse(raw);
      const nextConcurrency = Number(parsed?.concurrency);
      if (Number.isFinite(nextConcurrency)) {
        state.concurrency = clamp(Math.round(nextConcurrency), 1, 6);
      }
      state.autoStart = parsed?.autoStart !== false;

      const now = nowIso();
      const tasks = Array.isArray(parsed?.tasks) ? parsed.tasks : [];
      state.tasks = tasks.map((item) => {
        /** @type {BatchTaskStatus} */
        let status = item?.status;
        if (status === "waiting" || status === "processing") {
          status = "canceled";
        }

        const baseTask = {
          id: String(item?.id || createTaskId()),
          fileName: String(item?.fileName || "unknown"),
          fileSize: Number(item?.fileSize || 0),
          fileType: String(item?.fileType || ""),
          createdAt: String(item?.createdAt || now),
          updatedAt: now,
          startedAt: String(item?.startedAt || ""),
          endedAt: String(item?.endedAt || ""),
          durationMs: Number(item?.durationMs || 0),
          status,
          progress: Number(item?.progress || 0),
          attempt: Number(item?.attempt || 0),
          params: {
            endpoint: String(item?.params?.endpoint || "/detect"),
            concurrency: Number(item?.params?.concurrency || state.concurrency),
          },
          result: item?.result || null,
          resultSummary: String(item?.resultSummary || ""),
          errorMessage: String(item?.errorMessage || ""),
        };

        if ((item?.status === "waiting" || item?.status === "processing") && !baseTask.errorMessage) {
          baseTask.errorMessage = "页面刷新后任务被中断，请重新上传该文件重试。";
        }

        return baseTask;
      });

      const history = Array.isArray(parsed?.history) ? parsed.history : [];
      state.history = history.map((item) => ({
        id: String(item?.id || createTaskId()),
        taskId: String(item?.taskId || ""),
        fileName: String(item?.fileName || "unknown"),
        status: item?.status || "failed",
        startedAt: String(item?.startedAt || now),
        endedAt: String(item?.endedAt || now),
        durationMs: Number(item?.durationMs || 0),
        params: {
          endpoint: String(item?.params?.endpoint || "/detect"),
          concurrency: Number(item?.params?.concurrency || state.concurrency),
        },
        summary: String(item?.summary || ""),
      }));
    } catch {
      // Ignore invalid persisted state.
    }
  }

  function getTaskById(taskId) {
    return state.tasks.find((item) => item.id === taskId) || null;
  }

  function getTaskFile(taskId) {
    return fileByTaskId.get(taskId) || null;
  }

  function appendHistory(task, status, summary) {
    const historyItem = {
      id: createTaskId(),
      taskId: task.id,
      fileName: task.fileName,
      status,
      startedAt: task.startedAt || task.createdAt,
      endedAt: task.endedAt || nowIso(),
      durationMs: task.durationMs,
      params: task.params,
      summary,
    };

    state.history.unshift(historyItem);
    if (state.history.length > MAX_HISTORY_SIZE) {
      state.history.length = MAX_HISTORY_SIZE;
    }
  }

  function markTaskUpdated(task) {
    task.updatedAt = nowIso();
  }

  function requestSchedule() {
    if (scheduleRequested) return;

    scheduleRequested = true;
    queueMicrotask(() => {
      scheduleRequested = false;
      tryScheduleNext();
    });
  }

  async function runTask(task) {
    const file = fileByTaskId.get(task.id);
    if (!file) {
      task.status = "failed";
      task.errorMessage = "任务文件已丢失，请重新上传后重试。";
      task.endedAt = nowIso();
      task.durationMs = formatDurationMs(task.startedAt || task.createdAt, task.endedAt);
      task.resultSummary = task.errorMessage;
      markTaskUpdated(task);
      appendHistory(task, "failed", task.errorMessage);
      persistState();
      return;
    }

    const controller = new AbortController();
    abortByTaskId.set(task.id, controller);

    task.status = "processing";
    task.startedAt = nowIso();
    task.endedAt = "";
    task.durationMs = 0;
    task.progress = 0;
    task.errorMessage = "";
    task.resultSummary = "";
    task.result = null;
    task.attempt += 1;
    task.params = {
      endpoint: "/detect",
      concurrency: state.concurrency,
    };
    markTaskUpdated(task);
    persistState();

    try {
      const data = await detectForgery(
        file,
        (event) => {
          if (!event?.total) return;
          const progress = Math.min(100, Math.round((event.loaded * 100) / event.total));
          task.progress = progress;
          markTaskUpdated(task);

          const lastPersist = progressPersistCheckpoint.get(task.id) || 0;
          if (progress === 100 || progress - lastPersist >= 20) {
            progressPersistCheckpoint.set(task.id, progress);
            persistState();
          }
        },
        { signal: controller.signal },
      );

      task.status = "success";
      task.progress = 100;
      task.endedAt = nowIso();
      task.durationMs = formatDurationMs(task.startedAt, task.endedAt);
      task.result = {
        originalUrl: resolveTaskOriginalUrl(task, file),
        maskUrl: toAbsoluteUrl(data?.mask_url),
        overlayUrl: toAbsoluteUrl(data?.highlight_url),
        explanation: data?.explanation || null,
      };
      task.resultSummary = parseSummaryFromData(data);
      task.errorMessage = "";
      markTaskUpdated(task);

      appendHistory(task, "success", task.resultSummary || "任务成功完成。");
    } catch (error) {
      task.endedAt = nowIso();
      task.durationMs = formatDurationMs(task.startedAt, task.endedAt);

      if (isCanceledError(error)) {
        task.status = "canceled";
        task.resultSummary = "任务已取消";
        task.errorMessage = "用户取消或页面中断。";
        appendHistory(task, "canceled", task.resultSummary);
      } else {
        const message = parseErrorMessage(error);
        task.status = "failed";
        task.errorMessage = message;
        task.resultSummary = message;
        appendHistory(task, "failed", message);
      }

      markTaskUpdated(task);
    } finally {
      abortByTaskId.delete(task.id);
      progressPersistCheckpoint.delete(task.id);
      persistState();
      requestSchedule();
    }
  }

  function tryScheduleNext() {
    const processingCount = state.tasks.filter((item) => item.status === "processing").length;
    const slots = Math.max(0, state.concurrency - processingCount);
    if (slots <= 0) return;

    const waiting = state.tasks.filter((item) => item.status === "waiting");
    if (!waiting.length) return;

    waiting.slice(0, slots).forEach((task) => {
      void runTask(task);
    });
  }

  function enqueueFiles(fileList) {
    const files = Array.from(fileList || []).filter((item) => item && item.type && item.type.startsWith("image/"));
    if (!files.length) return;

    const createdAt = nowIso();

    files.forEach((file) => {
      const id = createTaskId();
      /** @type {BatchTask} */
      const task = {
        id,
        fileName: file.name,
        fileSize: file.size,
        fileType: file.type,
        createdAt,
        updatedAt: createdAt,
        startedAt: "",
        endedAt: "",
        durationMs: 0,
        status: "waiting",
        progress: 0,
        attempt: 0,
        params: {
          endpoint: "/detect",
          concurrency: state.concurrency,
        },
        result: null,
        resultSummary: "等待调度",
        errorMessage: "",
      };

      fileByTaskId.set(id, file);
      state.tasks.unshift(task);
    });

    persistState();

    if (state.autoStart) {
      requestSchedule();
    }
  }

  function setConcurrency(value) {
    const next = clamp(Math.round(Number(value) || 1), 1, 6);
    if (next === state.concurrency) return;

    state.concurrency = next;
    persistState();
    requestSchedule();
  }

  function setAutoStart(enabled) {
    state.autoStart = !!enabled;
    persistState();
    if (state.autoStart) {
      requestSchedule();
    }
  }

  function startQueue() {
    requestSchedule();
  }

  function cancelTask(taskId) {
    const task = getTaskById(taskId);
    if (!task) return;

    if (task.status === "processing") {
      const controller = abortByTaskId.get(taskId);
      controller?.abort();
      return;
    }

    if (task.status === "waiting") {
      task.status = "canceled";
      task.progress = 0;
      task.startedAt = task.startedAt || nowIso();
      task.endedAt = nowIso();
      task.durationMs = formatDurationMs(task.startedAt, task.endedAt);
      task.resultSummary = "任务在排队阶段被取消";
      task.errorMessage = "用户取消。";
      markTaskUpdated(task);
      appendHistory(task, "canceled", task.resultSummary);
      persistState();
    }
  }

  function cancelAll() {
    state.tasks.forEach((task) => {
      if (task.status === "processing") {
        abortByTaskId.get(task.id)?.abort();
      } else if (task.status === "waiting") {
        task.status = "canceled";
        task.progress = 0;
        task.startedAt = task.startedAt || nowIso();
        task.endedAt = nowIso();
        task.durationMs = formatDurationMs(task.startedAt, task.endedAt);
        task.resultSummary = "任务在排队阶段被批量取消";
        task.errorMessage = "批量取消。";
        markTaskUpdated(task);
        appendHistory(task, "canceled", task.resultSummary);
      }
    });

    persistState();
  }

  function retryTask(taskId) {
    const task = getTaskById(taskId);
    if (!task) return;
    if (task.status === "processing") return;

    if (!fileByTaskId.has(task.id)) {
      task.errorMessage = "该任务来自历史持久化，原始文件不可用，请重新上传后再试。";
      task.resultSummary = task.errorMessage;
      markTaskUpdated(task);
      persistState();
      return;
    }

    task.status = "waiting";
    task.progress = 0;
    task.startedAt = "";
    task.endedAt = "";
    task.durationMs = 0;
    task.result = null;
    task.resultSummary = "等待重试调度";
    task.errorMessage = "";
    markTaskUpdated(task);

    persistState();
    requestSchedule();
  }

  function clearCompletedTasks() {
    state.tasks = state.tasks.filter((task) => task.status === "waiting" || task.status === "processing");
    persistState();
  }

  function clearHistory() {
    state.history = [];
    persistState();
  }

  function buildTasksCsv() {
    const headers = [
      "id",
      "file_name",
      "status",
      "attempt",
      "progress",
      "started_at",
      "ended_at",
      "duration_ms",
      "summary",
      "error",
      "mask_url",
      "overlay_url",
    ];

    const lines = [headers.join(",")];
    state.tasks.forEach((task) => {
      const row = [
        task.id,
        task.fileName,
        task.status,
        task.attempt,
        task.progress,
        task.startedAt,
        task.endedAt,
        task.durationMs,
        task.resultSummary,
        task.errorMessage,
        task.result?.maskUrl || "",
        task.result?.overlayUrl || "",
      ].map(escapeCsv);

      lines.push(row.join(","));
    });

    return lines.join("\n");
  }

  function triggerDownload(content, fileName, mimeType) {
    if (typeof window === "undefined") return;

    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    link.click();
    URL.revokeObjectURL(url);
  }

  function exportJson() {
    const payload = {
      exportedAt: nowIso(),
      concurrency: state.concurrency,
      tasks: state.tasks.map(serializeTask),
      history: state.history,
    };

    triggerDownload(JSON.stringify(payload, null, 2), "batch-tasks.json", "application/json;charset=utf-8");
  }

  function exportCsv() {
    const csv = buildTasksCsv();
    triggerDownload(csv, "batch-tasks.csv", "text/csv;charset=utf-8");
  }

  function dispose() {
    abortByTaskId.forEach((controller) => {
      controller.abort();
    });
    abortByTaskId.clear();
    progressPersistCheckpoint.clear();
  }

  loadPersistedState();

  const statusCount = computed(() => {
    return state.tasks.reduce(
      (acc, item) => {
        if (item.status === "waiting") acc.waiting += 1;
        if (item.status === "processing") acc.processing += 1;
        if (item.status === "success") acc.success += 1;
        if (item.status === "failed") acc.failed += 1;
        if (item.status === "canceled") acc.canceled += 1;
        return acc;
      },
      {
        waiting: 0,
        processing: 0,
        success: 0,
        failed: 0,
        canceled: 0,
      },
    );
  });

  const canStartQueue = computed(() => state.tasks.some((item) => item.status === "waiting"));
  const hasRunningTask = computed(() => state.tasks.some((item) => item.status === "processing"));
  const hasTasks = computed(() => state.tasks.length > 0);

  return {
    state,
    statusCount,
    canStartQueue,
    hasRunningTask,
    hasTasks,
    enqueueFiles,
    setConcurrency,
    setAutoStart,
    startQueue,
    cancelTask,
    cancelAll,
    retryTask,
    clearCompletedTasks,
    clearHistory,
    exportJson,
    exportCsv,
    getTaskFile,
    dispose,
  };
}
