(function () {
  "use strict";
  const D = window.REPORT_DATA;
  const M = D.meta;

  /* ---------- 数据派生 ---------- */
  const byProject = M.projects.map((p) => ({ name: p, value: M.proj_cnt[p] || 0 }));
  const statusColors = { 1: "#ff9d5c", 2: "#ffcf6b", 3: "#4db8ff", 4: "#43d6a0" };
  const statusData = [4, 2, 1, 3]
    .filter((s) => M.status_cnt[String(s)])
    .map((s) => ({ key: s, name: M.status_map[s], value: M.status_cnt[String(s)], color: statusColors[s] }));

  /* 根据任务自动归纳成长点 */
  const gainPoints = [
    "独立负责 YWE-单号池服务：从需求澄清、开发到测试环境部署全流程闭环，具备端到端交付能力。",
    "跨系统对接经验丰富：累计对接 ACC、OTS、SFTP（DD 推送）、钉钉告警等外部系统与接口。",
    "多业务系统覆盖：在 CRM、LMS、PSM 三大系统中均独立完成需求开发与上线。",
    "接口与数据治理：完成客户主体类型、计费核算方式等字段改造及对应数据库初始化。",
    "关注运维与可观测性：为自助工单补充日志记录与钉钉告警，提升问题排查效率。",
  ];
  const issuePoints = [
    "重量计费差异：YWE 与 DD 空运因制单重量与机场称重不一致导致补运费，需优化取值逻辑。",
    "交货仓不符逻辑：EP61 生成逻辑判断需优化，避免异常节点误判。",
    "分箱件数均分：转运任务件数需按当前分箱总件数均分到每个箱内，边界场景易出错。",
    "多系统状态同步：开发中 / 测试中 / 已发布 状态需与 Redmine 保持对齐，避免口径不一致。",
  ];

  const futureData = [
    { tag: "短期 · 3个月", title: "夯实与提效", items: ["__补齐 PSM 单号池服务剩余需求__", "__梳理 LMS 高频接口，沉淀开发规范__", "__提升自测覆盖率，减少线上问题__"] },
    { tag: "中期 · 半年", title: "深耕业务", items: ["__深入理解计费/履约核心链路__", "__主导 1-2 个中型模块重构__", "__建立任务复盘机制__"] },
    { tag: "长期 · 1年", title: "技术担当", items: ["__成为所在系统技术骨干__", "__跨系统架构视角，参与方案设计__", "__带教新人，沉淀团队文档__"] },
  ];

  /* ---------- 工具 ---------- */
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  /* ---------- 渲染各区块 ---------- */
  function renderCover() { $("#cover-range").textContent = M.date_min + " ~ " + M.date_max; }

  function renderNav(sections) {
    const nav = $("#nav-list");
    nav.innerHTML = sections.map((s, i) => `<li data-i="${i}">${esc(s.dataset.title)}</li>`).join("");
    nav.addEventListener("click", (e) => { const li = e.target.closest("li"); if (li) go(+li.dataset.i); });
  }

  function renderAgenda(sections) {
    const titles = ["封面", "目录", "个人信息", "项目概览", "任务清单", "工作周报", "问题与成长", "未来规划", "致谢"];
    $("#agenda-list").innerHTML = sections.map((s, i) =>
      `<li data-i="${i}"><span class="num">${String(i + 1).padStart(2, "0")}</span>${esc(s.dataset.title)}</li>`).join("");
    $("#agenda-list").addEventListener("click", (e) => { const li = e.target.closest("li"); if (li) go(+li.dataset.i); });
  }

  function renderKPI() {
    const published = M.status_cnt["4"] || 0;
    const kpis = [
      { n: M.total, l: "负责任务总数" },
      { n: M.projects.length, l: "覆盖业务系统" },
      { n: published, l: "已发布任务" },
      { n: M.date_min.slice(5) + " ~ " + M.date_max.slice(5), l: "工作周期" },
    ];
    $("#kpi-row").innerHTML = kpis.map((k) =>
      `<div class="kpi"><div class="k-num">${esc(k.n)}</div><div class="k-label">${esc(k.l)}</div></div>`).join("");
  }

  function renderBarChart() {
    const max = Math.max(...byProject.map((d) => d.value), 1);
    const h = 200;
    $("#chart-project").innerHTML = `<div class="bar-wrap" style="height:${h}px">` + byProject.map((d) => {
      const bh = Math.max(8, (d.value / max) * (h - 30));
      return `<div class="bar-col"><div class="bar" style="height:0" data-h="${bh}"><span class="bar-val">${d.value}</span></div><div class="bar-label">${esc(d.name)}</div></div>`;
    }).join("") + `</div>`;
  }

  function renderDonut() {
    const total = statusData.reduce((a, b) => a + b.value, 0);
    const R = 60, r = 38, C = 2 * Math.PI * ((R + r) / 2);
    let acc = 0;
    const segs = statusData.map((d) => {
      const len = (d.value / total) * C;
      const seg = `<circle cx="80" cy="80" r="${(R + r) / 2}" fill="none" stroke="${d.color}" stroke-width="${R - r}" stroke-dasharray="${len} ${C - len}" stroke-dashoffset="${-acc}" transform="rotate(-90 80 80)"></circle>`;
      acc += len; return seg;
    }).join("");
    const legend = statusData.map((d) =>
      `<div class="legend-item"><span class="legend-dot" style="background:${d.color}"></span>${esc(d.name)} (${d.value})</div>`).join("");
    $("#chart-status").innerHTML =
      `<div class="donut-flex"><div class="donut"><svg width="160" height="160">${segs}</svg>` +
      `<div class="donut-center"><div class="dc-num">${total}</div><div class="dc-label">任务总数</div></div></div>` +
      `<div class="legend">${legend}</div></div>`;
  }

  function renderTasks() {
    const filters = [{ k: "all", n: "全部 (" + M.total + ")" }]
      .concat(M.projects.map((p) => ({ k: p, n: p + " (" + (M.proj_cnt[p] || 0) + ")" })));
    $("#task-filters").innerHTML = filters.map((f, i) =>
      `<button class="filter-btn${i === 0 ? " active" : ""}" data-k="${esc(f.k)}">${esc(f.n)}</button>`).join("");

    function draw(filter) {
      const list = D.tasks.filter((t) => filter === "all" || t.project === filter);
      $("#task-list").innerHTML = list.map((t) => {
        const sName = M.status_map[t.status] || "未知";
        return `<div class="task-card">
          <div class="tc-top"><span class="tc-no">#${esc(t.task_no)}</span><span class="tc-proj">${esc(t.project)}</span></div>
          <div class="tc-title">${esc(t.title)}</div>
          <div class="tc-foot"><span class="tc-date">${esc(t.created_at.slice(0, 10))}</span>
          <span class="status-pill s${t.status}">${esc(sName)}</span></div>
        </div>`;
      }).join("");
    }
    draw("all");
    $("#task-filters").addEventListener("click", (e) => {
      const b = e.target.closest(".filter-btn"); if (!b) return;
      $$(".filter-btn").forEach((x) => x.classList.remove("active"));
      b.classList.add("active"); draw(b.dataset.k);
    });
  }

  function renderTimeline() {
    $("#timeline").innerHTML = D.weeks.map((w) =>
      `<div class="tl-item"><div class="tl-date">${esc(w.date)}</div><div class="tl-content">${esc(w.content)}</div></div>`).join("");
  }

  function renderGrowth() {
    $("#growth-gain").innerHTML = gainPoints.map((g) => `<li>${esc(g)}</li>`).join("");
    $("#growth-issue").innerHTML = issuePoints.map((g) => `<li>${esc(g)}</li>`).join("");
  }

  function renderFuture() {
    $("#future-grid").innerHTML = futureData.map((f) =>
      `<div class="future-card"><span class="fc-tag">${esc(f.tag)}</span><h3>${esc(f.title)}</h3><ul>${f.items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul></div>`).join("");
  }

  /* ---------- 翻页控制 ---------- */
  const slides = $$(".slide");
  const dotsBox = $("#dots");
  let cur = 0;

  dotsBox.innerHTML = slides.map((_, i) => `<span class="dot" data-i="${i}"></span>`).join("");
  dotsBox.addEventListener("click", (e) => { const d = e.target.closest(".dot"); if (d) go(+d.dataset.i); });

  function go(i) {
    i = Math.max(0, Math.min(slides.length - 1, i));
    cur = i;
    slides.forEach((s, idx) => s.classList.toggle("active", idx === i));
    $$("#dots .dot").forEach((d, idx) => d.classList.toggle("active", idx === i));
    $$("#nav-list li").forEach((li, idx) => li.classList.toggle("active", idx === i));
    $("#progress-bar").style.width = ((i) / (slides.length - 1)) * 100 + "%";
    // 触发柱状图动画
    if (slides[i].classList.contains("slide-overview")) animateBars();
  }
  function next() { go(cur + 1); }
  function prev() { go(cur - 1); }
  function animateBars() {
    requestAnimationFrame(() => $$("#chart-project .bar").forEach((b) => { b.style.height = b.dataset.h + "px"; }));
  }

  $("#next-btn").addEventListener("click", next);
  $("#prev-btn").addEventListener("click", prev);
  document.addEventListener("keydown", (e) => {
    if (["ArrowRight", "ArrowDown", "PageDown", " "].includes(e.key)) { e.preventDefault(); next(); }
    else if (["ArrowLeft", "ArrowUp", "PageUp"].includes(e.key)) { e.preventDefault(); prev(); }
    else if (e.key === "Home") go(0);
    else if (e.key === "End") go(slides.length - 1);
  });
  // 滚轮翻页（带节流）
  let wheelLock = false;
  document.addEventListener("wheel", (e) => {
    if (wheelLock) return;
    if (Math.abs(e.deltaY) < 24) return;
    wheelLock = true; setTimeout(() => (wheelLock = false), 700);
    e.deltaY > 0 ? next() : prev();
  }, { passive: true });

  /* ---------- 初始化 ---------- */
  renderCover();
  renderNav(slides);
  renderAgenda(slides);
  renderKPI();
  renderBarChart();
  renderDonut();
  renderTasks();
  renderTimeline();
  renderGrowth();
  renderFuture();
  go(0);
})();
