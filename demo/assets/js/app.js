/**
 * 职教产品选题论证大师 —— 演示版应用逻辑
 * 所有样例数据已预计算嵌入 DEMO_DATA，无需后端
 */
const App = (() => {
  const IS_DEMO = true;
  let current = null;          // ParsedSubmission (from DEMO_DATA)
  let scoreResult = null;      // ScoringResponse (from DEMO_DATA)
  let currentDemoKey = null;   // 当前样例 key
  let charts = [];

  // 文件名 → 样例 key
  function matchFileToDemoKey(fileName) {
    const n = String(fileName || '');
    if (n.includes('婴幼儿') || n.includes('常见病')) return 'disease';
    if (n.includes('图形图像') || n.toLowerCase().includes('photoshop')) return 'photoshop';
    if (n.includes('信息技术') || n.includes('基础模块')) return 'it';
    if (n.includes('传统文化') || n.includes('文化教程')) return 'culture';
    return null;
  }

  /* ---------------- 视图切换 ---------------- */
  function show(viewId) {
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    document.getElementById(viewId).classList.add('active');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  function goHome() { destroyCharts(); show('view-upload'); }
  function showFormView() { show('view-form'); }

  /* ---------------- 进度遮罩 ---------------- */
  function showOverlay(title, steps) {
    const overlay = document.getElementById('parsingOverlay');
    document.getElementById('parsingTitle').textContent = title;
    document.getElementById('parsingBar').style.width = '0%';
    document.getElementById('parsingPercent').textContent = '0%';
    document.getElementById('parsingCurrent').textContent = '';
    // 构建分步清单
    const checklist = document.getElementById('parsingChecklist');
    checklist.innerHTML = (steps || []).map((s, i) =>
      `<li class="pstep${i === 0 ? ' active' : ''}"><span class="pstep-ico"></span><span class="pstep-label">${s}</span></li>`
    ).join('');
    overlay.classList.add('show');
  }

  function updateOverlay(stepIdx, detail, pct) {
    // 更新步骤状态: 之前的标记完成, 当前的标记活跃
    const steps = document.querySelectorAll('#parsingChecklist .pstep');
    steps.forEach((el, i) => {
      if (i < stepIdx) { el.className = 'pstep done'; }
      else if (i === stepIdx) { el.className = 'pstep active'; }
    });
    document.getElementById('parsingCurrent').textContent = detail;
    document.getElementById('parsingBar').style.width = pct + '%';
    document.getElementById('parsingPercent').textContent = Math.round(pct) + '%';
  }

  function hideOverlay() {
    // 所有步骤标记完成
    document.querySelectorAll('#parsingChecklist .pstep').forEach(el => el.className = 'pstep done');
    document.getElementById('parsingBar').style.width = '100%';
    document.getElementById('parsingPercent').textContent = '100%';
    document.getElementById('parsingCurrent').textContent = '处理完成 ✓';
    setTimeout(() => {
      document.getElementById('parsingOverlay').classList.remove('show');
    }, 600);
  }

  /* ---------------- 上传 / 解析(演示：匹配内置样例) ---------------- */
  async function handleFile(file) {
    const demoKey = matchFileToDemoKey(file.name);
    const STEPS = ['读取文件…', '识别文档结构，提取申报字段…', '解析作者与图书基本信息…', '提取目录结构与选题论述…', '生成申报单详情…'];
    showOverlay('正在解析选题单…', STEPS);
    updateOverlay(0, STEPS[0], 15);
    await new Promise(r => setTimeout(r, 500));

    if (!demoKey || !window.DEMO_DATA || !DEMO_DATA[demoKey]) {
      hideOverlay();
      alert('演示版仅支持下方 4 份内置样例。请点击样例按钮体验，或上传与样例同名的文件。');
      document.getElementById('fileInput').value = '';
      return;
    }

    updateOverlay(1, '匹配到样例: ' + file.name + ' → 加载预计算数据…', 35);
    await new Promise(r => setTimeout(r, 500));
    try {
      const data = DEMO_DATA[demoKey];
      current = data.parse;
      currentDemoKey = demoKey;
      updateOverlay(2, STEPS[2], 60); await new Promise(r => setTimeout(r, 400));
      updateOverlay(3, STEPS[3], 80); await new Promise(r => setTimeout(r, 400));
      updateOverlay(4, STEPS[4], 95); await new Promise(r => setTimeout(r, 300));
      hideOverlay();
      renderForm(current);
      show('view-form');
    } catch (err) {
      hideOverlay();
      alert('加载样例失败: ' + err.message);
    }
    document.getElementById('fileInput').value = '';
  }

  /* ---------------- 样例按钮（演示：直接读嵌入数据） ---------------- */
  async function loadSample(key) {
    if (!window.DEMO_DATA || !DEMO_DATA[key]) {
      alert('演示数据未找到，请刷新页面后重试。');
      return;
    }
    const STEPS = ['读取预计算解析结果…', '解析作者与图书基本信息…', '提取目录结构与选题论述…', '生成申报单详情…'];
    showOverlay('正在加载演示数据…', STEPS);
    updateOverlay(0, STEPS[0], 20);
    await new Promise(r => setTimeout(r, 400));
    try {
      const data = DEMO_DATA[key];
      current = data.parse;
      currentDemoKey = key;
      updateOverlay(1, STEPS[1], 50); await new Promise(r => setTimeout(r, 400));
      updateOverlay(2, STEPS[2], 75); await new Promise(r => setTimeout(r, 400));
      updateOverlay(3, STEPS[3], 95); await new Promise(r => setTimeout(r, 300));
      hideOverlay();
      renderForm(current);
      show('view-form');
    } catch (err) {
      hideOverlay();
      alert('加载样例失败: ' + err.message);
    }
  }
  /* ---------------- 论证分析(演示：使用预计算数据) ---------------- */
  async function runAnalysis() {
    if (!current || !currentDemoKey) {
      alert('请先选择一份样例');
      return;
    }
    const STEPS = [
      '检索国规教材目录，分析竞品格局…',
      '多维度评分：作者团队·内容质量·特色创新…',
      '市场匹配度分析：竞品检索与赛道评估…',
      '政策关键词匹配与契合度评估…',
      '市场风险分析…',
      '选题效益预估…',
      '整合论证报告…',
    ];
    showOverlay('正在进行选题论证分析…', STEPS);
    updateOverlay(0, STEPS[0], 8);
    await new Promise(r => setTimeout(r, 900));
    try {
      const data = DEMO_DATA[currentDemoKey];
      if (!data || !data.score) throw new Error('预计算数据缺失');
      updateOverlay(1, STEPS[1], 22); await new Promise(r => setTimeout(r, 900));
      updateOverlay(2, STEPS[2], 38); await new Promise(r => setTimeout(r, 900));
      updateOverlay(3, STEPS[3], 54); await new Promise(r => setTimeout(r, 900));
      scoreResult = data.score;
      updateOverlay(4, STEPS[4], 70); await new Promise(r => setTimeout(r, 800));
      updateOverlay(5, STEPS[5], 84); await new Promise(r => setTimeout(r, 800));
      updateOverlay(6, STEPS[6], 95); await new Promise(r => setTimeout(r, 500));
      hideOverlay();
      renderReport(scoreResult, current);
      show('view-report');
    } catch (err) {
      hideOverlay();
      alert('加载论证数据失败: ' + err.message);
    }
  }
  /* ---------------- 渲染:申报单详情 ---------------- */
  function field(k, v) {
    const has = v || v === 0;
    return `<div class="field${has ? '' : ' field-empty'}"><div class="k">${k}</div><div class="v">${has ? v : '—'}</div></div>`;
  }
  function fieldFull(k, v) {
    return `<div class="field field-full"><div class="k">${k}</div><div class="v">${v || '—'}</div></div>`;
  }
  function fieldList(k, arr) {
    const items = (arr || []).map(x => `<li>${x}</li>`).join('');
    return `<div class="field field-full"><div class="k">${k}</div><ul class="field-list">${items}</ul></div>`;
  }

  function renderForm(data) {
    const f = data.form || data;
    const bookName = f.书名 || '未命名';
    document.getElementById('formTitle').textContent = `《${bookName}》`;

    const basic = [
      ['书名', f.书名], ['丛书名', f.丛书名], ['估价', f.估价],
      ['开本', f.开本], ['成品尺寸', f.成品尺寸], ['装帧形式', f.装帧形式],
      ['颜色', f.颜色], ['封面用纸', f.封面用纸], ['内文用纸', f.内文用纸],
      ['印数', f.印数], ['预估字数', f.预估字数], ['预计销量', f.预计销量],
      ['交稿时间', f.预计交稿时间 || f.交稿时间], ['出版时间', f.预计出版时间], ['是否引进版权', f.是否引进版权],
    ].map(([k, v]) => field(k, v)).join('');

    const author = [
      ['作者', f.作者], ['著作方式', f.著作方式], ['职务职称', f.职务职称],
      ['作者单位', f.作者单位], ['作者专业', f.作者专业], ['联系电话', f.联系电话],
    ].map(([k, v]) => field(k, v)).join('');

    const meta = [
      ['报送日期', f.报送日期], ['编辑部', f.编辑部],
      ['出版方式', f.出版方式], ['书稿来源', f.书稿来源], ['责任编辑', f.责任编辑],
    ].map(([k, v]) => field(k, v)).join('');

    // Build ToC section if available
    let tocHtml = '';
    if (data.目录结构 && data.目录结构.project_count > 0) {
      const toc = data.目录结构;
      const projectsHtml = toc.projects ? toc.projects.map((p, i) => {
        const tasksHtml = p.tasks ? p.tasks.map(t =>
          `<div class="toc-task">↳ ${t.name}${t.cases ? ` <span class="toc-task-meta">${t.cases} 案例</span>` : ''}</div>`
        ).join('') : '';
        return `<div class="toc-project">
          <div class="toc-project-head">
            <span class="toc-project-idx">${i + 1}</span>
            <span class="toc-project-name">${p.name}</span>
            ${p.reviewer ? `<span class="toc-reviewer">编审 ${p.reviewer}</span>` : ''}
            <span class="toc-project-meta">${p.task_count}任务 · ${p.case_count}案例</span>
          </div>
          ${tasksHtml}
        </div>`;
      }).join('') : '';

      tocHtml = `
        <div class="form-card">
          <div class="form-card-head"><span class="ico">📑</span>教材目录结构</div>
          <div class="toc-body">
            <div class="toc-stats">
              <span class="toc-chip">📊 ${toc.project_count} 个项目</span>
              <span class="toc-chip">${toc.task_count} 个任务</span>
              <span class="toc-chip">${toc.case_count} 个案例</span>
              ${toc.has_three_level ? '<span class="toc-chip ok">✅ 项目→任务→案例 三级结构</span>' : ''}
              ${toc.credit_hours_practice ? `<span class="toc-chip">🕐 上机 ${toc.credit_hours_practice} 学时</span>` : ''}
            </div>
            <div class="toc-tree">${projectsHtml}</div>
          </div>
        </div>`;
    }

    // 解析完整度：关键评分输入是否齐全
    const critical = [
      { label: '作者', ok: !!(f.作者 && String(f.作者).trim()) },
      { label: '读者对象', ok: !!(f.读者对象 && String(f.读者对象).trim()) },
      { label: '内容提要', ok: !!(f.内容提要 && String(f.内容提要).trim()) },
      { label: '目录结构', ok: !!(data.目录结构 && data.目录结构.project_count > 0) },
    ];
    const missing = critical.filter(c => !c.ok);
    const banner = missing.length === 0
      ? `<div class="parse-banner ok">✅ 关键信息解析完整，可直接进行 AI 论证</div>`
      : `<div class="parse-banner warn">⚠️ 以下关键信息未解析到：<b>${missing.map(m => m.label).join('、')}</b> — 可能影响对应维度评分，建议核对原文档，或在论证后人工复核</div>`;

    document.getElementById('formContent').innerHTML = `
      ${banner}
      <div class="form-card">
        <div class="form-card-head"><span class="ico">📕</span>图书基本信息</div>
        <div class="field-grid">${basic}</div>
      </div>
      <div class="form-card">
        <div class="form-card-head"><span class="ico">✍️</span>作者信息</div>
        <div class="field-grid">${author}</div>
        <div class="field-grid">${fieldFull('作者简介', f.作者简介)}</div>
      </div>
      <div class="form-card">
        <div class="form-card-head"><span class="ico">🎯</span>读者对象与内容</div>
        <div class="field-grid">
          ${fieldFull('读者对象', f.读者对象)}
          ${fieldFull('内容提要', f.内容提要)}
        </div>
      </div>
      ${data.选题价值 && data.选题价值.length > 0 ? `
      <div class="form-card">
        <div class="form-card-head"><span class="ico">💡</span>选题价值</div>
        <div class="field-grid">${fieldList('选题价值', data.选题价值)}</div>
      </div>` : ''}
      ${data.选题背景 || (data.选题特色 && data.选题特色.length > 0) ? `
      <div class="form-card">
        <div class="form-card-head"><span class="ico">🔍</span>选题分析</div>
        <div class="field-grid">
          ${data.选题背景 ? fieldFull('选题背景', data.选题背景) : ''}
          ${data.选题特色 ? fieldList('选题特色', data.选题特色) : ''}
        </div>
      </div>` : ''}
      ${tocHtml}
      <div class="form-card">
        <div class="form-card-head"><span class="ico">📋</span>报送信息</div>
        <div class="field-grid">${meta}</div>
      </div>
    `;
  }

  /* ---------------- 深度分析(演示：使用预计算结果) ---------------- */
  async function runDeepAnalysis() {
    if (!current || !currentDemoKey) {
      alert('请先完成基础评分');
      return;
    }
    const bookName = (current.form && current.form.书名) || '未命名';
    document.getElementById('deepBookTitle').textContent = `《${bookName}》深度分析`;
    document.getElementById('deepContent').innerHTML = `
      <div class="deep-loading">
        <div class="spinner"></div>
        <p style="font-size:16px;color:var(--c-ink-2);">正在加载深度分析结果…</p>
        <p style="font-size:13px;color:var(--c-ink-3);margin-top:8px;">数据已预生成，即刻呈现</p>
      </div>`;
    show('view-deep');

    const DEEP_STEPS = ['整理选题数据与评分结果…', '构建深度分析提示词…', '大语言模型深度分析中…', '渲染深度分析结果…'];
    showOverlay('正在加载深度分析…', DEEP_STEPS);
    updateOverlay(0, DEEP_STEPS[0], 12);
    await new Promise(r => setTimeout(r, 1500));
    try {
      const data = DEMO_DATA[currentDemoKey];
      if (!data || !data.deep) throw new Error('预计算深度分析数据缺失');
      updateOverlay(1, DEEP_STEPS[1], 35); await new Promise(r => setTimeout(r, 1500));
      updateOverlay(2, DEEP_STEPS[2], 70); await new Promise(r => setTimeout(r, 2500));
      updateOverlay(3, DEEP_STEPS[3], 92); await new Promise(r => setTimeout(r, 1200));
      hideOverlay();
      renderDeepAnalysisPage(data.deep, bookName);
      document.getElementById('deepBookTitle').textContent = `《${bookName}》深度分析`;
    } catch (err) {
      hideOverlay();
      alert('加载深度分析失败: ' + err.message);
      show('view-report');
    }
  }
  function renderDeepAnalysisPage(markdown, bookName) {
    const md = (markdown || '').replace(/\r\n/g, '\n');
    const lines = md.split('\n');

    // 1) 按 ## / ### 标题切分为若干板块
    const sections = [];
    let cur = null;
    for (const raw of lines) {
      const m = raw.match(/^#{2,3}\s+(.+?)\s*$/);
      if (m) {
        if (cur) sections.push(cur);
        const title = m[1].trim().replace(/^\d+[.、]\s*/, ''); // 去掉前导 "4. " / "4、"
        cur = { title, lines: [] };
      } else {
        if (!cur) cur = { title: '深度分析', lines: [] };
        cur.lines.push(raw);
      }
    }
    if (cur) sections.push(cur);

    // 2) 渲染每个板块为一张卡片
    let html = '';
    sections.forEach((sec) => {
      const body = renderDeepBlocks(sec.lines);
      const cls = deepSectionClass(sec.title);
      html += `
        <div class="deep-section ${cls}">
          <h2><span class="d-icon">${deepIcon(sec.title)}</span>${escapeHtml(sec.title)}</h2>
          <div class="deep-content">${body}</div>
        </div>`;
    });

    // 3) 底部免责声明
    html += `
      <div class="deep-section deep-disclaimer">
        <p>⚡ 本分析由大语言模型生成，综合了选题内容、评分结果、国规目录及政策环境等多维度信息。<br>
        分析结论仅供参考，最终决策请以选题论证会集体讨论为准。</p>
      </div>`;

    document.getElementById('deepContent').innerHTML = html;
  }

  /* —— 深度分析 markdown：逐行块解析 —— */
  function renderDeepBlocks(lines) {
    const blocks = [];
    let para = [];
    let list = null; // { type: 'ol' | 'ul', items: [] }

    const flushPara = () => {
      const txt = para.join(' ').trim();
      if (txt) blocks.push(`<p>${deepInline(txt)}</p>`);
      para = [];
    };
    const flushList = () => {
      if (!list) return;
      const inner = list.items.map(it =>
        list.type === 'ol' ? renderStepItem(it) : `<li>${deepInline(it)}</li>`
      ).join('');
      blocks.push(`<${list.type} class="deep-list">${inner}</${list.type}>`);
      list = null;
    };

    for (const raw of lines) {
      const line = raw.trim();
      if (!line) { flushPara(); continue; } // 空行：仅断段，列表跨空行保持连续

      const ol = line.match(/^\d+[.、]\s+(.+)/);
      const ul = line.match(/^[-*]\s+(.+)/);
      const sub = line.match(/^\*\*(.+?)\*\*[:：]?\s*$/); // 整行加粗 = 小标题

      if (ol) {
        flushPara();
        if (!list || list.type !== 'ol') { flushList(); list = { type: 'ol', items: [] }; }
        list.items.push(ol[1].trim());
      } else if (ul) {
        flushPara();
        if (!list || list.type !== 'ul') { flushList(); list = { type: 'ul', items: [] }; }
        list.items.push(ul[1].trim());
      } else if (sub) {
        flushPara(); flushList();
        blocks.push(`<div class="deep-subhead">${deepInline(sub[1].trim())}</div>`);
      } else {
        flushList();
        para.push(line);
      }
    }
    flushPara(); flushList();
    return blocks.join('\n');
  }

  // 有序列表项：把"做什么"和"怎么做"拆成两行
  function renderStepItem(text) {
    const t = deepInline(text);
    const m = t.match(/<b>\s*怎么做[:：]?\s*<\/b>[:：]?/);
    if (m) {
      const idx = t.indexOf(m[0]);
      const what = t.slice(0, idx).trim();
      const how = t.slice(idx + m[0].length).trim();
      return `<li><div class="step-what">${what}</div>` +
             `<div class="step-how"><span class="how-tag">怎么做</span><span>${how}</span></div></li>`;
    }
    return `<li><div class="step-what">${t}</div></li>`;
  }

  function deepInline(s) {
    return s
      .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
      .replace(/`([^`]+)`/g, '<code>$1</code>');
  }

  function deepIcon(title) {
    if (/优势|亮点|强项|加分/.test(title)) return '🏆';
    if (/短板|风险|不足|问题|劣势|致命|隐患/.test(title)) return '⚠️';
    if (/竞争|判断|通过|概率|论证会|格局|前景/.test(title)) return '🎯';
    if (/建议|改进|优化|措施|行动|方案/.test(title)) return '🛠️';
    return '💡';
  }

  function deepSectionClass(title) {
    if (/优势|亮点|强项|加分/.test(title)) return 'deep-pos';
    if (/短板|风险|不足|问题|劣势|致命|隐患/.test(title)) return 'deep-neg';
    if (/建议|改进|优化|措施|行动|方案/.test(title)) return 'deep-action';
    return '';
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  }

  function goToAdjust() {
    // Navigate to the standalone adjustment page
    if (!scoreResult) {
      alert('请先完成 AI 评分');
      return;
    }
    const bookName = (current && current.form && current.form.书名) || '未命名';
    document.getElementById('adjustTitle').innerHTML = `<span style="color:var(--c-accent);font-size:32px;font-weight:900;">人工复核评分</span><br><span style="font-size:16px;color:var(--c-ink-2);font-weight:400;">《${bookName}》· AI 初评明细</span>`;
    // Clear previous notes
    const notesEl = document.getElementById('adjustNotes');
    if (notesEl) notesEl.value = '';
    renderAdjustableScoring(scoreResult);
    show('view-adjust');
  }

  function showReport() {
    show('view-report');
  }

  /* ---------------- 渲染:论证报告 ---------------- */
  function renderReport(result, submissionData) {
    destroyCharts();
    const a = result;
    const f = submissionData.form || submissionData;
    const rec = RECOMMENDATION_META[a.recommendation_key] || RECOMMENDATION_META.follow;
    const bookName = f.书名 || '未命名';
    document.getElementById('reportTitle').textContent = `《${bookName}》可行性论证`;

    const R = 56, C = 2 * Math.PI * R;
    const off = C * (1 - a.total_score / 100);
    const scoreColor = a.total_score >= 85 ? '#00873C' : '#ffffff';

    const breakdown = a.score_breakdown || a.dimensions.map(d => ({ dim: d.name, score: d.score, max: d.max_score }));

    // 维度下钻数据：需要含 rules 明细才能展开；否则回退到简单评分条
    const dimsData = (a.dimensions && a.dimensions.length && a.dimensions[0].rules) ? a.dimensions : null;

    // Competitors
    const competitors = a.competitors || [];

    // Trends
    const trends = a.trends || { keywords: [], trendline: { years: [], values: [] }, summary: '' };

    // Risks
    const risks = a.risks || [];

    // Benefit
    const benefit = a.benefit || {};

    const html = `
      <!-- 总评 -->
      <div class="verdict">
        <div class="score-ring">
          <svg width="132" height="132" viewBox="0 0 132 132">
            <circle cx="66" cy="66" r="${R}" fill="none" stroke="rgba(255,255,255,0.2)" stroke-width="12"/>
            <circle cx="66" cy="66" r="${R}" fill="none" stroke="${scoreColor}"
              stroke-width="12" stroke-linecap="round"
              stroke-dasharray="${C}" stroke-dashoffset="${C}"
              style="transition: stroke-dashoffset 1.4s ease;" id="scoreArc"/>
          </svg>
          <div class="score-num"><div><span class="n">${a.total_score}</span><div class="t">综合得分 / 100</div></div></div>
        </div>
        <div class="verdict-body">
          <h3>选题论证结论</h3>
          <div class="verdict-rec">${rec.icon} ${rec.label}<span class="grade">${a.grade}</span></div>
          <p>${a.one_line_verdict || ''}</p>
        </div>
      </div>

      <!-- 评分维度（可展开下钻） -->
      <div class="section">
        <div class="section-title"><span class="num">1</span>多维评分<span class="section-hint">点击维度展开评分依据</span></div>
        <div class="dim-list">
          ${dimsData ? dimsData.map(d => {
            const pct = d.max_score > 0 ? (d.score / d.max_score) * 100 : 0;
            const rulesHtml = (d.rules || []).map(r => `
              <div class="rule-row${r.needs_review ? ' review' : ''}">
                <div class="rule-main">
                  <div class="rule-desc">${r.description || ''}${r.needs_review ? '<span class="rule-flag">需人工确认</span>' : ''}</div>
                  ${r.evidence ? `<div class="rule-ev">${r.evidence}</div>` : ''}
                </div>
                <span class="rule-score">${r.score}/${r.max_score}</span>
              </div>`).join('');

            // 嵌入深度证据：市场匹配→竞品表格；政策契合→关键词云
            let extra = '';
            if (d.key === 'market' && competitors.length > 0) {
              extra = `
                <div class="drill-extra">
                  <div class="drill-extra-title">同类国规教材竞品（${competitors.length}）</div>
                  ${a.market_summary ? `<p class="drill-note">${a.market_summary}</p>` : ''}
                  <div style="overflow-x:auto;">
                    <table class="table">
                      <thead><tr><th>竞品书名</th><th>出版社</th><th>年份</th><th>定价</th><th>备注</th></tr></thead>
                      <tbody>
                        ${competitors.map(c => `
                          <tr><td>${c.书名 || c.book_name || ''}</td><td>${c.出版社 || c.publisher || ''}</td><td>${c.出版年 || c.publish_date || ''}</td>
                          <td>¥${c.定价 || c.price || ''}</td><td>${c.特点 || c.remark || ''}</td></tr>`).join('')}
                        <tr class="self-row">
                          <td>${bookName}<span class="badge-self">本选题</span></td>
                          <td>教育科学出版社</td><td>2026E</td>
                          <td>¥${benefit.定价 || '—'}</td><td>—</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>`;
            } else if (d.key === 'policy_fit' && trends.keywords.length > 0) {
              extra = `
                <div class="drill-extra">
                  <div class="drill-extra-title">政策关键词匹配</div>
                  ${trends.summary ? `<p class="drill-note">${trends.summary}</p>` : ''}
                  <div class="keyword-cloud">
                    ${trends.keywords.map(k => {
                      const kw = k.word || k;
                      const count = k.heat || 0;
                      return `<span class="kw">${kw}<span class="heat">×${count}</span></span>`;
                    }).join('')}
                  </div>
                </div>`;
            }

            return `
              <div class="dim-item" data-key="${d.key}">
                <div class="dim-head" onclick="App.toggleDim(this)" role="button" tabindex="0" aria-expanded="false">
                  <span class="dim-name">${d.name}</span>
                  <div class="dim-bar-track"><div class="dim-bar-fill" data-w="${pct}"></div></div>
                  <span class="dim-val">${d.score}/${d.max_score}</span>
                  <span class="dim-toggle"><span class="dim-toggle-txt"></span><span class="dim-chev">▾</span></span>
                </div>
                <div class="dim-drill" hidden>
                  <div class="rule-list">${rulesHtml || '<p class="drill-note">暂无明细</p>'}</div>
                  ${extra}
                </div>
              </div>`;
          }).join('') : breakdown.map(d => `
            <div class="score-bar-row">
              <span class="label">${d.dim}</span>
              <div class="score-bar-track"><div class="score-bar-fill" data-w="${(d.score / d.max) * 100}"></div></div>
              <span class="val">${d.score}/${d.max}</span>
            </div>`).join('')}
        </div>
        ${a.needs_review && a.needs_review.length > 0 ? `
        <div style="margin-top:14px;padding:10px 14px;background:#fdf6e3;border-radius:8px;font-size:13px;color:#b7791f;">
          ⚠️ 以下项目需人工确认：${a.needs_review.map(r => r.description || r.rule_id).join('、')}
        </div>` : ''}
      </div>

      <!-- 风险 -->
      <div class="section">
        <div class="section-title"><span class="num">2</span>市场风险提示</div>
        ${risks.length > 0 ? risks.map(r => `
          <div class="risk">
            <div class="risk-level ${r.level || '低'}">${r.level || '—'}险</div>
            <div>
              <div class="risk-title">${r.title || ''}${r.basis ? `<span class="risk-basis"> — ${r.basis}</span>` : ''}</div>
              <div class="risk-desc">${r.desc || ''}</div>
              ${r.mitigation ? `<div class="risk-mit"><b>应对:</b>${r.mitigation}</div>` : ''}
            </div>
          </div>`).join('') : '<p style="color:var(--c-ink-3);">暂无风险数据</p>'}
      </div>

      <!-- 效益 -->
      <div class="section">
        <div class="section-title"><span class="num">3</span>效益预估</div>
        <div class="benefit-grid">
          <div class="benefit-card"><div class="bn">${(benefit.预计销量 || 0).toLocaleString()}<span class="unit"> 册</span></div><div class="bl">预计首印动销 (动销率 ${((benefit.动销率 || 0.85)*100).toFixed(0)}%)</div></div>
          <div class="benefit-card"><div class="bn">${benefit.码洋 || 0}<span class="unit"> 万元</span></div><div class="bl">预计码洋</div></div>
          <div class="benefit-card"><div class="bn">¥${benefit.单册成本 || 0}</div><div class="bl">单册成本</div></div>
          <div class="benefit-card highlight"><div class="bn">${benefit.毛利 || 0}<span class="unit"> 万元</span></div><div class="bl">预计毛利 (毛利率 ${((benefit.毛利率 || 0)*100).toFixed(0)}%)</div></div>
        </div>
        <div class="two-col">
          <div class="chart-box-sm"><canvas id="benefitChart"></canvas></div>
          <div style="display:flex;flex-direction:column;justify-content:center;gap:14px;">
            <div style="font-size:14px;color:var(--c-ink-2);">📦 建议首印 <b style="color:var(--c-primary)">${(benefit.印数 || 0).toLocaleString()} 册</b>,定价 <b style="color:var(--c-primary)">¥${benefit.定价 || 0}</b></div>
            <div style="font-size:14px;color:var(--c-ink-2);">⏱ 预计回本周期 <b style="color:var(--c-primary)">${benefit.回本周期 || '—'}</b></div>
            <div style="font-size:14px;color:var(--c-ink-2);">💰 预计毛利率 <b style="color:var(--c-good)">${((benefit.毛利率 || 0)*100).toFixed(0)}%</b></div>
          </div>
        </div>
        <div style="text-align:center;margin-top:24px;padding-top:20px;border-top:1px solid var(--c-line);">
          <p style="font-size:13px;color:var(--c-ink-3);margin-bottom:16px;">🤖 以上为规则引擎自动评分。如需更深入的多维度论证分析，请使用 AI 深度分析</p>
          <button class="btn btn-deep" onclick="App.runDeepAnalysis()" style="font-size:15px;padding:14px 32px;">🧠 AI 深度分析</button>
        </div>
      </div>
    `;
    document.getElementById('reportContent').innerHTML = html;

    // Animate
    requestAnimationFrame(() => {
      const arc = document.getElementById('scoreArc');
      if (arc) arc.style.strokeDashoffset = off;
      document.querySelectorAll('.score-bar-fill, .dim-bar-fill').forEach(el => { el.style.width = el.dataset.w + '%'; });
    });
    setTimeout(() => buildCharts(a, f, benefit), 120);
  }

  /* 展开/折叠维度下钻 */
  function toggleDim(headEl) {
    const item = headEl.closest('.dim-item');
    if (!item) return;
    const drill = item.querySelector('.dim-drill');
    if (!drill) return;
    const isOpen = !drill.hasAttribute('hidden');
    if (isOpen) {
      drill.setAttribute('hidden', '');
      item.classList.remove('open');
      headEl.setAttribute('aria-expanded', 'false');
    } else {
      drill.removeAttribute('hidden');
      item.classList.add('open');
      headEl.setAttribute('aria-expanded', 'true');
    }
  }

  /* ---------------- 人工复核：可调整评分 ---------------- */
  let adjustedScores = {}; // {rule_id: adjusted_value}
  let adjustBaseTotal = 0; // AI 初评总分，用于计算实时增减

  function renderAdjustableScoring(result) {
    adjustedScores = {};
    const dims = result.dimensions || [];
    const GRADE_MAP = [
      [90, 'A', '重点跟进', 'follow'],
      [80, 'B+', '建议跟进', 'follow'],
      [65, 'B', '可跟进', 'follow'],
      [50, 'C', '暂缓观望', 'hold'],
      [0, 'D', '建议否决', 'reject'],
    ];

    function gradeInfo(total) {
      for (const [t, g, r, k] of GRADE_MAP) {
        if (total >= t) return { grade: g, rec: r, key: k };
      }
      return { grade: 'D', rec: '建议否决', key: 'reject' };
    }

    function recalcAndUpdate() {
      let newTotal = 0;
      dims.forEach(dim => {
        let dimScore = 0;
        dim.rules.forEach(r => {
          dimScore += adjustedScores[r.rule_id] !== undefined ? adjustedScores[r.rule_id] : r.score;
        });
        newTotal += (dimScore / dim.max_score) * dim.weight * 100;
      });
      newTotal = Math.round(newTotal * 10) / 10;
      const gi = gradeInfo(newTotal);
      document.getElementById('adjTotal').textContent = newTotal;
      document.getElementById('adjGrade').textContent = gi.grade;
      document.getElementById('adjRec').textContent = gi.rec;
    }

    // Build adjustment table
    let html = `<div class="section adjust-panel">
      <div class="section-title"><span class="num">🔧</span>AI 初评明细 · 人工复核调整</div>
      <p style="color:var(--c-ink-2);font-size:13px;margin-bottom:20px;">
        AI 自动评分结果如下。拖动滑块或直接修改分数，实时更新总分。调整完成后点击底部"保存复核结果"。
        <span style="background:#fef3c7;padding:1px 6px;border-radius:3px;font-size:11px;">🟡 黄色底</span> = 已有调整记录
      </p>`;

    dims.forEach((dim, di) => {
      const dimScore = dim.rules.reduce((s, r) => s + r.score, 0);
      html += `<div class="adjust-dim">
        <div class="adjust-dim-head">
          <span class="adjust-dim-name">${dim.name}</span>
          <span class="adjust-dim-weight">权重 ${Math.round(dim.weight * 100)}% · 满分 ${dim.max_score}分</span>
          <span class="adjust-dim-score">AI初评 <b>${dimScore}/${dim.max_score}</b> → 调整后 <b class="adj-dim-val" id="adjDimScore${di}">${dimScore}/${dim.max_score}</b></span>
        </div>
        <table class="adjust-table">
          <thead><tr>
            <th style="width:18%">评分项</th>
            <th style="width:28%">AI 判定依据</th>
            <th style="width:8%">AI评分</th>
            <th style="width:34%">人工调整</th>
            <th style="width:12%">调整后</th>
          </tr></thead>
          <tbody>`;

      dim.rules.forEach((r, ri) => {
        const ruleId = r.rule_id;
        const origScore = r.original_score !== undefined && r.original_score !== null ? r.original_score : r.score;
        const isAdjusted = r.adjusted === true;
        const curVal = adjustedScores[ruleId] !== undefined ? adjustedScores[ruleId] : r.score;
        const bgColor = isAdjusted ? 'background:#fef9e7;' : '';
        html += `<tr style="${bgColor}">
          <td class="rule-name">${r.description}${r.needs_review ? ' <span style="color:#e67e22;font-size:10px;">⚠需确认</span>' : ''}</td>
          <td class="rule-evidence">${(r.evidence || '').substring(0, 120)}</td>
          <td class="rule-ai-score">${origScore}/${r.max_score}${isAdjusted ? ' <span style="font-size:10px;color:#999;">(AI原评)</span>' : ''}</td>
          <td class="rule-slider-cell">
            <input type="range" class="adj-slider" id="slider_${ruleId}"
              min="0" max="${r.max_score}" step="0.5" value="${curVal}"
              oninput="App._onSliderChange('${ruleId}', this.value, ${di})" />
            <input type="number" class="adj-number" id="num_${ruleId}"
              min="0" max="${r.max_score}" step="0.5" value="${curVal}"
              onchange="App._onNumChange('${ruleId}', this.value, ${r.max_score}, ${di})" />
          </td>
          <td class="rule-adjusted-val" id="adjVal_${ruleId}">${curVal}</td>
        </tr>`;
      });

      html += `</tbody></table></div>`;
    });

    // Summary
    const gi = gradeInfo(result.total_score);
    html += `<div class="adjust-summary">
      <div class="adjust-summary-row">
        <div>
          <span style="color:var(--c-ink-2);">AI初评总分</span>
          <b style="font-size:24px;color:var(--c-primary);margin:0 8px;">${result.total_score}</b>
          <span style="color:var(--c-ink-3);">/ 100 · ${result.grade}级</span>
        </div>
        <div style="font-size:20px;color:var(--c-ink-3);">→</div>
        <div>
          <span style="color:var(--c-ink-2);">人工复核总分</span>
          <b style="font-size:28px;color:var(--c-accent);margin:0 8px;" id="adjTotal">${result.total_score}</b>
          <span style="color:var(--c-ink-3);">/ 100 · </span>
          <b style="font-size:18px;color:var(--c-accent);" id="adjGrade">${result.grade}</b>
          <span style="color:var(--c-ink-3);">级</span>
        </div>
        <div>
          <span style="font-size:13px;color:var(--c-ink-2);">建议：</span>
          <b style="font-size:15px;color:var(--c-primary);" id="adjRec">${result.recommendation}</b>
        </div>
      </div>
    </div></div>`;

    // Also build notes input in the adjust-cta area
    document.getElementById('adjustContent').innerHTML = html;

    // 初始化吸底实时总分条
    adjustBaseTotal = result.total_score;
    _updateLiveBar(result.total_score, result.grade, 0);
  }

  function _onSliderChange(ruleId, val, dimIdx) {
    adjustedScores[ruleId] = parseFloat(val);
    document.getElementById('num_' + ruleId).value = val;
    _applyRuleFeedback(ruleId, parseFloat(val));
    _recalcDimDisplay(dimIdx);
    _recalcTotal();
  }

  function _onNumChange(ruleId, val, max, dimIdx) {
    let v = parseFloat(val);
    if (isNaN(v)) v = 0;
    v = Math.max(0, Math.min(max, v));
    adjustedScores[ruleId] = v;
    document.getElementById('slider_' + ruleId).value = v;
    document.getElementById('num_' + ruleId).value = v;
    _applyRuleFeedback(ruleId, v);
    _recalcDimDisplay(dimIdx);
    _recalcTotal();
  }

  // 查 AI 对某项的初评分
  function _aiScoreOf(ruleId) {
    for (const dim of scoreResult.dimensions) {
      for (const r of dim.rules) if (r.rule_id === ruleId) return r.score;
    }
    return 0;
  }

  // 行级即时反馈：变色 + 涨跌角标
  function _applyRuleFeedback(ruleId, val) {
    const ai = _aiScoreOf(ruleId);
    const d = Math.round((val - ai) * 10) / 10;
    const cell = document.getElementById('adjVal_' + ruleId);
    if (cell) {
      cell.innerHTML = d === 0
        ? `${val}`
        : `${val} <span class="adj-delta-badge ${d > 0 ? 'up' : 'down'}">${d > 0 ? '+' : ''}${d}</span>`;
    }
    const row = document.getElementById('slider_' + ruleId)?.closest('tr');
    if (row) row.classList.toggle('row-changed', d !== 0);
  }

  // 更新吸底实时总分条
  function _updateLiveBar(total, grade, delta) {
    const t = document.getElementById('adjLiveTotal');
    const g = document.getElementById('adjLiveGrade');
    const d = document.getElementById('adjLiveDelta');
    if (t) t.textContent = total;
    if (g) g.textContent = grade + '级';
    if (d) {
      const dv = Math.round(delta * 10) / 10;
      if (dv === 0) { d.textContent = '与AI初评持平'; d.className = 'al-delta flat'; }
      else if (dv > 0) { d.textContent = '▲ +' + dv; d.className = 'al-delta up'; }
      else { d.textContent = '▼ ' + dv; d.className = 'al-delta down'; }
    }
  }

  function _recalcDimDisplay(dimIdx) {
    const dim = scoreResult.dimensions[dimIdx];
    let dimScore = 0;
    dim.rules.forEach(r => {
      dimScore += adjustedScores[r.rule_id] !== undefined ? adjustedScores[r.rule_id] : r.score;
    });
    dimScore = Math.round(dimScore * 10) / 10;
    const aiDim = Math.round(dim.rules.reduce((s, r) => s + r.score, 0) * 10) / 10;
    const el = document.getElementById('adjDimScore' + dimIdx);
    if (el) {
      el.textContent = dimScore + '/' + dim.max_score;
      el.classList.toggle('dim-changed', dimScore !== aiDim);
    }
  }

  function _recalcTotal() {
    const dims = scoreResult.dimensions;
    let newTotal = 0;
    const GRADE_MAP = [
      [90, 'A', '重点跟进'], [80, 'B+', '建议跟进'], [65, 'B', '可跟进'],
      [50, 'C', '暂缓观望'], [0, 'D', '建议否决'],
    ];
    dims.forEach(dim => {
      let dimScore = 0;
      dim.rules.forEach(r => {
        dimScore += adjustedScores[r.rule_id] !== undefined ? adjustedScores[r.rule_id] : r.score;
      });
      newTotal += (dimScore / dim.max_score) * dim.weight * 100;
    });
    newTotal = Math.round(newTotal * 10) / 10;
    let grade = 'D', rec = '建议否决';
    for (const [t, g, r] of GRADE_MAP) {
      if (newTotal >= t) { grade = g; rec = r; break; }
    }
    document.getElementById('adjTotal').textContent = newTotal;
    document.getElementById('adjGrade').textContent = grade;
    document.getElementById('adjRec').textContent = rec;
    _updateLiveBar(newTotal, grade, newTotal - adjustBaseTotal);
  }

  function resetAdjustments() {
    adjustedScores = {};
    renderAdjustableScoring(scoreResult);
  }

  async function saveAdjustments() {
    if (!scoreResult) {
      alert('请先完成 AI 评分后再进行人工复核。');
      return;
    }
    const notes = document.getElementById('adjustNotes')?.value || '';
    const overrides = {};
    const origTotal = scoreResult.total_score;
    scoreResult.dimensions.forEach(dim => {
      dim.rules.forEach(r => {
        if (adjustedScores[r.rule_id] !== undefined && adjustedScores[r.rule_id] !== r.score) {
          overrides[r.rule_id] = adjustedScores[r.rule_id];
        }
      });
    });
    if (Object.keys(overrides).length === 0) {
      alert('没有检测到任何分数调整。请先拖动滑块修改分数后再保存。');
      return;
    }

    // 本地套用 override（演示版无后端）
    const saved = JSON.parse(JSON.stringify(scoreResult));
    for (const dim of saved.dimensions) {
      let dimScore = 0;
      for (const rule of dim.rules) {
        if (overrides[rule.rule_id] !== undefined) {
          rule.original_score = rule.score;
          rule.score = overrides[rule.rule_id];
          rule.adjusted = true;
        }
        dimScore += rule.score;
      }
      dim.score = Math.round(dimScore * 10) / 10;
    }
    let total = 0;
    for (const dim of saved.dimensions) {
      total += (dim.score / dim.max_score) * dim.weight * 100;
    }
    total = Math.round(total * 10) / 10;
    const GRADE_MAP = [
      [90, 'A', '重点跟进', 'strong'], [80, 'B+', '建议跟进', 'follow'],
      [65, 'B', '可跟进', 'hold'], [50, 'C', '暂缓观望', 'hold'], [0, 'D', '建议否决', 'reject'],
    ];
    for (const [t, g, r, rk] of GRADE_MAP) {
      if (total >= t) {
        saved.total_score = total; saved.grade = g;
        saved.recommendation = r; saved.recommendation_key = rk;
        break;
      }
    }
    const now = new Date();
    const pad = n => String(n).padStart(2, '0');
    const stamp = `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
    saved.adjustments = { overrides, notes, saved_at: stamp };

    try {
      const store = JSON.parse(localStorage.getItem('demo_adjustments') || '{}');
      store[currentDemoKey || 'unknown'] = { overrides, notes, savedAt: stamp, total, grade: saved.grade };
      localStorage.setItem('demo_adjustments', JSON.stringify(store));
    } catch (e) { /* ignore */ }

    scoreResult = saved;
    adjustedScores = {};
    renderResultPage(saved, origTotal);
    show('view-result');
  }
  function renderResultPage(saved, origTotal) {
    const bookName = (current && current.form && current.form.书名) || '未命名';
    const diffNum = Math.round((saved.total_score - origTotal) * 10) / 10;
    const changed = diffNum !== 0;

    const GRADE_COLORS = {
      'A': '#00873C', 'B+': '#004EA2', 'B': '#1663B5', 'C': '#b7791f', 'D': '#c0392b'
    };
    const gradeColor = GRADE_COLORS[saved.grade] || '#004EA2';

    const dimSummary = (saved.dimensions || []).map(d => {
      const curDim = Math.round(d.rules.reduce((s, r) => s + r.score, 0) * 10) / 10;
      const aiDim = Math.round(d.rules.reduce((s, r) =>
        s + (r.adjusted && r.original_score != null ? r.original_score : r.score), 0) * 10) / 10;
      const dd = Math.round((curDim - aiDim) * 10) / 10;
      const adjustedCount = d.rules.filter(r => r.adjusted).length;
      return `
        <div class="result-dim${dd !== 0 ? ' is-changed' : ''}">
          <div class="result-dim-name">${d.name}</div>
          <div class="result-dim-score">${curDim}<span class="unit">/${d.max_score}</span></div>
          <div class="result-dim-weight">权重 ${Math.round(d.weight * 100)}%</div>
          ${adjustedCount > 0
            ? `<div class="result-dim-adj ${dd >= 0 ? 'up' : 'down'}">✏️ ${adjustedCount}项 · ${dd > 0 ? '+' : ''}${dd}</div>`
            : ''}
        </div>`;
    }).join('');

    const adj = saved.adjustments || {};
    const notes = (adj.notes || '').trim();
    const savedAt = adj.saved_at ? _fmtTime(adj.saved_at) : '';

    const html = `
      <div class="result-card">
        <div class="result-hero" style="border-bottom-color:${gradeColor};">
          <div class="result-badge" style="background:${gradeColor};">复核完成 ✅</div>
          <h1 class="result-book">《${bookName}》</h1>
          <div class="result-score-wrap">
            <div class="result-score" style="color:${gradeColor};">${saved.total_score}<span class="result-unit">/100</span></div>
            <div class="result-grade" style="background:${gradeColor};">${saved.grade} 级</div>
          </div>
          <div class="result-rec">📋 ${saved.recommendation || ''}</div>
          ${changed
            ? `<div class="result-diff">较 AI 初评 ${origTotal} <span class="diff-pill ${diffNum > 0 ? 'up' : 'down'}">${diffNum > 0 ? '▲ +' : '▼ '}${diffNum}</span> 至 <b>${saved.total_score}</b></div>`
            : `<div class="result-diff result-diff-flat">与 AI 初评一致 · 未改变总分</div>`}
          ${saved.one_line_verdict ? `<p class="result-verdict">${saved.one_line_verdict}</p>` : ''}
        </div>

        <div class="result-dims">
          <h3>各维度得分${changed ? ' <span class="rd-hint">绿/红角标为人工调整幅度</span>' : ''}</h3>
          <div class="result-dim-grid">${dimSummary}</div>
        </div>

        ${(notes || savedAt) ? `
        <div class="result-meta">
          ${notes ? `<div class="result-notes"><span class="rm-label">复核备注</span><span>${escapeHtml(notes)}</span></div>` : ''}
          ${savedAt ? `<div class="result-time">🕒 复核于 ${savedAt}</div>` : ''}
        </div>` : ''}

        <div class="result-actions no-print">
          <button class="btn btn-ghost" onclick="App.goHome()">🏠 返回首页</button>
          <button class="btn btn-ghost" onclick="App.showReport()">📊 回看论证报告</button>
          ${saved.deep_analysis_available !== false ? `<button class="btn btn-deep" onclick="App.runDeepAnalysis()">🧠 回看AI深度分析</button>` : ''}
          <button class="btn btn-accent" onclick="App.goToAdjust()">🔧 继续调整打分</button>
        </div>
      </div>`;

    document.getElementById('resultContent').innerHTML = html;
  }

  // ISO 时间 → "YYYY-MM-DD HH:MM"
  function _fmtTime(iso) {
    if (!iso) return '';
    return String(iso).replace('T', ' ').slice(0, 16);
  }

  /* ---------------- 图表 ---------------- */
  function destroyCharts() { charts.forEach(c => c.destroy()); charts = []; }

  function buildCharts(a, f, benefit) {
    if (typeof Chart === 'undefined') return;
    Chart.defaults.font.family = "-apple-system, 'PingFang SC', sans-serif";
    Chart.defaults.color = '#5a6573';
    const C_PRIMARY = '#004EA2', C_ACCENT = '#00873C', C_SOFT = 'rgba(0,78,162,0.12)';

    // Benefit doughnut (real data from form fields)
    const bCtx = document.getElementById('benefitChart');
    if (bCtx && benefit.总成本 !== undefined) charts.push(new Chart(bCtx, {
      type: 'doughnut',
      data: {
        labels: ['总成本 (万元)', '预计毛利 (万元)'],
        datasets: [{ data: [benefit.总成本 || 0, benefit.毛利 || 0],
          backgroundColor: [C_SOFT, C_ACCENT], borderColor: ['#fff', '#fff'], borderWidth: 2 }],
      },
      options: { cutout: '62%', plugins: { legend: { position: 'bottom' } },
        responsive: true, maintainAspectRatio: false },
    }));
  }

  /* ---------------- 事件绑定 ---------------- */
  function init() {
    const zone = document.getElementById('uploadZone');
    const input = document.getElementById('fileInput');
    zone.addEventListener('click', () => input.click());
    input.addEventListener('change', e => { if (e.target.files[0]) handleFile(e.target.files[0]); });
    zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('dragover'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));
    zone.addEventListener('drop', e => {
      e.preventDefault(); zone.classList.remove('dragover');
      if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
    });
  }
  document.addEventListener('DOMContentLoaded', init);

  return {
    goHome, showForm: showFormView, showReport, loadSample, runAnalysis, runDeepAnalysis,
    goToAdjust, saveAdjustments, resetAdjustments, toggleDim, IS_DEMO,
    _onSliderChange, _onNumChange,
  };
})();
