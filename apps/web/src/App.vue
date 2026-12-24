<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import * as api from "./api";
import type { ErrorItem, ImageItem, ReviewRecord, RunSummary } from "./api";

type Tab = "overview" | "compare" | "gallery" | "reviews";
type Json = Record<string, any>;

const tabs: { key: Tab; label: string; hint: string }[] = [
  {
    key: "overview",
    label: "评测总览",
    hint: "同一冻结阈值下的指标、民族切片与 1:N 开集识别。"
  },
  {
    key: "compare",
    label: "比对与识别",
    hint: "选两张图看分数落在接受、拒绝还是灰区；或把一张探针放进底库做 1:N。"
  },
  {
    key: "gallery",
    label: "误判画廊",
    hint: "逐对查看误接受 / 误拒绝 / 灰区样本，给出人工复核结论。"
  },
  {
    key: "reviews",
    label: "复核记录",
    hint: "已提交的复核结论与分布，写入本地 SQLite。"
  }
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

const tabMeta = computed(() => tabs.find((item) => item.key === tab.value) ?? tabs[0]);
const tabTitle = computed(() => tabMeta.value.label);
const tabHint = computed(() => tabMeta.value.hint);
const eyebrow = computed(() =>
  runId.value ? `EVAL RUN / ${runId.value}` : "FACESYNTH / WORKBENCH"
);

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
  <div class="app">
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
        <div class="brand-text">
          <strong>FACESYNTH</strong>
          <span>人脸识别评测 · 匹配与误判</span>
        </div>
      </div>

      <nav class="tabs" aria-label="视图">
        <button
          v-for="item in tabs"
          :key="item.key"
          type="button"
          class="tab"
          :class="{ active: tab === item.key }"
          @click="selectTab(item.key)"
        >
          {{ item.label }}
        </button>
      </nav>

      <div class="top-controls">
        <label class="run-picker">
          <span>RUN</span>
          <select v-model="runId" aria-label="评测运行">
            <option v-for="run in runs" :key="run.run_id" :value="run.run_id">
              {{ run.run_id }}
            </option>
          </select>
        </label>
        <span v-if="isStub" class="tag tag-warn">STUB</span>
      </div>
    </header>

    <main class="content">
      <div class="page-head">
        <p class="crumb"><span class="slash">//</span> {{ eyebrow }}</p>
        <h1>{{ tabTitle }}</h1>
        <p class="lede">{{ tabHint }}</p>
      </div>

      <p v-if="errorMessage" class="banner error">{{ errorMessage }}</p>
      <p v-else-if="!runs.length" class="banner info">
        还没有评测运行。先执行 <code>python -m facesynth eval --manifest …</code>，再刷新页面。
      </p>
      <p v-if="isStub" class="banner warn">
        STUB 演示运行：仅验证工程链路，FAR/FRR 等数字不是人脸识别准确率，不能写入报告。
      </p>
      <p v-if="busy" class="busy">LOADING…</p>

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
            <em>TAR@FAR=1% {{ percent(testSection.tar_at_far?.["0.01"]?.tar) }}</em>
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
        <div class="table-wrap">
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
        </div>

        <div v-if="groupRows.length" class="table-wrap">
          <table class="table">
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
        </div>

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
          <div class="composer">
            <div class="compare">
              <div class="slot">
                <label class="slot-label">SLOT A · 图片 A</label>
                <select v-model="compareA" aria-label="图片 A">
                  <option value="">选择图片 A…</option>
                  <option v-for="item in images" :key="item.image_id" :value="item.image_id">
                    {{ item.image_id }} · {{ item.split }} · {{ item.ethnicity }}
                  </option>
                </select>
                <img v-if="selectedA" :src="selectedA.url" :alt="selectedA.image_id" />
                <small v-if="selectedA">{{ selectedA.identity }} · {{ selectedA.split }}</small>
              </div>
              <button class="ghost swap" type="button" aria-label="交换 A 与 B" @click="swapPair">⇄</button>
              <div class="slot">
                <label class="slot-label">SLOT B · 图片 B</label>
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
            <div class="composer-actions">
              <button type="button" :disabled="!compareA || !compareB || verifying" @click="runVerify">
                {{ verifying ? "计算中…" : "开始比对" }}
              </button>
              <span class="muted">分数与 τ、τ−δ 比较后给出三态判定；灰区不自动接受。</span>
            </div>
          </div>

          <div v-if="verifyResult" class="result">
            <div class="result-head">
              <span class="badge" :class="decisionClass(verifyResult.decision)">{{ decisionText(verifyResult.decision) }}</span>
              <strong>SCORE {{ pct(verifyResult.score, 4) }}</strong>
              <span class="muted">τ = {{ pct(verifyResult.tau, 4) }} · τ−δ = {{ pct(verifyResult.tau_lo, 4) }}</span>
            </div>
            <div class="gauge">
              <div class="gauge-track"></div>
              <div class="gauge-lo" :style="tauLoStyle"></div>
              <div class="gauge-tau" :style="tauStyle"></div>
              <div class="gauge-dot" :style="gaugeStyle"></div>
            </div>
            <div class="gauge-scale">
              <span>−1</span>
              <span>τ−δ = {{ pct(verifyResult.tau_lo, 4) }}</span>
              <span>τ = {{ pct(verifyResult.tau, 4) }}</span>
              <span>+1</span>
            </div>
            <p class="hint">
              真值：{{ verifyResult.same_identity ? "同一身份" : "不同身份" }} ·
              原因码 {{ (verifyResult.reason_codes ?? []).join(", ") || "无" }} ·
              质量标志 {{ (verifyResult.quality_flags ?? []).join(", ") || "无" }}
            </p>
          </div>

          <h2>1:N 识别</h2>
          <div class="composer">
            <div class="inline">
              <select v-model="identifyProbe" aria-label="探针图片">
                <option value="">选择探针图片…</option>
                <option v-for="item in images" :key="item.image_id" :value="item.image_id">
                  {{ item.image_id }} · {{ item.split }} · {{ item.ethnicity }}
                </option>
              </select>
              <button type="button" :disabled="!identifyProbe || verifying" @click="runIdentify">识别</button>
            </div>
          </div>
          <div v-if="identifyResult" class="result">
            <div class="result-head">
              <span class="badge" :class="decisionClass(identifyResult.decision)">{{ decisionText(identifyResult.decision) }}</span>
              <strong>TOP1 {{ pct(identifyResult.top1, 4) }}</strong>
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
        <div class="chips">
          <button type="button" class="chip-btn" :class="{ active: galleryKind === 'FA' }" @click="galleryKind = 'FA'">误接受 FA</button>
          <button type="button" class="chip-btn" :class="{ active: galleryKind === 'FR' }" @click="galleryKind = 'FR'">误拒绝 FR</button>
          <button type="button" class="chip-btn" :class="{ active: galleryKind === 'REVIEW' }" @click="galleryKind = 'REVIEW'">灰区复核</button>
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
                <span class="muted">VS</span>
                <code>{{ item.identity_b }}</code>
              </div>
              <div class="pair-line">
                <strong>SCORE {{ pct(item.score, 4) }}</strong>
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
        行号与阈值来自 <code>artifacts/runs/&lt;run_id&gt;/metrics.json</code> · 复核写入
        <code>artifacts/facesynth.sqlite</code> · 接口文档 <a href="/docs" target="_blank" rel="noreferrer">/docs</a> ·
        服务状态 <a href="/health" target="_blank" rel="noreferrer">/health</a>
      </footer>
    </main>
  </div>
</template>

<style>
:root {
  color-scheme: light;
  --bg: #e9e9e6;
  --surface: #ffffff;
  --surface-2: #f6f6f3;
  --ink: #0c0c0c;
  --ink-2: #242424;
  --muted: #6a6a68;
  --line: #111111;
  --line-soft: #d9d9d5;
  --accent: #e4007f;
  --accent-ink: #b3005f;
  --ok: #0f7a3d;
  --bad: #d92b4b;
  --warn: #b06a00;
  --mono: "Consolas", "JetBrains Mono", ui-monospace, "SFMono-Regular", monospace;
  --disp: "Bahnschrift", "DIN Alternate", "Barlow Condensed", "Arial Narrow", "Microsoft YaHei",
    "PingFang SC", sans-serif;
  --sans: "Bahnschrift", "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif;
}
* {
  box-sizing: border-box;
}
html,
body {
  margin: 0;
  padding: 0;
}
body {
  padding-top: 4px;
  background-color: var(--bg);
  background-image:
    radial-gradient(1100px 480px at 0% 0%, rgba(255, 255, 255, 0.9), transparent 62%),
    radial-gradient(900px 460px at 100% 100%, rgba(228, 0, 127, 0.055), transparent 60%);
  color: var(--ink);
  font-family: var(--sans);
  font-size: 13.5px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  min-height: 100vh;
}
/* printing colour bar along the very top edge (cyan / magenta / yellow / black) */
body::before {
  content: "";
  position: fixed;
  left: 0;
  right: 0;
  top: 0;
  height: 4px;
  z-index: 100;
  background: repeating-linear-gradient(
    90deg,
    #00a8e8 0 18px,
    #e4007f 18px 36px,
    #ffcc00 36px 54px,
    #111111 54px 72px
  );
}
a {
  color: var(--ink);
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
}
a:hover {
  color: var(--accent-ink);
}
code {
  font-family: var(--mono);
  font-size: 11.5px;
  background: var(--surface-2);
  border: 1px solid var(--line);
  color: var(--ink);
  padding: 0 5px;
  border-radius: 2px;
  word-break: break-all;
}

/* ---------------- top bar ---------------- */
.topbar {
  position: sticky;
  top: 4px;
  z-index: 20;
  display: flex;
  align-items: center;
  gap: 22px;
  height: 58px;
  padding: 0 22px;
  background: rgba(255, 255, 255, 0.93);
  backdrop-filter: blur(10px);
  border-bottom: 2px solid var(--line);
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 0 0 auto;
}
.brand-mark {
  display: inline-flex;
  align-items: flex-end;
  gap: 3px;
  height: 22px;
  transform: skewX(-18deg);
}
.brand-mark i {
  display: block;
  width: 6px;
  background: var(--ink);
}
.brand-mark i:nth-child(1) {
  height: 22px;
}
.brand-mark i:nth-child(2) {
  height: 16px;
}
.brand-mark i:nth-child(3) {
  height: 11px;
  background: var(--accent);
}
.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}
.brand-text strong {
  font-family: var(--disp);
  font-size: 17px;
  font-weight: 800;
  letter-spacing: 0.16em;
  color: var(--ink);
}
.brand-text span {
  font-size: 11px;
  color: var(--muted);
  letter-spacing: 0.04em;
}
.tabs {
  display: flex;
  align-items: stretch;
  gap: 2px;
  height: 100%;
  flex: 1 1 auto;
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: none;
}
.tabs::-webkit-scrollbar {
  display: none;
}
.tab {
  position: relative;
  display: inline-flex;
  align-items: center;
  padding: 0 15px;
  height: 100%;
  border: none;
  border-radius: 0;
  background: transparent;
  color: #616160;
  font-family: var(--disp);
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.1em;
  white-space: nowrap;
  cursor: pointer;
  transition: color 0.12s ease, background 0.12s ease;
}
.tab:hover:not(:disabled) {
  background: rgba(12, 12, 12, 0.05);
  color: var(--ink);
}
.tab.active {
  color: var(--ink);
}
.tab.active::after {
  content: "";
  position: absolute;
  left: 11px;
  right: 11px;
  bottom: 0;
  height: 4px;
  background: var(--line);
}
.tab.active::before {
  content: "";
  position: absolute;
  left: 0;
  bottom: 0;
  width: 8px;
  height: 4px;
  background: var(--accent);
}
.top-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 0 0 auto;
}
.run-picker {
  display: flex;
  align-items: center;
  gap: 8px;
}
.run-picker span {
  font-family: var(--mono);
  font-size: 10px;
  letter-spacing: 0.2em;
  color: var(--muted);
}
.tag {
  font-family: var(--disp);
  font-size: 10.5px;
  font-weight: 800;
  letter-spacing: 0.14em;
  padding: 3px 8px;
  border-radius: 2px;
  border: 1px solid var(--line);
}
.tag-warn {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}

/* ---------------- layout ---------------- */
.content {
  width: 100%;
  max-width: 1060px;
  margin: 0 auto;
  padding: 34px 28px 72px;
}
.page-head {
  position: relative;
  margin-bottom: 16px;
  padding-right: 240px;
}
.page-head::after {
  content: "";
  position: absolute;
  right: 0;
  top: 4px;
  width: 216px;
  height: 52px;
  background: radial-gradient(var(--ink) 1.3px, transparent 1.5px) 0 0 / 8px 8px;
  opacity: 0.16;
  pointer-events: none;
}
.crumb {
  margin: 0 0 8px;
  font-family: var(--mono);
  font-size: 11.5px;
  letter-spacing: 0.06em;
  color: var(--muted);
}
.slash {
  color: var(--accent);
}
h1 {
  margin: 0 0 10px;
  font-family: var(--disp);
  font-size: 36px;
  font-weight: 800;
  letter-spacing: 0.02em;
  line-height: 1.12;
  color: var(--ink);
}
.lede {
  margin: 0;
  font-size: 13.5px;
  color: #555553;
  max-width: 720px;
}
h2 {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 32px 0 10px;
  font-family: var(--disp);
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 0.1em;
  color: var(--ink);
}
h2::before {
  content: "";
  width: 9px;
  height: 9px;
  background: var(--ink);
  box-shadow: 3px 3px 0 var(--accent);
}

/* ---------------- banners ---------------- */
.banner {
  margin: 12px 0;
  padding: 10px 14px;
  font-size: 12.5px;
  border: 1px solid var(--line);
  border-left-width: 5px;
  border-radius: 2px;
  background: var(--surface);
}
.banner.warn {
  background: #fff8e3;
  border-left-color: var(--ink);
  color: #5c4700;
}
.banner.info {
  background: var(--surface);
  border-left-color: var(--ink);
  color: #333331;
}
.banner.error {
  background: #ffeaf2;
  border-left-color: var(--accent);
  color: #8a0040;
}
.busy {
  margin: 8px 0;
  font-family: var(--mono);
  font-size: 11.5px;
  letter-spacing: 0.1em;
  color: var(--accent-ink);
}
.panel {
  margin-top: 8px;
}

/* ---------------- cards ---------------- */
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 10px;
}
.card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 17px 15px 13px;
  background: linear-gradient(135deg, #ffffff 0%, #f7f7f5 58%, #ececeb 100%);
  border: 1px solid var(--line);
  border-radius: 2px;
  overflow: hidden;
  transition: box-shadow 0.12s ease, transform 0.12s ease;
}
.card::before {
  content: "";
  position: absolute;
  left: 0;
  top: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, var(--ink) 0 72%, var(--accent) 72% 100%);
}
.card:hover {
  box-shadow: 4px 4px 0 rgba(12, 12, 12, 0.16);
  transform: translate(-1px, -1px);
}
.card .k {
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #6a6a68;
}
.card strong {
  font-family: var(--disp);
  font-size: 23px;
  font-weight: 800;
  letter-spacing: 0.01em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.card em {
  font-style: normal;
  font-size: 11.5px;
  color: #6a6a68;
}
.hint {
  margin: 6px 0 10px;
  font-size: 12px;
  color: #666664;
}
.muted {
  color: var(--muted);
  font-size: 12px;
}
.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--surface);
}

/* ---------------- tables ---------------- */
.table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.8px;
  margin: 8px 0;
  font-variant-numeric: tabular-nums;
}
.table-wrap .table {
  margin: 0;
}
.table th,
.table td {
  padding: 8px 11px;
  text-align: left;
  vertical-align: top;
  border-bottom: 1px solid #e4e4e0;
}
.table th {
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #ffffff;
  background: var(--ink);
  border-bottom: none;
  white-space: nowrap;
}
.table td {
  color: var(--ink-2);
}
.table tbody tr:hover {
  background: #f4f4f1;
}
.table.kv {
  border: 1px solid var(--line);
  background: var(--surface);
}
.table.kv th {
  width: 136px;
  background: transparent;
  color: #6a6a68;
  text-transform: none;
  letter-spacing: 0.02em;
  font-size: 11.5px;
  border-bottom: 1px solid #e4e4e0;
}
.table.kv td {
  color: var(--ink);
}

/* ---------------- controls ---------------- */
select {
  font-family: var(--sans);
  font-size: 12.5px;
  color: var(--ink);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 2px;
  padding: 7px 9px;
  max-width: 100%;
}
select:hover {
  background: #fafaf8;
}
select:focus {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
  border-color: var(--ink);
}
button {
  font-family: var(--disp);
  font-size: 12.5px;
  font-weight: 800;
  letter-spacing: 0.08em;
  padding: 9px 18px;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--ink);
  color: #ffffff;
  cursor: pointer;
  transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}
button:hover:not(:disabled) {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}
button:disabled {
  opacity: 0.32;
  cursor: not-allowed;
}
button.ghost {
  background: var(--surface);
  color: var(--ink);
  font-weight: 700;
  font-size: 12px;
  letter-spacing: 0.05em;
  padding: 6px 11px;
}
button.ghost:hover:not(:disabled) {
  background: var(--ink);
  border-color: var(--ink);
  color: #ffffff;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin: 4px 0 12px;
}
.chip-btn {
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--line);
  border-radius: 2px;
  padding: 6px 13px;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
}
.chip-btn:hover:not(:disabled) {
  background: #f0f0ed;
  border-color: var(--line);
  color: var(--ink);
}
.chip-btn.active {
  background: var(--ink);
  border-color: var(--ink);
  color: #ffffff;
}
.chip {
  font-family: var(--mono);
  font-size: 10.5px;
  padding: 1px 6px;
  border-radius: 2px;
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--ink);
}

/* ---------------- compare ---------------- */
.composer {
  position: relative;
  background: linear-gradient(180deg, #ffffff 0%, #fafaf8 100%);
  border: 1px solid var(--line);
  border-radius: 2px;
  padding: 18px 16px 14px;
  margin-bottom: 6px;
}
/* print crop marks in the corners */
.composer::before {
  content: "";
  position: absolute;
  inset: -1px;
  pointer-events: none;
  background:
    linear-gradient(var(--ink), var(--ink)) 0 0 / 14px 2px no-repeat,
    linear-gradient(var(--ink), var(--ink)) 0 0 / 2px 14px no-repeat,
    linear-gradient(var(--ink), var(--ink)) 100% 0 / 14px 2px no-repeat,
    linear-gradient(var(--ink), var(--ink)) 100% 0 / 2px 14px no-repeat,
    linear-gradient(var(--ink), var(--ink)) 0 100% / 14px 2px no-repeat,
    linear-gradient(var(--ink), var(--ink)) 0 100% / 2px 14px no-repeat,
    linear-gradient(var(--ink), var(--ink)) 100% 100% / 14px 2px no-repeat,
    linear-gradient(var(--ink), var(--ink)) 100% 100% / 2px 14px no-repeat;
}
.compare {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  gap: 12px;
  align-items: center;
}
.slot {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}
.slot-label {
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.14em;
  color: var(--ink);
}
.slot-label::before {
  content: "";
  display: inline-block;
  width: 6px;
  height: 6px;
  background: var(--accent);
  margin-right: 6px;
  vertical-align: 1px;
}
.slot select {
  max-width: 100%;
}
.slot img {
  width: 100%;
  max-height: 240px;
  object-fit: contain;
  background: #f1f1ef;
  border: 1px solid var(--line);
  border-radius: 2px;
}
.slot small {
  font-family: var(--mono);
  font-size: 11px;
  color: var(--muted);
}
.swap {
  align-self: center;
  width: 34px;
  height: 34px;
  padding: 0;
  border-radius: 2px;
  font-size: 15px;
  line-height: 1;
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--line);
}
.swap:hover:not(:disabled) {
  background: var(--ink);
  color: #ffffff;
}
.composer-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed #c9c9c5;
}
.inline {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.result {
  position: relative;
  margin-top: 14px;
  padding: 15px 16px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-left: 6px solid var(--ink);
  border-radius: 2px;
}
.result-head {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-bottom: 10px;
}
.result-head strong {
  font-family: var(--disp);
  font-size: 18px;
  font-weight: 800;
  letter-spacing: 0.03em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.badge {
  display: inline-block;
  padding: 3px 10px;
  font-family: var(--disp);
  font-size: 10.5px;
  font-weight: 800;
  letter-spacing: 0.1em;
  border: 1px solid var(--line);
  border-radius: 2px;
  transform: rotate(-1.2deg);
}
.badge.ok {
  background: var(--ink);
  color: #ffffff;
}
.badge.bad {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}
.badge.warn {
  background: #ffffff;
  color: var(--ink);
  box-shadow: 3px 3px 0 var(--ink);
}
.badge.muted {
  background: #eeeeeb;
  color: #3c3c3a;
}
.gauge {
  position: relative;
  height: 34px;
  margin: 8px 0 0;
}
.gauge-track {
  position: absolute;
  left: 0;
  right: 0;
  top: 14px;
  height: 8px;
  border: 1px solid var(--line);
  background: repeating-linear-gradient(90deg, #111111 0 1.5px, #ffffff 1.5px 6px);
}
.gauge-tau,
.gauge-lo {
  position: absolute;
  top: 4px;
  height: 28px;
}
.gauge-tau {
  width: 2px;
  background: var(--accent);
  box-shadow: 0 0 0 1px #ffffff;
}
.gauge-lo {
  width: 2px;
  background: repeating-linear-gradient(180deg, var(--ink) 0 3px, transparent 3px 6px);
}
.gauge-dot {
  position: absolute;
  top: 9px;
  width: 13px;
  height: 13px;
  margin-left: -6.5px;
  background: var(--ink);
  border: 2px solid #ffffff;
  box-shadow: 0 0 0 1px var(--ink);
  transform: rotate(45deg);
}
.gauge-scale {
  display: flex;
  justify-content: space-between;
  font-family: var(--mono);
  font-size: 10.5px;
  color: var(--muted);
  margin-top: 4px;
}

/* ---------------- gallery ---------------- */
.gallery {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
  gap: 14px;
  margin-top: 12px;
}
.pair-card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 2px;
  overflow: hidden;
  transition: box-shadow 0.12s ease, transform 0.12s ease;
}
.pair-card:hover {
  box-shadow: 5px 5px 0 var(--ink);
  transform: translate(-1px, -1px);
}
.pair-images {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 2px;
  background: var(--ink);
  border-bottom: 1px solid var(--line);
}
.pair-images img {
  width: 100%;
  height: 176px;
  object-fit: cover;
  display: block;
  background: #f1f1ef;
}
.pair-meta {
  padding: 11px 13px 13px;
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.pair-line {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  font-size: 12.8px;
}
.pair-line strong {
  font-family: var(--disp);
  font-size: 14.5px;
  font-weight: 800;
  letter-spacing: 0.03em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.pair-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.foot {
  margin-top: 34px;
  padding-top: 14px;
  border-top: 2px solid var(--line);
  color: #6a6a68;
  font-size: 11.5px;
}

@media (max-width: 900px) {
  .topbar {
    height: auto;
    flex-wrap: wrap;
    padding: 10px 14px;
    gap: 10px;
  }
  .tabs {
    order: 3;
    flex-basis: 100%;
    height: 42px;
  }
  .tab {
    padding: 0 12px;
  }
  .top-controls {
    margin-left: auto;
  }
  .page-head {
    padding-right: 0;
  }
  .page-head::after {
    display: none;
  }
  .content {
    padding: 22px 16px 56px;
  }
  h1 {
    font-size: 28px;
  }
  .compare {
    grid-template-columns: 1fr;
  }
  .swap {
    justify-self: center;
  }
}
</style>
