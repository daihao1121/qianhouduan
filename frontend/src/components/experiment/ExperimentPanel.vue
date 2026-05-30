<template>
  <section class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-panel backdrop-blur">
    <header class="mb-4 flex items-center justify-between gap-3">
      <div>
        <h2 class="font-title text-lg font-semibold text-brand-900">参数实验面板</h2>
        <p class="mt-1 text-sm text-slate-600">配置参数、管理模板并记录实验结果。</p>
      </div>
      <button
        type="button"
        class="rounded-lg px-3 py-1.5 text-xs font-semibold text-white transition"
        :class="props.runActive ? 'cursor-not-allowed bg-slate-400' : 'bg-brand-600 hover:bg-brand-700'"
        :disabled="props.runActive"
        @click="$emit('run-detect')"
      >
        {{ props.runActive ? "检测进行中..." : "用当前参数运行检测" }}
      </button>
    </header>

    <section v-if="props.runProgressVisible" class="mb-4 rounded-xl border border-brand-100 bg-brand-50/40 p-3">
      <div class="flex flex-wrap items-center gap-2">
        <span class="inline-flex rounded-full px-2 py-0.5 text-xs font-medium" :class="runStatusClass">
          {{ props.runStatusLabel }}
        </span>
        <span class="text-xs text-slate-700">完成情况：{{ runCompleted ? "已完成" : "进行中" }}</span>
      </div>
      <p class="mt-1 text-xs text-slate-600">
        {{ runProgressHint }}
      </p>
    </section>

    <div class="grid gap-4 lg:grid-cols-3">
      <label class="block">
        <span class="mb-1 block text-xs text-slate-700">伪造判定线(0.01-0.99)</span>
        <input
          v-model.number="store.form.binaryThreshold"
          type="number"
          min="0.01"
          max="0.99"
          step="0.01"
          class="w-full rounded-lg border border-brand-100 px-3 py-2 text-sm"
          @blur="store.validateCurrentParams()"
        />
        <p v-if="store.errors.binaryThreshold" class="mt-1 text-xs text-rose-600">{{ store.errors.binaryThreshold }}</p>
      </label>

      <label class="block">
        <span class="mb-1 block text-xs text-slate-700">背景过滤线(0-1)</span>
        <input
          v-model.number="store.form.bgThreshold"
          type="number"
          min="0"
          max="1"
          step="0.01"
          class="w-full rounded-lg border border-brand-100 px-3 py-2 text-sm"
          @blur="store.validateCurrentParams()"
        />
        <p v-if="store.errors.bgThreshold" class="mt-1 text-xs text-rose-600">{{ store.errors.bgThreshold }}</p>
      </label>

      <label class="block">
        <span class="mb-1 block text-xs text-slate-700">聚类选项</span>
        <select
          v-model="store.form.clusterType"
          class="w-full rounded-lg border border-brand-100 px-3 py-2 text-sm"
          @change="store.validateCurrentParams()"
        >
          <option value="kmeans">kmeans</option>
          <option value="dbscan">dbscan</option>
        </select>
        <p v-if="store.errors.clusterType" class="mt-1 text-xs text-rose-600">{{ store.errors.clusterType }}</p>
      </label>

      <label v-if="store.form.clusterType === 'kmeans'" class="block">
        <span class="mb-1 block text-xs text-slate-700">kmeans 聚类数</span>
        <input
          v-model.number="store.form.kmeansClusters"
          type="number"
          min="2"
          max="12"
          class="w-full rounded-lg border border-brand-100 px-3 py-2 text-sm"
          @blur="store.validateCurrentParams()"
        />
        <p v-if="store.errors.kmeansClusters" class="mt-1 text-xs text-rose-600">{{ store.errors.kmeansClusters }}</p>
      </label>

      <label v-if="store.form.clusterType === 'dbscan'" class="block">
        <span class="mb-1 block text-xs text-slate-700">dbscan 聚类邻近距离</span>
        <input
          v-model.number="store.form.dbscanEps"
          type="number"
          min="0.01"
          max="2"
          step="0.01"
          class="w-full rounded-lg border border-brand-100 px-3 py-2 text-sm"
          @blur="store.validateCurrentParams()"
        />
        <p v-if="store.errors.dbscanEps" class="mt-1 text-xs text-rose-600">{{ store.errors.dbscanEps }}</p>
      </label>

      <label v-if="store.form.clusterType === 'dbscan'" class="block">
        <span class="mb-1 block text-xs text-slate-700">dbscan min samples</span>
        <input
          v-model.number="store.form.dbscanMinSamples"
          type="number"
          min="1"
          max="32"
          class="w-full rounded-lg border border-brand-100 px-3 py-2 text-sm"
          @blur="store.validateCurrentParams()"
        />
        <p v-if="store.errors.dbscanMinSamples" class="mt-1 text-xs text-rose-600">{{ store.errors.dbscanMinSamples }}</p>
      </label>
    </div>

    <div class="mt-4 flex flex-wrap items-center gap-2">
      <button
        type="button"
        class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-300"
        @click="onValidate"
      >
        校验参数
      </button>
      <span class="text-xs" :class="validationHintClass">{{ validationHint }}</span>
    </div>

    <section class="mt-5 rounded-xl border border-brand-100 bg-brand-50/40 p-4">
      <header class="mb-2 flex flex-wrap items-center gap-2">
        <h3 class="font-title text-base font-semibold text-brand-900">参数模板</h3>
      </header>

      <div class="flex flex-wrap items-center gap-2">
        <input
          v-model="store.templateName.value"
          type="text"
          placeholder="输入模板名称"
          class="min-w-56 rounded-lg border border-brand-100 px-3 py-2 text-sm"
        />
        <button
          type="button"
          class="rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-brand-700"
          @click="onSaveTemplate"
        >
          保存模板
        </button>
        <span class="text-xs text-slate-600">{{ templateHint }}</span>
      </div>

      <ul v-if="store.templates.value.length > 0" class="mt-3 space-y-2">
        <li
          v-for="tpl in store.templates.value"
          :key="tpl.id"
          class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-brand-100 bg-white px-3 py-2"
        >
          <div>
            <p class="text-sm font-medium text-slate-800">{{ tpl.name }}</p>
            <p class="text-xs text-slate-500">更新时间：{{ formatTime(tpl.updatedAt) }}</p>
          </div>
          <div class="flex items-center gap-1">
            <button
              type="button"
              class="rounded-md border border-brand-100 bg-white px-2 py-1 text-xs text-slate-700 transition hover:border-brand-300"
              @click="store.loadTemplate(tpl.id)"
            >
              加载
            </button>
            <button
              type="button"
              class="rounded-md border border-rose-300 bg-rose-50 px-2 py-1 text-xs text-rose-700 transition hover:bg-rose-100"
              @click="store.deleteTemplate(tpl.id)"
            >
              删除
            </button>
          </div>
        </li>
      </ul>

      <div v-else class="mt-3 rounded-lg bg-white px-4 py-5 text-center text-sm text-slate-500">
        暂无模板，建议保存常用实验参数组合。
      </div>
    </section>

    <section class="mt-5 rounded-xl border border-brand-100 bg-white p-4">
      <header class="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 class="font-title text-base font-semibold text-brand-900">实验记录</h3>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-300"
            @click="store.exportRecordsCsv"
          >
            导出 CSV
          </button>
          <button
            type="button"
            class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-300"
            @click="store.exportRecordsJson"
          >
            导出 JSON
          </button>
        </div>
      </header>

      <div class="mb-3 grid gap-2 sm:grid-cols-4">
        <select v-model="store.filterStatus.value" class="rounded-lg border border-brand-100 px-3 py-2 text-sm">
          <option value="all">全部状态</option>
          <option value="success">成功</option>
          <option value="failed">失败</option>
          <option value="canceled">取消</option>
        </select>

        <select v-model="store.sortBy.value" class="rounded-lg border border-brand-100 px-3 py-2 text-sm">
          <option value="createdAt">按时间</option>
          <option value="durationMs">按耗时</option>
          <option value="forgedAreaRatio">按伪造占比</option>
        </select>

        <select v-model="store.sortOrder.value" class="rounded-lg border border-brand-100 px-3 py-2 text-sm">
          <option value="desc">降序</option>
          <option value="asc">升序</option>
        </select>

        <input
          v-model="store.searchKeyword.value"
          type="text"
          placeholder="搜索文件/摘要/错误"
          class="rounded-lg border border-brand-100 px-3 py-2 text-sm"
        />
      </div>

      <div class="overflow-hidden rounded-lg border border-brand-100">
        <table v-if="store.filteredSortedRecords.value.length > 0" class="min-w-full divide-y divide-brand-100 text-sm">
          <thead class="bg-brand-50/60 text-xs uppercase tracking-wide text-brand-700">
            <tr>
              <th class="px-3 py-2 text-left">时间</th>
              <th class="px-3 py-2 text-left">文件</th>
              <th class="px-3 py-2 text-left">状态</th>
              <th class="px-3 py-2 text-left">结果摘要</th>
              <th class="px-3 py-2 text-left">操作</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-brand-100 bg-white">
            <tr v-for="record in store.filteredSortedRecords.value" :key="record.id">
              <td class="px-3 py-2 align-top text-xs text-slate-700">{{ formatTime(record.createdAt) }}</td>
              <td class="px-3 py-2 align-top text-xs text-slate-700">{{ record.fileName }}</td>
              <td class="px-3 py-2 align-top text-xs">
                <span class="inline-flex rounded-full px-2 py-0.5 font-medium" :class="statusClass(record.status)">
                  {{ statusLabel(record.status) }}
                </span>
              </td>
              <td class="px-3 py-2 align-top text-xs text-slate-700">
                {{ record.summary || record.errorMessage || "--" }}
              </td>
              <td class="px-3 py-2 align-top">
                <div class="flex flex-wrap gap-1">
                  <button
                    type="button"
                    class="rounded-md border border-brand-100 bg-white px-2 py-1 text-xs text-slate-700 transition hover:border-brand-300"
                    @click="store.applyParams(record.params)"
                  >
                    回填参数
                  </button>
                  <button
                    type="button"
                    class="rounded-md border border-rose-300 bg-rose-50 px-2 py-1 text-xs text-rose-700 transition hover:bg-rose-100"
                    @click="store.deleteRecord(record.id)"
                  >
                    删除
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>

        <div v-else class="flex min-h-28 items-center justify-center bg-slate-50 px-4 text-sm text-slate-500">
          暂无实验记录。完成一次检测后会自动记录“参数-结果”。
        </div>
      </div>
    </section>
  </section>
</template>

<script setup>
import { computed, ref } from "vue";

import { useExperimentStore } from "../../composables/useExperimentStore";

const props = defineProps({
  runActive: {
    type: Boolean,
    default: false,
  },
  runProgressVisible: {
    type: Boolean,
    default: false,
  },
  runStatus: {
    type: String,
    default: "idle",
  },
  runStatusLabel: {
    type: String,
    default: "待开始",
  },
});

defineEmits(["run-detect"]);

const store = useExperimentStore();
const validationHint = ref("参数尚未校验");
const templateHint = ref("可覆盖保存同名模板");

const validationHintClass = computed(() => {
  if (validationHint.value.includes("通过")) return "text-emerald-700";
  if (validationHint.value.includes("失败")) return "text-rose-700";
  return "text-slate-600";
});

const runCompleted = computed(() => ["success", "fail", "cancel"].includes(props.runStatus));

const runStatusClass = computed(() => {
  if (props.runStatus === "success") return "bg-emerald-100 text-emerald-800";
  if (props.runStatus === "fail") return "bg-rose-100 text-rose-800";
  if (props.runStatus === "cancel") return "bg-slate-200 text-slate-700";
  if (props.runStatus === "running") return "bg-amber-100 text-amber-800";
  return "bg-brand-50 text-brand-700";
});

const runProgressHint = computed(() => {
  if (props.runStatus === "running") {
    return "检测流程正在执行中，请稍候。";
  }
  if (props.runStatus === "success") {
    return "本次参数实验已完成，可在结果与解释页查看详情。";
  }
  if (props.runStatus === "fail") {
    return "本次参数实验执行失败，请检查错误信息后重试。";
  }
  if (props.runStatus === "cancel") {
    return "本次参数实验已取消。";
  }
  return "点击“用当前参数运行检测”后将显示运行状态。";
});

function onValidate() {
  const result = store.validateCurrentParams();
  validationHint.value = result.valid ? "参数校验通过" : "参数校验失败，请修正红色提示项";
}

function onSaveTemplate() {
  const result = store.saveTemplate();
  templateHint.value = result.message;
}

function formatTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "--";
  return date.toLocaleString("zh-CN", { hour12: false });
}

function statusLabel(status) {
  if (status === "success") return "成功";
  if (status === "failed") return "失败";
  if (status === "canceled") return "取消";
  return status;
}

function statusClass(status) {
  if (status === "success") return "bg-emerald-100 text-emerald-800";
  if (status === "failed") return "bg-rose-100 text-rose-800";
  if (status === "canceled") return "bg-slate-100 text-slate-700";
  return "bg-slate-100 text-slate-700";
}
</script>
