import sys, os, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sessions import S

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mods = [(1,4,"模块 0 · 工具与数学","把忘掉的数学捡回来，用代码算"),
        (5,14,"模块 1 · 机械臂","建臂、观察、控制、做任务"),
        (15,23,"模块 2 · 学习","示范、奖励、生成模型与 VLA"),
        (24,28,"模块 3 · 感知与系统","相机、点云、滤波、ROS 2"),
        (29,30,"模块 4 · 世界模型与部署","预测未来，安全上线"),
        (31,32,"模块 5 · 项目","两次工作坊，把闭环交付")]
rows = []
for a, b, name, desc in mods:
    rows.append(f'<tr class="mod"><td colspan="4"><strong>{name}</strong><span>{desc}</span></td></tr>')
    for n, slug, title, sub, objs, prereq, lab, src, new in S:
        if a <= n <= b:
            tag = '<span class="new">新</span>' if new else ''
            rows.append(f'<tr><td class="num">S{n:02d}</td><td class="topic"><a href="s{n:02d}-{slug}.html">{html.escape(title)}</a>{tag}</td><td class="sub">{html.escape(sub)}</td><td class="lab">{html.escape(lab)}</td></tr>')

html_doc = '''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>32 讲目录 · 具身智能</title>
<style>
:root{--primary:#0E7490;--accent:#155E75;--heading:#1A1A1A;--text:#333;--border:#E5E7EB;--muted:#EAF3F6}
*{box-sizing:border-box}
body{margin:0;background:#E6EDEF;color:var(--text);font-family:"Noto Sans SC",system-ui,-apple-system,"Segoe UI","Microsoft YaHei UI",sans-serif;line-height:1.7}
.page{max-width:1060px;margin:0 auto;padding:34px 20px 70px}
a{color:var(--primary);text-decoration:none}
.top{display:flex;justify-content:space-between;gap:16px;margin-bottom:18px;font-weight:600}
header{background:linear-gradient(135deg,#0E7490,#155E75);color:#fff;border-radius:18px;padding:32px 36px;box-shadow:0 18px 40px rgba(21,94,117,.18)}
header h1{margin:0 0 8px;font-size:2em}
header p{margin:0;opacity:.92}
.note{background:#F0F9FF;border-left:4px solid var(--primary);border-radius:10px;padding:14px 16px;margin:20px 0;font-size:.94em}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--border);border-radius:14px;overflow:hidden;box-shadow:0 10px 24px rgba(21,94,117,.06)}
th,td{padding:10px 12px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top;font-size:.95em}
th{background:var(--muted);color:var(--heading);font-size:.88em;letter-spacing:.02em}
tr.mod td{background:#F8FBFC;padding:14px 12px;border-top:2px solid var(--border)}
tr.mod strong{color:var(--accent);font-size:1.02em}
tr.mod span{margin-left:10px;color:#5B6670;font-size:.9em}
td.num{width:64px;font-family:"Roboto Mono",monospace;font-weight:700;color:var(--primary);white-space:nowrap}
td.topic{width:30%;font-weight:600;color:var(--heading)}
td.topic a{color:inherit}
td.sub{width:34%;color:#4B5563}
td.lab{width:22%;color:#5B6670;font-size:.9em}
.new{display:inline-block;margin-left:6px;padding:0 6px;border-radius:999px;background:#DCFCE7;color:#166534;font-size:.72em;vertical-align:1px}
.footer{text-align:center;color:#6B7280;font-size:.9em;margin-top:24px}
@media (max-width:720px){td.lab{display:none}thead th:nth-child(4){display:none}.page{padding:20px 10px 50px}header{padding:24px 20px}}
</style></head><body>
<div class="page">
  <div class="top"><a href="./index.html">← 返回课程目录</a><a href="./zero-compute.html">零算力学习路线 →</a></div>
  <header><h1>32 讲目录</h1><p>一讲一个 HTML，按顺序学；原 21 个章节保留为参考讲义，需要查细节时再回去。</p></header>
  <p class="note"><strong>用法：</strong>先按 S01 → S32 走主线；每讲末尾的自检与习题做完再进下一讲。标 <span class="new">新</span> 的 5 讲是本轮新增（数值、线代、概率、经典控制、工作坊 I）。没有 GPU 的先看 <a href="zero-compute.html">零算力路线</a>。</p>
  <table>
    <thead><tr><th>讲次</th><th>主题</th><th>一句话</th><th>配套实验</th></tr></thead>
    <tbody>
''' + "\n".join(rows) + '''
    </tbody>
  </table>
  <p class="footer">具身智能（Embodied AI）· 32 讲 · 参考讲义仍可单独访问</p>
</div>
</body></html>
'''
open(os.path.join(BASE, "sessions.html"), "w", encoding="utf-8").write(html_doc)
print("syllabus updated", len(rows), "rows")
