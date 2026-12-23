<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import * as api from "./api";
import type { ErrorItem, ImageItem, ReviewRecord, RunSummary } from "./api";

type Tab = "overview" | "compare" | "gallery" | "reviews";
type Json = Record<string, any>;

const tabs: { key: Tab; label: string }[] = [
  { key: "overview", label: "评测总览" },
  { key: "compare", label: "比对与识别" },
  { key: "gallery", label: "误判画廊" },
  { key: "reviews", label: "复核记录" }
];

const runs = ref<RunSummary[]>([]);
const runId = ref("");
const detail = ref<{
  run: Json;
  metrics: Json;
  reviews: Json;
  has_identification: boolean;
  has_manifest: boolean;
} | null>(null);
const images = ref<ImageItem[]>([]);
const tab = ref<Tab>("overview");
const errorMessage = ref("");
const busy = ref(false);

const currentRun = computed(() => runs.value.find((run) => run.run_id === runId.value) ?? null);
const metrics = computed<Json>(() => detail.value?.metrics ?? {});
const testSection = computed<Json>(() => metrics.value.test ?? {});
const thresholds = computed<Json>(() => testSection.value.thresholds ?? {});
const slices = computed<Json>(() => metrics.value.slices ?? {});
const identification = computed<Json | null>(() => metrics.value.identification ?? null);
const isStub = computed(() => Boolean(metrics.value.stub ?? currentRun.value?.stub));

const sliceRows = computed(() => {
  const bySlice = (slices.value.by_slice ?? {}) as Record<string, Json>;
  return Object.entries(bySlice).map(([name, item]) => ({
    name,
    n: item.n_pairs ?? 0,
    frr: item.frr_at_tau ?? null,
    far: item.far_at_tau ?? null,
    review: item.review_rate ?? null,
    mean: item.mean_score ?? null
  }));
});

const groupRows = computed(() => {
  const rows: Json[] = [];
  for (const key of ["asian", "non_asian", "unspecified"]) {
    const block = slices.value[key] as Json | undefined;
    if (!block) continue;
    const genuine = block.genuine ?? {};
    const impostor = block.impostor ?? {};
    if (!genuine.n_pairs && !impostor.n_pairs) continue;
    rows.push({
      name: key,
      genuine: genuine.n_pairs ?? 0,
      frr: genuine.frr_at_tau ?? null,
      impostor: impostor.n_pairs ?? 0,
      far: impostor.far_at_tau ?? null,
      auc: block.auc ?? null,
      tar: block.tar_at_far_1pct?.tar ?? null
    });
  }
  return rows;
});

async function loadRuns() {
  const payload = await api.listRuns();
  runs.value = payload.runs;
  if (!runId.value && runs.value.length) {
    runId.value = runs.value[0].run_id;
  }
}

async function loadRun() {
  if (!runId.value) return;
  errorMessage.value = "";
  busy.value = true;
  try {
    const payload = await api.getRun(runId.value);
    detail.value = {
      run: payload.run,
      metrics: payload.metrics,
      reviews: payload.reviews,
      has_identification: payload.has_identification,
      has_manifest: payload.has_manifest
    };
    if (payload.has_manifest) {
      try {
        const list = await api.getImages(runId.value);
        images.value = list.images;
      } catch {
        images.value = [];
      }
    } else {
      images.value = [];
    }
    await Promise.all([loadGallery(), loadReviews()]);
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : String(error);
  } finally {
    busy.value = false;
  }
}

// ---- gallery ----
const galleryKind = ref<"FA" | "FR" | "REVIEW">("FA");
const galleryItems = ref<ErrorItem[]>([]);
const galleryTotal = ref(0);
async function loadGallery() {
  if (!runId.value) return;
  try {
    const payload = await api.getErrors(runId.value, galleryKind.value, 48);
    galleryItems.value = payload.items;
    galleryTotal.value = payload.total;
  } catch {
    galleryItems.value = [];
    galleryTotal.value = 0;
  }
}

// ---- reviews ----
const reviews = ref<ReviewRecord[]>([]);
const reviewSummary = ref<Json>({});
async function loadReviews() {
  if (!runId.value) return;
  try {
    const payload = await api.listReviews(runId.value);
    reviews.value = payload.reviews;
    reviewSummary.value = payload.summary;
  } catch {
    reviews.value = [];
    reviewSummary.value = {};
  }
}

const decisionLabels: Record<string, string> = {
  confirmed_error: "确认误判",
  false_alarm: "判为正常",
  inconclusive: "存疑待核"
};

async function reviewItem(item: ErrorItem, decision: string) {
  if (!runId.value) return;
  const note = window.prompt("复核备注（可选）", "");
  if (note === null) return;
  try {
    await api.submitReview({
      run_id: runId.value,
      pair_id: item.pair_id,
      decision,
      note,
      error_type: item.error_type
    });
    await loadReviews();
    await loadGallery();
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : String(error);
  }
}

// ---- compare ----
const compareA = ref("");
const compareB = ref("");
const verifyResult = ref<Json | null>(null);
const identifyProbe = ref("");
const identifyResult = ref<Json | null>(null);
const verifying = ref(false);

const selectedA = computed(() => images.value.find((item) => item.image_id === compareA.value) ?? null);
const selectedB = computed(() => images.value.find((item) => item.image_id === compareB.value) ?? null);

function swapPair() {
  const tmp = compareA.value;
  compareA.value = compareB.value;
  compareB.value = tmp;
}

function pickPair(list: ErrorItem) {
  compareA.value = list.image_a;
  compareB.value = list.image_b;
  verifyResult.value = null;
  tab.value = "compare";
}

async function runVerify() {
  if (!runId.value || !compareA.value || !compareB.value) return;
  verifying.value = true;
  errorMessage.value = "";
  try {
    verifyResult.value = await api.verify({
      run_id: runId.value,
      image_id_a: compareA.value,
      image_id_b: compareB.value
    });
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : String(error);
  } finally {
    verifying.value = false;
  }
}

async function runIdentify() {
  if (!runId.value || !identifyProbe.value) return;
  verifying.value = true;
  errorMessage.value = "";
  try {
    identifyResult.value = await api.identify({
      run_id: runId.value,
      image_id: identifyProbe.value,
      top_k: 5
    });
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : String(error);
  } finally {
    verifying.value = false;
  }
}

function pct(value: number | null | undefined, digits = 4): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  return Number(value).toFixed(digits);
}

function percent(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  return `${(Number(value) * 100).toFixed(2)}%`;
}

function decisionClass(decision: string | null | undefined): string {
  switch (decision) {
    case "ACCEPT":
    case "IDENTIFIED":
      return "ok";
    case "REJECT":
    case "UNKNOWN":
      return "bad";
    case "REVIEW":
    case "INCONCLUSIVE":
      return "warn";
    default:
      return "muted";
  }
}

function decisionText(decision: string | null | undefined): string {
  const map: Record<string, string> = {
    ACCEPT: "接受（同一人）",
    REJECT: "拒绝（不同人）",
    REVIEW: "灰区 · 转人工复核",
    REJECT_HARD: "硬失败（无法判定）",
    IDENTIFIED: "已识别",
    UNKNOWN: "未知 / 不在库中"
  };
  return map[String(decision ?? "")] ?? String(decision ?? "—");
}

const gaugeStyle = computed(() => {
  const score = Number(verifyResult.value?.score ?? 0);
  return { left: `${Math.max(0, Math.min(100, ((score + 1) / 2) * 100))}%` };
});
const tauStyle = computed(() => {
  const tau = Number(thresholds.value.tau ?? 0);
  return { left: `${Math.max(0, Math.min(100, ((tau + 1) / 2) * 100))}%` };
});
const tauLoStyle = computed(() => {
  const tauLo = Number(thresholds.value.tau_lo ?? 0);
  return { left: `${Math.max(0, Math.min(100, ((tauLo + 1) / 2) * 100))}%` };
});

function selectTab(next: Tab) {
  tab.value = next;
  if (next === "gallery") void loadGallery();
  if (next === "reviews") void loadReviews();
}

watch(galleryKind, () => void loadGallery());
watch(runId, () => void loadRun());

onMounted(async () => {
  const params = new URLSearchParams(window.location.search);
  const requested = params.get("tab");
  if (requested && tabs.some((item) => item.key === requested)) {
    tab.value = requested as Tab;
  }
  try {
    await loadRuns();
    const requestedRun = params.get("run");
    if (requestedRun && runs.value.some((run) => run.run_id === requestedRun)) {
      runId.value = requestedRun;
    }
    if (runId.value) await loadRun();
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : String(error);
  }
});
</script>

<template>
  <main class="shell">
    <header class="top">
      <div>
        <p class="eyebrow">FaceSynth · 基于深度学习的人脸识别演示（真实公开数据集优先 · 亚洲人脸切片 · 误判复核）</p>
        <h1>匹配与误判工作台</h1>
      </div>
      <label class="run-picker">
        <span>评测运行</span>
        <select v-model="runId">
          <option v-for="run in runs" :key="run.run_id" :value="run.run_id">
            {{ run.run_id }} · {{ run.dataset_id }} · {{ run.model_id }}
          </option>
        </select>
      </label>
    </header>

    <p v-if="errorMessage" class="banner error">{{ errorMessage }}</p>
    <p v-else-if="!runs.length" class="banner info">
      还没有评测运行。先执行 <code>python -m facesynth eval --manifest …</code>，再刷新页面。
    </p>
    <p v-if="isStub" class="banner warn">
      STUB 演示运行：仅验证工程链路，FAR/FRR 等数字不是人脸识别准确率，不能写入报告。
    </p>

    <nav class="tabs" aria-label="视图">
      <button
        v-for="item in tabs"
        :key="item.key"
        type="button"
        :class="{ active: tab === item.key }"
        @click="selectTab(item.key)"
      >
        {{ item.label }}
      </button>
      <span v-if="busy" class="busy">加载中…</span>
    </nav>

    <!-- 评测总览 -->
    <section v-if="tab === 'overview' && detail" class="panel">
      <div class="cards">
        <article class="card">
          <span class="k">阈值 τ / 灰区下界 τ−δ</span>
          <strong>{{ pct(thresholds.tau, 4) }} / {{ pct(thresholds.tau_lo, 4) }}</strong>
          <em>目标 FAR {{ percent(metrics.calibration?.target_far) }}</em>
        </article>
        <article class="card">
          <span class="k">测试 FAR @ τ</span>
          <strong>{{ percent(testSection.threshold_metrics?.far) }}</strong>
          <em>误接受 {{ metrics.error_summary?.false_accepts }} 对</em>
        </article>
        <article class="card">
          <span class="k">测试 FRR @ τ</span>
          <strong>{{ percent(testSection.threshold_metrics?.frr) }}</strong>
          <em>误拒绝 {{ metrics.error_summary?.false_rejects }} 对</em>
        </article>
        <article class="card">
          <span class="k">AUC / EER</span>
          <strong>{{ pct(testSection.auc, 4) }} / {{ pct(testSection.eer, 4) }}</strong>
          <em>TAR@FAR=1% {{ percent(testSection.tar_at_far?.['0.01']?.tar) }}</em>
        </article>
        <article class="card">
          <span class="k">灰区复核率</span>
          <strong>{{ percent(testSection.gray_zone?.review_rate) }}</strong>
          <em>复核 {{ testSection.gray_zone?.review_pairs }} 对 · 自动覆盖率 {{ percent(testSection.gray_zone?.auto_coverage) }}</em>
        </article>
        <article class="card">
          <span class="k">测试规模</span>
          <strong>{{ testSection.identities }} 身份</strong>
          <em>同人 {{ testSection.pairs?.genuine }} · 异人 {{ testSection.pairs?.impostor }} 对</em>
        </article>
      </div>

      <h2>民族切片（同一冻结阈值）</h2>
      <p class="hint">
        切片只按身份的民族标注分组，不重新选阈值。genuine_* 是同类身份的同人对，impostor_within_* 是同族异人对，
        impostor_cross_* 是跨族异人对（检查“跨族更像”的偏差）。
      </p>
      <table class="table">
        <thead>
          <tr><th>切片</th><th>对数</th><th>FRR@τ</th><th>FAR@τ</th><th>复核率</th><th>平均分</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in sliceRows" :key="row.name">
            <td><code>{{ row.name }}</code></td>
            <td>{{ row.n }}</td>
            <td>{{ percent(row.frr) }}</td>
            <td>{{ percent(row.far) }}</td>
            <td>{{ percent(row.review) }}</td>
            <td>{{ pct(row.mean, 4) }}</td>
          </tr>
        </tbody>
      </table>

      <table v-if="groupRows.length" class="table">
        <thead>
          <tr><th>分组</th><th>同人对</th><th>FRR</th><th>同族异人对</th><th>FAR</th><th>AUC</th><th>TAR@FAR=1%</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in groupRows" :key="row.name">
            <td><code>{{ row.name }}</code></td>
            <td>{{ row.genuine }}</td>
            <td>{{ percent(row.frr) }}</td>
            <td>{{ row.impostor }}</td>
            <td>{{ percent(row.far) }}</td>
            <td>{{ pct(row.auc, 4) }}</td>
            <td>{{ percent(row.tar) }}</td>
          </tr>
        </tbody>
      </table>

      <template v-if="identification">
        <h2>1:N 识别（开集）</h2>
        <div class="cards">
          <article class="card">
            <span class="k">Rank-1 / Rank-5</span>
            <strong>{{ percent(identification.metrics?.closed_set_rank1) }} / {{ percent(identification.metrics?.closed_set_rank5) }}</strong>
            <em>gallery {{ identification.gallery?.identities }} 身份</em>
          </article>
          <article class="card">
            <span class="k">已知探针识别率</span>
            <strong>{{ percent(identification.metrics?.known_identification_rate) }}</strong>
            <em>误识 {{ identification.counts?.known_identified_wrong }} · 复核 {{ identification.counts?.known_review }} · 未识别 {{ identification.counts?.known_not_identified }}</em>
          </article>
          <article class="card">
            <span class="k">未知探针误识率</span>
            <strong>{{ percent(identification.metrics?.unknown_false_identify_rate) }}</strong>
            <em>未知探针 {{ identification.probes?.unknown }} 张 · 复核 {{ identification.counts?.unknown_review }}</em>
          </article>
        </div>
      </template>

      <h2>运行信息</h2>
      <table class="table kv">
        <tbody>
          <tr><th>数据集</th><td>{{ metrics.dataset?.dataset_id }}（{{ metrics.dataset?.source?.name }}）</td></tr>
          <tr><th>模型</th><td>{{ metrics.model?.model_id }} · {{ metrics.model?.dim }} 维 · sha256 {{ (metrics.model?.model_sha256 ?? "—").slice(0, 16) }}</td></tr>
          <tr><th>标定集</th><td>{{ metrics.calibration?.n_identities }} 身份 · {{ metrics.calibration?.n_genuine_pairs }} 同人对 · {{ metrics.calibration?.n_impostor_pairs }} 异人对</td></tr>
          <tr><th>异人对抽样</th><td>{{ metrics.pair_protocol?.impostor_sampled ? `已抽样 ${metrics.pair_protocol?.test_impostor_used} / ${metrics.pair_protocol?.test_impostor_total}` : "全量" }}</td></tr>
          <tr><th>数据目录</th><td>{{ detail.run.data_root ?? "—" }}</td></tr>
        </tbody>
      </table>
    </section>

    <!-- 比对与识别 -->
    <section v-if="tab === 'compare'" class="panel">
      <p v-if="!images.length" class="banner info">该运行没有可用的 manifest 图片索引。</p>
      <template v-else>
        <h2>1:1 比对</h2>
        <div class="compare">
          <div class="slot">
            <select v-model="compareA" aria-label="图片 A">
              <option value="">选择图片 A…</option>
              <option v-for="item in images" :key="item.image_id" :value="item.image_id">
                {{ item.image_id }} · {{ item.split }} · {{ item.ethnicity }}
              </option>
            </select>
            <img v-if="selectedA" :src="selectedA.url" :alt="selectedA.image_id" />
            <small v-if="selectedA">{{ selectedA.identity }} · {{ selectedA.split }}</small>
          </div>
          <button class="ghost" type="button" @click="swapPair">⇄</button>
          <div class="slot">
            <select v-model="compareB" aria-label="图片 B">
              <option value="">选择图片 B…</option>
              <option v-for="item in images" :key="item.image_id" :value="item.image_id">
                {{ item.image_id }} · {{ item.split }} · {{ item.ethnicity }}
              </option>
            </select>
            <img v-if="selectedB" :src="selectedB.url" :alt="selectedB.image_id" />
            <small v-if="selectedB">{{ selectedB.identity }} · {{ selectedB.split }}</small>
          </div>
        </div>
        <button type="button" :disabled="!compareA || !compareB || verifying" @click="runVerify">
          {{ verifying ? "计算中…" : "开始比对" }}
        </button>

        <div v-if="verifyResult" class="result">
          <div class="result-head">
            <span class="badge" :class="decisionClass(verifyResult.decision)">{{ decisionText(verifyResult.decision) }}</span>
            <strong>score = {{ pct(verifyResult.score, 4) }}</strong>
            <span class="muted">τ = {{ pct(verifyResult.tau, 4) }} · τ−δ = {{ pct(verifyResult.tau_lo, 4) }}</span>
          </div>
          <div class="gauge">
            <div class="gauge-track"></div>
            <div class="gauge-lo" :style="tauLoStyle"></div>
            <div class="gauge-tau" :style="tauStyle"></div>
            <div class="gauge-dot" :style="gaugeStyle"></div>
          </div>
          <p class="hint">
            真值：{{ verifyResult.same_identity ? "同一身份" : "不同身份" }} ·
            原因码 {{ (verifyResult.reason_codes ?? []).join(", ") }} ·
            质量标志 {{ (verifyResult.quality_flags ?? []).join(", ") || "无" }}
          </p>
        </div>

        <h2>1:N 识别</h2>
        <div class="inline">
          <select v-model="identifyProbe" aria-label="探针图片">
            <option value="">选择探针图片…</option>
            <option v-for="item in images" :key="item.image_id" :value="item.image_id">
              {{ item.image_id }} · {{ item.split }} · {{ item.ethnicity }}
            </option>
          </select>
          <button type="button" :disabled="!identifyProbe || verifying" @click="runIdentify">识别</button>
        </div>
        <div v-if="identifyResult" class="result">
          <div class="result-head">
            <span class="badge" :class="decisionClass(identifyResult.decision)">{{ decisionText(identifyResult.decision) }}</span>
            <strong>top1 = {{ pct(identifyResult.top1, 4) }}</strong>
            <span class="muted">gap = {{ pct(identifyResult.gap, 4) }} · 真值 {{ identifyResult.true_identity }}</span>
          </div>
          <table class="table">
            <thead><tr><th>候选</th><th>相似度</th></tr></thead>
            <tbody>
              <tr v-for="item in identifyResult.candidates ?? []" :key="item.label">
                <td>{{ item.label }}</td>
                <td>{{ pct(item.score, 4) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
    </section>

    <!-- 误判画廊 -->
    <section v-if="tab === 'gallery'" class="panel">
      <div class="inline">
        <button type="button" :class="{ active: galleryKind === 'FA' }" @click="galleryKind = 'FA'">误接受 FA</button>
        <button type="button" :class="{ active: galleryKind === 'FR' }" @click="galleryKind = 'FR'">误拒绝 FR</button>
        <button type="button" :class="{ active: galleryKind === 'REVIEW' }" @click="galleryKind = 'REVIEW'">灰区复核</button>
        <span class="muted">共 {{ galleryTotal }} 对，显示前 {{ galleryItems.length }} 对</span>
      </div>
      <p v-if="!galleryItems.length" class="banner info">该类别下没有样本（或运行未生成误差清单）。</p>
      <div class="gallery">
        <article v-for="item in galleryItems" :key="item.pair_id" class="pair-card">
          <div class="pair-images">
            <img :src="item.image_a_url" :alt="item.image_a" />
            <img :src="item.image_b_url" :alt="item.image_b" />
          </div>
          <div class="pair-meta">
            <div class="pair-line">
              <code>{{ item.identity_a }}</code>
              <span>vs</span>
              <code>{{ item.identity_b }}</code>
            </div>
            <div class="pair-line">
              <strong>score {{ pct(item.score, 4) }}</strong>
              <span class="muted">margin {{ pct(item.margin_to_tau, 4) }}</span>
              <span class="chip">{{ item.slice }}</span>
            </div>
            <div class="pair-actions">
              <button type="button" class="ghost" @click="pickPair(item)">去比对</button>
              <button type="button" class="ghost" @click="reviewItem(item, 'confirmed_error')">确认误判</button>
              <button type="button" class="ghost" @click="reviewItem(item, 'false_alarm')">判为正常</button>
              <button type="button" class="ghost" @click="reviewItem(item, 'inconclusive')">存疑</button>
            </div>
            <p v-if="item.review" class="hint">
              已复核：{{ decisionLabels[item.review.decision] ?? item.review.decision }}{{ item.review.note ? ` · ${item.review.note}` : "" }}
            </p>
          </div>
        </article>
      </div>
    </section>

    <!-- 复核记录 -->
    <section v-if="tab === 'reviews'" class="panel">
      <div class="cards">
        <article class="card"><span class="k">复核总数</span><strong>{{ reviewSummary.total ?? 0 }}</strong></article>
        <article class="card"><span class="k">确认误判</span><strong>{{ reviewSummary.confirmed_error ?? 0 }}</strong></article>
        <article class="card"><span class="k">判为正常</span><strong>{{ reviewSummary.false_alarm ?? 0 }}</strong></article>
        <article class="card"><span class="k">存疑待核</span><strong>{{ reviewSummary.inconclusive ?? 0 }}</strong></article>
      </div>
      <p v-if="!reviews.length" class="banner info">还没有复核记录。到“误判画廊”里对样本给出结论后会自动出现在这里。</p>
      <table v-else class="table">
        <thead><tr><th>pair_id</th><th>类型</th><th>结论</th><th>备注</th><th>更新时间 (UTC)</th></tr></thead>
        <tbody>
          <tr v-for="item in reviews" :key="item.pair_id">
            <td><code>{{ item.pair_id }}</code></td>
            <td>{{ item.error_type || "—" }}</td>
            <td>{{ decisionLabels[item.decision] ?? item.decision }}</td>
            <td>{{ item.note || "—" }}</td>
            <td>{{ item.updated_at }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <footer class="foot">
      API 文档：<a href="/docs" target="_blank" rel="noreferrer">/docs</a> ·
      行号与阈值来自 <code>artifacts/runs/&lt;run_id&gt;/metrics.json</code> ·
      复核写入 <code>artifacts/facesynth.sqlite</code>
    </footer>
  </main>
</template>

<style>
:root {
  color-scheme: light;
}
body {
  margin: 0;
  background: #f4f6f8;
  color: #1f2933;
  font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  line-height: 1.55;
}
.shell {
  max-width: 1180px;
  margin: 0 auto;
  padding: 28px 20px 56px;
}
.top {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: flex-end;
  justify-content: space-between;
}
.eyebrow {
  margin: 0 0 4px;
  color: #5b6b7c;
  font-size: 13px;
}
h1 {
  margin: 0;
  font-size: 26px;
  font-weight: 650;
}
h2 {
  margin: 26px 0 8px;
  font-size: 17px;
  font-weight: 650;
}
.run-picker {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
  color: #5b6b7c;
}
select {
  max-width: 420px;
  padding: 7px 10px;
  border: 1px solid #cfd8e3;
  border-radius: 8px;
  background: #fff;
  font-size: 13px;
}
.banner {
  margin: 14px 0;
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 13px;
}
.banner.warn {
  background: #fdf3d8;
  border: 1px solid #f0d58c;
  color: #7a5200;
}
.banner.info {
  background: #e8f2f2;
  border: 1px solid #b9d6d6;
  color: #0d4a4a;
}
.banner.error {
  background: #fde8e8;
  border: 1px solid #f3b4b4;
  color: #8a1c1c;
}
.tabs {
  display: flex;
  gap: 8px;
  margin: 18px 0 12px;
  flex-wrap: wrap;
  align-items: center;
}
button {
  padding: 8px 14px;
  border: 1px solid #0f5c5c;
  border-radius: 8px;
  background: #0f5c5c;
  color: #fff;
  font-size: 13px;
  cursor: pointer;
}
button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
button.ghost {
  background: #fff;
  color: #0f5c5c;
  border-color: #b9d6d6;
  padding: 5px 10px;
}
.tabs button {
  background: #fff;
  color: #33404d;
  border-color: #cfd8e3;
}
.tabs button.active,
.inline button.active {
  background: #0f5c5c;
  color: #fff;
  border-color: #0f5c5c;
}
.busy {
  color: #5b6b7c;
  font-size: 12px;
}
.panel {
  background: #fff;
  border: 1px solid #dfe5ec;
  border-radius: 12px;
  padding: 18px 20px 22px;
}
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 12px;
}
.card {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  background: #fbfcfd;
}
.card .k {
  font-size: 12px;
  color: #5b6b7c;
}
.card strong {
  font-size: 19px;
  font-weight: 650;
}
.card em {
  font-style: normal;
  font-size: 12px;
  color: #5b6b7c;
}
.hint {
  margin: 6px 0 10px;
  color: #5b6b7c;
  font-size: 12.5px;
}
.table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  margin: 8px 0 4px;
}
.table th,
.table td {
  padding: 7px 10px;
  border-bottom: 1px solid #e6ebf1;
  text-align: left;
  vertical-align: top;
}
.table th {
  background: #f8fafb;
  font-weight: 600;
  color: #344250;
}
.table.kv th {
  width: 150px;
}
code {
  font-family: ui-monospace, Consolas, monospace;
  font-size: 12px;
  background: #eef2f6;
  padding: 1px 5px;
  border-radius: 4px;
  word-break: break-all;
}
.compare {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  gap: 12px;
  align-items: end;
  margin-bottom: 12px;
}
.slot {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}
.slot select {
  max-width: 100%;
}
.slot img {
  width: 100%;
  max-height: 260px;
  object-fit: contain;
  background: #eef2f6;
  border-radius: 8px;
}
.slot small {
  color: #5b6b7c;
  font-size: 12px;
}
.inline {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin: 10px 0;
}
.result {
  margin-top: 14px;
  padding: 14px;
  border: 1px solid #dfe5ec;
  border-radius: 10px;
  background: #fbfcfd;
}
.result-head {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-bottom: 10px;
}
.badge {
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 600;
}
.badge.ok {
  background: #e3f4ea;
  color: #17603a;
}
.badge.bad {
  background: #fde8e8;
  color: #8a1c1c;
}
.badge.warn {
  background: #fdf3d8;
  color: #7a5200;
}
.badge.muted {
  background: #eef2f6;
  color: #33404d;
}
.muted {
  color: #5b6b7c;
  font-size: 12.5px;
}
.gauge {
  position: relative;
  height: 34px;
  margin: 8px 0 4px;
}
.gauge-track {
  position: absolute;
  left: 0;
  right: 0;
  top: 14px;
  height: 6px;
  border-radius: 3px;
  background: linear-gradient(90deg, #e8b4b4, #f3e3b0 55%, #a8d8bd);
}
.gauge-tau,
.gauge-lo {
  position: absolute;
  top: 4px;
  width: 2px;
  height: 26px;
}
.gauge-tau {
  background: #0f5c5c;
}
.gauge-lo {
  background: #7a5200;
}
.gauge-dot {
  position: absolute;
  top: 8px;
  width: 14px;
  height: 14px;
  margin-left: -7px;
  border-radius: 50%;
  background: #1f2933;
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px #1f2933;
}
.gallery {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 14px;
  margin-top: 12px;
}
.pair-card {
  border: 1px solid #dfe5ec;
  border-radius: 10px;
  overflow: hidden;
  background: #fff;
}
.pair-images {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 2px;
  background: #eef2f6;
}
.pair-images img {
  width: 100%;
  height: 180px;
  object-fit: cover;
  display: block;
  background: #eef2f6;
}
.pair-meta {
  padding: 10px 12px 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.pair-line {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  font-size: 13px;
}
.pair-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.chip {
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 999px;
  background: #e8f2f2;
  color: #0d4a4a;
}
.foot {
  margin-top: 22px;
  color: #5b6b7c;
  font-size: 12px;
}
.foot a {
  color: #0b5f8a;
}
@media (max-width: 760px) {
  .compare {
    grid-template-columns: 1fr;
  }
}
</style>
