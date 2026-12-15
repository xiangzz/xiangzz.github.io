/* 《机体装配手册》SPA —— 纯前端，无依赖 */
/* global AFZ_CONTENT */
(function () {
  "use strict";

  const C = window.AFZ_CONTENT;
  const CHP = {};                       // num -> chapter
  C.chapters.forEach((c) => { CHP[c.num] = c; });
  const TOTAL = C.chapters.reduce((a, c) => a + c.checkpoints.length, 0);
  const STORE_KEY = "afz.progress.v1";
  const LANG_KEY = "afz.lang.v1";
  const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const KANJI = ["壱", "弐", "参", "肆", "伍", "陸", "漆", "捌", "玖", "拾", "拾壱", "拾弐"];
  const EN_ORGAN = { 1: "BRAIN", 2: "PERSONA", 3: "SCHEMA", 4: "STM BUFFER", 5: "HANDS",
    6: "TOOL REGISTRY", 7: "REACT LOOP", 8: "LONG-TERM MEMORY", 9: "PLANNER",
    10: "IMMUNE SYSTEM", 11: "INTEGRATION", 12: "CLONES" };

  let progress = {};
  try { progress = JSON.parse(localStorage.getItem(STORE_KEY) || "{}"); } catch (e) { progress = {}; }
  let lang = localStorage.getItem(LANG_KEY) === "ts" ? "ts" : "py";

  const save = () => {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(progress)); } catch (e) { /* 隐私模式等 */ }
  };

  /* 正文行内代码的 Python→TypeScript 口径换算（仅 TS 模式） */
  const PY2TS_CODE = [
    [/pip install openai/g, "npm install openai"],
    [/^python3? ([\w./-]+)\.py$/g, (_m, f) => "npx tsx " + f + ".ts"],
    [/\bllm\.py\b/g, "llm.ts"],
    [/\bmodel=MODEL\b/g, "model: MODEL"],
    [/\bmessages=\[\.\.\.\]/g, "messages: [...]"],
    [/resp\.choices\[0\]\.message\.content/g, "resp.choices[0].message?.content"],
  ];
  const tsifyInline = (s) => PY2TS_CODE.reduce((t, [re, to]) => t.replace(re, to), s);

  /** 应用语言切换：切 <html data-lang>、更新按钮态、把终端命令与正文行内代码换算成 TS 口径 */
  function applyLang() {
    document.documentElement.dataset.lang = lang;
    try { localStorage.setItem(LANG_KEY, lang); } catch (e) { /* 忽略 */ }
    document.querySelectorAll(".lang-opt").forEach((b) =>
      b.classList.toggle("active", b.dataset.langOpt === lang));
    document.querySelectorAll(".codecard[data-shell] pre").forEach((pre) => {
      if (!pre.dataset.orig) pre.dataset.orig = pre.textContent;
      if (lang === "ts") {
        const converted = pre.dataset.orig
          .replaceAll("pip install openai", "npm install openai")
          .replace(/python3? ([\w./-]+)\.py\b/g, (_m, f) => `npx tsx ${f}.ts`);
        if (converted !== pre.dataset.orig) pre.textContent = converted;
        else pre.textContent = pre.dataset.orig;
      } else {
        pre.textContent = pre.dataset.orig;
      }
    });
    document.querySelectorAll(".doc code").forEach((code) => {
      if (!code.dataset.orig) code.dataset.orig = code.textContent;
      code.textContent = lang === "ts" ? tsifyInline(code.dataset.orig) : code.dataset.orig;
    });
  }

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

  /* ---------------- 机体装配图（签名元素） ---------------- */

  const ROBOT_SVG = `
  <svg class="robot" viewBox="0 0 440 470" role="img"
       aria-label="一号机装配图：每完成一章的关卡，对应器官就会点亮">
    <line class="ground" x1="92" y1="452" x2="352" y2="452"/>

    <!-- 12 分身 -->
    <g class="organ" data-ch="12">
      <rect class="shape" x="40" y="406" width="42" height="36"/>
      <rect class="shape" x="47" y="384" width="28" height="24"/>
      <circle cx="56" cy="396" r="2.3" fill="currentColor"/>
      <circle cx="66" cy="396" r="2.3" fill="currentColor"/>
      <path class="leader" d="M89 402 h14"/>
      <text class="organ-label" x="106" y="406">12 分身</text>
    </g>

    <!-- 腿脚（静态） -->
    <rect class="frame-shape" x="172" y="394" width="32" height="44"/>
    <rect class="frame-shape" x="236" y="394" width="32" height="44"/>
    <rect class="frame-shape" x="158" y="434" width="54" height="14"/>
    <rect class="frame-shape" x="228" y="434" width="54" height="14"/>

    <!-- 08 长期记忆背包（在身体后面探出） -->
    <g class="organ" data-ch="8">
      <rect class="shape" x="262" y="178" width="50" height="50"/>
      <line class="detail" x1="272" y1="196" x2="302" y2="196"/>
      <line class="detail" x1="272" y1="208" x2="294" y2="208"/>
      <path class="leader" d="M314 190 h12"/>
      <text class="organ-label" x="330" y="194">08 记忆</text>
    </g>

    <!-- 身体（静态） -->
    <rect class="frame-shape" x="128" y="222" width="184" height="178"/>

    <!-- 11 胸口核心（六边形） -->
    <g class="organ" data-ch="11">
      <polygon class="shape" points="190,318 205,290 235,290 250,318 235,346 205,346"/>
      <circle class="detail" cx="220" cy="318" r="16" stroke-dasharray="4 4"/>
      <circle cx="220" cy="318" r="8" fill="currentColor"/>
      <path class="leader" d="M192 340 l-16 14"/>
      <text class="organ-label" x="118" y="366">11 合体</text>
    </g>

    <!-- 07 思考循环 -->
    <g class="organ" data-ch="7">
      <path class="detail" d="M166 254 a 13 13 0 1 0 13 13" />
      <path class="detail" d="M174 254 l 8 -6 M174 254 l 9 5" />
      <circle class="shape" cx="166" cy="267" r="4.5" stroke-dasharray="none"/>
      <path class="leader" d="M148 268 h-14"/>
      <text class="organ-label" x="76" y="272">07 循环</text>
    </g>

    <!-- 10 免疫护盾 -->
    <g class="organ" data-ch="10">
      <path class="shape" d="M300 310 l17 6 v15 c0 13 -8 20 -17 25 c-9 -5 -17 -12 -17 -25 v-15 z"/>
      <path class="detail" d="M292 333 l6 6 l12 -13"/>
      <path class="leader" d="M320 348 h12"/>
      <text class="organ-label" x="336" y="352">10 免疫</text>
    </g>

    <!-- 手臂（静态，机械分段） -->
    <line x1="140" y1="258" x2="98" y2="284" stroke="#333B47" stroke-width="9" stroke-linecap="square"/>
    <line x1="300" y1="258" x2="342" y2="284" stroke="#333B47" stroke-width="9" stroke-linecap="square"/>

    <!-- 05 右手 -->
    <g class="organ" data-ch="5">
      <rect class="shape" x="333" y="278" width="22" height="22"/>
      <path class="detail" d="M355 280 l16 -9"/>
      <path class="detail" d="M355 296 l16 9"/>
      <path class="leader" d="M350 272 l8 -12"/>
      <text class="organ-label" x="356" y="254">05 双手</text>
    </g>

    <!-- 09 左手的地图 -->
    <g class="organ" data-ch="9">
      <rect class="shape" x="56" y="256" width="60" height="46"/>
      <line class="detail" x1="76" y1="262" x2="76" y2="296"/>
      <line class="detail" x1="96" y1="262" x2="96" y2="296"/>
      <circle cx="86" cy="279" r="4" fill="currentColor"/>
      <path class="leader" d="M70 252 v-10"/>
      <text class="organ-label" x="42" y="236">09 规划</text>
    </g>

    <!-- 头（静态） -->
    <rect class="frame-shape" x="146" y="58" width="148" height="124"/>

    <!-- 02 人格（面罩视野带） -->
    <g class="organ" data-ch="2">
      <rect class="visor" x="182" y="128" width="76" height="9"/>
      <path class="leader" d="M178 132 h-26"/>
      <text class="organ-label" x="80" y="136">02 人格</text>
    </g>

    <!-- 01 大脑（处理器） -->
    <g class="organ" data-ch="1">
      <rect class="shape" x="190" y="68" width="60" height="36"/>
      <path class="detail" d="M202 68 v-8 M220 68 v-8 M238 68 v-8"/>
      <path class="detail" d="M202 104 v8 M220 104 v8 M238 104 v8"/>
      <path class="leader" d="M254 86 h54"/>
      <text class="organ-label" x="312" y="90">01 大脑</text>
    </g>

    <!-- 04 短期记忆耳片 -->
    <g class="organ" data-ch="4">
      <rect class="shape" x="128" y="112" width="18" height="38"/>
      <line class="detail" x1="133" y1="122" x2="141" y2="122"/>
      <line class="detail" x1="133" y1="132" x2="139" y2="132"/>
      <path class="leader" d="M124 130 h-12"/>
      <text class="organ-label" x="44" y="134">04 记忆</text>
    </g>
    <rect class="frame-shape" x="294" y="112" width="18" height="38"/>

    <!-- 天线（静态，警报灯） -->
    <line x1="220" y1="58" x2="220" y2="36" stroke="#333B47" stroke-width="3"/>
    <rect x="216.5" y="28" width="7" height="7" fill="#E5484D"/>

    <!-- 颈（静态） -->
    <rect class="frame-shape" x="200" y="182" width="40" height="44"/>

    <!-- 03 读取格式 -->
    <g class="organ" data-ch="3">
      <text x="220" y="216" text-anchor="middle" font-family="JetBrains Mono, Menlo, monospace"
            font-size="19" font-weight="600" fill="currentColor">{ }</text>
      <path class="leader" d="M198 210 h-12"/>
      <text class="organ-label" x="116" y="214">03 格式</text>
    </g>

    <!-- 06 工具箱 -->
    <g class="organ" data-ch="6">
      <path class="detail" d="M362 396 a17 17 0 0 1 34 0" />
      <rect class="shape" x="346" y="396" width="66" height="48"/>
      <rect class="detail" x="371" y="414" width="16" height="11"/>
      <text class="organ-label" x="338" y="384" text-anchor="end">06 工具箱</text>
    </g>
  </svg>`;

  /* ---------------- 通用工具 ---------------- */

  const esc = (s) => String(s).replace(/[&<>"']/g,
    (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));

  const el = (main) => document.getElementById(main);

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
          '<span class="s-name"><span class="s-tag">' + esc(ch.organ) +
          '</span><span class="s-short">' + esc(ch.short) + "</span>" +
          '<span class="s-prog">0/' + ch.checkpoints.length + "</span></a>");
      });
    });
    el("sidebar").innerHTML =
      '<a class="side-link" data-route="/" href="#/"><span class="s-num">SYS</span>' +
      '<span class="s-name">装配总控台</span></a>' +
      '<a class="side-link" data-route="readme" href="#/readme"><span class="s-num">DOC</span>' +
      '<span class="s-name">教程总览</span></a>' +
      groups.join("") +
      '<a class="side-link" data-route="answers" href="#/answers"><span class="s-num">ANS</span>' +
      '<span class="s-name">参考答案</span></a>' +
      '<a class="side-link" data-route="glossary" href="#/glossary"><span class="s-num">FAQ</span>' +
      '<span class="s-name">术语表 · FAQ</span></a>' +
      '<a class="side-link" data-route="prompts" href="#/prompts"><span class="s-num">IMG</span>' +
      '<span class="s-name">配图工坊</span></a>' +
      '<div class="side-stats">已同步 <b id="sideDone">' + doneTotal() + "</b> / " + TOTAL +
      " 项试验<br>进度保存在本机浏览器</div>" +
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
      ? '<a class="btn btn-primary" href="#/ch' + next.num + '">继续装配 → 第 ' + next.num + " 章 · " +
        esc(next.organ) + "</a>"
      : '<a class="btn btn-primary" href="#/ch12">已全部装配 ✓ 回顾第 12 章</a>';

    return '<div class="main-inner wide">' +
      '<section class="hero"><div>' +
      '<span class="hero-kicker">AGENT · FROM · ZERO · 装配手册</span>' +
      '<h1>不装框架，亲手把一颗大脑<br>装配成完整的<span class="hl">智能体</span></h1>' +
      '<p class="hero-lede">12 章就是 12 个器官：<b>大脑、人格、记忆、双手、思考循环、免疫系统…</b>' +
      "每跑通一个关卡，就回到路线图打卡一次——右侧的机体也随之被点亮。学完之时，「一号机」诞生。</p>" +
      '<div class="hero-actions">' + cta +
      '<a class="btn btn-ghost" href="#/readme">先看总览</a></div>' +
      '<div class="hero-meta">' +
      '<div class="hm"><b>' + C.chapters.length + "</b><span>章 · 器官</span></div>" +
      '<div class="hm"><b>' + TOTAL + "</b><span>个可打卡关卡</span></div>" +
      '<div class="hm"><b id="heroDone">' + doneTotal() + "</b><span>已同步</span></div></div>" +
      "</div>" +
      '<div class="bay crt"><span class="tick-b"></span>' +
      '<div class="bay-head"><span class="bay-title">UNIT-01 · ASSEMBLY CAGE</span>' +
      '<span class="bay-num"><b>' + doneTotal() + "</b>/" + TOTAL + " 已同步</span></div>" +
      ROBOT_SVG + "</div></section>" +
      '<section class="stages"><div class="stages-head"><h2>装配路线图</h2>' +
      "<span>点卡片进入章节 · 打卡后同步率上升</span></div>" + stageRows + "</section>" +
      '<section class="demo"><div class="demo-head"><h2>最终验收 · 一号机在工作</h2>' +
      '<button class="replay-btn" id="replayBtn" type="button">↻ 重播</button></div>' +
      '<div class="terminal crt"><div class="terminal-bar"><i></i><i></i><i></i>' +
      '<span class="t-title">UNIT-01 — ReAct CONSOLE</span></div>' +
      '<div class="terminal-body" id="termBody"></div></div></section>' +
      '<section class="guide">' +
      '<div class="guide-card"><div class="g-step">STEP 01</div><h3>读一章</h3>' +
      "<p>每章只装一个器官，配图和故事先建立直觉，代码逐段讲解。</p></div>" +
      '<div class="guide-card"><div class="g-step">STEP 02</div><h3>跑通 4 个关卡</h3>' +
      "<p>每段代码都可复制运行，运行结果就写在卡片下面，对照着验证。</p></div>" +
      '<div class="guide-card"><div class="g-step">STEP 03</div><h3>打卡点亮机体</h3>' +
      "<p>勾选关卡即存入本机，路线图、进度条和装配舱里的机体一起更新。</p></div>" +
      "</section>" +
      '<div class="colophon"><span>《从零开始写一个 AI Agent》交互版 · 纯前端实现</span>' +
      '<span>理念参考 <a href="https://github.com/pguso/ai-agents-from-scratch" target="_blank" rel="noopener">pguso/ai-agents-from-scratch</a></span></div>' +
      "</div>";
  }

  /* ---------------- 终端演示 ---------------- */

  const DEMO_LINES = [
    { cls: "t-user", text: "你 > 北京和上海今天哪个更热？温差多少？" },
    { cls: "t-tool", text: "一号机 [tool] get_weather({\"city\": \"北京\"})  →  晴 28℃" },
    { cls: "t-tool", text: "一号机 [tool] get_weather({\"city\": \"上海\"})  →  多云 33℃" },
    { cls: "t-tool", text: "一号机 [tool] calculator({\"expression\": \"33-28\"})  →  5" },
    { cls: "t-bot", text: "一号机 > 上海更热。北京 28℃，上海 33℃，温差 5℃。" },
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
    const next = n < 12 ? CHP[n + 1] : null;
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
      "<h1>" + esc(ch.title.replace(/^第\s*\d+\s*章\s*·\s*/, "")
        .replace(/\s*[\u{1F000}-\u{1FAFF}\u{2B50}\u{2600}-\u{27BF}]+\s*$/u, "")) + "</h1>" +
      '<span class="ch-en" aria-hidden="true">EPISODE ' + String(n).padStart(2, "0") +
      " — " + (EN_ORGAN[n] || "") + "</span>" +
      "</div>" +
      '<div class="cp-panel"><div class="cp-panel-head">' +
      '<span class="cpt">本章关卡 · CHECKLIST</span><span class="cpp">本章进度 <b>0/' +
      ch.checkpoints.length + "</b></span></div>" +
      '<ul class="checklist">' + cps + "</ul></div>" +
      "</header>" +
      '<div class="ts-note">🧩 当前展示 <b>TypeScript</b> 对照版代码：运行方式为 <code>npx tsx 文件名.ts</code>，' +
      "环境变量与 Python 版完全一致。切回 Python 请用顶栏开关。</div>" +
      '<article class="doc">' + ch.html + "</article>" +
      '<nav class="pager">' +
      (prev ? '<a href="#/ch' + prev.num + '"><span class="p-dir">← 上一章</span>' +
        '<span class="p-title"><span class="p-tag">' + esc(prev.organ) + '</span>' + esc(prev.short) + "</span></a>"
        : "<span></span>") +
      (next ? '<a class="next" href="#/ch' + next.num + '"><span class="p-dir">下一章 →</span>' +
        '<span class="p-title"><span class="p-tag">' + esc(next.organ) + '</span>' + esc(next.short) + "</span></a>"
        : '<a class="next" href="#/prompts"><span class="p-dir">彩蛋 →</span>' +
          '<span class="p-title">配图工坊 · 42 条 Prompt</span></a>') +
      "</nav></div>";
  }

  /* ---------------- 其他页面 ---------------- */

  function docPageHTML(title, body, extra) {
    return '<div class="main-inner"><header class="ch-head">' +
      '<div class="ch-eyebrow"><span class="ch-organ-chip">' + extra + "</span></div>" +
      "<h1>" + title + "</h1></header>" +
      '<article class="doc">' + body + "</article>" +
      '<div class="colophon"><span>《从零开始写一个 AI Agent》</span>' +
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
      const n = Math.min(12, Math.max(1, +m[1]));
      window.__currentCh = n;
      html = chapterHTML(n);
      mark = "ch" + n;
      document.title = "第 " + n + " 章 · " + CHP[n].organ + " — 从零开始写一个 AI Agent";
    } else if (hash.indexOf("#/readme") === 0) {
      window.__currentCh = 0;
      html = docPageHTML("教程总览 · 路线图", C.readme, "README");
      mark = "readme";
      document.title = "总览 — 从零开始写一个 AI Agent";
    } else if (hash.indexOf("#/prompts") === 0) {
      window.__currentCh = 0;
      html = docPageHTML("配图工坊 · 42 条文生图 Prompt", C.prompts, "IMAGE PROMPTS");
      mark = "prompts";
      document.title = "配图工坊 — 从零开始写一个 AI Agent";
    } else if (hash.indexOf("#/answers") === 0) {
      window.__currentCh = 0;
      html = docPageHTML("附录 A · 练习题参考答案", C.answers, "ANSWERS");
      mark = "answers";
      document.title = "参考答案 — 从零开始写一个 AI Agent";
    } else if (hash.indexOf("#/glossary") === 0) {
      window.__currentCh = 0;
      html = docPageHTML("附录 B · 术语表 与 常见问题", C.glossary, "GLOSSARY / FAQ");
      mark = "glossary";
      document.title = "术语表 · FAQ — 从零开始写一个 AI Agent";
    } else {
      window.__currentCh = 0;
      html = homeHTML();
      mark = "/";
      document.title = "从零开始写一个 AI Agent · 机体装配手册";
    }
    el("main").innerHTML = html;
    el("main").scrollTop = 0;
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });

    const active = document.querySelector('.side-link[data-route="' + mark + '"]') ||
      document.querySelector('.side-link[data-ch="' + (m ? +m[1] : -1) + '"]');
    if (active) active.classList.add("active");

    syncUI();
    applyLang();
    if (mark === "/") playTerminal();
    el("main").focus({ preventScroll: true });
  }

  /* ---------------- 全局事件 ---------------- */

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
      void box.offsetWidth;             // 重启动画
      box.classList.add("play");
    }
    clearTimeout(alertTimer);
    alertTimer = setTimeout(() => box.classList.remove("play", "static"),
      REDUCED ? 1600 : 2000);
  }

  /* ---------------- MAGI 起動程序（仅首次访问） ---------------- */

  const BOOT_KEY = "afz.boot.v1";
  const BOOT_HEAD = "AGENT-FROM-ZERO · ASSEMBLY MANUAL";
  const BOOT_LINES = [
    "MAGI SYSTEM LINK .............. 接続",
    "MELCHIOR-1 .................... 同意",
    "BALTHASAR-2 ................... 同意",
    "CASPER-3 ...................... 保留",
    "机体装配数据 12/12 ............ 载入",
    "UNIT-01 起動許可 .............. GRANTED",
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

    if (REDUCED) {                    // 降级：整屏静态一闪而过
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
        if (i < hexes.length) hexes[i].classList.add("on");   // 三贤人逐个应答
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
    // 页内锚点（#h-xxx、跳到正文 #main 等）：滚动定位而不是丢进 hash 路由
    const anchor = e.target.closest('a[href^="#"]:not([href^="#/"])');
    if (anchor) {
      const target = document.getElementById(anchor.getAttribute("href").slice(1));
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
      }
      return;
    }
    const langBtn = e.target.closest(".lang-opt");
    if (langBtn) {
      lang = langBtn.dataset.langOpt;
      applyLang();
      return;
    }
    const btn = e.target.closest(".copy-btn");
    if (btn) {
      const fig = btn.closest("figure");
      let pre;
      if (fig.classList.contains("dual")) {
        const ts = document.documentElement.dataset.lang === "ts";
        pre = fig.querySelector(ts ? ".codebody.lang-ts pre" : ".codebody.lang-py pre");
      } else {
        pre = fig.querySelector("pre");
      }
      let text = pre.textContent.replace(/\n$/, "");
      if (fig.classList.contains("promptcard") && !fig.classList.contains("full")) {
        text = C.stylePrefix + "\n" + text;
      }
      copyText(text, btn);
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
  applyLang();
  playBoot(false);
})();
