/* 《视觉装配手册》SPA —— 纯前端，无依赖 */
/* global CVT_CONTENT */
(function () {
  "use strict";

  const C = window.CVT_CONTENT;
  const CHP = {};                       // num -> chapter
  C.chapters.forEach((c) => { CHP[c.num] = c; });
  const N_CH = C.chapters.length;
  const TOTAL = C.chapters.reduce((a, c) => a + c.checkpoints.length, 0);
  const STORE_KEY = "cvt.progress.v1";
  const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const KANJI = ["壱", "弐", "参", "肆", "伍", "陸", "漆", "捌", "玖", "拾",
    "拾壱", "拾弐", "拾参", "拾肆", "拾伍", "拾陸", "拾漆", "拾捌", "拾玖",
    "弐拾", "弐拾壱", "弐拾弐", "弐拾参", "弐拾肆", "弐拾伍", "弐拾陸"];
  const EN_ORGAN = { 1: "TASK MAP", 2: "NEURON", 3: "CORTEX", 4: "CLASSIC CV",
    5: "MEMORY", 6: "NEAREST & LINEAR", 7: "OPTIMIZER", 8: "WORKBENCH",
    9: "LENET → RESNET", 10: "DATAPIPE", 11: "RECOGNIZE", 12: "DETECT",
    13: "SEGMENT", 14: "VIDEO", 15: "SPATIAL", 16: "EXPLAIN", 17: "GENERATE",
    18: "POLICY", 19: "TRANSFER", 20: "ATTENTION", 21: "TRANSFORMER",
    22: "COMPRESS", 23: "VISION-LANGUAGE", 24: "RESTORE",
    25: "CAPSTONE", 26: "SURVEY" };
  const BAY_LABELS = ["概述", "神经元", "卷积", "传统功夫", "记忆", "分类", "优化",
    "厨房", "眼睛", "数据", "识别", "检测", "分割", "视频", "空间", "自省",
    "生成", "决策", "迁移", "注意力", "大一统", "压缩", "图文", "复原", "毕业", "巡礼"];

  let progress = {};
  try { progress = JSON.parse(localStorage.getItem(STORE_KEY) || "{}"); } catch (e) { progress = {}; }

  const save = () => {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(progress)); } catch (e) { /* 隐私模式等 */ }
  };

  /* 旧版第 23/24 章已顺延为第 25/26 章：迁移一次旧打卡记录，避免进度错位 */
  (function migrateProgress() {
    const FLAG = "cvt.progress.migrated.v2";
    try {
      if (localStorage.getItem(FLAG)) return;
      const moved = {};
      Object.keys(progress).forEach((k) => {
        const m = k.match(/^(\d+)\.(\d+)$/);
        if (!m) return;
        const n = +m[1];
        if (n === 23 || n === 24) {
          moved[(n + 2) + "." + m[2]] = progress[k];
          delete progress[k];
        }
      });
      Object.assign(progress, moved);
      save();
      localStorage.setItem(FLAG, "1");
    } catch (e) { /* 隐私模式下忽略 */ }
  })();

  /* ---------------- 通用工具 ---------------- */

  const esc = (s) => String(s).replace(/[&<>"']/g,
    (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
  const el = (id) => document.getElementById(id);

  const chDone = (n) => {
    const ch = CHP[n];
    return ch ? ch.checkpoints.filter((cp) => progress[cp.id]).length : 0;
  };
  const chState = (n) => {
    const t = CHP[n] ? CHP[n].checkpoints.length : 0;
    const d = chDone(n);
    return d === 0 ? "" : d === t ? "on" : "half";
  };
  const doneTotal = () => Object.keys(progress).filter((k) => progress[k]).length;
  const stageOf = (n) => C.stages.find((s) => s.chapters.includes(n));
  const stageDone = (s) => {
    const t = s.chapters.reduce((a, n) => a + CHP[n].checkpoints.length, 0);
    return s.chapters.reduce((a, n) => a + chDone(n), 0) === t;
  };

  /* ---------------- 小视模块仓（签名元素） ---------------- */

  function robotSVG() {
    let bays = "";
    for (let i = 0; i < N_CH; i++) {
      const left = i < 12;
      const row = i % 12;
      const x = left ? 10 : 512;
      const y = 42 + row * 36;
      const n = i + 1;
      bays +=
        '<g class="organ" data-ch="' + n + '">' +
        '<rect class="shape" x="' + x + '" y="' + y + '" width="118" height="30" rx="7"/>' +
        '<text class="organ-label" x="' + (x + 13) + '" y="' + (y + 20) + '">' +
        String(n).padStart(2, "0") + " " + BAY_LABELS[i] + "</text>" +
        '<path class="leader" d="' + (left ? "M128 " + (y + 15) + " H196"
                                            : "M512 " + (y + 15) + " H444") + '"/>' +
        "</g>";
    }
    return `
  <svg class="robot" viewBox="0 0 640 500" role="img"
       aria-label="小视模块仓：每完成一章的关卡，对应模块就会点亮">
    <line class="spine" x1="196" y1="57" x2="196" y2="446"/>
    <line class="spine" x1="444" y1="57" x2="444" y2="446"/>
    <path class="leader spine-link" d="M196 262 H262"/>
    <path class="leader spine-link" d="M444 262 H378"/>
    ${bays}

    <line class="ground" x1="230" y1="472" x2="410" y2="472"/>

    <!-- 天线 -->
    <line x1="320" y1="66" x2="320" y2="46" stroke="#B9C6DE" stroke-width="3"/>
    <circle cx="320" cy="41" r="5" fill="#F97316"/>

    <!-- 头 -->
    <rect class="frame-shape" x="250" y="66" width="140" height="112" rx="16"/>
    <rect class="face" x="266" y="86" width="108" height="56" rx="12"/>
    <circle class="eye" cx="298" cy="114" r="10"/>
    <circle class="eye-pupil" cx="301" cy="117" r="4"/>
    <circle class="eye" cx="342" cy="114" r="10"/>
    <circle class="eye-pupil" cx="345" cy="117" r="4"/>
    <path class="mouth" d="M304 132 Q320 140 336 132"/>

    <!-- 颈 + 身体 -->
    <rect class="frame-shape" x="302" y="178" width="36" height="26" rx="6"/>
    <rect class="frame-shape" x="262" y="204" width="116" height="142" rx="14"/>

    <!-- 胸口六边形插槽（23 毕业设计点亮的得主位） -->
    <g class="organ chest" data-ch="23">
      <polygon class="shape" points="320,238 346,252 346,282 320,296 294,282 294,252"/>
      <circle class="detail" cx="320" cy="267" r="13" stroke-dasharray="4 4"/>
      <circle cx="320" cy="267" r="6" fill="currentColor"/>
      <text class="organ-label chest-label" x="320" y="316" text-anchor="middle">23 毕业设计</text>
    </g>

    <!-- 腿脚 -->
    <rect class="frame-shape" x="284" y="346" width="26" height="104" rx="8"/>
    <rect class="frame-shape" x="330" y="346" width="26" height="104" rx="8"/>
    <rect class="frame-shape" x="266" y="448" width="56" height="16" rx="6"/>
    <rect class="frame-shape" x="318" y="448" width="56" height="16" rx="6"/>
  </svg>`;
  }

  function updatePill() {
    const d = doneTotal();
    el("pillNum").textContent = d + "/" + TOTAL;
    el("pillFill").style.width = (d / TOTAL * 100).toFixed(1) + "%";
  }

  function syncUI() {
    updatePill();
    const sideDone = document.getElementById("sideDone");
    if (sideDone) sideDone.textContent = doneTotal();
    document.querySelectorAll(".organ[data-ch]").forEach((g) => {
      g.classList.remove("on", "half");
      const s = chState(+g.dataset.ch);
      if (s) g.classList.add(s);
    });
    document.querySelectorAll(".side-link[data-ch]").forEach((a) => {
      const n = +a.dataset.ch, d = chDone(n), t = CHP[n].checkpoints.length;
      a.querySelector(".s-prog").textContent = d + "/" + t;
      a.classList.toggle("done", d === t);
    });
    document.querySelectorAll(".cc-fill[data-ch]").forEach((b) => {
      const n = +b.dataset.ch, d = chDone(n), t = CHP[n].checkpoints.length;
      b.style.width = (d / t * 100) + "%";
      b.classList.toggle("half", d > 0 && d < t);
      const card = b.closest(".ch-card");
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
    if (panel && window.__currentCh) {
      const d = chDone(window.__currentCh), t = CHP[window.__currentCh].checkpoints.length;
      panel.innerHTML = "本章进度 <b>" + d + "/" + t + "</b>";
    }
    const heroNum = document.getElementById("heroDone");
    if (heroNum) heroNum.textContent = doneTotal();
  }

  /* ---------------- 侧边栏 ---------------- */

  function renderSidebar() {
    const groups = [];
    C.stages.forEach((s) => {
      groups.push('<div class="side-group">' + esc(s.name) + " · " + esc(s.label) + "</div>");
      s.chapters.forEach((n) => {
        const ch = CHP[n];
        groups.push(
          '<a class="side-link" data-ch="' + n + '" href="#/ch' + n + '">' +
          '<span class="s-num">' + String(n).padStart(2, "0") + "</span>" +
          '<span class="s-name">' + esc(ch.organ) + " · " + esc(ch.short) + "</span>" +
          '<span class="s-prog">0/' + ch.checkpoints.length + "</span></a>");
      });
    });
    el("sidebar").innerHTML =
      '<a class="side-link" data-route="/" href="#/"><span class="s-num">SYS</span>' +
      '<span class="s-name">装配总控台</span></a>' +
      '<a class="side-link" data-route="readme" href="#/readme"><span class="s-num">DOC</span>' +
      '<span class="s-name">教程总览</span></a>' +
      groups.join("") +
      '<a class="side-link" data-route="roadmap" href="#/roadmap"><span class="s-num">MAP</span>' +
      '<span class="s-name">路线图 · 总清单</span></a>' +
      '<a class="side-link" data-route="prompts" href="#/prompts"><span class="s-num">IMG</span>' +
      '<span class="s-name">配图工坊 · ' + C.promptsCount + " 条 Prompt</span></a>" +
      '<div class="side-stats">已同步 <b id="sideDone">' + doneTotal() + "</b> / " + TOTAL +
      " 关<br>进度保存在本机浏览器</div>" +
      '<button class="side-reset" id="resetBtn" type="button">清除同步记录</button>' +
      '<button class="side-reset" id="bootReplayBtn" type="button">重播起動程序</button>';
  }

  /* ---------------- 首页 ---------------- */

  function homeHTML() {
    const stageRows = C.stages.map((s, si) => {
      const cards = s.chapters.map((n) => {
        const ch = CHP[n], d = chDone(n), t = ch.checkpoints.length;
        const star = t && d === t ? " ✓" : "";
        return '<a class="ch-card" href="#/ch' + n + '">' +
          '<span class="cc-check" hidden></span>' +
          '<span class="cc-kanji" aria-hidden="true">' + KANJI[n - 1] + "</span>" +
          '<div class="cc-top"><span class="cc-num">EP.' + String(n).padStart(2, "0") + "</span>" +
          '<span class="cc-organ">' + esc(ch.organ) + "</span></div>" +
          '<div class="cc-name">' + esc(ch.short) + star + "</div>" +
          '<div class="cc-bar"><span class="cc-fill" data-ch="' + n + '" style="width:' +
          (d / t * 100) + '%"></span></div></a>';
      }).join("");
      return '<div class="stage-row">' +
        '<div class="stage-tag' + (stageDone(s) ? " done" : "") + '" data-stage="' + si + '">' +
        '<span class="st-name">' + esc(s.name) + '</span><span class="st-label">' + esc(s.label) +
        "</span></div>" +
        '<div class="stage-chapters">' + cards + "</div></div>";
    }).join("");

    const next = C.chapters.find((c) => chDone(c.num) < c.checkpoints.length);
    const cta = next
      ? '<a class="btn btn-primary" href="#/ch' + next.num + '">继续学习 → 第 ' + next.num + " 章 · " +
        esc(next.organ) + "</a>"
      : '<a class="btn btn-primary" href="#/ch' + N_CH + '">已全部完成 ✓ 回顾毕业设计</a>';

    return '<div class="main-inner wide">' +
      '<section class="hero"><div>' +
      '<span class="hero-kicker">COMPUTER · VISION · 装配手册</span>' +
      '<h1>不装框架，从一张图片开始<br>装配一台<span class="hl">看得懂世界</span>的机器</h1>' +
      '<p class="hero-lede">24 章就是「小视」的 24 个模块：<b>脑细胞、视觉皮层、记忆、学习引擎、定位之手、决策中枢…</b>' +
      "每跑通一个关卡，就回到路线图打卡一次——右侧机体也随之被点亮。学完之时，「小视」诞生。</p>" +
      '<div class="hero-actions">' + cta +
      '<a class="btn btn-ghost" href="#/readme">先看总览</a></div>' +
      '<div class="hero-meta">' +
      '<div class="hm"><b>' + C.chapters.length + "</b><span>章 · 模块</span></div>" +
      '<div class="hm"><b>' + TOTAL + "</b><span>个可打卡关卡</span></div>" +
      '<div class="hm"><b id="heroDone">' + doneTotal() + "</b><span>已同步</span></div></div>" +
      "</div>" +
      '<div class="bay crt"><span class="tick-b"></span>' +
      '<div class="bay-head"><span class="bay-title">XIAOSHI-01 · ASSEMBLY CAGE</span>' +
      '<span class="bay-num"><b>' + doneTotal() + "</b>/" + TOTAL + " 已同步</span></div>" +
      robotSVG() + "</div></section>" +
      '<section class="stages"><div class="stages-head"><h2>学习路线图</h2>' +
      "<span>点卡片进入章节 · 打卡后模块点亮</span></div>" + stageRows + "</section>" +
      '<section class="demo"><div class="demo-head"><h2>最终验收 · 小视在工作</h2>' +
      '<button class="replay-btn" id="replayBtn" type="button">↻ 重播</button></div>' +
      '<div class="terminal crt"><div class="terminal-bar"><i></i><i></i><i></i>' +
      '<span class="t-title">XIAOSHI-01 — VISION CONSOLE</span></div>' +
      '<div class="terminal-body" id="termBody"></div></div></section>' +
      '<section class="guide">' +
      '<div class="guide-card"><div class="g-step">STEP 01</div><h3>读一章</h3>' +
      "<p>每章只解决一类任务：先讲清任务是什么，再亲手实现它的经典解法。</p></div>" +
      '<div class="guide-card"><div class="g-step">STEP 02</div><h3>跑通代码</h3>' +
      "<p>每段代码都可复制运行，运行结果就写在卡片下面，对照着验证。</p></div>" +
      '<div class="guide-card"><div class="g-step">STEP 03</div><h3>打卡点亮模块</h3>' +
      "<p>勾选关卡即存入本机，路线图、进度条和装配舱里的机体一起更新。</p></div>" +
      "</section>" +
      '<div class="colophon"><span>《计算机视觉教程 · 视觉装配手册》交互版 · 纯前端实现</span>' +
      '<span>站点机制学习自 agent-from-zero</span></div>' +
      "</div>";
  }

  /* ---------------- 终端演示 ---------------- */

  const DEMO_LINES = [
    { cls: "t-user", text: "你 > 小视，看看这张照片是什么？" },
    { cls: "t-tool", text: "小视 [look]   cat.jpg      →  猫 72%（第 11 章）" },
    { cls: "t-tool", text: "小视 [locate] street.jpg   →  检测到 3 个目标（第 12 章）" },
    { cls: "t-tool", text: "小视 [decide] frame#512    →  动作：右移（DQN · 第 18 章）" },
    { cls: "t-bot", text: "小视 > 接住啦！本局 41 个方块，同期率 +1。" },
  ];

  let termTimer = null;
  function playTerminal() {
    const body = el("termBody");
    if (!body) return;
    clearTimeout(termTimer);
    body.innerHTML = "";
    if (REDUCED) {
      body.innerHTML = DEMO_LINES.map((l) =>
        '<div class="' + l.cls + '">' + esc(l.text) + "</div>").join("");
      return;
    }
    let li = 0, ci = 0;
    const cur = document.createElement("span");
    cur.className = "caret";
    (function tick() {
      if (li >= DEMO_LINES.length) { cur.remove(); return; }
      const line = DEMO_LINES[li];
      let div = body.children[li];
      if (!div) {
        div = document.createElement("div");
        div.className = line.cls;
        body.appendChild(div);
        div.appendChild(cur);
      }
      if (ci < line.text.length) {
        div.insertBefore(document.createTextNode(line.text[ci]), cur);
        ci++;
        termTimer = setTimeout(tick, line.cls === "t-user" ? 55 : 18);
      } else {
        li++; ci = 0;
        termTimer = setTimeout(tick, li === 1 ? 500 : 320);
      }
    })();
  }

  /* ---------------- 章节页 ---------------- */

  function chapterHTML(n) {
    const ch = CHP[n];
    const stage = stageOf(n);
    const cps = ch.checkpoints.map((cp) =>
      '<li class="cp" data-cp="' + cp.id + '"><label>' +
      '<input type="checkbox" data-cp="' + cp.id + '"' + (progress[cp.id] ? " checked" : "") + ">" +
      '<span class="cp-id">' + cp.id + '</span><span class="cp-title">' + esc(cp.title) +
      "</span></label></li>").join("");
    const prev = n > 1 ? CHP[n - 1] : null;
    const next = n < N_CH ? CHP[n + 1] : null;
    return '<div class="main-inner">' +
      '<header class="ch-head">' +
      '<div class="ch-eyebrow">' +
      '<span class="ch-num">EP.' + String(n).padStart(2, "0") + "</span>" +
      '<span class="ch-organ-chip">器官 · ' + esc(ch.organ) + "</span>" +
      (stage ? '<span class="ch-stage-chip">PHASE ' +
        String(C.stages.indexOf(stage) + 1).padStart(2, "0") + " · " + esc(stage.label) + "</span>" : "") +
      "</div>" +
      '<div class="ch-titlecard">' +
      '<span class="ch-ep" aria-hidden="true">第' + KANJI[n - 1] + "話</span>" +
      "<h1>" + esc(ch.title.replace(/^第\s*\d+\s*章\s*/, "")) + "</h1>" +
      '<span class="ch-en" aria-hidden="true">MODULE ' + String(n).padStart(2, "0") +
      " — " + (EN_ORGAN[n] || "") + "</span>" +
      "</div>" +
      '<div class="cp-panel"><div class="cp-panel-head">' +
      '<span class="cpt">本章关卡 · CHECKLIST</span><span class="cpp">本章进度 <b>0/' +
      ch.checkpoints.length + "</b></span></div>" +
      '<ul class="checklist">' + cps + "</ul></div>" +
      "</header>" +
      '<article class="doc">' + ch.html + "</article>" +
      '<nav class="pager">' +
      (prev ? '<a href="#/ch' + prev.num + '"><span class="p-dir">← 上一章</span>' +
        '<span class="p-title">' + esc(prev.organ) + " · " + esc(prev.short) + "</span></a>"
        : "<span></span>") +
      (next ? '<a class="next" href="#/ch' + next.num + '"><span class="p-dir">下一章 →</span>' +
        '<span class="p-title">' + esc(next.organ) + " · " + esc(next.short) + "</span></a>"
        : '<a class="next" href="#/prompts"><span class="p-dir">彩蛋 →</span>' +
          '<span class="p-title">配图工坊 · ' + C.promptsCount + " 条 Prompt</span></a>") +
      "</nav></div>";
  }

  /* ---------------- 其他页面 ---------------- */

  function docPageHTML(title, body, extra) {
    return '<div class="main-inner"><header class="ch-head">' +
      '<div class="ch-eyebrow"><span class="ch-organ-chip">' + extra + "</span></div>" +
      "<h1>" + title + "</h1></header>" +
      '<article class="doc">' + body + "</article>" +
      '<div class="colophon"><span>《计算机视觉教程 · 视觉装配手册》</span>' +
      '<a href="#/">← 返回装配总控台</a></div></div>';
  }

  /* ---------------- 路由 ---------------- */

  function route() {
    const hash = location.hash || "#/";
    el("sidebar").classList.remove("open");
    el("menuBtn").setAttribute("aria-expanded", "false");
    document.querySelectorAll(".side-link").forEach((a) => a.classList.remove("active"));

    let html, mark = "/";
    const m = hash.match(/^#\/ch(\d+)$/);
    if (m) {
      const n = Math.min(N_CH, Math.max(1, +m[1]));
      window.__currentCh = n;
      html = chapterHTML(n);
      mark = "ch" + n;
      document.title = "第 " + n + " 章 · " + CHP[n].organ + " — 计算机视觉教程";
    } else if (hash.indexOf("#/readme") === 0) {
      window.__currentCh = 0;
      html = docPageHTML("教程总览 · 任务与经典方案", C.readme, "README");
      mark = "readme";
      document.title = "总览 — 计算机视觉教程";
    } else if (hash.indexOf("#/roadmap") === 0) {
      window.__currentCh = 0;
      html = docPageHTML("路线图 · " + TOTAL + " 关总清单", C.roadmap, "ROADMAP");
      mark = "roadmap";
      document.title = "路线图 — 计算机视觉教程";
    } else if (hash.indexOf("#/prompts") === 0) {
      window.__currentCh = 0;
      html = docPageHTML("配图工坊 · " + C.promptsCount + " 条文生图 Prompt",
        C.prompts, "IMAGE PROMPTS");
      mark = "prompts";
      document.title = "配图工坊 — 计算机视觉教程";
    } else {
      window.__currentCh = 0;
      html = homeHTML();
      mark = "/";
      document.title = "计算机视觉教程 · 视觉装配手册";
    }
    el("main").innerHTML = html;
    el("main").scrollTop = 0;
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });

    const active = document.querySelector('.side-link[data-route="' + mark + '"]') ||
      document.querySelector('.side-link[data-ch="' + (m ? +m[1] : -1) + '"]');
    if (active) active.classList.add("active");

    syncUI();
    if (window.cvtRenderMath) window.cvtRenderMath();   // 章节切换后重渲染 LaTeX 公式
    if (mark === "/") playTerminal();
    el("main").focus({ preventScroll: true });
  }

  /* ---------------- PATTERN GREEN 打卡反馈 ---------------- */

  let alertTimer = null;
  function patternGreen(msg) {
    let box = document.getElementById("patternAlert");
    if (!box) {
      box = document.createElement("div");
      box.id = "patternAlert";
      box.setAttribute("role", "status");
      document.body.appendChild(box);
    }
    box.textContent = "■ " + msg;
    box.classList.remove("static", "play");
    if (REDUCED) {
      box.classList.add("static");
    } else {
      void box.offsetWidth;
      box.classList.add("play");
    }
    clearTimeout(alertTimer);
    alertTimer = setTimeout(() => box.classList.remove("play", "static"),
      REDUCED ? 1600 : 2000);
  }

  /* ---------------- 小视开机程序（仅首次访问） ---------------- */

  const BOOT_KEY = "cvt.boot.v1";
  const BOOT_HEAD = "CV-FROM-ZERO · 视觉装配手册";
  const BOOT_LINES = [
    "MAGI SYSTEM LINK .............. 接続",
    "MELCHIOR-1 .................... 同意",
    "BALTHASAR-2 ................... 同意",
    "CASPER-3 ...................... 保留",
    "经典方案库 " + TOTAL + " 关卡 ....... 载入",
    "UNIT-XIAOSHI 起動許可 ......... GRANTED",
  ];
  const BOOT_TAIL = "起動完毕 · 进入指挥室";

  function playBoot(force) {
    let flagged = true;
    try { flagged = localStorage.getItem(BOOT_KEY); } catch (e) { if (!force) return; }
    if (!force && flagged) return;
    try { localStorage.setItem(BOOT_KEY, "1"); } catch (e) { /* 忽略 */ }

    const ov = document.createElement("div");
    ov.id = "bootScreen";
    ov.className = "crt";
    ov.setAttribute("aria-hidden", "true");
    const hex = (label) => '<span class="boot-hex"><svg viewBox="0 0 40 44" aria-hidden="true">' +
      '<polygon points="20,3 37,13 37,31 20,41 3,31 3,13"/></svg>' +
      '<span class="boot-hex-name">' + label + "</span></span>";
    ov.innerHTML =
      '<div class="boot-box">' +
      '<div class="boot-hexes">' + hex("MELCHIOR-1") + hex("BALTHASAR-2") + hex("CASPER-3") + "</div>" +
      '<div class="boot-head">' + BOOT_HEAD + "</div>" +
      '<div class="boot-lines"></div>' +
      '<div class="boot-skip">点击任意处跳过 · SKIP</div></div>';
    document.body.appendChild(ov);
    document.documentElement.classList.add("boot-lock");

    const linesBox = ov.querySelector(".boot-lines");
    const hexes = ov.querySelectorAll(".boot-hex");
    const ac = new AbortController();
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      ac.abort();
      ov.remove();
      document.documentElement.classList.remove("boot-lock");
    };
    ov.addEventListener("click", finish, { signal: ac.signal });
    window.addEventListener("keydown", finish, { signal: ac.signal });

    const addLine = (cls, text) => {
      const d = document.createElement("div");
      d.className = "boot-line" + (cls ? " " + cls : "");
      d.textContent = "> " + text;
      linesBox.appendChild(d);
    };

    if (REDUCED) {
      addLine("boot-strong", BOOT_HEAD);
      BOOT_LINES.forEach((t) => addLine("", t));
      hexes.forEach((h) => h.classList.add("on"));
      addLine("boot-green", BOOT_TAIL);
      setTimeout(finish, 1100);
      return;
    }

    addLine("boot-strong", BOOT_HEAD);
    let i = 0;
    (function tick() {
      if (finished) return;
      if (i < BOOT_LINES.length) {
        addLine("", BOOT_LINES[i]);
        if (i < hexes.length) hexes[i].classList.add("on");
        i += 1;
        setTimeout(tick, i === BOOT_LINES.length ? 420 : 190);
      } else {
        addLine("boot-green", BOOT_TAIL);
        setTimeout(finish, 650);
      }
    })();
  }

  document.addEventListener("change", (e) => {
    const cp = e.target.getAttribute && e.target.getAttribute("data-cp");
    if (!cp) return;
    progress[cp] = e.target.checked;
    if (!e.target.checked) delete progress[cp];
    save();
    syncUI();
    if (e.target.checked) {
      const n = parseInt(cp, 10);
      const total = CHP[n] ? CHP[n].checkpoints.length : 0;
      patternGreen(chDone(n) === total
        ? "PATTERN GREEN — EP." + String(n).padStart(2, "0") + " 全关卡同步完成"
        : "PATTERN GREEN — 起動確認 " + cp);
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
      const fig = btn.closest("figure");
      const pre = fig.querySelector("pre");
      copyText(pre.textContent.replace(/\n$/, ""), btn);
      return;
    }
    if (e.target.id === "replayBtn") { playTerminal(); return; }
    if (e.target.id === "bootReplayBtn") { playBoot(true); return; }
    if (e.target.id === "resetBtn") {
      if (window.confirm("确定清除全部同步记录？此操作不可撤销。")) {
        progress = {};
        save();
        renderSidebar();
        route();
      }
      return;
    }
    const sideLink = e.target.closest(".side-link");
    if (sideLink) {
      el("sidebar").classList.remove("open");
      el("menuBtn").setAttribute("aria-expanded", "false");
    }
  });

  el("menuBtn").addEventListener("click", () => {
    const open = el("sidebar").classList.toggle("open");
    el("menuBtn").setAttribute("aria-expanded", String(open));
  });

  window.addEventListener("hashchange", route);

  /* ---------------- 启动 ---------------- */

  renderSidebar();
  route();
  playBoot(false);
})();
