/* 《现代软件工程与实践 · 交付线》SPA —— 纯前端，无依赖 */
/* global SE_CONTENT */
(function () {
  "use strict";

  const C = window.SE_CONTENT;
  const WK = {};                        // num -> week
  C.weeks.forEach((w) => { WK[w.num] = w; });
  const TOTAL = C.weeks.reduce((a, w) => a + w.checkpoints.length, 0);
  const STORE_KEY = "se-course.progress.v1";
  const BOOT_KEY = "se-course.boot.v1";
  const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    && !new URLSearchParams(location.search).has("motion");   // ?motion=1 强制开动画

  const STAGE_COLOR = { s1: "#5CC8FF", s2: "#B08CFF", s3: "#41E296" };
  const STAGE_OF = {};                  // num -> stage
  C.stages.forEach((s) => s.weeks.forEach((n) => { STAGE_OF[n] = s; }));
  const stageColor = (n) => STAGE_COLOR[STAGE_OF[n].key];

  let progress = {};
  try { progress = JSON.parse(localStorage.getItem(STORE_KEY) || "{}"); } catch (e) { progress = {}; }
  const save = () => {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(progress)); } catch (e) { /* 隐私模式 */ }
  };

  /* ---------------- 进度计算 ---------------- */

  const wkDone = (n) => {
    const w = WK[n];
    return w ? w.checkpoints.filter((cp) => progress[cp.id]).length : 0;
  };
  const wkState = (n) => {
    const t = WK[n] ? WK[n].checkpoints.length : 0;
    const d = wkDone(n);
    return d === 0 ? "" : d === t ? "on" : "half";
  };
  const doneTotal = () => Object.keys(progress).filter((k) => progress[k]).length;
  const stageDone = (s) => s.weeks.reduce((a, n) => a + wkDone(n), 0) ===
    s.weeks.reduce((a, n) => a + WK[n].checkpoints.length, 0);
  const pad2 = (n) => String(n).padStart(2, "0");
  const esc = (s) => String(s).replace(/[&<>"']/g,
    (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
  const el = (id) => document.getElementById(id);

  /* 当前列车位置：最后一个有打卡记录的周；无记录停在始发端 */
  function trainPos() {
    let cur = 0;
    C.weeks.forEach((w) => { if (wkDone(w.num) > 0) cur = w.num; });
    if (doneTotal() === 0) cur = 0;
    if (cur === 0) return { x: 52, y: 110, rot: 0 };
    return stationXY(cur);
  }

  /* ---------------- 线路图（签名元素） ---------------- */

  const ROW_Y = { top: 110, bottom: 240 };
  const X = (n) => (n <= 8 ? 80 + (n - 1) * 90 : 710 - (n - 9) * 90);
  const stationXY = (n) => ({ x: X(n), y: n <= 8 ? ROW_Y.top : ROW_Y.bottom });

  function metroSVG() {
    const seg = [];
    const line = (x1, y1, x2, y2, color) =>
      seg.push(`<line class="ml-line" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="5"/>`);
    line(34, ROW_Y.top, X(1), ROW_Y.top, STAGE_COLOR.s1);          // 始发端
    for (let n = 1; n < 8; n++) line(X(n), ROW_Y.top, X(n + 1), ROW_Y.top, stageColor(n + 1));
    seg.push(`<path class="ml-line" d="M ${X(8)} ${ROW_Y.top} A 65 65 0 0 1 ${X(9)} ${ROW_Y.bottom}" stroke="${stageColor(9)}" stroke-width="5"/>`);
    for (let n = 9; n < 16; n++) line(X(n), ROW_Y.bottom, X(n + 1), ROW_Y.bottom, stageColor(n + 1));
    line(X(16), ROW_Y.bottom, 34, ROW_Y.bottom, STAGE_COLOR.s3);   // 终点端

    const sts = C.weeks.map((w) => {
      const { x, y } = stationXY(w.num);
      const top = y === ROW_Y.top;
      const ms = C.milestones[w.num];
      const term = w.num === C.terminus.week;
      const numY = top ? y - 32 : y + 36;
      const nameY = top ? y - 18 : y + 50;
      const tagY = top ? y + 26 : y - 20;
      let ring = "", tag = "";
      if (ms || term) {
        const label = term ? "v1.0" : ms.tag;
        ring = `<circle class="ms-ring" cx="${x}" cy="${y}" r="13.5" style="stroke:${term ? "rgba(65,226,150,.55)" : ""}"/>`;
        tag = `<text class="ms-tag" x="${x}" y="${tagY}"${term ? ' style="fill:#41E296"' : ""}>${label}</text>`;
      }
      return `<g class="st" data-wk="${w.num}" style="--sc:${stageColor(w.num)}">` +
        ring +
        `<circle class="st-c" cx="${x}" cy="${y}" r="8"/>` +
        `<circle class="st-core" cx="${x}" cy="${y}" r="3.4"/>` +
        `<text class="st-num" x="${x}" y="${numY}">${pad2(w.num)}</text>` +
        `<text class="st-name" x="${x}" y="${nameY}">${esc(w.short)}</text>` +
        tag + "</g>";
    }).join("");

    const train = `<g class="train" id="metroTrain">
      <line class="tr-glow" x1="-16" y1="0" x2="16" y2="0"/>
      <rect class="tr-body" x="-14" y="-6" width="28" height="12" rx="3"/>
      <rect class="tr-win" x="-8" y="-2.6" width="5" height="5.2" rx="1"/>
      <rect class="tr-win" x="3" y="-2.6" width="5" height="5.2" rx="1"/></g>`;

    return `<svg class="metro" viewBox="0 0 800 322" role="img"
      aria-label="交付线线路图：16 站对应 16 周，打卡自测题后车站点亮，列车前进">${seg}${sts}${train}</svg>`;
  }

  function moveTrain() {
    const t = el("metroTrain");
    if (!t) return;
    const { x, y } = trainPos();
    const top = y === ROW_Y.top;
    const rot = top ? 0 : 180;                   // 下行段掉头
    const dx = top ? -30 : 30;                   // 停在站台来车方向一侧，不遮站名
    t.style.transform = `translate(${x + dx}px, ${y}px) rotate(${rot}deg)`;
  }

  /* ---------------- 侧边栏 ---------------- */

  function sideRow(numText, name, en, href, routeKey, extra) {
    return '<div class="side-row">' +
      `<a class="side-link" data-route="${routeKey}" href="${href}">` +
      `<span class="s-num">${numText}</span>` +
      '<span class="s-name"><span class="s-short">' + name + "</span>" +
      (en ? '<span class="s-en">' + en + "</span>" : "") +
      '</span>' + (extra || "") + "</a>" + (extra ? "" : "</div>");
  }

  function renderSidebar() {
    const groups = C.stages.map((s) => {
      const rows = s.weeks.map((n) => {
        const w = WK[n];
        return '<div class="side-row">' +
          `<a class="side-link" data-wk="${n}" href="#/w${n}">` +
          `<span class="s-num">${pad2(n)}</span>` +
          '<span class="s-name"><span class="s-short">' + esc(w.short) + "</span>" +
          '<span class="s-en">' + esc(w.en) + "</span></span>" +
          '<span class="s-prog">0/' + w.checkpoints.length + "</span></a>" +
          "</div>";
      }).join("");
      return `<div class="side-group" style="color:${STAGE_COLOR[s.key]}">${esc(s.name)} · ${esc(s.label)}</div>` + rows;
    }).join("");

    el("sidebar").innerHTML =
      sideRow("MAP", "线路总览", "DELIVERY LINE", "#/", "/") +
      sideRow("SYL", "教学大纲", "SYLLABUS", "#/syllabus", "syllabus") +
      sideRow("GUI", "自学指南", "SELF-STUDY", "#/guide", "guide") +
      sideRow("LEC", "讲义总览", "16 LECTURES", "#/about", "about") +
      sideRow("GLO", "术语速查", "GLOSSARY", "#/glossary", "glossary") +
      groups +
      sideRow("MAT", "演示材料包", "MATERIALS", "#/materials", "materials") +
      '<div class="side-stats">已打卡 <b id="sideDone">' + doneTotal() + "</b> / " + TOTAL +
      " 道自测题<br>进度保存在本机浏览器</div>" +
      '<button class="side-reset" id="resetBtn" type="button">清除打卡记录</button>' +
      '<button class="side-reset" id="bootReplayBtn" type="button">重播开机程序</button>';
  }

  /* ---------------- 状态同步 ---------------- */

  function updatePill() {
    const d = doneTotal();
    el("pillNum").textContent = d + "/" + TOTAL;
    el("pillFill").style.width = (d / TOTAL * 100).toFixed(1) + "%";
  }

  function syncUI() {
    updatePill();
    const sideDone = el("sideDone");
    if (sideDone) sideDone.textContent = doneTotal();

    document.querySelectorAll(".st[data-wk]").forEach((g) => {
      const s = wkState(+g.dataset.wk);
      g.classList.remove("on", "half");
      if (s) g.classList.add(s);
    });
    moveTrain();

    document.querySelectorAll(".side-link[data-wk]").forEach((a) => {
      const n = +a.dataset.wk, d = wkDone(n), t = WK[n].checkpoints.length;
      a.querySelector(".s-prog").textContent = d + "/" + t;
      a.classList.toggle("done", d === t);
    });
    document.querySelectorAll(".cc-fill[data-wk]").forEach((b) => {
      const n = +b.dataset.wk, d = wkDone(n), t = WK[n].checkpoints.length;
      b.style.width = (d / t * 100) + "%";
      b.classList.toggle("half", d > 0 && d < t);
      const card = b.closest(".wk-card");
      let check = card.querySelector(".cc-check");
      if (d === t && !check) {
        check = document.createElement("span");
        check.className = "cc-check";
        check.textContent = "✓";
        card.appendChild(check);
      } else if (d < t && check) check.remove();
    });
    document.querySelectorAll(".stage-tag[data-stage]").forEach((tag) => {
      tag.classList.toggle("done", stageDone(C.stages[+tag.dataset.stage]));
    });
    document.querySelectorAll("input[data-cp]").forEach((input) => {
      input.checked = !!progress[input.dataset.cp];
      input.closest("li").classList.toggle("done", !!progress[input.dataset.cp]);
    });
    const panel = document.querySelector(".cp-panel .cpp");
    if (panel && window.__curWk) {
      const d = wkDone(window.__curWk), t = WK[window.__curWk].checkpoints.length;
      panel.innerHTML = "本讲进度 <b>" + d + "/" + t + "</b>";
    }
    const heroNum = el("heroDone");
    if (heroNum) heroNum.textContent = doneTotal();
  }

  /* ---------------- 首页 ---------------- */

  function homeHTML() {
    const stageRows = C.stages.map((s, si) => {
      const cards = s.weeks.map((n) => {
        const w = WK[n], d = wkDone(n), t = w.checkpoints.length;
        const star = t && d === t ? " ✓" : "";
        const ms = w.milestone
          ? '<span class="cc-ms">' + esc(w.milestone) + "</span>"
          : (n === C.terminus.week ? '<span class="cc-ms" style="color:#41E296;border-color:rgba(65,226,150,.5)">v1.0</span>' : "");
        return '<a class="wk-card" style="--sc:' + stageColor(n) + '" href="#/w' + n + '">' +
          '<span class="cc-check" hidden></span>' +
          '<div class="wk-top"><span class="cc-num">WEEK ' + pad2(n) + "</span>" + ms + "</div>" +
          '<div class="cc-name">' + esc(w.short) + star + "</div>" +
          '<div class="cc-sub">' + esc(w.en) + "</div>" +
          '<div class="cc-bar"><span class="cc-fill" data-wk="' + n + '" style="width:' +
          (d / t * 100) + '%"></span></div></a>';
      }).join("");
      return '<div class="stage-row">' +
        '<div class="stage-tag' + (stageDone(s) ? " done" : "") + '" data-stage="' + si +
        '" style="--sc:' + STAGE_COLOR[s.key] + '">' +
        '<span class="st-name">' + esc(s.name) + '</span><span class="st-label">' + esc(s.label) + "</span></div>" +
        '<div class="stage-cards">' + cards + "</div></div>";
    }).join("");

    const next = C.weeks.find((w) => wkDone(w.num) < w.checkpoints.length);
    const cta = next
      ? '<a class="btn btn-primary" href="#/w' + next.num + '">继续出发 → 第 ' + next.num +
        " 周 · " + esc(next.short) + "</a>"
      : '<a class="btn btn-primary" href="#/w1">全线通车 ✓ 回顾第 1 周</a>';

    const legend =
      '<span><i style="background:' + STAGE_COLOR.s1 + '"></i>阶段一 · 工程与 AI 素养</span>' +
      '<span><i style="background:' + STAGE_COLOR.s2 + '"></i>阶段二 · 设计与实现</span>' +
      '<span><i style="background:' + STAGE_COLOR.s3 + '"></i>阶段三 · 质量与交付</span>' +
      '<span><i style="background:transparent;border:2px dotted var(--ms);width:7px;height:7px"></i>里程碑枢纽 M1a/M1b/M2/M3</span>' +
      '<span><i style="background:transparent;border:2px solid var(--s3);width:7px;height:7px"></i>终点 · v1.0 答辩</span>';

    return '<div class="main-inner wide">' +
      '<section class="hero"><div>' +
      '<span class="hero-kicker">DELIVERY LINE · 现代软件工程与实践</span>' +
      "<h1>16 站，从第一行需求<br>到<span class=\"hl\">上线的系统</span></h1>" +
      '<p class="hero-lede">这门课带你以团队形式完整走一遍软件生命周期：<b>需求 → 建模 → 架构 → AI 辅助实现 → 测试 → CI → 安全 → 部署 → 复盘</b>。' +
      "每周先读讲义、做自测题，再动手产出——每勾掉一道自测题，下方线路图就多亮一站，列车向前开一站。</p>" +
      '<div class="hero-actions">' + cta +
      '<a class="btn btn-ghost" href="#/about">先看讲义总览</a></div>' +
      '<div class="hero-meta">' +
      '<div class="hm"><b>16</b><span>周 · 车站</span></div>' +
      '<div class="hm"><b>' + TOTAL + "</b><span>道自测打卡题</span></div>" +
      '<div class="hm"><b>4</b><span>个里程碑枢纽</span></div>' +
      '<div class="hm"><b id="heroDone">' + doneTotal() + "</b><span>已打卡</span></div></div>" +
      "</div>" +
      '<div class="hero-side"><div class="demo-side-head">' +
      '<span class="metro-title">终点站发车前 · 你的项目会经历什么</span>' +
      '<button class="replay-btn" id="replayBtn" type="button">↻ 重播</button></div>' +
      '<div class="terminal crt"><div class="terminal-bar"><i></i><i></i><i></i>' +
      '<span class="t-title">campus-events — CI/CD PIPELINE</span></div>' +
      '<div class="terminal-body" id="termBody"></div></div></div>' +
      "</section>" +
      '<section class="lineboard"><div class="metro-head">' +
      '<span class="metro-title">DELIVERY LINE · 16 站线路图 · v1.0 直通</span>' +
      '<span class="metro-num"><b>' + doneTotal() + "</b>/" + TOTAL + " 已打卡</span></div>" +
      metroSVG() +
      '<div class="metro-legend">' + legend + "</div></section>" +
      '<section class="stages"><div class="stages-head"><h2>线路图 · 三个阶段</h2>' +
      "<span>点卡片进入该周讲义</span></div>" + stageRows + "</section>" +
      '<section class="guide">' +
      '<div class="guide-card"><div class="g-step">STEP 01 · 每周循环</div><h3>读讲义 · 做自测</h3>' +
      "<p>每周一篇理论讲义，先读导读与正文，再做 8 道自测题——做一题、勾一题，对照讲义末的参考答案。</p></div>" +
      '<div class="guide-card"><div class="g-step">STEP 02 · 动手产出</div><h3>做项目 · 交证据</h3>' +
      "<p>把讲义的方法用进自己的项目：章程、故事卡、ADR、CI 配置——用可验证的产物证明每一步真的做过。</p></div>" +
      '<div class="guide-card"><div class="g-step">STEP 03 · 打卡通车</div><h3>回线路图 · 看进度</h3>' +
      "<p>勾选即存入本机浏览器：车站点亮、列车前进、通车率上升——四个里程碑枢纽全部通过，你就在 v1.0 终点站答辩了。</p></div>" +
      "</section>" +
      '<div class="colophon"><span>《现代软件工程与实践》课程网站 · 纯前端实现</span>' +
      "<span>内容来源 tutorial/ Markdown · 构建于 " + esc(C.builtAt) + "</span></div>" +
      "</div>";
  }

  /* ---------------- CI 终端演示 ---------------- */

  const DEMO_LINES = [
    { cls: "t-user", text: "git push origin main", pre: "$ " },
    { cls: "t-ci", text: "[ci 1/5] lint ............ <span class='ok'>✓</span> 0 problems" },
    { cls: "t-ci", text: "[ci 2/5] test ............ <span class='ok'>✓</span> 132 passed" },
    { cls: "t-ci", text: "[ci 3/5] coverage ........ <span class='ok'>✓</span> 87%" },
    { cls: "t-ci", text: "[ci 4/5] build ........... <span class='ok'>✓</span> 41s" },
    { cls: "t-ci", text: "[ci 5/5] security scan ... <span class='ok'>✓</span> 0 critical" },
    { cls: "t-deploy", text: "🚀 v1.0.0 已发布 → https://campus-events.example  （第 16 周见）" },
  ];

  let termTimer = null;
  function playTerminal() {
    const body = el("termBody");
    if (!body) return;
    clearTimeout(termTimer);
    body.innerHTML = "";
    if (REDUCED) {
      body.innerHTML = DEMO_LINES.map((l) =>
        '<div class="' + l.cls + '">' + (l.pre || "") + esc(l.text.replace(/<[^>]+>/g, "")) + "</div>").join("");
      return;
    }
    let li = 0;
    const cur = document.createElement("span");
    cur.className = "caret";
    (function nextLine() {
      if (li >= DEMO_LINES.length) { cur.remove(); return; }
      const line = DEMO_LINES[li];
      const div = document.createElement("div");
      div.className = line.cls;
      body.appendChild(div);
      div.appendChild(cur);
      const plain = line.text.replace(/<[^>]+>/g, "");
      let ci = 0;
      (function tick() {
        if (ci < plain.length) {
          div.insertBefore(document.createTextNode(plain[ci]), cur);
          ci++;
          termTimer = setTimeout(tick, line.cls === "t-user" ? 42 : 11);
        } else {
          if (line.text.includes("<span")) div.innerHTML = line.text;  // 恢复上色
          div.appendChild(cur);
          li++;
          termTimer = setTimeout(nextLine, li === 1 ? 420 : 260);
        }
      })();
    })();
  }

  /* ---------------- 讲义页 ---------------- */

  function cpListHTML(w) {
    return w.checkpoints.map((cp) => {
      const done = !!progress[cp.id];
      return '<li class="cp' + (done ? " done" : "") + '">' +
        "<label>" +
        '<input type="checkbox" data-cp="' + cp.id + '"' + (done ? " checked" : "") + ">" +
        '<span class="cp-id">Q' + cp.n + "</span>" +
        (cp.type ? '<span class="cp-type">' + esc(cp.type) + "</span>" : "") +
        "</label>" +
        '<a class="cp-q" href="#q-' + cp.id + '" title="跳到正文题目与答案">' + esc(cp.title) + "</a></li>";
    }).join("");
  }

  function tocHTML(toc, planMode) {
    if (!toc || toc.length < 3) return "";
    const chips = toc.map(([slug, text]) => {
      const t = text.replace(/（[^）]*）/g, "").trim();
      const hot = planMode && /任务单|附录\s*B/i.test(text);
      return '<a class="toc-chip' + (hot ? " hot" : "") + '" href="#h-' + slug + '">' + esc(t) + "</a>";
    }).join("");
    return '<nav class="toc" aria-label="本页目录"><span class="toc-label">本页结构</span>' +
      chips + "</nav>";
  }

  function weekHTML(n) {
    const w = WK[n];
    const stage = STAGE_OF[n];
    const ms = w.milestone;
    const prev = n > 1 ? WK[n - 1] : null;
    const next = n < 16 ? WK[n + 1] : null;
    return '<div class="main-inner" style="--sc:' + stageColor(n) + '">' +
      '<header class="ch-head">' +
      '<div class="ch-eyebrow">' +
      '<span class="ch-num">WEEK ' + pad2(n) + "</span>" +
      '<span class="chip chip-stage">' + esc(stage.name) + " · " + esc(stage.label) + "</span>" +
      (ms ? '<span class="chip chip-ms">' + esc(ms) + " · " + esc(w.milestoneName) + "</span>" : "") +
      "</div>" +
      '<div class="ch-titlecard">' +
      '<span class="ch-week-tag">' + pad2(n) + " / 16</span>" +
      "<h1>" + esc(w.title) + "</h1>" +
      '<span class="ch-en">WEEK ' + pad2(n) + " — " + esc(w.en) + " · THEORY</span>" +
      "</div>" +
      tocHTML(w.toc, false) +
      '<div class="cp-panel"><div class="cp-panel-head">' +
      '<span class="cpt">本讲自测 · CHECKPOINTS</span>' +
      '<span class="cpp">本讲进度 <b>0/' + w.checkpoints.length + "</b></span></div>" +
      '<ul class="checklist">' + cpListHTML(w) + "</ul></div>" +
      "</header>" +
      '<article class="doc">' + w.html + "</article>" +
      '<nav class="pager">' +
      (prev
        ? '<a href="#/w' + prev.num + '"><span class="p-dir">← 上一周</span>' +
          '<span class="p-title"><span class="p-tag">W' + pad2(prev.num) + "</span>" + esc(prev.short) + "</span></a>"
        : '<a href="#/"><span class="p-dir">← 回到起点</span><span class="p-title">线路总览</span></a>') +
      (next
        ? '<a class="next" href="#/w' + next.num + '"><span class="p-dir">下一周 →</span>' +
          '<span class="p-title"><span class="p-tag">W' + pad2(next.num) + "</span>" + esc(next.short) + "</span></a>"
        : '<a class="next" href="#/"><span class="p-dir">终点站 →</span><span class="p-title">回总览看通车率</span></a>') +
      "</nav></div>";
  }

  /* ---------------- 文档页 ---------------- */

  function docPageHTML(title, chip, body) {
    return '<div class="main-inner">' +
      '<header class="ch-head">' +
      '<div class="ch-eyebrow"><span class="chip chip-stage">' + chip + "</span></div>" +
      '<div class="ch-titlecard"><h1>' + title + "</h1></div></header>" +
      '<article class="doc">' + body + "</article>" +
      '<div class="colophon"><span>《现代软件工程与实践》</span>' +
      '<a href="#/">← 返回线路总览</a></div></div>';
  }

  /* ---------------- 路由 ---------------- */

  function route() {
    const hash = location.hash || "#/";
    el("sidebar").classList.remove("open");
    el("menuBtn").setAttribute("aria-expanded", "false");
    document.querySelectorAll(".side-link").forEach((a) => a.classList.remove("active"));

    let html, mark = "/", title = "现代软件工程与实践 · 交付线";
    window.__curWk = 0;
    let m = hash.match(/^#\/w(\d+)$/);
    if (m) {
      const n = Math.min(16, Math.max(1, +m[1]));
      window.__curWk = n;
      html = weekHTML(n);
      mark = "w" + n;
      title = "第 " + n + " 周 · " + WK[n].short + " — 交付线";
    } else if (hash.indexOf("#/syllabus") === 0) {
      html = docPageHTML("教学大纲 · 课程宪法", "SYLLABUS", C.pages.syllabus);
      mark = "syllabus";
      title = "教学大纲 — 交付线";
    } else if (hash.indexOf("#/guide") === 0) {
      html = docPageHTML("自学指南 · 单人模式补丁", "SELF-STUDY GUIDE", C.pages.guide);
      mark = "guide";
      title = "自学指南 — 交付线";
    } else if (hash.indexOf("#/about") === 0) {
      html = docPageHTML("讲义总览 · 16 讲地图", "LECTURES", C.pages.about);
      mark = "about";
      title = "讲义总览 — 交付线";
    } else if (hash.indexOf("#/glossary") === 0) {
      html = docPageHTML("术语速查 · 全课程一张表", "GLOSSARY", C.pages.glossary);
      mark = "glossary";
      title = "术语速查 — 交付线";
    } else if (hash.indexOf("#/materials") === 0) {
      html = docPageHTML("演示材料包 · 可运行代码", "MATERIALS", C.pages.materials);
      mark = "materials";
      title = "演示材料包 — 交付线";
    } else {
      html = homeHTML();
      mark = "/";
    }
    el("main").innerHTML = html;
    el("main").scrollTop = 0;
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
    document.title = title;

    const active = document.querySelector('.side-link[data-route="' + mark + '"]') ||
      document.querySelector('.side-link[data-wk="' + (window.__curWk || -1) + '"]');
    if (active) active.classList.add("active");

    syncUI();
    if (mark === "/") playTerminal();
    if (window.__pendingAnchor) {              // 搜索跳转：渲染后滚动到命中小节
      const t = document.getElementById(window.__pendingAnchor);
      window.__pendingAnchor = null;
      if (t) {
        t.scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
        t.classList.add("anchor-flash");
        setTimeout(() => t.classList.remove("anchor-flash"), 1800);
      }
    }
    el("main").focus({ preventScroll: true });
  }

  /* ---------------- 打卡反馈 ---------------- */

  let toastTimer = null;
  function greenLight(msg) {
    let box = el("lightToast");
    if (!box) {
      box = document.createElement("div");
      box.id = "lightToast";
      box.setAttribute("role", "status");
      document.body.appendChild(box);
    }
    box.textContent = "■ " + msg;
    box.classList.remove("static", "play");
    if (REDUCED) box.classList.add("static");
    else {
      void box.offsetWidth;
      box.classList.add("play");
    }
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => box.classList.remove("play", "static"), REDUCED ? 1600 : 2100);
  }

  /* ---------------- 开机程序（仅首次访问） ---------------- */

  const BOOT_HEAD = "MAGI SYSTEM · 现代软件工程与实践";
  const BOOT_LINES = [
    "MAGI SYSTEM 起動 — 制御モード: DELIVERY LINE",
    "> MAGI-01 MELCHIOR  「复杂性」分解 · 抽象 · 边界 ......... 適用",
    "> MAGI-02 BALTHASAR 「协作」版本控制 · 约定 · 流程 ...... 適用",
    "> MAGI-03 CASPER    「演化」测试 · 可维护性 · 债务 ...... 適用",
    "> 路线数据库 ........ 16 站 · 4 枢纽 · 自测 " + TOTAL + " 道 · 同期",
    "> 人机分工协议 ...... 人负责决策与责任 / 流程负责验证 / AI 负责产能 · 承认",
    "ALL SUBSYSTEMS OPERATIONAL — 発進準備完了",
  ];
  const BOOT_TAIL = "欢迎登车 · 从第一行需求开往 v1.0";

  function playBoot(force) {
    let flagged = true;
    try { flagged = localStorage.getItem(BOOT_KEY); } catch (e) { if (!force) return; }
    if (!force && flagged) return;

    const ov = document.createElement("div");
    ov.id = "bootScreen";
    ov.className = "crt";
    ov.setAttribute("aria-hidden", "true");
    const msChips = ["MELCHIOR·01", "BALTHASAR·02", "CASPER·03"].map((t) => "<span>" + t + "</span>").join("");
    ov.innerHTML =
      '<div class="boot-box">' +
      '<div class="boot-ms">' + msChips + "</div>" +
      '<div class="boot-head">' + BOOT_HEAD + "</div>" +
      '<div class="boot-lines"></div>' +
      '<div class="boot-skip">点击任意处跳过 · SKIP</div></div>';
    document.body.appendChild(ov);
    document.documentElement.classList.add("boot-lock");

    const linesBox = ov.querySelector(".boot-lines");
    const chips = ov.querySelectorAll(".boot-ms span");
    const ac = new AbortController();
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      // 看过（或跳过）才记标记：若动效从未真正展示，下次进站重播
      try { localStorage.setItem(BOOT_KEY, "1"); } catch (e) { /* 隐私模式 */ }
      ac.abort();
      ov.remove();
      document.documentElement.classList.remove("boot-lock");
    };
    ov.addEventListener("click", finish, { signal: ac.signal });
    window.addEventListener("keydown", finish, { signal: ac.signal });

    const addLine = (cls, text) => {
      const d = document.createElement("div");
      d.className = "boot-line" + (cls ? " " + cls : "");
      d.textContent = text;
      linesBox.appendChild(d);
    };

    // 开机序列始终完整播放：逐行文字读出无大幅度运动，且随时可点击跳过；
    // REDUCED 只约束页面滚动等其他动效，不再把开机屏降级成"一闪而过"。
    let i = 0;
    const tick = () => {
      if (finished) return;
      if (i < BOOT_LINES.length) {
        addLine("", BOOT_LINES[i]);
        if (i >= 1 && i <= chips.length) chips[i - 1].classList.add("on");  // 三贤人信标逐个点亮
        i += 1;
        const wasMagiLine = i - 1 >= 1 && i - 1 <= 3;
        setTimeout(tick, i === BOOT_LINES.length ? 380 : wasMagiLine ? 320 : 200);
      } else {
        addLine("boot-green", BOOT_TAIL);
        setTimeout(finish, 750);
      }
    };
    // 起表前先等开机屏真正上屏：正常浏览器等首帧绘制（rAF）；
    // 部分 webview 会吞掉 rAF，用 140ms 定时器兜底，两路谁先到谁触发。
    // 否则脚本解析 / 后台标签页期间定时器会空跑，等到可见时动效已经放完。
    const arm = () => {
      let go = false;
      const start = () => {
        if (go || finished) return;
        go = true;
        tick();
      };
      requestAnimationFrame(start);
      setTimeout(start, 140);
    };
    if (document.hidden) {
      document.addEventListener("visibilitychange",
        () => { if (!document.hidden) arm(); }, { once: true, signal: ac.signal });
    } else {
      arm();
    }
  }

  /* ---------------- 全文搜索 ---------------- */

  let INDEX = null;
  const stripHTML = (h) => h
    .replace(/<[^>]+>/g, " ")
    .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">").replace(/&amp;/g, "&")
    .replace(/\s+/g, " ");

  function buildIndex() {
    const items = [];
    const add = (route, badge, title, html) => {
      const headings = [...html.matchAll(/<h([23])[^>]*id="h-([^"]+)"[^>]*>([\s\S]*?)<\/h\1>/g)]
        .map((m) => ({ id: "h-" + m[2], text: stripHTML(m[3]) }));
      items.push({ route, badge, title: stripHTML(title), text: stripHTML(html), headings });
    };
    C.weeks.forEach((w) =>
      add("#/w" + w.num, "W" + pad2(w.num) + " 讲义", w.title + " " + w.short + " " + w.en, w.html));
    Object.entries({
      syllabus: "教学大纲", guide: "自学指南",
      about: "讲义总览", materials: "演示材料包", glossary: "术语速查",
    }).forEach(([k, t]) =>
      add("#/" + k, "资料", t, C.pages[k]));
    return items;
  }

  function doSearch(q) {
    q = q.trim().toLowerCase();
    if (q.length < 1) return [];
    if (!INDEX) INDEX = buildIndex();
    const hits = [];
    INDEX.forEach((item) => {
      const tl = item.title.toLowerCase();
      if (tl.includes(q)) hits.push({ item, rank: 0, anchor: null, at: 0 });
      const hd = item.headings.find((h) => h.text.toLowerCase().includes(q));
      if (hd) hits.push({ item, rank: 1, anchor: hd.id, at: hd.text.toLowerCase().indexOf(q) });
      const at = item.text.toLowerCase().indexOf(q);
      if (at >= 0) hits.push({ item, rank: 2, anchor: null, at });
    });
    hits.sort((a, b) => a.rank - b.rank || a.at - b.at);
    return hits.slice(0, 24);
  }

  const escQuery = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  function snippet(text, q) {
    const at = text.toLowerCase().indexOf(q);
    const from = Math.max(0, at - 32);
    let s = esc(text.slice(from, at + q.length + 48));
    s = s.replace(new RegExp(escQuery(esc(q)), "gi"), (m) => "<mark>" + m + "</mark>");
    return (from > 0 ? "…" : "") + s + "…";
  }

  function renderResults(q) {
    const box = el("searchResults");
    if (!box) return;
    const hits = doSearch(q);
    if (!q.trim()) { box.innerHTML = ""; return; }
    box.innerHTML = hits.length ? hits.map((h, i) => {
      const head = h.anchor
        ? h.item.headings.find((x) => x.id === h.anchor).text
        : h.item.title;
      const body = h.rank === 2 ? snippet(h.item.text, q.trim().toLowerCase())
        : (h.anchor ? snippet(
            h.item.text, q.trim().toLowerCase()) : "");
      return '<button class="sr" type="button" data-i="' + i + '">' +
        '<span class="sr-badge">' + esc(h.item.badge) + "</span>" +
        '<span class="sr-main"><span class="sr-title">' + esc(head) + "</span>" +
        (body ? '<span class="sr-snippet">' + body + "</span>" : "") + "</span></button>";
    }).join("") : '<div class="sr-empty">没有找到「' + esc(q) + "」——换个更短的关键词试试</div>";
    window.__lastHits = hits;
  }

  function openSearch() {
    if (el("searchOverlay")) { el("searchInput").focus(); return; }
    const ov = document.createElement("div");
    ov.id = "searchOverlay";
    ov.innerHTML =
      '<div class="search-box crt" role="dialog" aria-label="搜索课程内容">' +
      '<div class="search-head"><span class="search-glyph">⌕</span>' +
      '<input id="searchInput" type="search" autocomplete="off" ' +
      'placeholder="搜讲义 / 大纲 / 术语，如：MoSCoW、ADR、故事点" aria-label="搜索课程内容">' +
      '<button class="replay-btn" id="searchClose" type="button">ESC</button></div>' +
      '<div class="search-results" id="searchResults"></div>' +
      '<div class="search-hint">↑ 点击结果直达 · Esc 关闭 · 命中小节会高亮</div></div>';
    document.body.appendChild(ov);
    const input = el("searchInput");
    input.addEventListener("input", () => renderResults(input.value));
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        const first = ov.querySelector(".sr");
        if (first) first.click();
      }
    });
    setTimeout(() => input.focus(), 30);
  }

  function closeSearch() {
    el("searchOverlay")?.remove();
  }

  function gotoHit(hit) {
    closeSearch();
    const target = hit.item.route;
    window.__pendingAnchor = hit.anchor || null;
    if (location.hash === target) route();       // 同页跳锚点：hashchange 不会触发
    else location.hash = target;
  }

  /* ---------------- 全局事件 ---------------- */

  document.addEventListener("change", (e) => {
    const cp = e.target.getAttribute && e.target.getAttribute("data-cp");
    if (!cp) return;
    progress[cp] = e.target.checked;
    if (!e.target.checked) delete progress[cp];
    save();
    syncUI();
    if (e.target.checked) {
      const n = parseInt(cp.slice(1), 10);
      const t = WK[n] ? WK[n].checkpoints.length : 0;
      greenLight(wkDone(n) === t
        ? "GREEN LIGHT — 第 " + pad2(n) + " 站 · " + WK[n].short + " 全部自测通过"
        : cp.toUpperCase() + " 已打卡");
    }
  });

  function copyText(text, btn) {
    const ok = () => {
      btn.classList.add("ok");
      const old = btn.textContent;
      btn.textContent = "已复制 ✓";
      setTimeout(() => { btn.classList.remove("ok"); btn.textContent = old; }, 1400);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(ok, () => fallbackCopy(text, ok));
    } else fallbackCopy(text, ok);
  }

  function fallbackCopy(text, ok) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.cssText = "position:fixed;left:-999px;top:0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); ok(); } catch (e) { /* 忽略 */ }
    ta.remove();
  }

  document.addEventListener("click", (e) => {
    // 搜索浮层：结果 / 关闭 / 点背景关闭
    const sr = e.target.closest(".sr");
    if (sr) { gotoHit(window.__lastHits[+sr.dataset.i]); return; }
    if (e.target.id === "searchClose" || e.target.id === "searchOverlay") { closeSearch(); return; }
    if (e.target.closest("#searchBtn")) { openSearch(); return; }
    // 页内锚点（#h-xxx、#q-xxx）：滚动定位而不是丢进 hash 路由
    const anchor = e.target.closest('a[href^="#"]:not([href^="#/"])');
    if (anchor) {
      const target = document.getElementById(anchor.getAttribute("href").slice(1));
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
      }
      return;
    }
    const btn = e.target.closest(".copy-btn");
    if (btn) {
      const pre = btn.closest("figure").querySelector("pre");
      if (pre) copyText(pre.textContent.replace(/\n$/, ""), btn);
      return;
    }
    if (e.target.id === "replayBtn") { playTerminal(); return; }
    if (e.target.id === "bootReplayBtn") { playBoot(true); return; }
    if (e.target.id === "resetBtn") {
      if (window.confirm("确定清除全部打卡记录？此操作不可撤销。")) {
        progress = {};
        save();
        renderSidebar();
        route();
      }
      return;
    }
    const sideLink = e.target.closest(".side-link, .side-plan");
    if (sideLink) {
      el("sidebar").classList.remove("open");
      el("menuBtn").setAttribute("aria-expanded", "false");
    }
  });

  el("menuBtn").addEventListener("click", () => {
    const open = el("sidebar").classList.toggle("open");
    el("menuBtn").setAttribute("aria-expanded", String(open));
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { closeSearch(); return; }
    const inField = /^(input|textarea|select)$/i.test(e.target.tagName) || e.target.isContentEditable;
    if (e.key === "/" && !inField && !el("searchOverlay")) {
      e.preventDefault();
      openSearch();
    }
  });

  document.addEventListener("input", (e) => {
    if (!e.target.id || e.target.id !== "glossFilter") return;
    const q = e.target.value.trim().toLowerCase();
    document.querySelectorAll("tr[data-g]").forEach((tr) => {
      tr.style.display = !q || tr.dataset.g.includes(q) ? "" : "none";
    });
  });

  window.addEventListener("hashchange", route);

  /* ---------------- 启动 ---------------- */

  playBoot(false);            // 开机屏最先入 DOM，再做首屏渲染
  renderSidebar();
  route();
})();
