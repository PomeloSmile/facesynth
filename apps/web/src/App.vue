<script setup lang="ts">
const pages = [
  { name: "工作台", purpose: "数据集概况、最近评测、阈值来源与复核待办" },
  { name: "比对验证", purpose: "两张图 → 分数、阈值位置、三态判定、质量标志" },
  { name: "识别", purpose: "探针图 → Top-K 候选、间隔、未知/灰区提示" },
  { name: "评测中心", purpose: "运行评测、ROC、分数分布、因子切片、导出" },
  { name: "误判样本", purpose: "FA/FR 筛选、并排对比、人工复核" },
  { name: "数据集", purpose: "清单版本、图片网格、校验与许可信息" },
  { name: "设置", purpose: "阈值、灰区、质量门限（修改写审计）" },
  { name: "记录", purpose: "比对、评测、复核、设置变更时间线" }
];
</script>

<template>
  <main class="shell">
    <header class="hero">
      <p class="eyebrow">课程实训 · 题目 07 · 阶段：骨架（v0.1.0）</p>
      <h1>FaceSynth</h1>
      <p class="lede">
        基于深度学习的人脸识别演示系统：用合成样本演示匹配与误判。
        当前仓库已完成身份隔离划分、阈值标定、灰区与聚类 bootstrap 的核心逻辑与 stub 管线；
        真实模型与以下页面在 M3 接入。
      </p>
      <p class="warning">
        本页面只是脚手架占位，不展示任何指标。stub 管线产物仅用于验证工程链路，不能当作人脸识别准确率。
      </p>
    </header>

    <section class="grid" aria-label="计划页面">
      <article v-for="page in pages" :key="page.name" class="card">
        <h2>{{ page.name }}</h2>
        <p>{{ page.purpose }}</p>
      </article>
    </section>

    <footer class="foot">
      核心代码与测试在 <code>apps/api</code>；命令见根目录 README。
    </footer>
  </main>
</template>

<style scoped>
.shell {
  max-width: 1080px;
  margin: 0 auto;
  padding: 48px 24px 64px;
  color: #1f2937;
  font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  line-height: 1.6;
}
.eyebrow {
  margin: 0 0 8px;
  color: #64748b;
  font-size: 13px;
}
h1 {
  margin: 0 0 12px;
  font-size: 34px;
  font-weight: 600;
  letter-spacing: 0.5px;
}
.lede {
  max-width: 760px;
  margin: 0 0 16px;
  font-size: 15px;
}
.warning {
  max-width: 760px;
  margin: 0 0 32px;
  padding: 10px 14px;
  border: 1px solid #f0d58c;
  border-radius: 8px;
  background: #fdf6e3;
  color: #7a5200;
  font-size: 13px;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 14px;
}
.card {
  padding: 16px 18px;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  background: #ffffff;
}
.card h2 {
  margin: 0 0 6px;
  font-size: 15px;
  font-weight: 600;
}
.card p {
  margin: 0;
  color: #475569;
  font-size: 13px;
}
.foot {
  margin-top: 28px;
  color: #64748b;
  font-size: 13px;
}
code {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
}
</style>
