import { computed, inject, provide, reactive, ref } from "vue";

const ExperimentStoreKey = Symbol("ExperimentStore");
const TEMPLATE_STORAGE_KEY = "zong.experiment.templates.v1";
const RECORD_STORAGE_KEY = "zong.experiment.records.v1";
const MAX_RECORDS = 500;

/**
 * @typedef {"success" | "failed" | "canceled"} ExperimentStatus
 */

/**
 * @typedef {Object} ExperimentParams
 * @property {number} binaryThreshold
 * @property {string} postprocessMode
 * @property {number} postprocessKernel
 * @property {string} clusterType
 * @property {number} kmeansClusters
 * @property {number} dbscanEps
 * @property {number} dbscanMinSamples
 * @property {number} bgThreshold
 */

/**
 * @typedef {Object} ExperimentTemplate
 * @property {string} id
 * @property {string} name
 * @property {ExperimentParams} params
 * @property {string} createdAt
 * @property {string} updatedAt
 */

/**
 * @typedef {Object} ExperimentMetrics
 * @property {number} forgedAreaRatio
 * @property {number} confidence
 * @property {number} sourceRegions
 */

/**
 * @typedef {Object} ExperimentRecord
 * @property {string} id
 * @property {string} createdAt
 * @property {string} fileName
 * @property {ExperimentStatus} status
 * @property {number} durationMs
 * @property {ExperimentParams} params
 * @property {ExperimentMetrics} metrics
 * @property {string} summary
 * @property {string} errorMessage
 */

function nowIso() {
  return new Date().toISOString();
}

function createId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `exp-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function createDefaultParams() {
  return {
    binaryThreshold: 0.5,
    postprocessMode: "none",
    postprocessKernel: 3,
    clusterType: "kmeans",
    kmeansClusters: 3,
    dbscanEps: 0.2,
    dbscanMinSamples: 1,
    bgThreshold: 0,
  };
}

function cloneParams(params) {
  return {
    binaryThreshold: Number(params.binaryThreshold),
    postprocessMode: String(params.postprocessMode),
    postprocessKernel: Number(params.postprocessKernel),
    clusterType: String(params.clusterType),
    kmeansClusters: Number(params.kmeansClusters),
    dbscanEps: Number(params.dbscanEps),
    dbscanMinSamples: Number(params.dbscanMinSamples),
    bgThreshold: Number(params.bgThreshold),
  };
}

function parseStorageJson(key, fallback) {
  if (typeof window === "undefined") return fallback;

  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
}

function saveStorageJson(key, payload) {
  if (typeof window === "undefined") return;

  try {
    window.localStorage.setItem(key, JSON.stringify(payload));
  } catch {
    // ignore storage errors
  }
}

function toNumber(value) {
  const n = Number(value);
  return Number.isFinite(n) ? n : NaN;
}

export function createExperimentStore() {
  const form = reactive(createDefaultParams());
  const errors = reactive({
    binaryThreshold: "",
    postprocessMode: "",
    postprocessKernel: "",
    clusterType: "",
    kmeansClusters: "",
    dbscanEps: "",
    dbscanMinSamples: "",
    bgThreshold: "",
  });

  /** @type {import('vue').Ref<ExperimentTemplate[]>} */
  const templates = ref([]);
  /** @type {import('vue').Ref<ExperimentRecord[]>} */
  const records = ref([]);

  const templateName = ref("");
  const filterStatus = ref("all");
  const searchKeyword = ref("");
  const sortBy = ref("createdAt");
  const sortOrder = ref("desc");

  function resetErrors() {
    Object.keys(errors).forEach((key) => {
      errors[key] = "";
    });
  }

  /**
   * @param {ExperimentParams} params
   */
  function validateParams(params) {
    const nextErrors = {};

    const binaryThreshold = toNumber(params.binaryThreshold);
    if (!Number.isFinite(binaryThreshold) || binaryThreshold < 0.01 || binaryThreshold > 0.99) {
      nextErrors.binaryThreshold = "伪造判定线需在 0.01 到 0.99 之间。";
    }

    if (!["none", "open", "close"].includes(params.postprocessMode)) {
      nextErrors.postprocessMode = "后处理模式仅支持 none/open/close。";
    }

    const postprocessKernel = toNumber(params.postprocessKernel);
    if (!Number.isFinite(postprocessKernel) || postprocessKernel < 1 || postprocessKernel > 31) {
      nextErrors.postprocessKernel = "后处理核大小需在 1 到 31 之间。";
    } else if (Math.round(postprocessKernel) % 2 === 0) {
      nextErrors.postprocessKernel = "后处理核大小必须为奇数。";
    }

    if (!["kmeans", "dbscan"].includes(params.clusterType)) {
      nextErrors.clusterType = "聚类选项仅支持 kmeans/dbscan。";
    }

    if (params.clusterType === "kmeans") {
      const kmeansClusters = toNumber(params.kmeansClusters);
      if (!Number.isFinite(kmeansClusters) || kmeansClusters < 2 || kmeansClusters > 12) {
        nextErrors.kmeansClusters = "kmeans 聚类数需在 2 到 12 之间。";
      }
    }

    if (params.clusterType === "dbscan") {
      const dbscanEps = toNumber(params.dbscanEps);
      if (!Number.isFinite(dbscanEps) || dbscanEps < 0.01 || dbscanEps > 2) {
        nextErrors.dbscanEps = "dbscan 聚类邻近距离需在 0.01 到 2.0 之间。";
      }

      const dbscanMinSamples = toNumber(params.dbscanMinSamples);
      if (!Number.isFinite(dbscanMinSamples) || dbscanMinSamples < 1 || dbscanMinSamples > 32) {
        nextErrors.dbscanMinSamples = "dbscan min samples 需在 1 到 32 之间。";
      }
    }

    const bgThreshold = toNumber(params.bgThreshold);
    if (!Number.isFinite(bgThreshold) || bgThreshold < 0 || bgThreshold > 1) {
      nextErrors.bgThreshold = "背景过滤线需在 0 到 1 之间。";
    }

    return {
      valid: Object.keys(nextErrors).length === 0,
      errors: nextErrors,
    };
  }

  function validateCurrentParams() {
    const result = validateParams(cloneParams(form));
    resetErrors();

    Object.entries(result.errors).forEach(([key, value]) => {
      errors[key] = value;
    });

    return result;
  }

  function applyParams(params) {
    const normalized = cloneParams({
      ...createDefaultParams(),
      ...params,
    });

    form.binaryThreshold = clamp(normalized.binaryThreshold, 0.01, 0.99);
    form.postprocessMode = ["none", "open", "close"].includes(normalized.postprocessMode)
      ? normalized.postprocessMode
      : "none";

    let kernel = Math.round(normalized.postprocessKernel);
    kernel = Math.max(1, Math.min(31, kernel));
    if (kernel % 2 === 0) kernel += 1;
    form.postprocessKernel = kernel;

    form.clusterType = ["kmeans", "dbscan"].includes(normalized.clusterType)
      ? normalized.clusterType
      : "kmeans";

    form.kmeansClusters = Math.max(2, Math.min(12, Math.round(normalized.kmeansClusters)));
    form.dbscanEps = clamp(normalized.dbscanEps, 0.01, 2);
    form.dbscanMinSamples = Math.max(1, Math.min(32, Math.round(normalized.dbscanMinSamples)));
    form.bgThreshold = clamp(normalized.bgThreshold, 0, 1);

    validateCurrentParams();
  }

  function snapshotParams() {
    return cloneParams(form);
  }

  function toBackendParams(paramsSnapshot) {
    return {
      binary_threshold: paramsSnapshot.binaryThreshold,
      postprocess_mode: paramsSnapshot.postprocessMode,
      postprocess_kernel: paramsSnapshot.postprocessKernel,
      model_option: "integrated",
      cluster_type: paramsSnapshot.clusterType,
      kmeans_clusters: paramsSnapshot.kmeansClusters,
      dbscan_eps: paramsSnapshot.dbscanEps,
      dbscan_min_samples: paramsSnapshot.dbscanMinSamples,
      bg_threshold: paramsSnapshot.bgThreshold,
    };
  }

  function persistTemplates() {
    saveStorageJson(TEMPLATE_STORAGE_KEY, templates.value);
  }

  function persistRecords() {
    saveStorageJson(RECORD_STORAGE_KEY, records.value);
  }

  function saveTemplate() {
    const name = templateName.value.trim();
    if (!name) {
      return { ok: false, message: "请先填写模板名称。" };
    }

    const validation = validateCurrentParams();
    if (!validation.valid) {
      return { ok: false, message: "参数校验未通过，请先修正表单错误。" };
    }

    const now = nowIso();
    const existing = templates.value.find((item) => item.name === name);

    if (existing) {
      existing.params = snapshotParams();
      existing.updatedAt = now;
      persistTemplates();
      return { ok: true, message: `模板 ${name} 已更新。` };
    }

    templates.value.unshift({
      id: createId(),
      name,
      params: snapshotParams(),
      createdAt: now,
      updatedAt: now,
    });

    persistTemplates();
    return { ok: true, message: `模板 ${name} 已保存。` };
  }

  function loadTemplate(templateId) {
    const tpl = templates.value.find((item) => item.id === templateId);
    if (!tpl) return false;
    applyParams(tpl.params);
    return true;
  }

  function deleteTemplate(templateId) {
    const before = templates.value.length;
    templates.value = templates.value.filter((item) => item.id !== templateId);
    if (templates.value.length !== before) {
      persistTemplates();
    }
  }

  function getRecordById(recordId) {
    return records.value.find((item) => item.id === recordId) || null;
  }

  function deleteRecord(recordId) {
    const before = records.value.length;
    records.value = records.value.filter((item) => item.id !== recordId);
    if (records.value.length !== before) {
      persistRecords();
      return true;
    }
    return false;
  }

  /**
   * @param {Omit<ExperimentRecord, "id" | "createdAt">} payload
   */
  function addRecord(payload) {
    const record = {
      id: createId(),
      createdAt: nowIso(),
      ...payload,
    };

    records.value.unshift(record);
    if (records.value.length > MAX_RECORDS) {
      records.value.length = MAX_RECORDS;
    }

    persistRecords();
  }

  function exportRecordsJson() {
    const payload = {
      exportedAt: nowIso(),
      count: records.value.length,
      records: records.value,
    };

    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: "application/json;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "experiment-records.json";
    link.click();
    URL.revokeObjectURL(url);
  }

  function exportRecordsCsv() {
    const headers = [
      "created_at",
      "file_name",
      "status",
      "duration_ms",
      "binary_threshold",
      "postprocess_mode",
      "postprocess_kernel",
      "cluster_type",
      "kmeans_clusters",
      "dbscan_eps",
      "dbscan_min_samples",
      "bg_threshold",
      "forged_area_ratio",
      "confidence",
      "source_regions",
      "summary",
      "error_message",
    ];

    const escape = (value) => {
      const str = value == null ? "" : String(value);
      if (/[,\n"]/.test(str)) {
        return `"${str.replace(/"/g, '""')}"`;
      }
      return str;
    };

    const lines = [headers.join(",")];
    records.value.forEach((item) => {
      const row = [
        item.createdAt,
        item.fileName,
        item.status,
        item.durationMs,
        item.params.binaryThreshold,
        item.params.postprocessMode,
        item.params.postprocessKernel,
        item.params.clusterType,
        item.params.kmeansClusters,
        item.params.dbscanEps,
        item.params.dbscanMinSamples,
        item.params.bgThreshold,
        item.metrics.forgedAreaRatio,
        item.metrics.confidence,
        item.metrics.sourceRegions,
        item.summary,
        item.errorMessage,
      ].map(escape);

      lines.push(row.join(","));
    });

    const blob = new Blob([lines.join("\n")], {
      type: "text/csv;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "experiment-records.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  const filteredSortedRecords = computed(() => {
    const keyword = searchKeyword.value.trim().toLowerCase();

    const filtered = records.value.filter((item) => {
      if (filterStatus.value !== "all" && item.status !== filterStatus.value) {
        return false;
      }

      if (!keyword) return true;

      return (
        item.fileName.toLowerCase().includes(keyword) ||
        (item.summary || "").toLowerCase().includes(keyword) ||
        (item.errorMessage || "").toLowerCase().includes(keyword)
      );
    });

    const sorted = [...filtered].sort((a, b) => {
      let cmp = 0;

      if (sortBy.value === "createdAt") {
        cmp = new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
      } else if (sortBy.value === "durationMs") {
        cmp = a.durationMs - b.durationMs;
      } else if (sortBy.value === "forgedAreaRatio") {
        cmp = a.metrics.forgedAreaRatio - b.metrics.forgedAreaRatio;
      }

      return sortOrder.value === "asc" ? cmp : -cmp;
    });

    return sorted;
  });

  function loadPersisted() {
    const persistedTemplates = parseStorageJson(TEMPLATE_STORAGE_KEY, []);
    if (Array.isArray(persistedTemplates)) {
      templates.value = persistedTemplates.map((item) => ({
        id: String(item?.id || createId()),
        name: String(item?.name || "模板"),
        params: cloneParams({
          ...createDefaultParams(),
          ...(item?.params || {}),
        }),
        createdAt: String(item?.createdAt || nowIso()),
        updatedAt: String(item?.updatedAt || nowIso()),
      }));
    }

    const persistedRecords = parseStorageJson(RECORD_STORAGE_KEY, []);
    if (Array.isArray(persistedRecords)) {
      records.value = persistedRecords.map((item) => ({
        id: String(item?.id || createId()),
        createdAt: String(item?.createdAt || nowIso()),
        fileName: String(item?.fileName || "unknown"),
        status: ["success", "failed", "canceled"].includes(item?.status) ? item.status : "failed",
        durationMs: Number(item?.durationMs || 0),
        params: cloneParams({
          ...createDefaultParams(),
          ...(item?.params || {}),
        }),
        metrics: {
          forgedAreaRatio: Number(item?.metrics?.forgedAreaRatio || 0),
          confidence: Number(item?.metrics?.confidence || 0),
          sourceRegions: Number(item?.metrics?.sourceRegions || 0),
        },
        summary: String(item?.summary || ""),
        errorMessage: String(item?.errorMessage || ""),
      }));
    }
  }

  loadPersisted();
  validateCurrentParams();

  return {
    form,
    errors,
    templateName,
    templates,
    records,
    filterStatus,
    searchKeyword,
    sortBy,
    sortOrder,
    filteredSortedRecords,
    validateCurrentParams,
    snapshotParams,
    applyParams,
    toBackendParams,
    saveTemplate,
    loadTemplate,
    deleteTemplate,
    addRecord,
    deleteRecord,
    getRecordById,
    exportRecordsJson,
    exportRecordsCsv,
  };
}

export function provideExperimentStore(store) {
  provide(ExperimentStoreKey, store);
}

export function useExperimentStore() {
  const store = inject(ExperimentStoreKey, null);
  if (!store) {
    throw new Error("ExperimentStore is not provided.");
  }
  return store;
}
