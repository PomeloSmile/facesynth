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
  color-scheme: dark;
  --bg0: #0e1012;
  --bg1: #13161a;
  --panel: #181b20;
  --panel-2: #1d2126;
  --line: #2a2f35;
  --line-soft: #22262b;
  --ink: #e9ebee;
  --ink-2: #c3c9cf;
  --muted: #878f97;
  --orange: #f0a21c;
  --orange-2: #ffbd45;
  --blue: #5e9ed6;
  --red: #e2543d;
  --green: #74bf78;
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
  background:
    radial-gradient(1100px 520px at 12% -12%, rgba(240, 162, 28, 0.13), transparent 62%),
    radial-gradient(900px 460px at 100% 0%, rgba(94, 158, 214, 0.1), transparent 60%),
    var(--bg0);
  color: var(--ink);
  font-family: var(--sans);
  font-size: 13.5px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  min-height: 100vh;
}
a {
  color: var(--orange);
  text-decoration: none;
}
a:hover {
  text-decoration: underline;
}
code {
  font-family: var(--mono);
  font-size: 11.5px;
  background: #23282e;
  border: 1px solid #2e343b;
  color: #d9c08a;
  padding: 1px 5px;
  border-radius: 2px;
  word-break: break-all;
}

/* ---------------- top bar ---------------- */
.topbar {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  gap: 22px;
  height: 58px;
  padding: 0 22px;
  background: rgba(13, 15, 17, 0.92);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line);
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.03), 0 10px 30px rgba(0, 0, 0, 0.35);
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
  background: var(--orange);
  box-shadow: 0 0 10px rgba(240, 162, 28, 0.45);
}
.brand-mark i:nth-child(1) {
  height: 22px;
}
.brand-mark i:nth-child(2) {
  height: 16px;
  background: #e9ebee;
  box-shadow: none;
}
.brand-mark i:nth-child(3) {
  height: 11px;
  background: var(--blue);
  box-shadow: none;
}
.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}
.brand-text strong {
  font-family: var(--disp);
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 0.14em;
  color: #fff;
}
.brand-text span {
  font-size: 11px;
  color: var(--muted);
  letter-spacing: 0.04em;
}
.tabs {
  display: flex;
  align-items: stretch;
  gap: 4px;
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
  padding: 0 16px;
  height: 100%;
  border: none;
  border-radius: 0;
  background: transparent;
  color: #9aa2aa;
  font-family: var(--disp);
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.1em;
  white-space: nowrap;
  cursor: pointer;
  clip-path: none;
  transition: color 0.12s ease, background 0.12s ease;
}
.tab:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.045);
  color: var(--ink);
  filter: none;
}
.tab.active {
  color: #fff;
  background: rgba(255, 255, 255, 0.035);
}
.tab.active::after {
  content: "";
  position: absolute;
  left: 12px;
  right: 12px;
  bottom: 0;
  height: 3px;
  background: linear-gradient(90deg, var(--orange), var(--orange-2));
  box-shadow: 0 0 12px rgba(240, 162, 28, 0.65);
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
  font-family: var(--disp);
  font-size: 10px;
  letter-spacing: 0.2em;
  color: var(--muted);
}
.tag {
  font-family: var(--disp);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.14em;
  padding: 3px 8px;
  clip-path: polygon(5px 0, 100% 0, 100% calc(100% - 5px), calc(100% - 5px) 100%, 0 100%, 0 5px);
}
.tag-warn {
  background: var(--orange);
  color: #14161a;
}

/* ---------------- layout ---------------- */
.content {
  width: 100%;
  max-width: 1060px;
  margin: 0 auto;
  padding: 34px 28px 72px;
}
.page-head {
  margin-bottom: 16px;
}
.crumb {
  margin: 0 0 8px;
  font-family: var(--mono);
  font-size: 11.5px;
  letter-spacing: 0.06em;
  color: var(--muted);
}
.slash {
  color: var(--orange);
}
h1 {
  margin: 0 0 8px;
  font-family: var(--disp);
  font-size: 34px;
  font-weight: 700;
  letter-spacing: 0.04em;
  line-height: 1.15;
  color: #fff;
  text-shadow: 0 0 26px rgba(240, 162, 28, 0.14);
}
.lede {
  margin: 0;
  font-size: 13.5px;
  color: var(--muted);
  max-width: 760px;
}
h2 {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 32px 0 10px;
  font-family: var(--disp);
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 0.09em;
  color: #eef0f2;
}
h2::before {
  content: "";
  width: 4px;
  height: 15px;
  background: var(--orange);
  transform: skewX(-14deg);
  box-shadow: 0 0 10px rgba(240, 162, 28, 0.55);
}

/* ---------------- banners ---------------- */
.banner {
  margin: 12px 0;
  padding: 10px 14px;
  font-size: 12.5px;
  border: 1px solid transparent;
  border-left-width: 3px;
  border-radius: 2px;
  background: rgba(255, 255, 255, 0.03);
}
.banner.warn {
  background: rgba(240, 162, 28, 0.1);
  border-color: rgba(240, 162, 28, 0.35);
  border-left-color: var(--orange);
  color: #f2c279;
}
.banner.info {
  background: rgba(94, 158, 214, 0.09);
  border-color: rgba(94, 158, 214, 0.32);
  border-left-color: var(--blue);
  color: #a9cdea;
}
.banner.error {
  background: rgba(226, 84, 61, 0.11);
  border-color: rgba(226, 84, 61, 0.4);
  border-left-color: var(--red);
  color: #f0a091;
}
.busy {
  margin: 8px 0;
  font-family: var(--mono);
  font-size: 11.5px;
  letter-spacing: 0.1em;
  color: var(--orange);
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
  padding: 15px 15px 13px;
  background: linear-gradient(180deg, #1b1f24 0%, #15181c 100%);
  border: 1px solid var(--line);
  border-radius: 2px;
  transition: border-color 0.12s ease, transform 0.12s ease;
}
.card::before {
  content: "";
  position: absolute;
  left: 0;
  top: 0;
  width: 34px;
  height: 2px;
  background: var(--orange);
  box-shadow: 0 0 10px rgba(240, 162, 28, 0.5);
}
.card:hover {
  border-color: #3c434a;
}
.card .k {
  font-family: var(--disp);
  font-size: 10.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--muted);
}
.card strong {
  font-family: var(--disp);
  font-size: 22px;
  font-weight: 700;
  letter-spacing: 0.01em;
  color: #fff;
  font-variant-numeric: tabular-nums;
}
.card em {
  font-style: normal;
  font-size: 11.5px;
  color: #8d959d;
}
.hint {
  margin: 6px 0 10px;
  font-size: 12px;
  color: #818992;
}
.muted {
  color: var(--muted);
  font-size: 12px;
}
.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--line-soft);
  border-radius: 2px;
  background: rgba(17, 20, 23, 0.55);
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
  border-bottom: 1px solid #21252a;
}
.table th {
  font-family: var(--disp);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #9aa2aa;
  background: #191d21;
  border-bottom: 1px solid #2d3238;
  white-space: nowrap;
}
.table td {
  color: #cfd5da;
}
.table tbody tr:hover {
  background: rgba(240, 162, 28, 0.06);
}
.table.kv {
  border: 1px solid var(--line-soft);
  background: rgba(17, 20, 23, 0.55);
}
.table.kv th {
  width: 134px;
  background: transparent;
  text-transform: none;
  letter-spacing: 0.02em;
  font-size: 11.5px;
  color: var(--muted);
  border-bottom: 1px solid #21252a;
}
.table.kv td {
  color: var(--ink-2);
}

/* ---------------- controls ---------------- */
select {
  font-family: var(--sans);
  font-size: 12.5px;
  color: var(--ink);
  background: #15181c;
  border: 1px solid #343a41;
  border-radius: 2px;
  padding: 7px 9px;
  max-width: 100%;
  color-scheme: dark;
}
select:hover {
  border-color: #4a525a;
}
select:focus {
  outline: none;
  border-color: var(--orange);
  box-shadow: 0 0 0 2px rgba(240, 162, 28, 0.22);
}
button {
  font-family: var(--disp);
  font-size: 12.5px;
  font-weight: 700;
  letter-spacing: 0.08em;
  padding: 9px 18px;
  border: 1px solid #f6b743;
  border-radius: 0;
  background: linear-gradient(180deg, #f3ab2b 0%, #d98c12 100%);
  color: #14161a;
  cursor: pointer;
  clip-path: polygon(8px 0, 100% 0, 100% calc(100% - 8px), calc(100% - 8px) 100%, 0 100%, 0 8px);
  transition: filter 0.12s ease;
}
button:hover:not(:disabled) {
  filter: brightness(1.1);
}
button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  filter: none;
}
button.ghost {
  background: transparent;
  color: #cfd4d9;
  border: 1px solid #3a4047;
  font-weight: 600;
  font-size: 12px;
  letter-spacing: 0.05em;
  padding: 6px 11px;
  clip-path: polygon(6px 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%, 0 6px);
}
button.ghost:hover:not(:disabled) {
  background: rgba(240, 162, 28, 0.1);
  border-color: var(--orange);
  color: var(--orange-2);
  filter: none;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin: 4px 0 12px;
}
.chip-btn {
  background: transparent;
  color: #aab2ba;
  border: 1px solid #3a4047;
  border-radius: 0;
  padding: 6px 13px;
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.08em;
  clip-path: polygon(6px 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%, 0 6px);
}
.chip-btn:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.05);
  border-color: #59616a;
  color: var(--ink);
  filter: none;
}
.chip-btn.active {
  background: var(--orange);
  border-color: var(--orange);
  color: #14161a;
}
.chip {
  font-family: var(--mono);
  font-size: 10.5px;
  padding: 1px 7px;
  border-radius: 2px;
  background: #23282e;
  border: 1px solid #2e343b;
  color: #9aa2aa;
}

/* ---------------- compare ---------------- */
.composer {
  position: relative;
  background: linear-gradient(180deg, #171b1f 0%, #121518 100%);
  border: 1px solid #2c3137;
  border-radius: 2px;
  padding: 16px 16px 14px;
  margin-bottom: 6px;
}
.composer::before {
  content: "";
  position: absolute;
  inset: -1px;
  pointer-events: none;
  background:
    linear-gradient(var(--orange), var(--orange)) 0 0 / 16px 2px no-repeat,
    linear-gradient(var(--orange), var(--orange)) 0 0 / 2px 16px no-repeat,
    linear-gradient(var(--orange), var(--orange)) 100% 100% / 16px 2px no-repeat,
    linear-gradient(var(--orange), var(--orange)) 100% 100% / 2px 16px no-repeat;
  opacity: 0.8;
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
  font-family: var(--disp);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.16em;
  color: var(--orange);
}
.slot select {
  max-width: 100%;
}
.slot img {
  width: 100%;
  max-height: 240px;
  object-fit: contain;
  background: #0d0f11;
  border: 1px solid #2c3137;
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
  border-radius: 0;
  font-size: 15px;
  line-height: 1;
  clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%);
  background: #23282e;
  border-color: #3a4047;
  color: var(--orange);
}
.composer-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid #23282d;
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
  background: linear-gradient(180deg, #171b1f 0%, #131619 100%);
  border: 1px solid #2c3137;
  border-left: 3px solid var(--orange);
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
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: #fff;
  font-variant-numeric: tabular-nums;
}
.badge {
  padding: 3px 10px;
  font-family: var(--disp);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.1em;
  border: 1px solid transparent;
  border-radius: 2px;
  clip-path: polygon(6px 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%, 0 6px);
}
.badge.ok {
  background: rgba(116, 191, 120, 0.14);
  border-color: rgba(116, 191, 120, 0.5);
  color: #8fd693;
}
.badge.bad {
  background: rgba(226, 84, 61, 0.14);
  border-color: rgba(226, 84, 61, 0.5);
  color: #f08d7a;
}
.badge.warn {
  background: rgba(240, 162, 28, 0.14);
  border-color: rgba(240, 162, 28, 0.5);
  color: #f4bb62;
}
.badge.muted {
  background: rgba(255, 255, 255, 0.06);
  border-color: #3a4047;
  color: #c3c8cd;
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
  height: 6px;
  background: linear-gradient(90deg, #d9534f 0%, #f0a21c 55%, #79b36f 100%);
  opacity: 0.9;
}
.gauge-tau,
.gauge-lo {
  position: absolute;
  top: 4px;
  height: 26px;
}
.gauge-tau {
  width: 2px;
  background: #fff;
  box-shadow: 0 0 8px rgba(255, 255, 255, 0.6);
}
.gauge-lo {
  width: 2px;
  background: repeating-linear-gradient(180deg, #9aa0a8 0 3px, transparent 3px 6px);
}
.gauge-dot {
  position: absolute;
  top: 8px;
  width: 14px;
  height: 14px;
  margin-left: -7px;
  background: var(--orange);
  border: 2px solid #101211;
  box-shadow: 0 0 0 1px var(--orange), 0 0 12px rgba(240, 162, 28, 0.7);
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
  background: linear-gradient(180deg, #181b1f 0%, #14171a 100%);
  border: 1px solid var(--line);
  border-radius: 2px;
  overflow: hidden;
  transition: border-color 0.12s ease;
}
.pair-card:hover {
  border-color: #4a525a;
}
.pair-images {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1px;
  background: #0b0d0f;
}
.pair-images img {
  width: 100%;
  height: 176px;
  object-fit: cover;
  display: block;
  background: #0d0f11;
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
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: #fff;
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
  border-top: 1px solid var(--line-soft);
  color: #7b838b;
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
  .content {
    padding: 22px 16px 56px;
  }
  h1 {
    font-size: 27px;
  }
  .compare {
    grid-template-columns: 1fr;
  }
  .swap {
    justify-self: center;
  }
}
</style>
