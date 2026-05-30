<template>
  <section class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-panel backdrop-blur">
    <header class="mb-3 flex items-center justify-between gap-3">
      <h2 class="font-title text-lg font-semibold text-brand-900">可解释性分析</h2>
      <span class="rounded-full bg-amber-100 px-3 py-1 text-xs font-medium text-amber-800">模型结论</span>
    </header>

    <div v-if="entries.length > 0" class="space-y-3">
      <div class="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3">
        <p class="text-xs font-medium uppercase tracking-wide text-amber-700">检测结论</p>
        <p class="mt-1 text-sm leading-6 text-amber-900">{{ friendlyConclusion }}</p>
      </div>

      <div
        v-for="item in entries"
        :key="item.key"
        class="rounded-lg border border-brand-100 bg-brand-50/60 px-3 py-2"
      >
        <p class="text-xs tracking-wide text-brand-700">{{ item.label }}</p>
        <p class="mt-1 text-sm text-slate-700">{{ item.value }}</p>
      </div>
    </div>

    <p v-else class="rounded-lg bg-slate-100 px-4 py-3 text-sm text-slate-600">
      暂无解释结果。请先执行一次检测。
    </p>
  </section>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  explanation: {
    type: [Object, String, null],
    default: null,
  },
});

const FIELD_LABELS = {
  summary: "结果摘要",
  forged_area_ratio: "伪造区域占比",
  estimated_source_regions: "估计来源数",
};

const HIDDEN_KEYS = new Set(["max_confidence", "mean_confidence"]);

function toNumber(value) {
  if (typeof value === "number") return value;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

function formatMetricValue(key, value) {
  if (key === "forged_area_ratio") {
    const n = toNumber(value);
    if (n === null) return String(value);
    return `${(n * 100).toFixed(2)}%`;
  }

  if (key === "estimated_source_regions") {
    const n = toNumber(value);
    if (n === null) return String(value);
    return `${Math.round(n)} 个`;
  }

  return typeof value === "string" ? value : JSON.stringify(value);
}

function getExplanationObject(raw) {
  if (!raw) return null;

  if (typeof raw === "string") {
    try {
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : { summary: raw };
    } catch {
      return { summary: raw };
    }
  }

  if (typeof raw === "object") return raw;
  return { summary: String(raw) };
}

const entries = computed(() => {
  const data = getExplanationObject(props.explanation);
  if (!data) return [];

  const mapped = Object.entries(data)
    .filter(([key]) => !HIDDEN_KEYS.has(key))
    .map(([key, value]) => ({
      key,
      label: FIELD_LABELS[key] || `扩展字段：${key}`,
      value: formatMetricValue(key, value),
    }));

  const extensionCount = mapped.filter((item) => item.label.startsWith("扩展字段：")).length;
  let extensionTrimmed = 0;

  return mapped.filter((item) => {
    if (!item.label.startsWith("扩展字段：")) {
      return true;
    }

    if (extensionCount - extensionTrimmed <= 3) {
      return false;
    }

    extensionTrimmed += 1;
    return true;
  });
});

const friendlyConclusion = computed(() => {
  const data = getExplanationObject(props.explanation);
  if (!data) return "模型尚未输出解释信息。";

  const ratio = toNumber(data.forged_area_ratio);
  const sources = toNumber(data.estimated_source_regions);

  const ratioText = ratio === null ? "未知" : `${(ratio * 100).toFixed(2)}%`;
  const sourceText = sources === null ? "未知" : `${Math.round(sources)} 个`;

  let riskLevel = "中等";
  if (ratio !== null && ratio < 0.05) riskLevel = "较低";
  if (ratio !== null && ratio >= 0.2) riskLevel = "较高";

  const summary = data.summary ? String(data.summary) : "已完成联合推理分析。";
  return `${summary} 当前判定伪造风险为${riskLevel}，疑似伪造区域约占整图 ${ratioText}，估计涉及 ${sourceText} 来源区域。`;
});
</script>
