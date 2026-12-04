/* Trader315 Blog Studio v1.0.34 — UI */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var DRAFT_KEY = 'trader315.studio.draft.v1';
  var MODE_KEY = 'trader315.studio.articleMode.v1';

  // v1.0.19) 테마 3단 양식 / 일반 서술형 칼럼 — 프롬프트·구조·체크리스트가 이 값으로 갈린다
  var MODE_INFO = {
    theme: {
      label: '🔥 테마·관련주 글',
      guide: '최신 뉴스 + 과거 흐름으로 도입 → <b>비교표 없이</b> 전 종목을 <b>1. 2. 3.</b> 번호 소제목으로 하나씩 → 마무리·고정 엔딩 → 맨 하단 📌 3대 칼럼 박스.',
      format: [
        '① 도입 — 오늘 최신 뉴스 팩트 + 이 테마의 과거 흐름·이력',
        '② 전 종목 하나씩 — 표 없이 바로 1. 종목명(코드) 번호 소제목 · [차트 위치] / [재무제표 이미지 자리]',
        '③ 마무리 — 리스크·기준 정리 → 고정 엔딩 → 면책 → 맨 하단 3대 칼럼 박스'
      ],
      planStatus: '테마 3단 양식입니다. 설계도에는 도입·전 종목 번호 소제목·3대 칼럼 박스만 잡힙니다.',
      toast: '🔥 테마·관련주 글 모드 — 3단 양식(비교표 없음)'
    },
    general: {
      label: '📝 일반 경제·투자 글',
      guide: '표·종목 강제 없이 <b>서술형 칼럼</b>. `>` 인용구 소제목 3~5개 + 핵심 차트/자료 1~2곳 + 고정 엔딩.',
      format: [
        '① 도입 — 확인된 뉴스 사실 3줄 훅',
        '② 본론 — 문제·맥락 → 기준·해석(70%) → 숫자 예시 1개',
        '③ 마무리 — 반대 시각·리스크 → 고정 엔딩 → 면책'
      ],
      planStatus: '일반 경제·투자 글입니다. 밸류체인 표·종목 개별 풀이 없이 칼럼 구조로 씁니다.',
      toast: '📝 일반 경제·투자 글 모드 — 표·종목 강제 없음'
    }
  };

  function savedMode() {
    try {
      return localStorage.getItem(MODE_KEY) === 'general' ? 'general' : 'theme';
    } catch (e) { return 'theme'; }
  }

  var state = {
    mode: savedMode(),
    status: null,
    config: {},
    usage: [],
    styles: [],
    links: [],
    keyword: '',
    subKeywords: [],
    kwRows: [],
    kwHidden: [],
    kwSort: 'rel',
    kwHiddenOpen: false,
    kwAuto: 0,
    // v1.0.29) 추천 키워드 1개 · 상위 1~3위 본문 해부 요약
    recommended: null,
    competitorSummary: null,
    kwTopics: [],
    kwOffTopic: 0,
    posts: [],
    total: 0,
    quotes: [],
    news: [],
    thumbs: [],
    quotes: [],
    faq: 'none',
    stockCheckNames: null,
    hotIssues: [],
    macroNews: [],
    macroInfo: null,
    macroRetry: 0,
    titles: [],
    titleIndex: -1,
    photos: [],
    linkSync: null,
    linkAutoCheck: 0,
    linkMap: null,
    linkPlan: null,
    lmPoll: null,
    lmSource: 'list',
    lmBusy: false,
    facts: null,
    plan: null,
    planTitle: '',
    styleDna: '',
    issueNews: null
  };

  /* ------------------------------------------------------------------ */
  /* 공통                                                               */
  /* ------------------------------------------------------------------ */

  function esc(v) {
    return String(v == null ? '' : v)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function num(v) {
    var n = Number(v || 0);
    return isFinite(n) ? n.toLocaleString('ko-KR') : '0';
  }

  async function api(path, opts) {
    opts = opts || {};
    var init = { method: opts.method || 'GET', headers: {} };
    if (opts.body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = typeof opts.body === 'string' ? opts.body : JSON.stringify(opts.body);
    }
    var res;
    try {
      res = await fetch(path, init);
    } catch (e) {
      throw new Error('로컬 서버에 연결하지 못했습니다. 창을 닫았다면 start_blog_studio.bat 을 다시 실행해 주세요.');
    }
    var data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!res.ok) {
      var msg = (data && (data.error || data.message)) || ('요청 실패 (HTTP ' + res.status + ')');
      var err = new Error(msg);
      err.hint = data && data.hint;
      err.status = res.status;
      throw err;
    }
    return data || {};
  }

  var toastTimer = null;
  function toast(msg, kind) {
    var el = $('toast');
    el.textContent = msg;
    el.className = 'toast show' + (kind ? ' ' + kind : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.className = 'toast'; }, 3400);
  }

  function setBusy(btn, busy, label) {
    if (!btn) return;
    if (busy) {
      if (!btn.dataset.label) btn.dataset.label = btn.textContent;
      btn.disabled = true;
      btn.textContent = label || '처리 중…';
    } else {
      btn.disabled = false;
      if (btn.dataset.label) btn.textContent = btn.dataset.label;
    }
  }

  function debounce(fn, ms) {
    var t = null;
    return function () {
      var args = arguments, self = this;
      clearTimeout(t);
      t = setTimeout(function () { fn.apply(self, args); }, ms);
    };
  }

  /* ------------------------------------------------------------------ */
  /* 초기화                                                             */
  /* ------------------------------------------------------------------ */

  document.addEventListener('DOMContentLoaded', function () {
    bind();
    boot();
  });

  async function boot() {
    setArticleMode(state.mode, true);
    try {
      var s = await api('/api/status');
      applyStatus(s);
    } catch (e) {
      toast(e.message, 'bad');
    }
    restoreDraft();
    updateSummary();
    loadHotIssues(false);
    loadMacroNews(false);
    loadLinkMap(true);
    refreshChecklist();
  }

  /* ------------------------------------------------------------------ */
  /* v1.0.19) 글 모드 — 테마·관련주 / 일반 경제·투자                     */
  /* ------------------------------------------------------------------ */

  function setArticleMode(mode, quiet) {
    var key = mode === 'general' ? 'general' : 'theme';
    state.mode = key;
    try { localStorage.setItem(MODE_KEY, key); } catch (e) { /* 사생활 모드 */ }
    Array.prototype.forEach.call(document.querySelectorAll('.mode-btn'), function (btn) {
      var on = btn.getAttribute('data-mode') === key;
      btn.classList.toggle('on', on);
      btn.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    var info = MODE_INFO[key];
    if ($('modeGuide')) $('modeGuide').innerHTML = info.guide;
    if ($('modeFormat')) {
      $('modeFormat').innerHTML = info.format.map(function (line) {
        return '<li>' + line + '</li>';
      }).join('');
    }
    if (!quiet) {
      // 모드가 바뀌면 추천 구조도 달라진다 — 예전 설계도는 버리고 다시 받게 한다
      state.plan = null;
      state.planTitle = '';
      if ($('planBox')) $('planBox').hidden = true;
      if ($('planStatus')) $('planStatus').textContent = info.planStatus;
    }
    updateSummary();
    refreshChecklist();
    if (!quiet) toast(info.toast, 'good');
  }

  function renderMigration(s) {
    var bar = $('migrateBar');
    if (!bar) return;
    var mig = (s && s.migration) || {};
    if (!mig.message) { bar.hidden = true; return; }
    bar.hidden = false;
    bar.innerHTML = '<b>💾 ' + esc(mig.message) + '</b> ' +
      '<span class="mini">새 버전을 풀어도 이 폴더의 설정을 그대로 이어 씁니다.</span> ' +
      '<button class="btn sm ghost" id="btnMigrateClose" type="button">닫기</button>';
    var close = $('btnMigrateClose');
    if (close) close.addEventListener('click', function () { bar.hidden = true; });
    if (!state.migrateToastShown) {
      state.migrateToastShown = true;
      toast(mig.message, 'good');
    }
  }

  /* 서버가 시작하면서 백그라운드로 내 블로그 글을 한 번 긁는다.
     그 결과가 늦게 도착하므로, 아직 동기화 기록이 없으면 몇 초 뒤 한 번만 상태를 다시 읽는다. */
  function watchAutoSync() {
    var sync = state.linkSync;
    if (!sync || sync.synced_at || state.linkAutoCheck >= 3) return;
    state.linkAutoCheck += 1;
    setTimeout(async function () {
      try {
        var s = await api('/api/status');
        var before = (state.links || []).length;
        applyStatus(s);
        if ((state.links || []).length !== before) updateSummary();
        if (!state.linkSync || !state.linkSync.synced_at) watchAutoSync();
      } catch (e) { /* 조용히 */ }
    }, 1500);
  }

  function applyStatus(s) {
    state.status = s;
    state.config = s.config || {};
    state.links = s.links || state.links;
    state.styles = s.styles || [];
    state.linkSync = s.links_sync || state.linkSync;
    renderUsage(s.usage || []);
    renderStyles();
    renderLinks();
    renderLinkSync();
    renderNotice(s.ready || {});
    renderMigration(s);
    renderMarket(s.market);
    if ($('lmUseAi')) {
      // v1.0.26) Gemini 또는 Groq(무료) 키가 하나라도 있으면 AI 다듬기가 켜진다
      var hasAi = !!(s.ready && s.ready.ai);
      var aiLabel = (s && s.ai_provider_label) || 'AI';
      $('lmUseAi').disabled = !hasAi;
      $('lmUseAi').checked = hasAi;
      if ($('lmUseAi').parentNode) {
        $('lmUseAi').parentNode.title = hasAi
          ? aiLabel + ' 로 문맥·삽입 위치·멘트를 다듬습니다.'
          : 'AI 키가 없어 문단 키워드 매칭으로 동작합니다. [API 설정]에서 Gemini 또는 Groq(무료) 키를 넣으면 켜집니다.';
      }
    }
    buildSettings();
    updateSummary();
    renderDna(state.config);
    watchAutoSync();
  }

  /* ------------------------------------------------------------------ */
  /* 사용량 게이지                                                      */
  /* ------------------------------------------------------------------ */

  function renderUsage(list) {
    if (!list || !list.length) { $('usageBar').innerHTML = ''; return; }
    state.usage = list;
    var html = list.map(function (u) {
      if (u.month_limit) {
        var pct = Math.max(0, Math.min(100, u.pct || 0));
        var cls = pct >= 90 ? 'gauge danger' : (pct >= 70 ? 'gauge warn' : 'gauge');
        var mp = Math.max(0, Math.min(100, u.month_pct || 0));
        var mtxt = '이번 달 ' + num(u.month) + '/' + num(u.month_limit);
        return '<div class="' + cls + '" title="' + esc(u.label) + (u.mode_label ? ' · ' + esc(u.mode_label) : '') +
          ' · 오늘 ' + num(u.day) + '/' + num(u.day_limit) + ' · ' + mtxt + '">' +
          '<div class="g-top"><span>' + esc(u.label) + '</span><b>' + num(u.day) + '/' + num(u.day_limit) + '</b></div>' +
          '<div class="g-bar"><i style="width:' + pct + '%"></i></div>' +
          '<div class="g-sub">' + mtxt + '</div></div>';
      }
      if (u.day_limit) {
        var pct = Math.max(0, Math.min(100, u.pct || 0));
        var cls = pct >= 90 ? 'gauge danger' : (pct >= 70 ? 'gauge warn' : 'gauge');
        var extra = u.short_limit
          ? ' · ' + (u.short_label || '분당') + ' ' + num(u.short) + '/' + num(u.short_limit)
          : (u.mode_label ? ' · ' + esc(u.mode_label) : '');
        return '<div class="' + cls + '" title="' + esc(u.label) + ' · 오늘 ' + num(u.day) + '/' + num(u.day_limit) +
          extra + '">' +
          '<div class="g-top"><span>' + esc(u.label) + '</span><b>' + num(u.day) + '/' + num(u.day_limit) + '</b></div>' +
          '<div class="g-bar"><i style="width:' + pct + '%"></i></div>' +
          (u.mode_label ? '<div class="g-sub">' + esc(u.mode_label) + '</div>' : '') + '</div>';
      }
      if (u.short_limit) {
        var p2 = Math.max(0, Math.min(100, u.pct || 0));
        var c2 = p2 >= 90 ? 'gauge danger' : (p2 >= 70 ? 'gauge warn' : 'gauge');
        return '<div class="' + c2 + '" title="' + esc(u.label) + ' · ' + (u.short_label || '시간당') +
          ' ' + num(u.short) + '/' + num(u.short_limit) + ' · 오늘 ' + num(u.day) + '회">' +
          '<div class="g-top"><span>' + esc(u.label) + '</span><b>' + num(u.short) + '/' + num(u.short_limit) + '</b></div>' +
          '<div class="g-bar"><i style="width:' + p2 + '%"></i></div></div>';
      }
      return '<div class="gauge plain" title="' + esc(u.label) + ' · 오늘 ' + num(u.day) + '회 (공식 한도 비공개)">' +
        '<div class="g-top"><span>' + esc(u.label) + '</span><b>' + num(u.day) + '회</b></div></div>';
    });
    $('usageBar').innerHTML = html.join('');
  }

  function renderMarket(market) {
    var el = $('marketTag');
    if (!market) { el.textContent = '–'; return; }
    el.textContent = market.label + (market.open ? ' · 시세 실시간' : '');
  }

  /* ------------------------------------------------------------------ */
  /* 키워드 분석                                                        */
  /* ------------------------------------------------------------------ */

  async function analyze() {
    var kw = $('kwInput').value.trim();
    if (!kw) { toast('키워드를 입력해 주세요.', 'bad'); $('kwInput').focus(); return; }
    var btn = $('btnAnalyze');
    setBusy(btn, true, '분석 중…');
    $('kwWarnings').hidden = true;
    try {
      // v1.0.32) 글 모드도 함께 보낸다 — 검색광고에 '대장주·관련주'를 지어내 보내지 않는 근거가 된다
      var r = await api('/api/keywords', { method: 'POST', body: { keyword: kw, mode: state.mode } });
      state.keyword = r.keyword || kw;
      state.posts = r.posts || [];
      state.total = r.total || 0;
      state.news = r.news || [];
      state.subKeywords = [];
      state.kwRows = r.rows || [];
      state.kwHidden = r.hidden || [];
      state.kwAuto = (r.autocomplete || []).length;
      state.kwHiddenOpen = false;
      // v1.0.29) 추천 세부 키워드 1개 — 처음 분석이면 자동으로 세부 키워드에 넣어 둔다
      state.recommended = r.recommended || null;
      state.competitorSummary = r.competitor_summary || null;
      state.kwTopics = r.topics || [];
      state.kwOffTopic = r.off_topic_count || 0;
      var pick = state.recommended && state.recommended.keyword;
      if (pick && pick !== state.keyword && !state.subKeywords.length) {
        state.subKeywords = [pick];
      }
      renderKeywordRows();
      renderKwFilter(r);
      renderRecommended();
      renderKwAnalysis(state.competitorSummary);
      renderPosts();
      renderNews();
      renderChips();
      renderWarnings($('kwWarnings'), r.warnings || []);
      renderUsage(r.usage || state.usage);
      var hints = (r.searchad_hints || []).join(' · ');
      var hintNote = (hints && hints !== state.keyword) ? ' · 검색광고 조회어 ' + hints : '';
      $('kwSummary').textContent = '‘' + state.keyword + '’ · 문서 ' + num(state.total) +
        '개 · 관련 세부키워드 ' + (r.rows || []).length + '개' +
        (r.hidden_count ? ' (무관 ' + r.hidden_count + '개 숨김)' : '') + hintNote;      updateSummary();
      saveDraft();
    } catch (e) {
      renderWarnings($('kwWarnings'), [e.message + (e.hint ? ' (' + e.hint + ')' : '')]);
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  function kwRowCompare(a, b) {
    if (state.kwSort === 'vol') return (Number(b.total) || 0) - (Number(a.total) || 0);
    var tier = (Number(a.tier) || 0) - (Number(b.tier) || 0);
    if (tier) return tier;
    return (Number(b.total) || 0) - (Number(a.total) || 0);
  }

  function kwBadgeHtml(r) {
    var tier = Number(r.tier);
    var label = String(r.match || '');
    if (!label) return '';
    if (tier >= 3) return '<span class="rel hid" title="기본 목록에서 숨긴 키워드">' + esc(label) + '</span>';
    var cls = tier === 0 ? 'rel' : (tier === 1 ? 'rel seed' : 'rel ctx');
    return '<span class="' + cls + '">' + esc(label) + '</span>';
  }

  function renderKeywordRows() {
    var tbody = $('kwRows');
    var rows = state.kwRows.slice().sort(kwRowCompare);
    var list = state.kwHiddenOpen ? rows.concat(state.kwHidden || []) : rows;
    if (!list.length) {
      tbody.innerHTML = '<tr class="empty"><td colspan="7">결과가 없습니다. 다른 키워드로 시도해 보세요.</td></tr>';
      return;
    }
    tbody.innerHTML = list.map(function (r) {
      var comp = String(r.competition || '');
      var dotCls = comp === '낮음' ? 'low' : (comp === '중간' ? 'mid' : (comp === '높음' ? 'high' : 'none'));
      // v1.0.6) 검색량을 못 받아 자동완성으로만 채운 행은 0 대신 – 로 둔다
      var unknown = r.vol_unknown ? '<span class="muted">–</span>' : null;
      var approx = r.approx && !r.vol_unknown ? '≈' : '';
      var volCell = function (v) { return unknown || (approx + num(v)); };
      var on = state.subKeywords.indexOf(r.keyword) >= 0 ? ' class="on"' : '';
      return '<tr data-kw="' + esc(r.keyword) + '"' + on + '>' +
        '<td>' + esc(r.keyword) + kwBadgeHtml(r) + '</td>' +
        '<td class="num">' + volCell(r.pc) + '</td>' +
        '<td class="num">' + volCell(r.mobile) + '</td>' +
        '<td class="num"><b>' + volCell(r.total) + '</b></td>' +
        '<td class="num">' + (r.docs == null ? '<span class="muted">–</span>' : num(r.docs)) + '</td>' +
        '<td class="num">' + (r.ratio == null ? '<span class="muted">–</span>' : Number(r.ratio).toFixed(1)) + '</td>' +
        '<td>' + (comp ? '<span class="dot ' + dotCls + '">' + esc(comp) + '</span>' : '<span class="dot none">–</span>') + '</td>' +
        '</tr>';
    }).join('');
  }

  /* v1.0.29) 검색량 표를 고르지 않아도 되게 — 추천 1개를 맨 위에 크게 보여준다 */
  function renderRecommended() {
    var box = $('kwPick');
    var pick = state.recommended || null;
    if (!box) return;
    if (!pick || !pick.keyword) {
      box.hidden = true;
      if ($('kwTableCount')) $('kwTableCount').textContent = '';
      return;
    }
    box.hidden = false;
    $('kwPickName').textContent = pick.keyword;
    $('kwPickWhy').textContent = pick.reason || '지금 쓰기 좋은 세부 키워드';
    var picked = state.subKeywords.indexOf(pick.keyword) >= 0;
    var btn = $('btnUseKeyword');
    if (pick.keyword === state.keyword) {
      btn.disabled = true;
      btn.textContent = '메인 키워드와 같습니다';
      btn.classList.remove('primary');
    } else {
      btn.disabled = false;
      btn.textContent = picked ? '세부 키워드에서 빼기' : '세부 키워드로 넣기';
      btn.classList.toggle('primary', !picked);
    }
    var count = (state.kwRows || []).length;
    if ($('kwTableCount')) {
      $('kwTableCount').textContent = count
        ? '· 주제에 맞는 ' + count + '개'
        : '· 결과 없음';
    }
  }

  function useRecommendedKeyword() {
    var pick = state.recommended || {};
    var kw = pick.keyword;
    if (!kw) return;
    var i = state.subKeywords.indexOf(kw);
    if (i >= 0) state.subKeywords.splice(i, 1);
    else {
      state.subKeywords.unshift(kw);
      if (state.subKeywords.length > 3) state.subKeywords.length = 3;
    }
    renderChips();
    renderRecommended();
    updateSummary();
    saveDraft();
    toast(i >= 0 ? '세부 키워드에서 뺐습니다.' : '‘' + kw + '’를 세부 키워드로 넣었습니다.', 'ok');
  }

  function copyRecommendedKeyword() {
    var kw = (state.recommended || {}).keyword;
    if (!kw) return;
    var done = function () { toast('‘' + kw + '’ 복사했습니다.', 'ok'); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(kw).then(done, function () {
        $('kwInput').value = kw;
        toast('복사가 안 돼 입력창에 넣었습니다.', 'ok');
      });
      return;
    }
    $('kwInput').value = kw;
    toast('복사 대신 입력창에 넣었습니다.', 'ok');
  }

  /* v1.0.29) 상위 1~3위 본문 해부 — 파이썬 요약 2~3줄 (AI 호출 0회) */
  function renderKwAnalysis(summary) {
    var box = $('kwAnalysis');
    if (!box) return;
    var lines = (summary && summary.lines) || [];
    if (!summary || !summary.count || !lines.length) {
      box.hidden = true;
      box.innerHTML = '';
      return;
    }
    box.hidden = false;
    box.innerHTML = '<div class="kwa-head">🔬 상위 ' + summary.count + '개 글 본문 해부 <span class="hint">(파이썬 로컬 분석 · AI 호출 없음)</span></div>' +
      lines.map(function (line) {
        var bad = line.indexOf('빠진 점') === 0;
        return '<div class="kwa-line' + (bad ? ' bad' : '') + '">' + esc(line) + '</div>';
      }).join('');
  }

  function renderKwFilter(r) {
    var hidden = Number((r && r.hidden_count) || (state.kwHidden || []).length);
    var note = $('kwFilterNote');
    if (note) {
      var base = (state.kwAuto ? '네이버 자동완성 ' + state.kwAuto + '개 반영 · ' : '') + '관련도 높은 순';
      note.innerHTML = hidden
        ? base + ' · 관련 없는 키워드 <b>' + hidden + '개</b> 숨김'
        : base;
      if (state.kwTopics && state.kwTopics.length) {
        note.innerHTML += ' · 주제어 <b>' + esc(state.kwTopics.join('·')) + '</b> 있는 키워드만';
      }
    }
    var toggle = $('kwToggleHidden');
    if (toggle) {
      toggle.hidden = !hidden;
      toggle.textContent = state.kwHiddenOpen ? '제외된 키워드 숨기기' : '제외된 키워드 보기';
      toggle.classList.toggle('on', state.kwHiddenOpen);
    }
    $('kwSortRel').classList.toggle('on', state.kwSort !== 'vol');
    $('kwSortVol').classList.toggle('on', state.kwSort === 'vol');
  }

  function setKwSort(mode) {
    state.kwSort = mode;
    renderKeywordRows();
    renderKwFilter(null);
  }

  function toggleKwHidden() {
    state.kwHiddenOpen = !state.kwHiddenOpen;
    renderKeywordRows();
    renderKwFilter(null);
  }

  function pickKeyword(kw) {
    var i = state.subKeywords.indexOf(kw);
    if (i >= 0) state.subKeywords.splice(i, 1);
    else {
      state.subKeywords.push(kw);
      if (state.subKeywords.length > 3) state.subKeywords.shift();
    }
    renderChips();
    Array.prototype.forEach.call($('kwRows').querySelectorAll('tr[data-kw]'), function (tr) {
      tr.classList.toggle('on', state.subKeywords.indexOf(tr.getAttribute('data-kw')) >= 0);
    });
    updateSummary();
    saveDraft();
  }

  function renderChips() {
    var box = $('pickChips');
    if (!state.keyword) { box.innerHTML = ''; return; }
    var html = ['<span class="chip on" title="메인 키워드">' + esc(state.keyword) + '</span>'];
    state.subKeywords.forEach(function (k) {
      html.push('<span class="chip" data-sub="' + esc(k) + '">' + esc(k) + ' <span class="x">×</span></span>');
    });
    box.innerHTML = html.join('');
  }

  function renderPosts() {
    var box = $('topPosts');
    if (!state.posts.length) {
      box.innerHTML = '<p class="muted">상위 글을 가져오지 못했습니다. (네이버 오픈API 키가 필요합니다)</p>';
      return;
    }
    box.innerHTML = state.posts.map(function (p, i) {
      var ex = p.excerpt
        ? '<details><summary>본문 일부 보기</summary><div class="excerpt">' + esc(p.excerpt) + '</div></details>'
        : '';
      // v1.0.29) 글자 수·소제목·표·Q&A·수치는 파이썬이 본문에서 뽑은 값
      var a = p.analysis;
      var meta = '';
      if (a && a.chars) {
        var bits = [num(a.chars) + '자', '소제목 ' + num(a.subhead_count) + '개'];
        if (a.has_table) bits.push('표');
        if (a.has_qa) bits.push('Q&A');
        bits.push('수치 ' + num(a.numbers) + '개');
        meta = '<div class="p-meta">' + bits.join(' · ') + '</div>' +
          (a.flow ? '<div class="p-flow">흐름: ' + esc(a.flow) + '</div>' : '');
      }
      return '<div class="post"><div class="p-top"><span class="rank">' + (i + 1) + '</span><div>' +
        '<a class="p-title" href="' + esc(p.link) + '" target="_blank" rel="noopener">' + esc(p.title) + '</a>' +
        '<p class="p-desc">' + esc(p.description || '') + '</p></div></div>' + meta + ex + '</div>';
    }).join('');
  }

  function renderWarnings(box, list) {
    if (!box) return;
    var items = (list || []).filter(Boolean);
    if (!items.length) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    box.innerHTML = items.map(function (m) { return '• ' + esc(m); }).join('<br>');
  }

  /* ------------------------------------------------------------------ */
  /* 오늘 핫이슈 + 최신 뉴스                                              */
  /* ------------------------------------------------------------------ */

  async function loadHotIssues(force) {
    var btn = $('btnHotIssues');
    if (force) setBusy(btn, true, '뉴스 읽는 중…');
    try {
      var r = force
        ? await api('/api/hot-issues', { method: 'POST', body: { refresh: true } })
        : await api('/api/hot-issues');
      state.hotIssues = r.issues || [];
      renderHotIssues(r);
      if (r.usage) renderUsage(r.usage);
    } catch (e) {
      $('hotInfo').className = 'hotinfo bad';
      $('hotInfo').textContent = '핫이슈를 못 가져왔습니다: ' + e.message;
      if (force) toast(e.message, 'bad');
    } finally {
      if (force) setBusy(btn, false);
    }
  }

  function renderHotIssues(r) {
    var box = $('hotChips');
    var info = $('hotInfo');
    var issues = (r && r.issues) || [];
    if (!issues.length) {
      box.innerHTML = '';
      info.className = 'hotinfo';
      info.textContent = (r && r.empty)
        ? '[오늘 증시·경제 핫이슈 5선] 오늘 뉴스에서 5개를 뽑습니다 — 버튼을 누르세요'
        : '핫이슈가 없습니다. 다시 눌러 보세요.';
      return;
    }
    box.innerHTML = issues.map(function (issue) {
      var sample = (issue.titles || []).join(' / ');
      var on = state.keyword === issue.keyword ? ' active' : '';
      return '<span class="chip' + on + '" data-hot="' + esc(issue.keyword) + '" title="' + esc(sample) + '">' +
        esc(issue.keyword) + ' <span class="n">' + num(issue.hits) + '</span></span>';
    }).join('');
    info.className = 'hotinfo ok';
    var when = r.as_of ? r.as_of.slice(11) : '';
    info.textContent = '기준 ' + when + ' · ' + (r.source_label || '뉴스') + ' · 기사 ' + num(r.checked || 0) + '건 확인' +
      ((r.cached) ? ' (저장된 결과)' : '');
    if (r.warnings && r.warnings.length) info.title = r.warnings.join('\n');
    else info.removeAttribute('title');
  }

  function pickHotIssue(keyword) {
    if (!keyword) return;
    $('kwInput').value = keyword;
    state.keyword = keyword;
    saveDraft();
    analyze();
  }

  /* ------------------------------------------------------------------ */
  /* 정책·거시 빅이슈 속보 (v1.0.5)                                     */
  /* ------------------------------------------------------------------ */

  async function loadMacroNews(force) {
    var btn = $('btnMacroRefresh');
    if (force) setBusy(btn, true, '4갈래 쿼리 확인 중…');
    try {
      var r = force
        ? await api('/api/macro-news/refresh', { method: 'POST', body: { refresh: true } })
        : await api('/api/macro-news');
      renderMacroNews(r);
      if (r.usage) renderUsage(r.usage);
      // 서버가 켜지자마자 도는 첫 수집이 아직이면 몇 초 뒤 한 번 더 읽어온다
      if (!(r.issues || []).length && (r.auto || {}).running && state.macroRetry < 4) {
        state.macroRetry += 1;
        setTimeout(function () { loadMacroNews(false); }, 3000);
      } else if ((r.issues || []).length) {
        state.macroRetry = 0;
      }
      if (force) {
        var n = (r.issues || []).length;
        toast(n ? '정책·거시 속보 ' + n + '건을 확인했습니다.' : '새로 잡힌 정책·거시 속보가 없습니다.', n ? 'good' : null);
      }
    } catch (e) {
      $('macroState').className = 'macro-state bad';
      $('macroState').textContent = '속보를 못 가져왔습니다: ' + e.message;
      if (force) toast(e.message, 'bad');
    } finally {
      if (force) setBusy(btn, false);
    }
  }

  function renderMacroNews(r) {
    r = r || {};
    state.macroInfo = r;
    state.macroNews = r.issues || [];
    var auto = r.auto || {};
    var issues = state.macroNews;
    var grid = $('macroGrid');

    // 4갈래 쿼리 안내 칩
    var queries = r.queries || [];
    $('macroQueries').innerHTML = queries.map(function (q) {
      return '<span class="mq" title="자동 감지 쿼리">' + esc(q) + '</span>';
    }).join('');

    // 자동 감지 상태
    var autoOn = !!auto.running;
    $('macroAuto').className = 'macro-auto' + (autoOn ? ' on' : ' off');
    $('macroAuto').textContent = autoOn
      ? '자동 감지 ON (' + (auto.interval_label || '15분마다') + ')'
      : (auto.enabled ? '자동 감지 대기 중 (' + (auto.interval_label || '15분마다') + ')' : '자동 감지 OFF');
    $('macroAuto').title = auto.last_run
      ? '마지막 자동 확인 ' + auto.last_run + (auto.last_error ? ' · ' + auto.last_error : '')
      : '프로그램이 켜져 있는 동안 자동으로 다시 확인합니다.';

    $('macroTime').textContent = '마지막 확인 ' + (r.as_of || '–') + (r.cached ? ' (저장분)' : '');

    if (issues.length) {
      var win = r.window_hours ? '최근 ' + r.window_hours + '시간' : '최근 기사';
      $('macroState').className = 'macro-state ok';
      $('macroState').textContent = '속보 카드 ' + issues.length + '개';
      $('macroMeta').textContent = [r.source_label || '', win + ' ' + num(r.checked || 0) + '건 확인',
        r.recent_count ? '24시간 내 ' + num(r.recent_count) + '건' : ''].filter(Boolean).join(' · ');
    } else {
      $('macroState').className = 'macro-state';
      $('macroState').textContent = autoOn ? '첫 수집 중…' : '수집된 속보 없음';
      $('macroMeta').textContent = '국무회의·금융위·공매도·연준 — 밤사이 정책 뉴스를 4갈래로 모아 굵직한 이슈만 봅니다';
    }

    if (!issues.length) {
      grid.innerHTML = '<div class="macro-empty">' +
        (autoOn
          ? '아직 저장된 속보가 없습니다. 자동 감지가 ' + esc(auto.interval_label || '15분마다') +
            ' 다시 확인합니다 — [지금 새로고침]을 누르면 바로 가져옵니다.'
          : '아직 저장된 속보가 없습니다. [지금 새로고침]을 눌러 주세요.') +
        '</div>';
      renderWarnings($('macroWarnings'), r.warnings || []);
      return;
    }

    grid.innerHTML = issues.map(function (issue, i) {
      var kws = (issue.keywords || []).map(function (k) {
        return '<span class="mc-kw">' + esc(k) + '</span>';
      }).join('');
      var arts = (issue.articles || []).map(function (a) {
        return '<li><a href="' + esc(a.link) + '" target="_blank" rel="noopener">' + esc(a.title) + '</a>' +
          '<span class="a-meta">' + esc([a.press, a.pub_text].filter(Boolean).join(' · ')) + '</span></li>';
      }).join('');
      return '<article class="macro-card" data-macro-card="' + i + '">' +
        '<div class="mc-top">' +
        '<span class="mc-press">' + esc(issue.press_label || '') + '</span>' +
        '<span class="mc-time">' + esc(issue.latest_short || issue.latest_at || '') + '</span></div>' +
        '<a class="mc-title" href="' + esc(issue.link) + '" target="_blank" rel="noopener">' + esc(issue.title) + '</a>' +
        (kws ? '<div class="mc-kws">' + kws + '</div>' : '') +
        (issue.summary ? '<p class="mc-sum">' + esc(issue.summary) + '</p>' : '') +
        '<div class="mc-actions">' +
        '<button class="btn xs primary" type="button" data-macro-kw="' + esc(issue.keyword) + '">이 주제로 키워드 분석</button>' +
        '<button class="btn xs ghost" type="button" data-macro-memo="' + i + '">이 이슈로 글감 넣기</button>' +
        '</div>' +
        ((issue.articles || []).length > 1
          ? '<details class="mc-arts"><summary>관련 기사 ' + num(issue.article_count) + '건 보기' +
            ((issue.presses || []).length ? ' · ' + esc((issue.presses || []).join(', ')) : '') +
            '</summary><ul>' + arts + '</ul></details>'
          : '') +
        '</article>';
    }).join('');
    renderWarnings($('macroWarnings'), r.warnings || []);
  }

  function analyzeMacroTopic(keyword) {
    keyword = String(keyword || '').trim();
    if (!keyword) { toast('분석할 키워드가 없습니다.', 'bad'); return; }
    $('kwInput').value = keyword;
    state.keyword = keyword;
    state.subKeywords = [];
    renderChips();
    saveDraft();
    $('cardKeyword').scrollIntoView({ behavior: 'smooth', block: 'start' });
    analyze();
  }

  function fillMacroMemo(idx) {
    var issue = (state.macroNews || [])[idx];
    if (!issue) { toast('속보를 찾지 못했습니다. 새로고침 후 다시 눌러 주세요.', 'bad'); return; }
    var memo = $('memoInput');
    if (memo.value.indexOf(issue.title) >= 0) {
      toast('이미 글감에 들어 있는 이슈입니다.');
      memo.focus();
      return;
    }
    var block = '[정책·거시 속보] ' + issue.title +
      '\n· ' + [issue.press_label, issue.article_count ? '기사 ' + issue.article_count + '건' : '',
        issue.latest_short ? '최신 ' + issue.latest_short : ''].filter(Boolean).join(' · ') +
      ((issue.keywords || []).length ? '\n· 키워드: ' + (issue.keywords || []).join(', ') : '') +
      (issue.summary ? '\n· 요약: ' + issue.summary : '') +
      (issue.link ? '\n· 원문: ' + issue.link : '');
    var cur = memo.value.trim();
    memo.value = cur ? (cur + '\n\n' + block) : block;
    saveDraft();
    memo.scrollIntoView({ behavior: 'smooth', block: 'center' });
    memo.focus();
    toast('④번 [내 생각 · 꼭 들어갈 내용]에 이 속보를 넣었습니다.', 'good');
  }

  /* v1.0.11) 예전에는 뉴스가 0건일 때 부모(#newsBox)의 innerHTML 을 통째로 비워
     그 안의 #newsList 까지 DOM 에서 사라졌다. 그러면 다음 검색에서 $('newsList') 가 null 이 되어
     "Cannot set properties of null (setting 'innerHTML')" 오류가 났다.
     이제는 목록 요소(#newsList)만 비우고, 부모·목록 요소가 없어도 조용히 넘어간다. */
  function renderNews() {
    var box = $('newsBox');
    var newsListEl = $('newsList');
    var list = state.news || [];
    if (newsListEl) newsListEl.innerHTML = '';
    if (!list.length) {
      if (box) box.hidden = true;
      return;
    }
    if (!box || !newsListEl) return;
    box.hidden = false;
    newsListEl.innerHTML = list.map(function (n) {
      var meta = [n.pub_text, n.press].filter(Boolean).join(' · ');
      return '<div class="news-item"><a href="' + esc(n.link) + '" target="_blank" rel="noopener">' +
        esc(n.title) + '</a>' + (n.description ? '<div class="n-desc">' + esc(n.description) + '</div>' : '') +
        '<div class="n-meta">' + esc(meta) + '</div></div>';
    }).join('');
  }

  /* ------------------------------------------------------------------ */
  /* 내 스타일                                                          */
  /* ------------------------------------------------------------------ */

  function renderStyles() {
    var box = $('styleList');
    var list = state.styles || [];
    $('styleCount').textContent = list.length + '개';
    if (!list.length) {
      box.innerHTML = '<p class="muted">아직 스타일 파일이 없습니다. .txt / .md 를 올려 주세요.</p>';
      return;
    }
    var checked = JSON.parse(localStorage.getItem('trader315.styles.checked') || 'null');
    box.innerHTML = list.map(function (s) {
      var on = checked ? checked.indexOf(s.name) >= 0 : true;
      return '<div class="style-item' + (s.sample ? ' sample' : '') + '" data-name="' + esc(s.name) + '">' +
        '<input class="cb" type="checkbox"' + (on ? ' checked' : '') + ' aria-label="' + esc(s.name) + ' 학습 사용">' +
        '<div class="s-body"><div class="s-name" title="' + esc(s.name) + '">' + esc(s.name) + '</div>' +
        '<div class="s-meta">' + num(s.chars) + '자 · ' + esc(s.mtime) + (s.sample ? ' · 기본 제공' : '') + '</div>' +
        '<div class="s-prev">' + esc(s.preview || '') + '</div></div>' +
        '<button class="btn xs ghost" data-del="' + esc(s.name) + '" type="button">삭제</button>' +
        '</div>';
    }).join('');
  }

  function checkedStyles(persist) {
    var out = [];
    Array.prototype.forEach.call($('styleList').querySelectorAll('.style-item'), function (item) {
      var cb = item.querySelector('input.cb');
      if (cb && cb.checked) out.push(item.getAttribute('data-name'));
    });
    if (persist) localStorage.setItem('trader315.styles.checked', JSON.stringify(out));
    return out;
  }

  /* ------------------------------------------------------------------ */
  /* v1.0.15) 내 말투 DNA — 과거 글 문장을 베끼지 않고 규칙만 뽑아 쓴다      */
  /* ------------------------------------------------------------------ */

  function renderDna(cfg) {
    var style = (cfg && cfg.style) || {};
    var dna = style.dna || '';
    state.styleDna = dna;
    if (!dna) {
      if ($('dnaSaved')) $('dnaSaved').textContent = '아직 뽑은 말투 DNA가 없습니다.';
      return;
    }
    if ($('dnaResult') && !$('dnaResult').value.trim()) $('dnaResult').value = dna;
    var bits = ['저장된 규칙 ' + dna.split('\n').filter(function (l) { return l.trim(); }).length + '줄'];
    if (style.updated) bits.push(style.updated + ' 추출');
    if (style.sources) bits.push(style.sources + '편에서 추출');
    if ($('dnaSaved')) $('dnaSaved').textContent = bits.join(' · ') + ' — 원고 생성에 자동 적용됩니다.';
    if ($('dnaStatus') && $('dnaStatus').dataset.done !== '1') {
      $('dnaStatus').textContent = '이미 뽑아 둔 말투 DNA가 있습니다. 새 글을 넣고 다시 뽑으면 덮어씁니다.';
    }
  }

  function dnaInputTexts() {
    var raw = ($('dnaInput') ? $('dnaInput').value : '').trim();
    if (!raw) return [];
    // 빈 줄 두 칸 이상 또는 --- 로 글을 나눈다 (1~5편)
    return raw.split(/\n\s*\n\s*\n+|\n-{3,}\n/).map(function (t) { return t.trim(); }).filter(Boolean).slice(0, 5);
  }

  async function extractStyleDna() {
    var btn = $('btnStyleDna');
    var texts = dnaInputTexts();
    setBusy(btn, true, '말투 뽑는 중… 10~30초');
    if ($('dnaStatus')) $('dnaStatus').textContent = '과거 글에서 문체 규칙만 뽑고 있습니다. 원문 문장은 버립니다.';
    try {
      var r = await api('/api/style-dna', {
        method: 'POST',
        body: { texts: texts, styleNames: checkedStyles() }
      });
      $('dnaResult').value = r.dna || '';
      state.styleDna = r.dna || '';
      if ($('dnaStatus')) {
        $('dnaStatus').dataset.done = '1';
        $('dnaStatus').textContent = (r.lines || []).length + '줄 규칙을 뽑아 저장했습니다. 아래에서 직접 고쳐도 됩니다.';
      }
      if ($('dnaSaved')) $('dnaSaved').textContent = '저장됨 · ' + (r.updated || '') + ' · ' + (r.sources || 0) + '편에서 추출' + (r.warning ? ' · ' + r.warning : '');
      toast('말투 DNA ' + (r.lines || []).length + '줄을 뽑았습니다.', 'good');
      if (r.usage) renderUsage(r.usage);
    } catch (e) {
      if ($('dnaStatus')) $('dnaStatus').textContent = e.message;
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  async function saveStyleDna() {
    var text = ($('dnaResult') ? $('dnaResult').value : '').trim();
    if (!text) {
      toast('저장할 말투 DNA 규칙이 없습니다.', 'bad');
      return;
    }
    try {
      var r = await api('/api/config', { method: 'POST', body: { style: { dna: text } } });
      state.styleDna = text;
      state.config = r.config || state.config;
      renderDna(state.config);
      if ($('dnaSaved')) $('dnaSaved').textContent = '직접 고진 규칙을 저장했습니다 — 원고 생성에 적용됩니다.';
      toast('말투 DNA를 저장했습니다.', 'good');
    } catch (e) {
      toast(e.message, 'bad');
    }
  }

  /* ------------------------------------------------------------------ */
  /* v1.0.15) '내 생각' 이슈 → 실제 뉴스 먼저 보기                        */
  /* ------------------------------------------------------------------ */

  function renderIssueNews(data) {
    var box = $('issueNewsList');
    if (!box) return;
    var items = (data && data.items) || [];
    var queries = (data && data.queries) || [];
    if (!items.length) {
      box.innerHTML = queries.length
        ? '<p class="muted">검색어 ' + esc(queries.join(' / ')) + ' 로 넣었지만 기사를 찾지 못했습니다. 원고는 확인된 사실만 쓰도록 돌아갑니다.</p>'
        : '<p class="muted">이슈 검색어를 찾지 못했습니다. \'내 생각\'에 기사에 나온 기업명·지역을 적으면 더 잘 찾습니다.</p>';
      return;
    }
    box.innerHTML = '<div class="issue-news-head">검색어 <b>' + esc(queries.join(' / ')) + '</b> · 기사 ' + items.length + '건</div>' +
      items.map(function (it, i) {
        var tail = [it.press, it.pub_text].filter(Boolean).join(' · ');
        return '<div class="issue-news-item"><b>' + (i + 1) + '.</b> ' + esc(it.title || '') +
          (tail ? ' <span class="in-meta">(' + esc(tail) + ')</span>' : '') +
          (it.description ? '<div class="in-desc">' + esc(it.description) + '</div>' : '') + '</div>';
      }).join('') +
      (((data && data.warnings) || []).length
        ? '<div class="issue-news-warn">' + ((data.warnings) || []).map(function (m) { return '• ' + esc(m); }).join('<br>') + '</div>'
        : '');
  }

  async function loadIssueNews() {
    var memo = ($('memoInput') ? $('memoInput').value : '').trim();
    if (!memo) {
      toast('먼저 ④번 [내 생각 · 꼭 들어갈 내용]에 이슈를 적어 주세요.', 'bad');
      $('memoInput').focus();
      return;
    }
    var btn = $('btnIssueNews');
    setBusy(btn, true, '찾는 중…');
    if ($('issueNewsStatus')) $('issueNewsStatus').textContent = '네이버 뉴스 + 구글 뉴스에서 실제 기사를 찾고 있습니다.';
    try {
      var r = await api('/api/issue-news', {
        method: 'POST',
        body: { memo: memo, keyword: state.keyword || '' }
      });
      state.issueNews = r;
      state.issueNewsMemo = memo;
      renderIssueNews(r);
      var bits = ['기사 ' + ((r.items || []).length) + '건'];
      if ((r.uncertain || []).length) bits.push('불확실 수치 ' + r.uncertain.join(', ') + ' 는 기사에 없으면 쓰지 않습니다');
      if ($('issueNewsStatus')) $('issueNewsStatus').textContent = bits.join(' · ');
    } catch (e) {
      if ($('issueNewsStatus')) $('issueNewsStatus').textContent = e.message;
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  async function uploadStyleFiles(files) {
    if (!files || !files.length) return;
    var okCount = 0, errs = [];
    for (var i = 0; i < files.length; i++) {
      var file = files[i];
      try {
        var b64 = await readBase64(file);
        var r = await api('/api/styles', { method: 'POST', body: { name: file.name, contentBase64: b64 } });
        state.styles = r.styles || state.styles;
        rememberStyle(r.name || file.name);
        okCount++;
      } catch (e) {
        errs.push(file.name + ': ' + e.message);
      }
    }
    renderStyles();
    updateSummary();
    if (okCount) toast(okCount + '개 파일을 스타일에 추가했습니다.', 'good');
    if (errs.length) toast(errs.join(' / '), 'bad');
  }

  function rememberStyle(name) {
    var cur = null;
    try { cur = JSON.parse(localStorage.getItem('trader315.styles.checked') || 'null'); } catch (e) { cur = null; }
    if (!cur) return;
    if (cur.indexOf(name) < 0) cur.push(name);
    localStorage.setItem('trader315.styles.checked', JSON.stringify(cur));
  }

  function forgetStyle(name) {
    var cur = null;
    try { cur = JSON.parse(localStorage.getItem('trader315.styles.checked') || 'null'); } catch (e) { cur = null; }
    if (!cur) return;
    localStorage.setItem('trader315.styles.checked', JSON.stringify(cur.filter(function (n) { return n !== name; })));
  }

  function readBase64(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () {
        var s = String(reader.result || '');
        resolve(s.substring(s.indexOf(',') + 1));
      };
      reader.onerror = function () { reject(new Error('파일을 읽지 못했습니다.')); };
      reader.readAsDataURL(file);
    });
  }

  async function deleteStyle(name) {
    if (!confirm('"' + name + '" 스타일 파일을 삭제할까요? (PC의 data/styles 폴더에서 지워집니다)')) return;
    try {
      var r = await api('/api/styles/delete', { method: 'POST', body: { name: name } });
      state.styles = r.styles || [];
      forgetStyle(name);
      renderStyles();
      updateSummary();
      toast('삭제했습니다.');
    } catch (e) { toast(e.message, 'bad'); }
  }

  async function learnStyle(url, cardBtn) {
    url = String(url || '').trim();
    if (!url) {
      toast('학습할 블로그 글 주소를 넣어 주세요.', 'bad');
      $('learnUrl').focus();
      return;
    }
    var btn = $('btnLearnUrl');
    setBusy(btn, true, '학습 중…');
    if (cardBtn) setBusy(cardBtn, true, '학습 중…');
    $('learnStatus').className = 'hint';
    $('learnStatus').textContent = '글 본문을 읽어 인용구·사진 위치·링크를 뽑는 중입니다…';
    try {
      var r = await api('/api/styles/learn', { method: 'POST', body: { url: url } });
      state.styles = r.styles || state.styles;
      rememberStyle(r.name);
      renderStyles();
      updateSummary();
      var c = r.counts || {};
      $('learnStatus').className = 'hint ok';
      $('learnStatus').textContent = '저장: ' + r.name + ' · 소제목 ' + num(c.quote || 0) + ' · 사진 ' + num(c.image || 0) +
        ' · 링크 ' + num(c.link || 0) + ' · 본문 ' + num(c.text || 0) + '문단 · ' + num(r.chars) + '자' +
        (r.created === false ? ' (같은 글을 새로 학습)' : '');
      toast('스타일 학습 완료 — 체크해서 원고에 반영하세요.', 'good');
      $('learnUrl').value = '';
      saveDraft();
    } catch (e) {
      $('learnStatus').className = 'warnbox';
      $('learnStatus').textContent = '학습 실패: ' + e.message + (e.hint ? ' (' + e.hint + ')' : '');
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
      if (cardBtn) setBusy(cardBtn, false);
    }
  }

  /* ------------------------------------------------------------------ */
  /* 종목 수치                                                          */
  /* ------------------------------------------------------------------ */

  async function loadStocks() {
    var q = $('stockInput').value.trim();
    if (!q) { toast('종목명을 입력해 주세요.', 'bad'); return; }
    var btn = $('btnStocks');
    setBusy(btn, true, '가져오는 중…');
    $('stockErrors').hidden = true;
    try {
      var r = await api('/api/stocks', { method: 'POST', body: { queries: q } });
      state.quotes = r.quotes || [];
      renderQuotes(r.quotes || [], r.errors || []);
      renderUsage(r.usage || state.usage);
      if (r.market) renderMarket(r.market);
      $('stockBlockInfo').textContent = state.quotes.length
        ? state.quotes.length + '종목이 원고 프롬프트에 자동 첨부됩니다.'
        : '';
      updateSummary();
      saveDraft();
    } catch (e) {
      toast(e.message, 'bad');
      renderWarnings($('stockErrors'), [e.message]);
    } finally {
      setBusy(btn, false);
    }
  }

  async function findRelatedStocks() {
    var raw = $('stockInput').value.trim();
    var parts = raw.split(/[,，\n]+/).map(function (x) { return x.trim(); }).filter(Boolean);
    // 입력창에 테마명 하나만 있으면 그것을, 아니면 ①번 키워드를 테마로 본다
    var theme = (parts.length === 1 ? parts[0] : '') || (state.keyword || '').trim();
    if (!theme) {
      toast('①번 키워드나 ③번 입력창에 테마명을 넣어 주세요. (예: 2차전지, 로봇, 반도체)', 'bad');
      $('stockInput').focus();
      return;
    }
    var btn = $('btnRelatedStocks');
    setBusy(btn, true, '관련주 찾는 중…');
    $('stockErrors').hidden = true;
    $('relatedHint').textContent = '‘' + theme + '’ 테마에서 종목을 찾고 있습니다…';
    try {
      var r = await api('/api/stocks/discover', { method: 'POST', body: { theme: theme, limit: 20 } });
      var quotes = r.quotes || [];
      if (!quotes.length) { toast('관련주를 찾지 못했습니다.', 'bad'); return; }
      state.quotes = quotes;
      $('stockInput').value = quotes.map(function (q) { return q.name; }).join(', ');
      renderQuotes(quotes, r.errors || []);
      renderUsage(r.usage || state.usage);
      if (r.market) renderMarket(r.market);
      $('stockBlockInfo').textContent = quotes.length + '종목이 원고 프롬프트에 자동 첨부됩니다.';
      var themeNames = (r.themes || []).map(function (t) { return t.name; }).join(' · ');
      $('relatedHint').textContent = '‘' + theme + '’ → ' + quotes.length + '종목' +
        (themeNames ? ' · 테마: ' + themeNames : '') + ' · ' + (r.source_label || '자동') +
        ' · 입력창에서 빼거나 더한 뒤 [현재 시세 가져오기]를 누르면 그 목록으로 다시 잰다.';
      renderWarnings($('stockErrors'), (r.warnings || []).concat((r.errors || []).map(function (e) {
        return e.query + ': ' + e.message;
      })));
      toast(quotes.length + '개 관련주를 찾았습니다. 입력창에서 빼거나 더한 뒤 [현재 시세 가져오기]를 누르세요.', 'good');
      updateSummary();
      saveDraft();
    } catch (e) {
      toast(e.message, 'bad');
      renderWarnings($('stockErrors'), [e.message]);
      $('relatedHint').textContent = '관련주를 찾지 못했습니다: ' + e.message;
    } finally {
      setBusy(btn, false);
    }
  }

  function renderQuotes(quotes, errors) {
    var tbody = $('stockRows');
    if (!quotes || !quotes.length) {
      tbody.innerHTML = '<tr class="empty"><td colspan="6">가져온 시세가 없습니다.</td></tr>';
    } else {
      tbody.innerHTML = quotes.map(function (q) {
        var up = Number(q.ratio) > 0;
        var color = Number(q.ratio) > 0 ? '#dc2626' : (Number(q.ratio) < 0 ? '#2563eb' : '#6b7280');
        // v1.0.10) 거래대금은 최근 1개월 최대값과 그 날짜를 함께 보여준다 (작은 줄에 오늘 값)
        var tvCell = q.max_trading_value_1m_text
          ? '<b>' + esc(q.max_trading_value_1m_text) + '</b>' +
            '<div class="mini">' + esc(q.max_trading_value_1m_date_text || '') +
            (q.max_trading_value_1m_today ? ' · 오늘' : '') + ' · 오늘 ' + esc(q.trading_value_text) + '</div>'
          : '<span class="muted">' + esc(q.max_trading_value_1m_label || q.trading_value_text) + '</span>' +
            (q.max_trading_value_1m_label && q.trading_value_text !== '장 시작 전'
              ? '<div class="mini">오늘 ' + esc(q.trading_value_text) + '</div>' : '');
        return '<tr>' +
          '<td><button type="button" class="sd-jump" data-sd-stock="' + esc(q.code) + '" title="차트·재무제표 열기"><b>' + esc(q.name) + '</b></button> <span class="muted">' + esc(q.code) + '</span></td>' +
          '<td class="num">' + esc(q.price_text) + '</td>' +
          '<td class="num" style="color:' + color + ';font-weight:700">' + esc(q.ratio_text) + '</td>' +
          '<td class="num">' + esc(q.market_value_text) + '</td>' +
          '<td class="num">' + tvCell + '</td>' +
          '<td><span class="dot ' + (q.status === 'OPEN' ? 'low' : 'none') + '">' + esc(q.status_label) + '</span>' +
          '<div class="mini">' + esc(q.as_of || '') + '</div></td>' +
          '</tr>';
      }).join('');
    }
    if (errors && errors.length) {
      renderWarnings($('stockErrors'), errors.map(function (e) { return e.query + ': ' + e.message; }));
    }
  }

  /* ------------------------------------------------------------------ */
  /* 내부 링크                                                          */
  /* ------------------------------------------------------------------ */

  function renderLinks() {
    var box = $('linkList');
    var links = state.links || [];
    if ($('linkCount')) $('linkCount').textContent = links.length + '개';
    if (!links.length) {
      box.innerHTML = '<p class="muted">링크 후보가 없습니다. [내 블로그 글 지금 불러오기] 를 눌러 보세요.</p>';
      return;
    }
    var saved = JSON.parse(localStorage.getItem('trader315.links.checked') || 'null');
    box.innerHTML = links.map(function (l, i) {
      var on = saved ? saved.indexOf(l.url) >= 0 : true;
      return '<div class="link-item"><input type="checkbox" data-link="' + esc(l.url) + '"' + (on ? ' checked' : '') + '>' +
        '<a href="' + esc(l.url) + '" target="_blank" rel="noopener" title="' + esc(l.url) + '">' +
        esc(l.title || l.url) + '</a>' +
        '<button class="btn xs ghost learn-one" type="button" data-learn="' + esc(l.url) + '" title="이 글의 구조를 스타일로 학습">학습에 추가</button></div>';
    }).join('');
  }

  function renderLinkSync() {
    var el = $('linkSyncInfo');
    if (!el) return;
    var s = state.linkSync || {};
    var blogId = s.blog_id || ((state.config && state.config.blog && state.config.blog.blog_id) || '');
    if (!s.synced_at) {
      el.className = 'sync-info';
      el.textContent = blogId
        ? '내 블로그(' + blogId + ') 글을 불러오는 중…'
        : '블로그 ID 가 없습니다. [API 설정] → 블로그 정보에 넣어 주세요.';
      return;
    }
    if (s.ok) {
      var add = s.added ? ' · 새 글 ' + s.added + '개 추가' : ' · 추가된 글 없음';
      el.className = 'sync-info ok';
      el.textContent = '마지막 동기화 ' + s.synced_at + ' · ' + blogId + ' 글 ' + num(s.count) + '개 확인' + add +
        ' · 링크 ' + num(s.total) + '개';
    } else {
      var err = s.error || '블로그 글을 불러오지 못했습니다.';
      el.className = 'sync-info bad';
      el.title = err;
      el.textContent = '마지막 시도 ' + s.synced_at + ' · ' +
        (err.length > 110 ? err.slice(0, 110) + '…' : err) +
        ' (기존 링크 ' + num(s.total) + '개 유지)';
    }
  }

  async function syncLinks() {
    var btn = $('btnLinkSync');
    setBusy(btn, true, '불러오는 중…');
    try {
      var r = await api('/api/internal-links/sync', { method: 'POST', body: {} });
      state.linkSync = r;
      if (Array.isArray(r.links)) state.links = r.links;
      // 새로 추가된 글은 바로 체크되게 해 둔다 (기존 체크 상태는 유지)
      var saved = null;
      try { saved = JSON.parse(localStorage.getItem('trader315.links.checked') || 'null'); } catch (e) { saved = null; }
      if (saved && (r.added_urls || []).length) {
        (r.added_urls || []).forEach(function (u) { if (saved.indexOf(u) < 0) saved.push(u); });
        localStorage.setItem('trader315.links.checked', JSON.stringify(saved));
      }
      renderLinks();
      renderLinkSync();
      updateSummary();
      if (r.ok) {
        toast(r.added ? '내 블로그 글 ' + r.count + '개 확인 · 새 글 ' + r.added + '개를 링크에 추가했습니다.'
                      : '내 블로그 글 ' + r.count + '개 확인 · 새로 추가할 글이 없습니다.', 'good');
      } else {
        toast(r.error || '블로그 글을 불러오지 못했습니다. 기존 목록은 그대로입니다.', 'bad');
      }
    } catch (e) {
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  function checkedLinks(persist) {
    var out = [];
    Array.prototype.forEach.call($('linkList').querySelectorAll('input[data-link]'), function (cb) {
      var url = cb.getAttribute('data-link');
      if (cb.checked) {
        var found = (state.links || []).filter(function (l) { return l.url === url; })[0];
        out.push(found || { title: '', url: url });
      }
    });
    if (persist) localStorage.setItem('trader315.links.checked', JSON.stringify(out.map(function (l) { return l.url; })));
    return out;
  }

  /* ------------------------------------------------------------------ */
  /* 내부 링크 지도 & 역연결 (v1.0.8)                                    */
  /* ------------------------------------------------------------------ */

  function copyText(text) {
    var value = String(text || '');
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(value).then(function () { return true; }, function () { return legacyCopy(value); });
    }
    return Promise.resolve(legacyCopy(value));
  }

  // 긴 프롬프트(1만 자 이상)도 복사되게 — Clipboard API 가 막힌 화면의 예비 수단
  function legacyCopy(value) {
    try {
      var ta = document.createElement('textarea');
      ta.value = value;
      ta.setAttribute('readonly', 'readonly');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      return !!ok;
    } catch (e) {
      return false;
    }
  }

  async function loadLinkMap(silent) {
    try {
      var r = await api('/api/linkmap');
      renderLinkMap(r);
      if (r.run && r.run.running) pollLinkMap();
    } catch (e) {
      if (!silent) toast(e.message, 'bad');
    }
  }

  function renderLinkRun(run) {
    if (!run) return;
    var bar = $('lmPbar') ? $('lmPbar').firstElementChild : null;
    var text = $('lmProgress');
    var btn = $('btnLmScan');
    if (run.running) {
      var pct = run.total ? Math.round(run.done / run.total * 100) : 8;
      if (bar) bar.style.width = Math.max(6, Math.min(100, pct)) + '%';
      if (text) text.textContent = '스캔 중… ' + (run.phase || '') + (run.total ? ' (' + run.done + '/' + run.total + ')' : '');
      state.lmBusy = true;
      setBusy(btn, true, '스캔 중…');
    } else {
      if (bar) bar.style.width = run.ok ? '100%' : '0';
      if (text) {
        if (run.phase === '완료') text.textContent = '스캔 완료 · ' + (run.done || 0) + '개 글 · ' + (run.finished_at || '');
        else if (run.error) text.textContent = run.error;
      }
      if (state.lmBusy) { state.lmBusy = false; setBusy(btn, false); }
    }
  }

  function lmPostByUrl(url) {
    var posts = (state.linkMap && state.linkMap.posts) || [];
    for (var i = 0; i < posts.length; i += 1) {
      if (posts[i].url === url) return posts[i];
    }
    return null;
  }

  function renderLinkRows(posts) {
    var tbody = $('lmRows');
    if (!tbody) return;
    if (!posts.length) {
      tbody.innerHTML = '<tr class="empty"><td colspan="6">[블로그 글 전체 스캔] 을 누르면 내 글과 링크 연결 상태가 나옵니다.</td></tr>';
      return;
    }
    tbody.innerHTML = posts.map(function (p) {
      var badge = p.error
        ? '<span class="lm-badge fail">확인 실패</span>'
        : (p.orphan
          ? '<span class="lm-badge orphan">고립 · 들어오는 링크 0</span>'
          : '<span class="lm-badge linked">연결됨</span>');
      var inTitles = (p.incoming_from || []).map(function (s) { return s.title; }).join(' / ');
      return '<tr>' +
        '<td class="title"><a href="' + esc(p.url) + '" target="_blank" rel="noopener">' + esc(p.title) + '</a></td>' +
        '<td>' + esc(String(p.published || '').slice(0, 10)) + '</td>' +
        '<td class="num"><span class="lm-hops' + (p.outgoing_count ? '' : ' zero') + '">' + p.outgoing_count + '</span></td>' +
        '<td class="num" title="' + esc(inTitles) + '"><span class="lm-hops' + (p.incoming_count ? '' : ' zero') + '">' + p.incoming_count + '</span></td>' +
        '<td>' + badge + '</td>' +
        '<td><a class="btn xs ghost lm-open" href="' + esc(p.url) + '" target="_blank" rel="noopener">원문 열기 ↗</a> ' +
        '<button class="btn xs ghost" type="button" data-lm-use="' + esc(p.url) + '">이 글 엮기</button></td>' +
        '</tr>';
    }).join('');
  }

  function renderLmPostOptions(posts) {
    var sel = $('lmPostSelect');
    if (!sel) return;
    var cur = sel.value;
    if (!posts.length) {
      sel.innerHTML = '<option value="">(스캔하면 내 글 목록이 나옵니다)</option>';
      return;
    }
    sel.innerHTML = '<option value="">— 글을 고르세요 (' + posts.length + '개) —</option>' + posts.map(function (p) {
      return '<option value="' + esc(p.url) + '">' + esc(String(p.published || '').slice(0, 10)) + ' · ' + esc(p.title) + '</option>';
    }).join('');
    if (cur) sel.value = cur;
  }

  function renderLinkMap(r) {
    r = r || {};
    state.linkMap = r;
    var posts = r.posts || [];
    if ($('lmTime')) $('lmTime').textContent = r.scanned_at ? '마지막 스캔 ' + r.scanned_at : '';
    if ($('lmStats')) {
      $('lmStats').innerHTML =
        '<span class="lm-stat">전체 글 <b>' + posts.length + '</b></span>' +
        '<span class="lm-stat">내부 링크 <b>' + num(r.link_total) + '</b></span>' +
        '<span class="lm-stat">고립 글 <b>' + (r.orphan_count || 0) + '</b></span>' +
        (r.error_post_count ? '<span class="lm-stat">확인 실패 <b>' + r.error_post_count + '</b></span>' : '') +
        (r.unknown_count ? '<span class="lm-stat">범위 밖 글 링크 <b>' + r.unknown_count + '</b></span>' : '');
    }
    renderLinkRows(posts);
    renderLmPostOptions(posts);
    renderLinkRun(r.run);
    var warns = [];
    if (r.error) warns.push(r.error);
    if (r.unknown_count) warns.push('스캔 범위 밖(더 오래된) 글 링크 ' + r.unknown_count + '개는 연결 계산에서 빠졌습니다. [최근 50개]로 스캔하면 더 정확합니다.');
    var failed = posts.filter(function (p) { return p.error; });
    if (failed.length) warns.push('본문을 읽지 못한 글 ' + failed.length + '개: ' + failed.slice(0, 3).map(function (p) { return p.title; }).join(' · '));
    renderWarnings($('lmWarnings'), warns);
  }

  async function startLinkMapScan(force) {
    var btn = $('btnLmScan');
    if (btn && btn.disabled) return;
    setBusy(btn, true, '스캔 시작…');
    try {
      var limit = Number(($('lmScanLimit') || {}).value || 30) || 30;
      var forceAll = !!force || !!($('lmForce') && $('lmForce').checked);
      var r = await api('/api/linkmap/scan', { method: 'POST', body: { limit: limit, force: forceAll } });
      if (r.map) renderLinkMap(r.map);
      if (r.run && r.run.running) {
        renderLinkRun(r.run);
        pollLinkMap();
        toast('내 블로그 글 ' + limit + '개까지 본문을 읽기 시작했습니다.', 'good');
      } else {
        setBusy(btn, false);
        if (r.run && r.run.error) toast(r.run.error, 'bad');
      }
    } catch (e) {
      setBusy(btn, false);
      toast(e.message, 'bad');
    }
  }

  function pollLinkMap() {
    if (state.lmPoll) clearTimeout(state.lmPoll);
    state.lmPoll = setTimeout(async function () {
      try {
        var r = await api('/api/linkmap/status');
        if (r.run && r.run.running) {
          renderLinkRun(r.run);
          pollLinkMap();
          return;
        }
        state.lmPoll = null;
        if (r.map) renderLinkMap(r.map);
        setBusy($('btnLmScan'), false);
        if (r.run && r.run.ok) {
          toast('링크 지도 완성 — 글 ' + (r.map ? r.map.count : '') + '개 · 고립 ' + (r.map ? r.map.orphan_count : 0) + '개', 'good');
        } else if (r.run && r.run.error) {
          toast(r.run.error, 'bad');
        }
      } catch (e) {
        state.lmPoll = null;
        setBusy($('btnLmScan'), false);
        toast(e.message, 'bad');
      }
    }, 1200);
  }

  function setLmSource(mode) {
    state.lmSource = mode || 'manual';
    Array.prototype.forEach.call(document.querySelectorAll('[data-lm-src]'), function (el) {
      if (el.getAttribute('data-lm-src') === state.lmSource) el.classList.add('on');
      else el.classList.remove('on');
    });
    if ($('lmPickRow')) $('lmPickRow').hidden = state.lmSource !== 'list';
    if ($('lmTargetInfo')) {
      $('lmTargetInfo').textContent = state.lmSource === 'list'
        ? '위 목록에서 글을 고르면 제목·주소가 채워집니다.'
        : (state.lmSource === 'editor'
          ? '④번 에디터의 제목·본문을 그대로 씁니다. 발행 전에도 점검할 수 있어요.'
          : '제목과 핵심 키워드를 직접 넣으세요. 주소는 발행 후에 넣어도 됩니다.');
    }
  }

  function fillLmFromPost(url) {
    var post = lmPostByUrl(url);
    if (!post) return;
    $('lmTitle').value = post.title || '';
    $('lmUrl').value = post.url || '';
    $('lmKeywords').value = '';
    $('lmBody').value = '';
    if ($('lmTargetInfo')) {
      $('lmTargetInfo').textContent = '고른 글: ' + (post.published || '') + ' · ' + post.title;
    }
  }

  function fillLmFromEditor() {
    var title = ($('titleInput') || {}).value || '';
    var body = ($('bodyInput') || {}).value || '';
    if (!title.trim() && !body.trim()) {
      toast('④번 에디터에 글이 없습니다. 제목이나 본문을 먼저 써 주세요.', 'bad');
      return false;
    }
    $('lmTitle').value = title.trim();
    $('lmBody').value = body;
    var kws = [];
    if (state.keyword) kws.push(state.keyword);
    (state.subKeywords || []).slice(0, 8).forEach(function (k) { if (kws.indexOf(k) < 0) kws.push(k); });
    $('lmKeywords').value = kws.join(', ');
    $('lmUrl').value = '';
    setLmSource('editor');
    return true;
  }

  function lmCopy(kind, index, asMarkdown) {
    var plan = state.linkPlan;
    if (!plan) return;
    var list = kind === 'reverse' ? plan.reverse : plan.forward;
    var item = (list || [])[index];
    if (!item) return;
    var done = asMarkdown
      ? copyText(item.message_markdown || item.message || '')
      : copyRich(item.message_html || '', item.message || '');
    done.then(function (ok) {
      toast(ok
        ? '복사 완료 → ‘' + (kind === 'reverse' ? '과거 글' : '이 글') + '’ 수정 화면에서 Ctrl+V'
        : '복사에 실패했습니다. 아래 멘트를 직접 선택해 복사해 주세요.', ok ? 'good' : 'bad');
    });
  }

  function lmCopyBox() {
    var box = state.linkPlan && state.linkPlan.box;
    if (!box || !(box.items || []).length) {
      toast('모음 박스에 넣을 글이 없습니다. [블로그 글 전체 스캔]을 먼저 눌러 주세요.', 'bad');
      return;
    }
    copyRich(box.html || '', box.text || '').then(function (ok) {
      toast(ok ? '📌 모음 박스 복사 완료 → 새 글 맨 아래에서 Ctrl+V' : '복사에 실패했습니다. [④번 본문 맨 아래에 붙이기]를 써 보세요.', ok ? 'good' : 'bad');
    });
  }

  function lmAppendBox() {
    var box = state.linkPlan && state.linkPlan.box;
    if (!box || !box.markdown) { toast('붙일 모음 박스가 없습니다.', 'bad'); return; }
    var input = $('bodyInput');
    if (!input) return;
    var head = input.value.replace(/\s+$/, '');
    input.value = (head ? head + '\n\n' : '') + box.markdown;
    input.dispatchEvent(new Event('input'));
    toast('④번 본문 맨 아래에 📌 모음 박스를 붙였습니다.', 'good');
    $('cardResult').scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  async function analyzeLinkMapTarget() {
    var title = ($('lmTitle').value || '').trim();
    var keywords = ($('lmKeywords').value || '').trim();
    var body = $('lmBody').value || '';
    if (!title && !keywords) {
      toast('글 제목이나 핵심 키워드를 먼저 넣어 주세요. (예: 재무제표 보는 법)', 'bad');
      $('lmTitle').focus();
      return;
    }
    var btn = $('btnLmAnalyze');
    var hint = $('lmAnalyzeHint');
    if (hint) hint.textContent = '과거 글 본문을 문단까지 읽는 중입니다. 처음 한 번은 10~20초 걸릴 수 있어요.';
    setBusy(btn, true, '과거 글 읽는 중…');
    try {
      var r = await api('/api/linkmap/analyze', {
        method: 'POST',
        body: {
          title: title,
          keywords: keywords,
          url: ($('lmUrl').value || '').trim(),
          body: body,
          source: state.lmSource,
          use_gemini: !!($('lmUseAi') && $('lmUseAi').checked),
          max_reverse: 6,
          box_size: 3
        }
      });
      state.linkPlan = r;
      renderLinkPlan(r);
      if (r.scanned) loadLinkMap(true);
      if ((r.reverse || []).length) {
        toast('연결 점검 완료 — 역연결 ' + r.reverse.length + '곳 · 모음 박스 ' + (r.box.items || []).length + '개', 'good');
      } else {
        toast((r.warnings || [])[0] || '이어질 과거 글을 찾지 못했습니다.', 'bad');
      }
    } catch (e) {
      toast(e.message + (e.hint ? ' — ' + e.hint : ''), 'bad');
    } finally {
      setBusy(btn, false);
      if (hint) hint.textContent = '내일 ‘재무제표 보는 법’을 쓰고 이 버튼을 누르면, 과거 글 어느 소제목·문단 뒤에 넣으면 좋은지 + 1초 복사 멘트를 띄웁니다.';
    }
  }

  function renderLinkPlan(r) {
    r = r || {};
    if ($('lmResults')) $('lmResults').hidden = false;
    var reverse = r.reverse || [];
    var forward = r.forward || [];
    var target = r.target || {};
    if ($('lmRevCount')) {
      $('lmRevCount').textContent = '스캔 글 ' + (r.map_count || 0) + '개 · 키워드 ' + (target.keywords || []).slice(0, 5).join(', ');
    }
    if ($('lmTargetInfo')) {
      $('lmTargetInfo').textContent = '이 글: ' + (target.title || '') + (target.url ? '' : ' (주소 없음 — 발행 후 링크가 붙습니다)');
    }
    var revBox = $('lmReverse');
    if (revBox) {
      if (!reverse.length) {
        revBox.innerHTML = '<div class="lm-empty">이 글과 이어질 과거 문단을 찾지 못했습니다. 핵심 키워드를 2~4개 넣고 다시 눌러 보세요.</div>';
      } else {
        revBox.innerHTML = reverse.map(function (item, i) {
          return '<div class="lm-card">' +
            '<div class="lm-card-head"><b>' + esc(item.title) + '</b><span class="lm-score">' + esc(item.score) + '점</span>' +
            '<a class="btn xs ghost" href="' + esc(item.url) + '" target="_blank" rel="noopener">그 글 열기 ↗</a></div>' +
            '<div class="lm-where">📍 ' + esc(item.location) + '</div>' +
            '<blockquote class="lm-quote">' + esc(item.quote) + '</blockquote>' +
            '<pre class="lm-msg">' + esc(item.message) + '</pre>' +
            '<div class="lm-actions">' +
            '<button class="btn xs primary" type="button" data-lm-copy="reverse" data-i="' + i + '">멘트+링크 1초 복사</button>' +
            '<button class="btn xs ghost" type="button" data-lm-copy="reverse" data-i="' + i + '" data-lm-md="1">마크다운 복사</button>' +
            '</div></div>';
        }).join('');
      }
    }
    var fwdBox = $('lmForward');
    if (fwdBox) {
      if (!forward.length) {
        fwdBox.innerHTML = '<div class="lm-empty">새 글 본문에 언급할 과거 글이 아직 없습니다.</div>';
      } else {
        fwdBox.innerHTML = forward.map(function (item, i) {
          return '<div class="lm-card">' +
            '<div class="lm-card-head"><b>' + esc(item.title) + '</b><span class="lm-score">' + esc(item.score) + '점</span>' +
            '<a class="btn xs ghost" href="' + esc(item.url) + '" target="_blank" rel="noopener">원문 ↗</a></div>' +
            '<div class="lm-where">📌 ' + esc(item.insert_hint) + '</div>' +
            '<blockquote class="lm-quote">' + esc(item.quote) + '</blockquote>' +
            '<pre class="lm-msg">' + esc(item.message) + '</pre>' +
            '<div class="lm-actions">' +
            '<button class="btn xs primary" type="button" data-lm-copy="forward" data-i="' + i + '">멘트+링크 1초 복사</button>' +
            '</div></div>';
        }).join('');
      }
    }
    var box = r.box || {};
    if ($('lmBoxPreview')) $('lmBoxPreview').textContent = box.text || '(넣을 글이 없습니다) — 먼저 스캔해 주세요.';
    renderWarnings($('lmWarnings'), r.warnings || []);
  }

  /* ------------------------------------------------------------------ */
  /* 원고 생성                                                          */
  /* ------------------------------------------------------------------ */

  function updateSummary() {
    var styles = checkedStyles();
    var links = checkedLinks();
    var parts = [];
    var modeInfo = MODE_INFO[state.mode] || MODE_INFO.theme;
    parts.push('<span class="mode-chip">' + esc(modeInfo.label) + '</span>');
    parts.push(state.keyword ? '<b>' + esc(state.keyword) + '</b>' : '<span class="miss">주제 없음</span>');
    if (state.subKeywords.length) parts.push('세부키워드 <b>' + state.subKeywords.length + '</b>개');
    parts.push('상위글 <b>' + state.posts.length + '</b>개');
    parts.push('스타일 <b>' + styles.length + '</b>개');
    parts.push('종목 <b>' + state.quotes.length + '</b>개');
    parts.push('링크 <b>' + links.length + '</b>개');
    parts.push('뉴스 <b>' + (state.news || []).length + '</b>건');
    $('genSummary').innerHTML = parts.join(' · ');
    var ready = (state.status && state.status.ready) || {};
    var engines = (state.status && state.status.ai_engines) || [];
    var provider = (state.status && state.status.ai_provider) || 'auto';
    if (!ready.ai) {
      $('genHint').textContent = 'AI 키 필요 (Gemini 또는 Groq 무료)';
    } else {
      var names = engines.map(function (n) { return n === 'groq' ? 'Groq' : 'Gemini'; });
      $('genHint').textContent = (provider === 'auto' && names.length > 1 ? '자동 · ' : '') +
        (names.join(' → ') || 'AI') + ' 연결됨';
    }
  }

  /* ------------------------------------------------------------------ */
  /* 글 설계도(제목·구조) 추천 (v1.0.12)                                  */
  /* ------------------------------------------------------------------ */

  function planPayload() {
    return {
      keyword: state.keyword,
      subKeywords: state.subKeywords,
      posts: state.posts.slice(0, 3),
      total: state.total,
      quotes: state.quotes,
      news: state.news,
      memo: $('memoInput').value,
      faq: faqValue(),
      // v1.0.19) 모드별 설계도 — 테마는 3단, 일반은 서술형 칼럼
      mode: state.mode
    };
  }

  function renderPlan(plan) {
    state.plan = plan || null;
    var box = $('planBox');
    if (!plan) {
      if (box) box.hidden = true;
      return;
    }
    var warn = $('planWarn');
    if (plan.warning) {
      warn.textContent = plan.warning;
      warn.hidden = false;
    } else {
      warn.hidden = true;
    }
    var titles = plan.titles || [];
    $('planTitles').innerHTML = titles.map(function (t, i) {
      var on = state.planTitle && state.planTitle === t.title ? ' on' : '';
      return '<button type="button" class="plan-title' + on + '" data-plan-title="' + esc(t.title) + '">' +
        '<span class="pt-hook">' + esc(t.hook || ('제목 ' + (i + 1))) + '</span>' +
        '<span class="pt-text">' + esc(t.title) + '</span></button>';
    }).join('') || '<p class="muted">제목안이 없습니다.</p>';
    $('planSteps').innerHTML = (plan.structure || []).map(function (s) {
      return '<li><b>' + esc(s.section) + '</b>' +
        (s.role ? '<span class="ps-role">' + esc(s.role) + '</span>' : '') +
        (s.why ? '<span class="ps-why">' + esc(s.why) + '</span>' : '') + '</li>';
    }).join('') || '<li>구조를 받지 못했습니다.</li>';
    $('planStory').innerHTML = (plan.story || []).map(function (s) {
      return '<li>' + esc(s) + '</li>';
    }).join('') || '<li class="muted">제안 없음</li>';
    var pl = plan.placements || {};
    var bits = [];
    if (pl.table && pl.table !== '표 없음') bits.push('표 ' + pl.table);
    else if (plan.mode === 'theme') bits.push('비교표 없음');
    if (pl.risk) bits.push('리스크 ' + pl.risk);
    if (pl.faq) bits.push('Q&A ' + pl.faq);
    if (plan.note) bits.push(plan.note);
    $('planNoteLine').textContent = bits.join(' · ');
    box.hidden = false;
  }

  function pickPlan(payload) {
    var t = String(payload || '');
    if (!t) return;
    state.planTitle = t;
    if (!$('planNote').value.trim()) {
      var idx = 0;
      (state.plan && state.plan.titles ? state.plan.titles : []).forEach(function (item, i) {
        if (item.title === t) idx = i + 1;
      });
      $('planNote').value = '제목 ' + idx + '번으로 하고, 구조는 추천안 그대로 가자.';
    }
    $('titleInput').value = t;
    renderPlan(state.plan);
    $('planStatus').textContent = '대표 제목을 잡았습니다. 아래 [AI 원고 생성]을 누르면 이 제목으로 씁니다.';
  }

  async function loadPlan() {
    if (!state.keyword) {
      toast('1단계에서 주제(키워드)를 먼저 정해 주세요.', 'bad');
      $('kwInput').focus();
      return;
    }
    var btn = $('btnPlan');
    setBusy(btn, true, '구조 짜는 중… 10~25초');
    $('planStatus').textContent = '주제에 맞춰 제목 3안과 배치를 고르고 있습니다.';
    try {
      var r = await api('/api/blueprint', { method: 'POST', body: planPayload() });
      state.planTitle = '';
      renderPlan(r);
      $('planStatus').textContent = (r.fallback ? '기본 설계도입니다. ' : '설계도 완성! ') +
        '아래 한 칸에 고칠 점을 적거나, 그대로 [AI 원고 생성]을 누르세요.';
      if (r.usage) renderUsage(r.usage);
    } catch (e) {
      $('planStatus').textContent = e.message;
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  /* v1.0.31) [AI 원고 생성] 과 [📋 Gemini용 프롬프트 복사] 가 같은 재료를 보내게 한 곳에 모은다 */
  function generateBody() {
    return {
      keyword: state.keyword,
      subKeywords: state.subKeywords,
      posts: state.posts.slice(0, 3),
      total: state.total,
      quotes: state.quotes,
      news: state.news,
      memo: $('memoInput').value,
      styleNames: checkedStyles(),
      links: checkedLinks(),
      plan: state.plan || null,
      planNote: ($('planNote') ? $('planNote').value : ''),
      planTitle: state.planTitle || '',
      faq: faqValue(),
      // v1.0.19) 글 모드가 프롬프트·구조·점검을 통째로 바꿈
      mode: state.mode,
      // v1.0.15) 방금 찾아 둔 기사가 이 메모의 것이면 다시 검색하지 않고 그대로 넘긴다
      issueNews: (state.issueNewsMemo === $('memoInput').value.trim()) ? state.issueNews : null
    };
  }

  async function generate() {
    if (!state.keyword) {
      toast('1단계에서 주제(키워드)를 먼저 정해 주세요.', 'bad');
      $('kwInput').focus();
      return;
    }
    var btn = $('btnGenerate');
    setBusy(btn, true, '원고 쓰는 중… 20~40초');
    $('genStatus').textContent = 'AI 가 스타일을 따라 쓰고 있습니다. 창을 닫지 마세요.';
    try {
      var r = await api('/api/generate', {
        method: 'POST',
        body: generateBody()
      });
      state.titles = r.titles || [];
      state.news = r.news || state.news;
      if (r.issue_news) {
        // v1.0.15) 이 원고가 실제로 어떤 기사를 근거로 썼는지 바로 보여준다
        state.issueNews = r.issue_news;
        renderIssueNews(r.issue_news);
      }
      if (r.quotes && r.quotes.length) {
        // v1.0.10) 본문에서 새로 찾은 종목까지 ③번 카드에 반영한다
        state.quotes = r.quotes;
        renderQuotes(state.quotes, []);
      }
      renderNews();
      renderResult(r);
      renderThumbs(r.thumbs || []);
      renderFacts(r.facts || null);
      renderChecklist(r.checklist || null);
      renderPrepublish(r.prepublish || null);
      renderUsage(r.usage || state.usage);
      var factLine = r.facts
        ? (r.facts.summary || '') + ((r.facts.corrections || []).length ? ' — 숫자는 실측값으로 이미 고쳤습니다.' : '')
        : (r.facts_error ? '팩트 검증 건너뜀: ' + r.facts_error : '팩트 검증 결과 없음');
      // v1.0.14) 종목 반영: 20 / 20개 — 빠진 종목은 자동 보완 결과까지 함께 보여준다
      var sc = r.stock_check || null;
      state.stockCheckNames = (sc && sc.names) || null;
      var polishLine = '';
      var pf = r.polish || null;
      if (pf && pf.applied) {
        polishLine = ' · 자동 다듬기 ' + ((pf.replaced || []).length) + '문장' +
          ((pf.fixed || []).length ? ' (해결: ' + pf.fixed.length + ')' : '') +
          ((pf.remaining || []).length ? ' · 남은 항목 ' + pf.remaining.length : '');
      } else if (pf && pf.message) {
        polishLine = ' · ' + pf.message;
      }
      if (pf && pf.message) $('polishHint').textContent = pf.message;
      var stockLine = '';
      if (sc && sc.label) {
        stockLine = ' · ' + sc.label;
        if ((sc.added || []).length) stockLine += ' (빠진 ' + sc.added.length + '개 자동 보완)';
        if (sc.warning) stockLine += ' · ' + sc.warning;
      }
      $('genStatus').textContent = '생성 완료 · ' + (r.parsed === 'json' ? 'JSON' : '텍스트') +
        ' 파싱 · 프롬프트 ' + num(r.prompt_chars) + '자 · 스타일 ' + ((r.styles_used || []).length) + '개 반영' +
        ' · 썸네일 ' + ((r.thumbs || []).length) + '안 · 뉴스 ' + ((r.news || []).length) + '건' +
        stockLine + ' · ' + factLine + polishLine;
      // v1.0.31) Groq 로 쓴 경우 — 8,000토큰 한도에 맞춰 압축한 프롬프트 크기를 함께 보여준다
      if ((r.grounding || {}).provider === 'groq' && r.prompt_chars_groq) {
        $('genStatus').textContent += ' · Groq 압축 프롬프트 ' + num(r.prompt_chars_groq) + '자';
      }
      toast('원고가 나왔습니다.', 'good');
      saveDraft();
      // 사진 자동 검색 (키가 있을 때만, 조용히)
      var ready = (state.status && state.status.ready) || {};
      if ((ready.unsplash || ready.pexels) && !state.photos.length) {
        if (!$('photoQuery').value) $('photoQuery').value = state.keyword;
        loadPhotos(true);
      }
    } catch (e) {
      $('genStatus').textContent = e.message;
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  /* ------------------------------------------------------------------ */
  /* 📋 Gemini용 프롬프트 복사 (v1.0.31)                                  */
  /*   AI 호출 0회 — 서버가 /api/generate 와 같은 재료로 만든 전체 프롬프트를  */
  /*   클립보드에 넣는다. Gemini 답(JSON)을 본문 칸에 붙이면 자동으로 나뉜다.  */
  /* ------------------------------------------------------------------ */

  async function copyPrompt() {
    if (!state.keyword) {
      toast('1단계에서 주제(키워드)를 먼저 정해 주세요.', 'bad');
      $('kwInput').focus();
      return;
    }
    var btn = $('btnCopyPrompt');
    var line = $('copyPromptStatus');
    setBusy(btn, true, '프롬프트 만드는 중…');
    line.textContent = 'AI 호출 없이 프롬프트만 만듭니다(1~2초).';
    try {
      var r = await api('/api/copy-prompt', { method: 'POST', body: generateBody() });
      var ok = await copyText(r.prompt || '');
      if (!ok) throw new Error('클립보드에 복사하지 못했습니다. 브라우저 창을 클릭한 뒤 다시 눌러 주세요.');
      line.textContent = '복사 완료 · ' + num(r.chars) + '자(약 ' + num(r.tokens_est) + '토큰) · 스타일 ' +
        ((r.styles_used || []).length) + '개 · 뉴스 ' + num(r.news_count) + '건 · 종목 ' + num(r.quote_count) + '개' +
        ' — Gemini 웹(@trader315-blog-writer)에 붙여넣고, 받은 JSON을 본문 칸에 붙여넣으세요.';
      toast('복사 완료! Gemini 웹(@trader315-blog-writer)에 붙여넣고 결과를 본문 칸에 붙여넣으세요', 'good');
      if (r.usage) renderUsage(r.usage);
    } catch (e) {
      line.textContent = e.message;
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  // v1.0.33) 붙여넣은 Gemini 답을 읽는다.
  //   Gemini 웹은 답을 ```json 코드블록에 담거나, "네, 작성했습니다!" 같은 인사말을 앞에 붙여 준다.
  //   예전에는 맨 첫 글자가 `{` 일 때만 읽어서 그런 답이 통째로 본문에 들어가 버렸다.
  //   이제는 ① 그대로 JSON ② 글 어디에 있든 ```json … ``` 블록 ③ 글에 섞인 { … } 객체 순으로 찾는다.
  function _hasReplyBody(data) {
    return !!(data && typeof data === 'object' && !(data instanceof Array) && String(data.body || data.content || '').trim());
  }

  function _parseJsonReply(text) {
    var s = String(text || '').trim();
    if (!s || s.charAt(0) !== '{') return null;
    try {
      var data = JSON.parse(s);
      return (data && typeof data === 'object' && !(data instanceof Array)) ? data : null;
    } catch (e) {
      return null;
    }
  }

  // 글 속에서 첫 `{` 부터 짝이 맞는 `}` 까지를 잘라 JSON 으로 읽는다 (문자열 속 중괄호·이스케이프 고려)
  function _findJsonReply(text) {
    var s = String(text || '');
    var start = s.indexOf('{');
    var firstOk = null;
    while (start >= 0) {
      var depth = 0, inStr = false, esc = false, end = -1, i, ch;
      for (i = start; i < s.length; i += 1) {
        ch = s.charAt(i);
        if (inStr) {
          if (esc) esc = false;
          else if (ch === '\\') esc = true;
          else if (ch === '"') inStr = false;
          continue;
        }
        if (ch === '"') { inStr = true; continue; }
        if (ch === '{') depth += 1;
        else if (ch === '}') {
          depth -= 1;
          if (depth === 0) { end = i; break; }
        }
      }
      if (end > start) {
        var data = _parseJsonReply(s.slice(start, end + 1));
        if (_hasReplyBody(data)) return data;   // 본문이 있는 객체를 먼저 고른다
        if (data && !firstOk) firstOk = data;
      }
      start = s.indexOf('{', start + 1);
    }
    return firstOk;
  }

  function parseGenerationReply(text) {
    var raw = String(text || '').replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').trim();
    if (!raw) return null;
    var direct = _parseJsonReply(raw);
    if (_hasReplyBody(direct)) return direct;
    // ```json … ``` · ``` … ``` 블록 — 앞뒤 인사말이 붙어 있어도 찾는다 (여러 개면 본문이 있는 첫 블록)
    var fenceRe = /```[a-zA-Z0-9_-]*[ \t]*\n?([\s\S]*?)```/g;
    var fence = null, m;
    while ((m = fenceRe.exec(raw)) !== null) {
      var fromFence = _parseJsonReply(m[1].trim()) || _findJsonReply(m[1]);
      if (_hasReplyBody(fromFence)) return fromFence;
      if (fromFence && !fence) fence = fromFence;
    }
    return _findJsonReply(raw) || fence || direct || null;
  }

  // v1.0.33) JSON 이 아니라 마크다운으로 답한 경우 — `## 본문` 칸이 있는 구조면 제목·태그·본문으로 나눈다.
  // v1.0.34) Gemini 웹의 **보통 마크다운** 답(`제목: …`, `### 소제목`, `#태그`)도 나눈다.
  //   제목·태그를 빼고, `## …` / `### …` / `#### …` 소제목은 `> …` 인용구 줄로 바꾼다.
  // `**`·`>`·`#`·불릿 기호를 떼고 한 줄 문구만 남긴다
  function _mdCleanText(value) {
    return String(value == null ? '' : value)
      .replace(/\*{2,}/g, '')
      .replace(/^[\s>#*_·•\-]+/, '')
      .replace(/[\s*_]+$/, '')
      .replace(/\s+/g, ' ')
      .trim();
  }

  // `제목:` · `**제목:**` · `제목 1:` · `태그:` · `본문` 같은 머리표 한 줄을 알아본다
  function _mdSectionLabel(line) {
    var plain = String(line || '').replace(/\*{2,}/g, '').replace(/^[\s>#]+/, '').replace(/\s+$/, '');
    if (!plain) return null;
    var m = plain.match(/^(?:제목|글\s*제목|title)\s*(?:안)?\s*(\d+)?\s*(?:[.):：]\s*(.*))?$/i);
    if (m) {
      var value = _mdCleanText(m[2] || '');
      if (value) return { kind: 'title', value: value };
      return m[1] ? { kind: 'title', value: '' } : { kind: 'title-list', value: '' };
    }
    m = plain.match(/^(?:태그|해시\s*태그|키워드|tags?|keywords?)\s*(?:[:：]\s*(.*))?$/i);
    if (m) return { kind: 'tags', value: _mdCleanText(m[1] || '') };
    if (/^(?:본문|내용|body|content|article)\s*(?:[:：].*)?$/i.test(plain)) return { kind: 'body', value: '' };
    if (/^(?:카테고리|분류|category)\s*(?:[:：].*)?$/i.test(plain)) return { kind: 'skip', value: '' };
    if (/^(?:썸네일(?:\s*문구)?|thumbnail)\s*(?:[:：].*)?$/i.test(plain)) return { kind: 'skip', value: '' };
    return null;
  }

  // 해시태그·쉼표로 나눠 태그 목록에 담는다 (중복 제거, '#' 떼기)
  function _mdPushTags(tags, text) {
    String(text || '').split(/[,，、#\/\n]+/).forEach(function (raw) {
      var t = String(raw || '').replace(/^[\s>*-]+/, '').replace(/[\s*.]+$/, '').trim();
      if (!t || t.length > 30) return;
      if (!/^[0-9A-Za-z가-힣ㄱ-ㅎㅏ-ㅣ]+$/.test(t)) return;
      for (var i = 0; i < tags.length; i++) {
        if (String(tags[i]).toLowerCase() === t.toLowerCase()) return;
      }
      tags.push(t);
    });
  }

  // `## …` / `### …` / `#### …` 줄 → `> …` 인용구 소제목
  function _mdHeadingToQuote(line) {
    var m = String(line || '').match(/^\s{0,3}(#{2,6})\s*(.+?)\s*#*\s*$/);
    if (!m) return line;
    var text = _mdCleanText(m[2]);
    return text ? '> ' + text : line;
  }

  // Gemini 웹 보통 마크다운 답인지 — 짧은 글은 건드리지 않고 그대로 붙게 둔다
  function _mdLooksLikeReply(raw) {
    if (!raw || String(raw).length < 120) return false;
    if (/^[ \t]*(?:\*\*)?\s*제목/m.test(raw)) return true;
    if (/^\s{0,3}#{1,6}\s+\S/m.test(raw)) return true;
    if (/^\s*(?:#[^\s#]+\s*)+$/m.test(raw)) return true;
    if (/\[\s*[^\]]*(?:차트|재무제표|사진|이미지)[^\]]*(?:자리|위치)[^\]]*\]/.test(raw)) return true;
    return false;
  }

  function _mdBodyHasText(bodyLines) {
    for (var i = 0; i < bodyLines.length; i++) {
      if (String(bodyLines[i] || '').trim()) return true;
    }
    return false;
  }

  // v1.0.34) 보통 마크다운 답 — `제목: …` → `### 소제목` → `#태그1 #태그2`
  function _parsePlainMarkdownReply(raw) {
    if (!_mdLooksLikeReply(raw)) return null;
    var lines = String(raw).split('\n');
    var titles = [], tags = [], bodyLines = [];
    var mode = 'top';   // top | title-list | tags | body
    for (var i = 0; i < lines.length; i++) {
      var line = String(lines[i]);
      var trimmed = line.replace(/\s+$/, '');
      if (!trimmed.trim()) {
        if (mode === 'title-list' || mode === 'tags') mode = 'top';
        if (_mdBodyHasText(bodyLines)) bodyLines.push('');
        continue;
      }
      // `#태그1 #태그2` 처럼 해시태그만 있는 줄 → 태그 (본문에서 뺀다)
      if (/^\s*(?:#[^\s#]+\s*)+$/.test(trimmed)) {
        _mdPushTags(tags, trimmed);
        continue;
      }
      // `제목:` · `**제목:**` · `태그:` · `본문` 머리표
      var label = _mdSectionLabel(trimmed);
      if (label) {
        if (label.kind === 'title') {
          if (label.value) titles.push(label.value);
          mode = label.value ? 'top' : 'title-list';
        } else if (label.kind === 'title-list') {
          mode = 'title-list';
        } else if (label.kind === 'tags') {
          if (label.value) _mdPushTags(tags, label.value);
          mode = 'tags';
        } else if (label.kind === 'body') {
          mode = 'body';
        }
        continue;
      }
      // 제목 목록(`1. …` / `2. …` / `- …`) — 번호가 없으면 바로 다음 한 줄을 제목으로 본다
      if (mode === 'title-list') {
        if (/^\s*(?:\d+[.)]|[-*•])\s+\S/.test(trimmed)) {
          var listTitle = _mdCleanText(trimmed.replace(/^\s*(?:\d+[.)]|[-*•])\s+/, ''));
          if (listTitle) titles.push(listTitle);
          continue;
        }
        // 제목 머리표 아래에 제목 한 줄만 있는 경우 — 긴 문장(본문)은 제목으로 삼키지 않는다
        var alone = _mdCleanText(trimmed);
        if (alone && alone.length <= 60 && !/[.!?。]$/.test(alone) && !/^\s{0,3}#/.test(trimmed)) {
          titles.push(alone);
          mode = 'top';
          continue;
        }
        mode = 'top';
      }
      if (mode === 'tags') {
        if (/^[0-9A-Za-z가-힣ㄱ-ㅎㅏ-ㅣ,，、\/·\s()&+_-]+$/.test(trimmed.trim()) && !/[.!?。]$/.test(trimmed.trim())) {
          _mdPushTags(tags, trimmed);
          continue;
        }
        mode = 'body';
      }
      // `# …` 한 줄 — 본문이 시작되기 전이면 제목, 본문 안이면 인용구 소제목
      var hm = trimmed.match(/^\s{0,3}(#{1,6})\s*(.+?)\s*#*\s*$/);
      if (hm) {
        var level = hm[1].length;
        var head = _mdCleanText(hm[2]);
        if (!head) continue;
        if (level === 1 && !titles.length && !_mdBodyHasText(bodyLines)) {
          titles.push(head);
          continue;
        }
        bodyLines.push(level >= 2 ? '> ' + head : head);
        mode = 'body';
        continue;
      }
      bodyLines.push(line);
      mode = 'body';
    }
    var body = bodyLines.join('\n').replace(/\n{3,}/g, '\n\n').trim();
    if (!body) return null;
    return { titles: titles, tags: tags, body: body };
  }

  // v1.0.33) `## 제목` · `## 태그` · `## 본문` 칸 구조
  function _parseSectionedMarkdownReply(raw) {
    if (!raw || raw.indexOf('##') < 0) return null;
    var sec = { title: [], tags: [], category: [], body: [] };
    var cur = null, bodyDeclared = false;
    raw.split('\n').forEach(function (line) {
      var m = line.match(/^\s{0,3}##\s*(.+?)\s*$/);
      if (m) {
        var label = m[1].replace(/^#+/, '').replace(/\*\*/g, '').trim();
        if (/^(제목|글\s*제목|title)$/i.test(label)) cur = 'title';
        else if (/^(태그|해시\s*태그|tags?|keywords?)$/i.test(label)) cur = 'tags';
        else if (/^(카테고리|분류|category)$/i.test(label)) cur = 'category';
        else if (/^(본문|내용|body|content|article)$/i.test(label)) { cur = 'body'; bodyDeclared = true; }
        else if (cur === 'body') sec.body.push(_mdHeadingToQuote(line));
        else cur = null;
        return;
      }
      if (cur) sec[cur].push(line);
    });
    var body = sec.body.map(function (line) { return _mdHeadingToQuote(line); }).join('\n').trim();
    if (!bodyDeclared || !body) return null;
    var titles = sec.title.map(function (t) {
      return String(t || '').replace(/^\s*(?:[-*•]|\d+[.)])?\s*/, '').replace(/^\*\*|\*\*$/g, '').trim();
    }).filter(function (t) { return t; });
    var tags = [];
    sec.tags.join('\n').split(/[,\n#]+/).forEach(function (t) {
      t = String(t || '').trim();
      if (t) tags.push(t);
    });
    return { titles: titles, tags: tags, body: body };
  }

  function parseMarkdownReply(text) {
    var raw = String(text || '').replace(/\r\n?/g, '\n').replace(/^\uFEFF/, '').trim();
    if (!raw) return null;
    var sectioned = _parseSectionedMarkdownReply(raw);
    if (sectioned) return sectioned;
    return _parsePlainMarkdownReply(raw);
  }

  function applyGenerationReply(data) {
    if (!data || typeof data !== 'object') return false;
    var body = String(data.body || data.content || '');
    // v1.0.33) 모델이 줄바꿈을 글자 그대로 `\n` 으로 줄 때 되살린다
    if (body.indexOf('\\n') >= 0 && body.indexOf('\n') < 0) body = body.replace(/\\n/g, '\n');
    if (!body.trim()) return false;
    var titles = (data.titles || []).map(function (t) {
      if (!t) return '';
      if (typeof t === 'string') return String(t).trim();
      return String(t.title || t.text || '').trim();
    }).filter(function (t) { return t; });
    var tags = data.tags || data.keywords || [];
    if (typeof tags === 'string') tags = tags.split(/[,\n#]+/);
    tags = tags.map(function (t) { return String(t || '').trim(); }).filter(function (t) { return t; });
    var thumbs = data.thumbs || data.thumbnail || [];
    if (!thumbs.length && data.thumbnail) thumbs = [data.thumbnail];
    state.titles = titles;
    renderResult({ titles: titles, body: body, tags: tags });
    if (thumbs && thumbs.length) renderThumbs(thumbs);
    updateBodyMeta();
    saveDraft();
    return true;
  }

  // v1.0.33) 테마 글 — 붙여넣은 본문에 📌 3대 칼럼 박스가 없으면 설정값 그대로 맨 하단에 붙인다
  function pinnedBoxMarkdown() {
    var pinned = (state.status && state.status.pinned_links) || {};
    if (state.mode !== 'theme' || !pinned.enabled) return '';
    var items = pinned.items || [];
    if (!items.length) return '';
    var out = ['> 📌 **' + (pinned.title || '') + '**', '>'];
    items.forEach(function (it, i) {
      var head = '> **' + (i + 1) + '. ' + (it.title || '') + '**';
      if (it.desc) head += ' — ' + it.desc;
      out.push(head);
      out.push('> ' + (it.url || ''));
      if (i < items.length - 1) out.push('>');
    });
    return out.join('\n');
  }

  function ensurePinnedBoxInBody() {
    var box = pinnedBoxMarkdown();
    if (!box) return false;
    var field = $('bodyInput');
    var body = (field && field.value) || '';
    if (!body.trim() || body.indexOf('📌') >= 0) return false;
    field.value = body.replace(/\s+$/, '') + '\n\n' + box + '\n';
    updateBodyMeta();
    saveDraft();
    return true;
  }

  // 붙여넣은 글을 Gemini 답으로 읽어 칸을 나눈다. 읽지 못하면 false — 그대로 붙게 둔다.
  function takeGenerationReply(text) {
    var data = parseGenerationReply(text);
    if (!data) data = parseMarkdownReply(text);
    if (!data) return false;
    if (!applyGenerationReply(data)) {
      if (parseGenerationReply(text)) toast('붙여넣은 JSON 에서 본문(body)을 찾지 못했습니다.', 'bad');
      return false;
    }
    var boxed = ensurePinnedBoxInBody();
    var tagsInput = $('tagsInput');
    $('genStatus').textContent = 'Gemini 답을 불러왔습니다 — 제목 ' + (state.titles || []).length +
      '안 · 본문 ' + num(($('bodyInput').value || '').length) + '자 · 태그 ' +
      (((tagsInput && tagsInput.value) || '').split(',').filter(function (t) { return t.trim(); }).length) + '개' +
      (boxed ? ' · 하단 📌 박스 자동 삽입' : '');
    toast('Gemini 답을 불러왔습니다. 발행 전 점검을 확인해 보세요.', 'good');
    refreshChecklist();
    return true;
  }

  function bindPasteGenerationReply() {
    var field = $('bodyInput');
    if (!field) return;
    field.addEventListener('paste', function (e) {
      var clip = e.clipboardData || window.clipboardData;
      if (!clip) return;
      var text = clip.getData('text');
      if (!text || !String(text).trim()) return;
      // 첫 글자가 `{` 인지 보지 않는다 — ```json 블록·인사말이 앞에 붙은 답도 읽는다 (v1.0.33)
      if (!parseGenerationReply(text) && !parseMarkdownReply(text)) return;
      // 본문(body)이 없어 나누지 못하면 그냥 붙게 둔다 (붙여넣은 글이 사라지면 안 된다)
      if (takeGenerationReply(text) && e.preventDefault) e.preventDefault();
    });
    // v1.0.33) 마우스 오른쪽 [붙여넣기]·가운데 버튼처럼 paste 이벤트를 거치지 않는 경우의 예비 경로
    // v1.0.34) Gemini 가 보통 마크다운(`제목:` · `# 소제목`)으로 답한 경우도 같이 읽는다
    field.addEventListener('input', function () {
      var text = field.value || '';
      var head = text.replace(/^\s+/, '');
      if (text.length < 60) return;
      var jsonish = head.charAt(0) === '{' || head.indexOf('```') === 0;
      var mdish = /^(?:\*{2})?\s*(?:제목|글\s*제목)\s*(?:안)?\s*\d*\s*[.):：]/.test(head) || head.charAt(0) === '#';
      if (!jsonish && !mdish) return;
      if (jsonish && !parseGenerationReply(text)) return;
      if (!jsonish && !parseMarkdownReply(text)) return;
      takeGenerationReply(text);
    });
  }

  function renderResult(r) {
    var titles = r.titles || [];
    var box = $('titleOptions');
    if (!titles.length) {
      box.innerHTML = '<p class="muted">제목 안이 없습니다. 본문 첫 줄에서 직접 골라 주세요.</p>';
    } else {
      // v1.0.28) 제목 카드에 글자 수를 붙인다 — 25자 안팎(최대 30자) 기준을 바로 보게
      box.innerHTML = titles.map(function (t, i) {
        return '<button type="button" class="title-opt' + (i === 0 ? ' on' : '') + '" data-title="' + esc(t) + '">' +
          '<span class="t-no">' + (i + 1) + '</span>' + esc(t) +
          '<span class="t-len" aria-hidden="true">' + String(t).replace(/\s+/g, ' ').trim().length + '자</span></button>';
      }).join('');
      $('titleInput').value = titles[0];
      state.titleIndex = 0;
    }
    $('bodyInput').value = r.body || '';
    var tags = r.tags || [];
    $('tagsInput').value = tags.join(', ');
    renderTagChips();
    updateBodyMeta();
    $('previewBox').hidden = true;
  }

  /* ------------------------------------------------------------------ */
  /* 썸네일 문구 + 홈판 체크리스트                                         */
  /* ------------------------------------------------------------------ */

  /* ------------------------------------------------------------------ */
  /* 썸네일 이미지 (v1.0.7)                                              */
  /*   Canvas 1000×1000 PNG · 클릭하면 클립보드 복사 · 내 차트 배경 합성   */
  /*   의존성 0개: 브라우저 기본 <canvas> + Clipboard API 만 쓴다.        */
  /* ------------------------------------------------------------------ */

  var THUMB_SIZE = 1000;
  var THUMB_WATERMARK = 'blog.naver.com/trader315';
  var THUMB_FONT = '"Pretendard","Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR","Noto Sans CJK KR","Segoe UI",Arial,sans-serif';
  var thumbChart = { img: null, name: '' };

  function thumbFont(size, weight) {
    return String(weight || 800) + ' ' + size + 'px ' + THUMB_FONT;
  }

  function thumbRoundRect(ctx, x, y, w, h, r) {
    var rr = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.lineTo(x + w - rr, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rr);
    ctx.lineTo(x + w, y + h - rr);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rr, y + h);
    ctx.lineTo(x + rr, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rr);
    ctx.lineTo(x, y + rr);
    ctx.quadraticCurveTo(x, y, x + rr, y);
    ctx.closePath();
  }

  // 긴 문구를 카드 폭에 맞춰 줄바꿈한다 (한 단어가 넘칠 때는 글자 단위).
  function thumbWrapText(ctx, text, maxWidth) {
    var lines = [];
    var src = String(text == null ? '' : text).replace(/\s+/g, ' ').trim();
    if (!src) return lines;
    var words = src.split(' ');
    var line = '';
    var i, c, chunk, test;
    for (i = 0; i < words.length; i++) {
      test = line ? line + ' ' + words[i] : words[i];
      if (ctx.measureText(test).width <= maxWidth) { line = test; continue; }
      if (line) { lines.push(line); line = ''; }
      if (ctx.measureText(words[i]).width <= maxWidth) { line = words[i]; continue; }
      chunk = '';
      for (c = 0; c < words[i].length; c++) {
        test = chunk + words[i].charAt(c);
        if (chunk && ctx.measureText(test).width > maxWidth) {
          lines.push(chunk);
          chunk = '';
        }
        chunk += words[i].charAt(c);
      }
      line = chunk;
    }
    if (line) lines.push(line);
    return lines;
  }

  // 모드 A) 다크 네이비 그라데이션 + 은은한 포인트 라이트 + 여백
  function thumbPaintNavy(ctx, W, H) {
    var bg = ctx.createLinearGradient(0, 0, W, H);
    bg.addColorStop(0, '#0b1324');
    bg.addColorStop(0.58, '#111b31');
    bg.addColorStop(1, '#172542');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);

    var mint = ctx.createRadialGradient(W * 0.5, H * 0.4, 0, W * 0.5, H * 0.4, W * 0.62);
    mint.addColorStop(0, 'rgba(52,211,153,0.13)');
    mint.addColorStop(0.55, 'rgba(52,211,153,0.04)');
    mint.addColorStop(1, 'rgba(52,211,153,0)');
    ctx.fillStyle = mint;
    ctx.fillRect(0, 0, W, H);

    var sky = ctx.createRadialGradient(W * 0.16, 0, 0, W * 0.16, 0, W * 0.72);
    sky.addColorStop(0, 'rgba(125,211,252,0.12)');
    sky.addColorStop(1, 'rgba(125,211,252,0)');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, H);

    var vignette = ctx.createRadialGradient(W / 2, H / 2, W * 0.3, W / 2, H / 2, W * 0.78);
    vignette.addColorStop(0, 'rgba(0,0,0,0)');
    vignette.addColorStop(1, 'rgba(0,0,0,0.34)');
    ctx.fillStyle = vignette;
    ctx.fillRect(0, 0, W, H);
  }

  // 이미지를 카드에 꽉 차게(cover) 그린다 — 비율은 자르고 빈 여백은 남기지 않는다.
  function thumbDrawCover(ctx, img, W, H) {
    var iw = img.naturalWidth || img.width;
    var ih = img.naturalHeight || img.height;
    if (!iw || !ih) return;
    var ir = iw / ih;
    var cr = W / H;
    var sw, sh, sx, sy;
    if (ir > cr) { sh = ih; sw = sh * cr; sx = (iw - sw) / 2; sy = 0; }
    else { sw = iw; sh = sw / cr; sx = 0; sy = (ih - sh) / 2; }
    ctx.drawImage(img, sx, sy, sw, sh, 0, 0, W, H);
  }

  // 문구(흰 제목 + 민트 부제)와 우측 하단 워터마크
  function thumbPaintText(ctx, W, H, title, sub) {
    var maxW = W - 220;
    var sizes = [112, 104, 96, 88, 80, 72, 64, 58, 52, 46];
    var titleSize = sizes[sizes.length - 1];
    var lines = [];
    var i;
    for (i = 0; i < sizes.length; i++) {
      ctx.font = thumbFont(sizes[i], 900);
      lines = thumbWrapText(ctx, title, maxW);
      if (lines.length <= 3 && lines.length * sizes[i] * 1.18 <= H * 0.54) {
        titleSize = sizes[i];
        break;
      }
    }
    if (!lines.length && title) {
      ctx.font = thumbFont(titleSize, 900);
      lines = thumbWrapText(ctx, title, maxW);
    }

    var subSize = 58;
    ctx.font = thumbFont(subSize, 800);
    while (sub && subSize > 32 && ctx.measureText(sub).width > maxW) {
      subSize -= 2;
      ctx.font = thumbFont(subSize, 800);
    }

    var titleLH = titleSize * 1.18;
    var titleH = Math.max(titleLH, lines.length * titleLH);
    var subH = sub ? subSize * 1.36 : 0;
    var barH = 8;
    var gapBar = 46;
    var gapSub = sub ? 38 : 0;
    var groupH = barH + gapBar + titleH + gapSub + subH;
    var top = Math.max(96, (H - groupH) / 2 - 4);

    // 포인트 라이트 (민트 짧은 선)
    ctx.save();
    ctx.fillStyle = '#34d399';
    ctx.shadowColor = 'rgba(52,211,153,0.55)';
    ctx.shadowBlur = 24;
    thumbRoundRect(ctx, (W - 88) / 2, top, 88, barH, 4);
    ctx.fill();
    ctx.restore();

    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    ctx.shadowColor = 'rgba(0,0,0,0.45)';
    ctx.shadowBlur = 26;
    ctx.shadowOffsetY = 6;
    var y = top + barH + gapBar;
    ctx.fillStyle = '#ffffff';
    ctx.font = thumbFont(titleSize, 900);
    for (i = 0; i < lines.length; i++) {
      ctx.fillText(lines[i], W / 2, y);
      y += titleLH;
    }
    if (sub) {
      ctx.fillStyle = '#34d399';
      ctx.font = thumbFont(subSize, 800);
      ctx.fillText(sub, W / 2, y + gapSub);
    }
    ctx.restore();

    // 워터마크 (이미지에는 1안/2안 뱃지를 그리지 않는다)
    ctx.save();
    ctx.textAlign = 'right';
    ctx.textBaseline = 'alphabetic';
    ctx.font = thumbFont(30, 700);
    ctx.fillStyle = 'rgba(255,255,255,0.66)';
    ctx.shadowColor = 'rgba(0,0,0,0.45)';
    ctx.shadowBlur = 12;
    ctx.fillText(THUMB_WATERMARK, W - 64, H - 58);
    ctx.restore();
  }

  function drawThumbCard(canvas, t) {
    if (!canvas) return;
    var W = THUMB_SIZE;
    var H = THUMB_SIZE;
    var ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, W, H);
    if (thumbChart.img) {
      // 모드 B) 내 차트 배경 + 어두운 오버레이
      thumbDrawCover(ctx, thumbChart.img, W, H);
      var ov = ctx.createLinearGradient(0, 0, 0, H);
      ov.addColorStop(0, 'rgba(10,16,30,0.62)');
      ov.addColorStop(0.55, 'rgba(10,16,30,0.70)');
      ov.addColorStop(1, 'rgba(10,16,30,0.78)');
      ctx.fillStyle = ov;
      ctx.fillRect(0, 0, W, H);
    } else {
      thumbPaintNavy(ctx, W, H);
    }
    thumbPaintText(ctx, W, H, (t && t.line1) || '', (t && t.line2) || '');
  }

  function thumbCanvasAt(i) {
    return document.getElementById('thumbCanvas' + i);
  }

  function drawAllThumbs() {
    for (var i = 0; i < state.thumbs.length; i++) {
      drawThumbCard(thumbCanvasAt(i), state.thumbs[i]);
    }
  }

  function thumbBgLabel() {
    var el = $('thumbBgState');
    var drop = $('thumbBgDrop');
    if (!el) return;
    if (thumbChart.img) {
      el.textContent = '배경 ON · ' + thumbChart.name + ' — 어두운 오버레이 위에 문구를 얹습니다';
      if (drop) drop.classList.add('has');
    } else {
      el.textContent = '배경 없음 · 다크 네이비 카드';
      if (drop) drop.classList.remove('has');
    }
  }

  function setThumbChartImage(file) {
    if (!file || !/^image\//.test(file.type || '')) {
      toast('이미지 파일만 배경으로 쓸 수 있습니다. (PNG · JPG)', 'bad');
      return;
    }
    var reader = new FileReader();
    reader.onload = function () {
      var img = new Image();
      img.onload = function () {
        thumbChart.img = img;
        thumbChart.name = file.name || '붙여넣은 이미지';
        thumbBgLabel();
        drawAllThumbs();
        toast('차트 배경을 얹었습니다. 카드에서 바로 확인하세요.', 'good');
      };
      img.onerror = function () {
        toast('이미지를 읽지 못했습니다. 다른 파일로 해보세요.', 'bad');
      };
      img.src = reader.result;
    };
    reader.onerror = function () { toast('파일을 읽지 못했습니다.', 'bad'); };
    reader.readAsDataURL(file);
  }

  function clearThumbChart() {
    if (!thumbChart.img) {
      toast('지울 배경이 없습니다. 카드는 다크 네이비 디자인입니다.', 'bad');
      return;
    }
    thumbChart.img = null;
    thumbChart.name = '';
    thumbBgLabel();
    drawAllThumbs();
    toast('차트 배경을 지웠습니다. 다크 네이비 카드로 돌아왔습니다.', 'good');
  }

  function thumbImageFromPaste(items, files) {
    var i, f;
    for (i = 0; items && i < items.length; i++) {
      if (items[i] && items[i].kind === 'file' && items[i].getAsFile) {
        f = items[i].getAsFile();
        if (f && /^image\//.test(f.type || '')) return f;
      }
    }
    for (i = 0; files && i < files.length; i++) {
      if (/^image\//.test(files[i].type || '')) return files[i];
    }
    return null;
  }

  function renderThumbs(thumbs) {
    state.thumbs = (thumbs || []).slice(0, 2);
    var field = $('thumbField');
    var box = $('thumbOptions');
    if (!state.thumbs.length) {
      field.hidden = true;
      box.innerHTML = '';
      return;
    }
    field.hidden = false;
    $('thumbHint').textContent = state.thumbs.length + '안 · 1000×1000 PNG · 카드를 누르면 이미지 복사';
    box.innerHTML = state.thumbs.map(function (t, i) {
      return '<div class="thumb-canvas-card">' +
        '<div class="tc-head"><span class="tc-badge">' + (i + 1) + '안</span>' +
          '<span class="tc-size">' + THUMB_SIZE + '×' + THUMB_SIZE + ' PNG</span></div>' +
        '<div class="tc-canvas-wrap" data-thumb-copy="' + i + '" role="button" tabindex="0" title="클릭하면 이 이미지가 클립보드로 복사됩니다">' +
          '<canvas id="thumbCanvas' + i + '" width="' + THUMB_SIZE + '" height="' + THUMB_SIZE + '"></canvas>' +
        '</div>' +
        '<div class="tc-edit">' +
          '<input class="input tc-input" type="text" data-thumb-line1="' + i + '" value="' + esc(t.line1 || '') + '" placeholder="메인 문구 (흰색)" maxlength="48">' +
          '<input class="input tc-input tc-sub" type="text" data-thumb-line2="' + i + '" value="' + esc(t.line2 || '') + '" placeholder="서브 문구 (민트)" maxlength="60">' +
        '</div>' +
        '<div class="tc-actions">' +
          '<button class="btn sm primary" type="button" data-thumb-copy="' + i + '">🖼️ 이미지 복사</button>' +
          '<button class="btn sm" type="button" data-thumb-png="' + i + '">💾 PNG 저장</button>' +
          '<button class="btn sm ghost" type="button" data-thumb-text="' + i + '">📋 문구만</button>' +
        '</div>' +
      '</div>';
    }).join('');
    thumbBgLabel();
    drawAllThumbs();
    // 웹폰트가 늦게 준비되면 글자 폭이 달라지므로 한 번 더 그린다
    if (document.fonts && document.fonts.ready && document.fonts.ready.then) {
      document.fonts.ready.then(function () {
        if (state.thumbs.length) drawAllThumbs();
      }, function () {});
    }
  }

  function thumbBlob(canvas) {
    return new Promise(function (resolve) {
      if (!canvas) { resolve(null); return; }
      if (canvas.toBlob) {
        canvas.toBlob(function (b) { resolve(b || null); }, 'image/png');
        return;
      }
      try {
        var data = canvas.toDataURL('image/png').split(',')[1];
        var bin = atob(data);
        var arr = new Uint8Array(bin.length);
        for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
        resolve(new Blob([arr], { type: 'image/png' }));
      } catch (e) { resolve(null); }
    });
  }

  function thumbFileName(i) {
    var d = new Date();
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    return 'Trader315_썸네일_' + (i + 1) + '안_' + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) +
      '_' + pad(d.getHours()) + pad(d.getMinutes()) + '.png';
  }

  function downloadThumbPng(i, blob) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = thumbFileName(i);
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
  }

  async function copyThumbImage(i) {
    var canvas = thumbCanvasAt(i);
    if (!canvas) return;
    var blob = await thumbBlob(canvas);
    if (!blob) { toast('썸네일 이미지를 만들지 못했습니다.', 'bad'); return; }
    var ok = false;
    try {
      if (navigator.clipboard && window.ClipboardItem && navigator.clipboard.write) {
        await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
        ok = true;
      }
    } catch (e) { ok = false; }
    if (ok) {
      toast('썸네일 이미지가 복사되었습니다! 네이버 에디터에서 Ctrl+V 하세요.', 'good');
      return;
    }
    // 이미지 클립보드가 막힌 브라우저 → PNG 다운로드로 자동 폴백
    downloadThumbPng(i, blob);
    toast('이 브라우저에서는 이미지 복사가 막혀 PNG로 저장했습니다. 에디터에 끌어다 놓으세요.', 'bad');
  }

  async function saveThumbPng(i) {
    var blob = await thumbBlob(thumbCanvasAt(i));
    if (!blob) { toast('PNG를 만들지 못했습니다.', 'bad'); return; }
    downloadThumbPng(i, blob);
    toast('PNG로 저장했습니다: ' + thumbFileName(i), 'good');
  }

  async function copyThumbText(i) {
    var t = state.thumbs[i] || {};
    var text = ((t.line1 || '') + '\n' + (t.line2 || '')).trim();
    if (!text) { toast('복사할 문구가 없습니다.', 'bad'); return; }
    try {
      await navigator.clipboard.writeText(text);
      toast('썸네일 문구를 복사했습니다.', 'good');
    } catch (e) {
      toast('복사에 실패했습니다. 문구를 직접 선택해 주세요.', 'bad');
    }
  }

  /* ------------------------------------------------------------------ */
  /* 팩트·시세 검증 (v1.0.10)                                          */
  /*   생성 직후 서버가 자동으로 돌린 결과를 그리고, 수동 재검증·문장 보정 */
  /* ------------------------------------------------------------------ */

  var FACT_STATUS = {
    pass: { cls: 'pass', label: '통과' },
    corrected: { cls: 'corrected', label: '자동 교정됨' },
    direction: { cls: 'warn', label: '방향 모순' },
    check: { cls: 'warn', label: '점검 필요' },
    empty: { cls: 'empty', label: '검증 안 함' }
  };

  function renderFacts(facts) {
    var badge = $('factBadge');
    var list = $('factList');
    var score = $('factScore');
    var fixBtn = $('btnFactFix');
    if (!badge || !list) return;
    if (!facts) {
      badge.hidden = true;
      list.innerHTML = '';
      if (score) { score.className = 'mini'; score.textContent = '원고를 만들면 자동으로 검증합니다'; }
      if (fixBtn) fixBtn.hidden = true;
      state.facts = null;
      return;
    }
    var st = FACT_STATUS[facts.status] || FACT_STATUS.check;
    badge.hidden = false;
    badge.className = 'fact-badge ' + st.cls;
    badge.innerHTML = '<b>' + (facts.status === 'pass' ? '✓' : (facts.status === 'direction' ? '!' : '↻')) + ' ' + esc(st.label) + '</b>' +
      '<span>' + esc(facts.summary || '') + '</span>';
    if (score) {
      score.className = 'mini ' + (facts.status === 'pass' ? 'ok' : 'bad');
      score.textContent = (facts.checked || 0) + '종목 확인 · ' + (facts.corrections || []).length + '건 교정 · ' +
        (facts.contradictions || []).length + '건 모순 · ' + String(facts.checked_at || '');
    }

    var rows = [];
    (facts.corrections || []).forEach(function (c) {
      rows.push('<div class="fact-item corr"><span class="fi-tag">보정</span>' +
        '<span class="fi-body">' + esc(c.note || (c.name + ' ' + c.field + ' ' + c.before + ' → ' + c.after)) + '</span></div>');
    });
    (facts.contradictions || []).forEach(function (c, i) {
      rows.push('<div class="fact-item conf"><span class="fi-tag">모순</span>' +
        '<span class="fi-body"><b>' + esc(c.name) + ' ' + esc(c.ratio_text) + '</b>' +
        ' <span class="muted">(' + esc(c.expected) + ' 흐름인데 ‘' + esc(c.found) + '’로 서술)</span>' +
        '<span class="fi-quote">' + esc(c.sentence) + '</span>' +
        '<button class="btn xs ghost" type="button" data-fact-jump="' + i + '">문장 찾기</button>' +
        '</span></div>');
    });
    (facts.placeholders || []).forEach(function (p) {
      rows.push('<div class="fact-item memo"><span class="fi-tag">문구</span>' +
        '<span class="fi-body">' + esc(p.line_no) + '번째 줄에 스튜디오 안내 문구가 남아 있습니다: ' +
        esc(p.text) + '</span></div>');
    });
    (facts.new_stocks || []).forEach(function (name) {
      rows.push('<div class="fact-item auto"><span class="fi-tag">자동</span>' +
        '<span class="fi-body">③번에 없던 <b>' + esc(name) + '</b> 을(를) 본문에서 찾아 실측 시세로 검증했습니다.</span></div>');
    });
    if (!rows.length) {
      rows.push('<div class="fact-item ok"><span class="fi-tag">OK</span>' +
        '<span class="fi-body">' + esc(facts.summary || '고칠 곳이 없습니다.') + '</span></div>');
    }
    list.innerHTML = rows.join('');
    if (fixBtn) fixBtn.hidden = !(facts.contradictions || []).length;
    state.facts = facts;
  }

  function applyFactBody(body) {
    if (typeof body !== 'string' || body === $('bodyInput').value) return;
    $('bodyInput').value = body;
    updateBodyMeta();
    saveDraft();
    refreshChecklist();
  }

  async function verifyFacts() {
    var body = $('bodyInput').value || '';
    if (!body.trim()) { toast('검증할 본문이 없습니다.', 'bad'); return; }
    var btn = $('btnFactCheck');
    setBusy(btn, true, '검증 중…');
    $('factHint').textContent = '본문에 나온 종목을 네이버 금융에서 다시 확인하고 있습니다…';
    try {
      var r = await api('/api/verify-facts', {
        method: 'POST',
        body: { body: body, quotes: state.quotes }
      });
      if (r.quotes && r.quotes.length) {
        state.quotes = r.quotes;
        renderQuotes(state.quotes, []);
      }
      applyFactBody(r.body);
      renderFacts(r);
      renderUsage(r.usage || state.usage);
      updateSummary();
      var corr = (r.corrections || []).length;
      $('factHint').textContent = (r.summary || '') + (corr ? ' — 숫자는 본문에 바로 반영했습니다.' : '');
      toast(corr ? corr + '건을 실측값으로 고쳤습니다.' : '검증했습니다: ' + (r.summary || ''), corr ? 'good' : 'good');
    } catch (e) {
      $('factHint').textContent = e.message;
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  async function fixFactSentences() {
    var body = $('bodyInput').value || '';
    if (!body.trim()) { toast('보정할 본문이 없습니다.', 'bad'); return; }
    var btn = $('btnFactFix');
    setBusy(btn, true, 'AI 보정 중…');
    try {
      var r = await api('/api/fact-fix', {
        method: 'POST',
        body: { body: body, quotes: state.quotes }
      });
      applyFactBody(r.body);
      if (r.facts) renderFacts(r.facts);
      renderUsage(r.usage || state.usage);
      toast(r.message || '모순 문장을 보정했습니다.', 'good');
      $('factHint').textContent = r.message || '';
    } catch (e) {
      toast(e.message, 'bad');
      $('factHint').textContent = e.message;
    } finally {
      setBusy(btn, false);
    }
  }

  function jumpToFactSentence(index) {
    var facts = state.facts || {};
    var item = (facts.contradictions || [])[index];
    var area = $('bodyInput');
    if (!item || !area) return;
    var pos = area.value.indexOf(item.sentence);
    if (pos < 0) { toast('본문에서 그 문장을 찾지 못했습니다. 직접 고쳐 주세요.', 'bad'); return; }
    area.focus();
    area.setSelectionRange(pos, pos + item.sentence.length);
    var ratio = area.value.slice(0, pos).split('\n').length;
    area.scrollTop = Math.max(0, (ratio - 3) * 22);
  }

  /* v1.0.16) 방금 찾아 둔 기사 팩트(제목+요약) — 자동 다듬기·점검이 미검증 수치를 대조할 근거 */
  function issueNewsText() {
    var n = state.issueNews || {};
    return (n.items || []).map(function (i) {
      return (i.title || '') + ' ' + (i.description || '');
    }).join(' ');
  }

  /* v1.0.16) [✨ 걸린 항목 자동 다듬기] — 이미 나온 글의 클리셰·어미·복사·미검증 수치를 한 번에 교정 */
  async function polishDraft() {
    var body = $('bodyInput').value || '';
    if (!body.trim()) { toast('다듬을 본문이 없습니다.', 'bad'); return; }
    var btn = $('btnPolish');
    setBusy(btn, true, '자동 다듬는 중… 20~40초');
    $('polishHint').textContent = '걸린 문장만 골라 고치고 있습니다. 표·종목은 그대로 둡니다.';
    try {
      var r = await api('/api/polish', {
        method: 'POST',
        body: {
          title: $('titleInput').value,
          body: body,
          tags: $('tagsInput').value,
          links: checkedLinks(),
          quotes: checklistQuotes(),
          styleNames: checkedStyles(),
          memo: $('memoInput') ? $('memoInput').value : '',
          newsText: issueNewsText(),
          faq: faqValue()
        }
      });
      if (r.applied && r.body) {
        $('bodyInput').value = r.body;
        updateBodyMeta();
        saveDraft();
      }
      renderChecklist(r.checklist || null);
      renderUsage(r.usage || state.usage);
      var left = (r.remaining || []).length;
      toast(r.message || '걸린 항목을 다듬었습니다.', left ? 'bad' : 'good');
      $('polishHint').textContent = r.message || '';
    } catch (e) {
      toast(e.message, 'bad');
      $('polishHint').textContent = e.message;
    } finally {
      setBusy(btn, false);
    }
  }

  function renderChecklist(cl) {
    var box = $('checkList');
    var score = $('checkScore');
    if (!cl || !cl.items || !cl.items.length) {
      box.innerHTML = '';
      score.className = 'mini';
      score.textContent = '본문을 넣으면 자동 점검합니다';
      return;
    }
    box.innerHTML = cl.items.map(function (item) {
      return '<div class="check ' + (item.ok ? 'ok' : 'no') + '" title="' + esc(item.need || '') + '">' +
        '<span class="ck">' + (item.ok ? '✓' : '!') + '</span>' +
        '<span class="c-body"><span class="c-label">' + esc(item.label) + '</span>' +
        '<span class="c-detail">' + esc(item.detail || '') + '</span></span></div>';
    }).join('') + (cl.badges || []).map(function (b) {
      /* v1.0.12) 통과·실패에는 넣지 않고 배지로만 알려준다 (리스크 변수 블록) */
      return '<div class="check badge ' + (b.ok ? 'ok' : 'no') + '">' +
        '<span class="ck">' + (b.ok ? '★' : '☆') + '</span>' +
        '<span class="c-body"><span class="c-label">' + esc(b.label) + ' <em>배지</em></span>' +
        '<span class="c-detail">' + esc(b.detail || '') + '</span></span></div>';
    }).join('');
    score.className = 'mini ' + (cl.ok ? 'ok' : 'bad');
    score.textContent = cl.passed + '/' + cl.total + ' 통과' + (cl.ok ? ' · 발행 가능' : ' · 보완 필요');
  }

  /* v1.0.14) 하단 Q&A 옵션 — none(기본) / auto / always */
  function faqValue() {
    var sel = $('faqMode');
    var v = sel ? sel.value : (state.faq || 'none');
    return v === 'auto' || v === 'always' ? v : 'none';
  }

  /* v1.0.14) 점검에는 처음 넣은 종목만 넘긴다(본문에서 새로 찾은 종목은 빠짐으로 세지 않는다) */
  function checklistQuotes() {
    var names = state.stockCheckNames;
    if (!names || !names.length) return state.quotes;
    var set = {};
    names.forEach(function (n) { set[n] = 1; });
    return state.quotes.filter(function (q) { return set[q.name || q.query]; });
  }

  var refreshChecklist = debounce(async function () {
    var body = $('bodyInput').value || '';
    if (!body.trim()) {
      renderChecklist(null);
      return;
    }
    try {
      var r = await api('/api/checklist', {
        method: 'POST',
        body: {
          title: $('titleInput').value,
          body: body,
          tags: $('tagsInput').value,
          links: checkedLinks(),
          quotes: checklistQuotes(),
          faq: faqValue(),
          // v1.0.16) 메모·말투 샘플·기사 팩트까지 넘겨 미검증 수치·문장 복사도 함께 점검
          memo: $('memoInput') ? $('memoInput').value : '',
          styleNames: checkedStyles(),
          newsText: issueNewsText(),
          mode: state.mode
        }
      });
      renderChecklist(r);
    } catch (e) { /* 점검은 조용히 */ }
  }, 700);

  /* v1.0.28) 발행 전 로컬 점검 — AI·네트워크 호출 0회 (서버가 파이썬으로만 본다) */
  var refreshPrepublish = debounce(async function () {
    var body = $('bodyInput').value || '';
    var title = $('titleInput').value || '';
    if (!body.trim() && !title.trim()) {
      renderPrepublish(null);
      return;
    }
    try {
      var r = await api('/api/prepublish', {
        method: 'POST',
        body: {
          title: title,
          body: body,
          keyword: state.keyword || ''
        }
      });
      renderPrepublish(r);
    } catch (e) { /* 점검은 조용히 */ }
  }, 350);

  function renderPrepublish(r) {
    var bar = $('prepublishBar');
    if (!bar) return;
    if (!r || r.empty) {
      bar.hidden = true;
      return;
    }
    bar.hidden = false;
    bar.className = 'prepublish' + (r.ok ? ' pass' : ' warn');
    var score = $('prepublishScore');
    if (score) {
      score.textContent = r.ok
        ? '✓ 통과 · 고칠 것 없음'
        : '! 고칠 것 ' + (r.warnings || []).length + '개';
    }
    var items = r.items || [];
    $('prepublishItems').innerHTML = items.map(function (item) {
      return '<span class="pp-chip ' + (item.ok ? 'ok' : 'no') + '">' +
        (item.ok ? '✓ ' : '! ') + esc(item.label) +
        ' <em>' + esc(item.detail) + '</em></span>';
    }).join('');
  }

  function renderTagChips() {
    var tags = $('tagsInput').value.split(/[,，、]/).map(function (t) { return t.trim(); }).filter(Boolean);
    $('tagCount').textContent = tags.length;
    $('tagChips').innerHTML = tags.map(function (t) { return '<span class="chip">#' + esc(t) + '</span>'; }).join('');
  }

  function updateBodyMeta() {
    var body = $('bodyInput').value || '';
    var chars = body.replace(/\s/g, '').length;
    var ph = (body.match(/\[\s*(사진|차트|이미지|그래프|image|chart|photo|img)/gi) || []).length;
    $('charCount').textContent = num(chars) + '자';
    $('bodyMeta').textContent = num(chars) + '자 · 사진/차트 자리 ' + ph + '곳';
    refreshPrepublish();
  }

  /* ------------------------------------------------------------------ */
  /* 결과 내보내기                                                      */
  /* ------------------------------------------------------------------ */

  function composeMarkdown() {
    var title = $('titleInput').value.trim();
    var tags = $('tagsInput').value.trim();
    var body = $('bodyInput').value.trim();
    if (!title && !body) return '';
    return '## 제목\n' + title + '\n\n## 태그\n' + tags + '\n\n## 본문\n\n' + body + '\n';
  }

  function copyRich(html, text) {
    return new Promise(function (resolve) {
      function fallback() {
        try {
          var holder = document.createElement('div');
          holder.setAttribute('contenteditable', 'true');
          holder.style.position = 'fixed';
          holder.style.left = '-9999px';
          holder.style.top = '0';
          holder.style.width = '640px';
          holder.style.opacity = '0';
          holder.innerHTML = html;
          document.body.appendChild(holder);
          var range = document.createRange();
          range.selectNodeContents(holder);
          var sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
          var ok = false;
          try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
          sel.removeAllRanges();
          document.body.removeChild(holder);
          resolve(ok);
        } catch (e) {
          resolve(false);
        }
      }
      try {
        if (navigator.clipboard && window.ClipboardItem && navigator.clipboard.write) {
          var item = new ClipboardItem({
            'text/html': new Blob([html], { type: 'text/html' }),
            'text/plain': new Blob([text], { type: 'text/plain' })
          });
          navigator.clipboard.write([item]).then(function () { resolve(true); }, fallback);
          return;
        }
      } catch (e) { /* fallback */ }
      fallback();
    });
  }

  async function copyNaver() {
    var md = composeMarkdown();
    if (!md) { toast('원고가 비어 있습니다.', 'bad'); return; }
    var btn = $('btnCopy');
    setBusy(btn, true, '변환 중…');
    try {
      // v1.0.33) 글 모드도 보낸다 — 테마 글인데 📌 3대 칼럼 박스가 빠졌으면 서버가 맨 하단에 넣는다
      var r = await api('/api/to-naver-html', { method: 'POST', body: { markdown: md, mode: state.mode } });
      if (!r.html) { toast('본문이 비어 있습니다.', 'bad'); return; }
      var ok = await copyRich(r.html, r.text);
      if (ok) toast('복사 완료 → 네이버 에디터 본문에서 Ctrl+V', 'good');
      else toast('복사에 실패했습니다. [미리보기]를 열어 직접 선택해 복사해 주세요.', 'bad');
      $('copyHint').textContent = '본문 ' + num(r.chars) + '자 · 사진/차트 자리 ' + (r.images || 0) +
        '곳 · 붙여넣은 뒤 표시 줄만 지우면 됩니다.';
    } catch (e) {
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  async function copyTags() {
    var tags = $('tagsInput').value.split(/[,，、]/).map(function (t) { return t.trim(); }).filter(Boolean);
    if (!tags.length) { toast('태그가 없습니다.', 'bad'); return; }
    try {
      await navigator.clipboard.writeText(tags.join(', '));
      toast('태그 ' + tags.length + '개를 복사했습니다 → 네이버 태그칸에 Ctrl+V', 'good');
    } catch (e) {
      toast('복사에 실패했습니다. 태그칸을 직접 선택해 주세요.', 'bad');
    }
  }

  async function showPreview() {
    var box = $('previewBox');
    if (!box.hidden) { box.hidden = true; return; }
    var md = composeMarkdown();
    if (!md) { toast('원고가 비어 있습니다.', 'bad'); return; }
    try {
      var r = await api('/api/to-naver-html', { method: 'POST', body: { markdown: md, mode: state.mode } });
      var html = '';
      if (r.title) html += '<h3 class="pv-title">' + esc(r.title) + '</h3>';
      if (r.tags && r.tags.length) {
        html += '<div class="pv-tags">' + r.tags.map(function (t) { return '<span>#' + esc(t) + '</span>'; }).join('') + '</div>';
      }
      html += r.html || '<p class="muted">본문이 비어 있습니다.</p>';
      box.innerHTML = html;
      box.hidden = false;
    } catch (e) { toast(e.message, 'bad'); }
  }

  async function saveMd() {
    var md = composeMarkdown();
    if (!md) { toast('원고가 비어 있습니다.', 'bad'); return; }
    var stamp = new Date();
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    var name = 'Trader315_' + stamp.getFullYear() + pad(stamp.getMonth() + 1) + pad(stamp.getDate()) +
      '_' + pad(stamp.getHours()) + pad(stamp.getMinutes()) + '_' + (state.keyword || 'draft').replace(/[\\/:*?"<>|\s]+/g, '_') + '.md';
    try {
      var r = await api('/api/save-md', { method: 'POST', body: { name: name, markdown: md } });
      var blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = name;
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
      toast('저장: ' + (r.path || name), 'good');
    } catch (e) { toast(e.message, 'bad'); }
  }

  /* ------------------------------------------------------------------ */
  /* 사진                                                               */
  /* ------------------------------------------------------------------ */

  async function loadPhotos(silent) {
    var q = $('photoQuery').value.trim() || state.keyword;
    if (!q) { toast('사진 검색어를 입력해 주세요.', 'bad'); return; }
    if (!$('photoQuery').value) $('photoQuery').value = q;
    var btn = $('btnPhotos');
    setBusy(btn, true, '찾는 중…');
    try {
      var r = await api('/api/photos', {
        method: 'POST',
        body: { query: q, source: $('photoSource').value, count: 3 }
      });
      state.photos = r.photos || [];
      renderPhotos(r);
      renderUsage(r.usage || state.usage);
      if (!silent) toast(state.photos.length + '장을 찾았습니다.', 'good');
    } catch (e) {
      if (!silent) toast(e.message, 'bad');
      if (!state.photos.length) {
        $('photoGrid').innerHTML = '<div class="photo-empty">' + esc(e.message) + '</div>';
      }
    } finally {
      setBusy(btn, false);
    }
  }

  function renderPhotos(r) {
    var box = $('photoGrid');
    var photos = r.photos || [];
    if (!photos.length) {
      box.innerHTML = '<div class="photo-empty">사진을 찾지 못했습니다. 영어 검색어로 다시 시도해 보세요.</div>';
      return;
    }
    box.innerHTML = photos.map(function (p, i) {
      var name = (state.keyword || 'photo') + '_' + (i + 1) + '.jpg';
      var dl = '/api/photo-download?url=' + encodeURIComponent(p.full || p.regular) + '&name=' + encodeURIComponent(name);
      return '<div class="photo">' +
        '<a href="' + esc(p.page || '#') + '" target="_blank" rel="noopener"><img class="ph-img" loading="lazy" src="' + esc(p.thumb) + '" alt="' + esc(p.alt || '') + '"></a>' +
        '<div class="ph-body"><div class="ph-alt">' + esc(p.alt || '무료 사진') + '</div>' +
        '<div class="ph-meta">' + esc(p.source) + ' · ' + (p.author ? (p.author_url ? '<a href="' + esc(p.author_url) + '" target="_blank" rel="noopener">' + esc(p.author) + '</a>' : esc(p.author)) : '') + '</div>' +
        '<div class="ph-actions">' +
        '<a class="btn xs" href="' + dl + '">저장</a>' +
        '<a class="btn xs ghost" href="' + esc(p.page || p.full) + '" target="_blank" rel="noopener">원본</a>' +
        '<button class="btn xs ghost" type="button" data-insert="' + esc(p.alt || state.keyword) + '">본문에 자리</button>' +
        '</div></div></div>';
    }).join('');
  }

  function insertPlaceholder(text) {
    var ta = $('bodyInput');
    var snippet = '\n\n[사진 위치: ' + (text || '사진 설명') + ']\n';
    var pos = typeof ta.selectionStart === 'number' ? ta.selectionStart : ta.value.length;
    ta.value = ta.value.slice(0, pos) + snippet + ta.value.slice(pos);
    ta.focus();
    ta.selectionStart = ta.selectionEnd = pos + snippet.length;
    updateBodyMeta();
    saveDraft();
    toast('본문에 사진 자리를 넣었습니다.');
  }

  /* ------------------------------------------------------------------ */
  /* 설정 모달                                                          */
  /* ------------------------------------------------------------------ */

  var SCHEMA = [
    {
      key: 'ai', title: 'AI 엔진 선택', ready: null,
      fields: [
        { k: 'provider', label: '엔진', type: 'select', options: [
          { value: 'auto', label: '자동 (Gemini → 429 시 Groq 전환)' },
          { value: 'groq', label: 'Groq (무료 · 카드 불필요)' },
          { value: 'gemini', label: 'Gemini' }
        ] }
      ],
      tip: 'Gemini 무료 한도(하루 250회)가 막히면 <b>Groq</b> 으로 자동 전환합니다. Groq 키만 있고 Gemini 키가 비어 있으면 자동·Gemini 를 골라도 Groq 으로 동작합니다.'
    },
    {
      key: 'groq', title: 'Groq (무료 AI · 카드 불필요)', ready: 'groq',
      fields: [
        { k: 'api_key', label: 'Groq API Key', secret: true, ph: 'gsk_...' },
        { k: 'model', label: '모델', ph: 'openai/gpt-oss-120b' }
      ],
      tip: '<a href="https://console.groq.com/keys" target="_blank" rel="noopener">console.groq.com/keys</a> — 구글 로그인만 하면 <b>카드 없이 무료 키</b>가 나옵니다. 무료 한도는 분당 30회 · 하루 1,000회 · 분당 8,000토큰 · 하루 200,000토큰입니다. 기본 모델 <code>openai/gpt-oss-120b</code> (또는 <code>openai/gpt-oss-20b</code> · <code>qwen/qwen3.8-27b</code>). 2026-08-16 종료된 <code>llama-3.3-70b-versatile</code> 같은 예전 이름을 넣어 두면 새 모델로 바꿔 부릅니다.<br>긴 원고(10종목 이상)는 분당 토큰 한도에 걸릴 수 있습니다 — 그때는 Gemini 가 낫습니다.'
    },
    {
      key: 'gemini', title: 'Gemini (AI 원고 생성)', ready: 'gemini',
      fields: [
        { k: 'api_key', label: 'API Key', secret: true, ph: 'AIza...' },
        { k: 'model', label: '모델', ph: 'gemini-2.5-flash' },
        { k: 'daily_limit', label: '일일 한도', type: 'number' },
        { k: 'minute_limit', label: '분당 한도', type: 'number' }
      ],
      tip: '무료 키: <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">Google AI Studio → Get API key</a>. 무료 한도는 시기에 따라 달라지니 숫자는 직접 맞춰 주세요(기본 250/일, 10/분).'
    },
    {
      key: 'searchad', title: '네이버 검색광고 (검색량 · 세부키워드)', ready: 'searchad',
      fields: [
        { k: 'customer_id', label: 'Customer ID', ph: '숫자 ID' },
        { k: 'access_license', label: 'Access License', secret: true },
        { k: 'secret_key', label: 'Secret Key', secret: true }
      ],
      tip: '<a href="https://searchad.naver.com" target="_blank" rel="noopener">searchad.naver.com</a> → 도구 → API 사용 관리 → 액세스라이선스 발급. 서명은 HMAC-SHA256 으로 자동 처리됩니다.'
    },
    {
      key: 'naver_open', title: '네이버 검색 API (블로그·뉴스)', ready: 'naver_open',
      fields: [
        { k: 'naver_api_mode', label: '발급 방식', type: 'select', options: [
          { value: 'apihub', label: 'NAVER API HUB (2026-07-31 이후 신규)' },
          { value: 'legacy', label: '구 개발자센터 (기존 키 · 2027-06-30 까지)' }
        ] },
        { k: 'client_id', label: 'Client ID', ph: 'API HUB 또는 개발자센터 Client ID' },
        { k: 'client_secret', label: 'Client Secret', secret: true },
        { k: 'daily_limit', label: '일일 한도', type: 'number' }
      ],
      tip: '<b>NAVER API HUB</b>: <a href="https://console.ncloud.com" target="_blank" rel="noopener">console.ncloud.com</a> → Services → Application Services → <b>NAVER API HUB</b> → Application 등록에서 <b>블로그·뉴스</b> 검색을 체크 → [인증 정보] 에서 Client ID · Client Secret. 하루 25,000건 · 한 달 775,000건을 블로그·뉴스가 함께 씁니다.<br>' +
        '<b>구 개발자센터</b>: <a href="https://developers.naver.com/apps/#/register" target="_blank" rel="noopener">developers.naver.com</a> → 애플리케이션 등록(사용 API: 검색). 2026-07-31 부로 신규 발급은 끝났고, 기존 키는 2027-06-30 까지 쓸 수 있습니다.<br>' +
        '뉴스 권한이 없어도 블로그 검색은 그대로 돌아가고, 핫이슈는 경제지 RSS 로 대신합니다.'
    },
    {
      key: 'unsplash', title: 'Unsplash (무료 사진 3장)', ready: 'unsplash',
      fields: [
        { k: 'access_key', label: 'Access Key', secret: true },
        { k: 'hourly_limit', label: '시간당 한도', type: 'number' }
      ],
      tip: '<a href="https://unsplash.com/developers" target="_blank" rel="noopener">unsplash.com/developers</a> → New application → Access Key. Demo 앱은 시간당 50회입니다.'
    },
    {
      key: 'pexels', title: 'Pexels (선택 — 사진 대체)', ready: 'pexels',
      fields: [
        { k: 'api_key', label: 'API Key', secret: true },
        { k: 'hourly_limit', label: '시간당 한도', type: 'number' }
      ],
      tip: '<a href="https://www.pexels.com/api/" target="_blank" rel="noopener">pexels.com/api</a> → 무료 키. Unsplash 가 막힐 때 대신 씁니다.'
    },
    {
      key: 'blog', title: '블로그 정보', ready: null,
      fields: [
        { k: 'blog_id', label: '블로그 ID', ph: 'trader315' },
        { k: 'url', label: '주소', ph: 'https://blog.naver.com/trader315' }
      ],
      tip: '내부 링크 후보는 아래 [링크] 항목에서 관리합니다.'
    }
  ];

  function buildSettings() {
    var cfg = state.config || {};
    var ready = (state.status && state.status.ready) || {};
    var body = $('settingsBody');
    var env = (state.status && state.status.env) || { path: '.env', exists: false, count: 0 };
    // v1.0.19) ~/.trader315 자동 보존 폴더 · 테마 글 하단 3대 칼럼 박스
    var gdata = (state.status && state.status.global_data) || {};
    var pinned = cfg.pinned_links || (state.status && state.status.pinned_links) || {};
    var pinnedItems = pinned.items || [];
    var pinnedSection = '<div class="sec pinned-sec">' +
      '<div class="sec-head"><h3>테마 글 하단 3대 칼럼 박스</h3>' +
      '<span class="badge ' + (pinned.enabled ? 'ok' : 'no') + '">' + (pinned.enabled ? '사용 중' : '꺼짐') + '</span></div>' +
      '<div class="f"><label>박스 제목</label>' +
      '<input class="input" id="pinnedTitle" type="text" value="' + esc(pinned.title || '') + '" placeholder="전업투자자의 필수 기준 3대 칼럼"></div>' +
      '<div class="f"><label>항목 (한 줄에 "제목 | 설명 | URL")</label>' +
      '<textarea class="input" id="pinnedInput" rows="4" placeholder="지지·저항선 잡는 법 | 지지와 저항을 알면 차트가 편안해집니다 | https://blog.naver.com/trader315/224488249819">' +
      esc(pinnedItems.map(function (it) { return (it.title || '') + ' | ' + (it.desc || '') + ' | ' + (it.url || ''); }).join('\n')) +
      '</textarea></div>' +
      '<label class="lm-force"><input type="checkbox" id="pinnedEnabled"' + (pinned.enabled ? ' checked' : '') + '> 테마·관련주 글 맨 하단에 이 박스 넣기</label>' +
      '<p class="tip">테마 글의 고정 엔딩·면책 문구 뒤, <b>맨 하단</b>에 <b>1칸 표 박스</b>(연한 파란 배경·파란 테두리)로 들어갑니다. 네이버가 표 스타일은 깎지 않아서 [1초 복붙]만 해도 그대로 붙고, 항목마다 <b>보러가기 →</b> 링크가 걸립니다.</p></div>';
    var globalSection = '<div class="sec global-sec">' +
      '<div class="sec-head"><h3>PC 영구 저장 폴더</h3>' +
      '<span class="badge ' + (gdata.enabled === false ? 'no' : 'ok') + '">' + (gdata.enabled === false ? '꺼짐' : '자동 백업') + '</span></div>' +
      '<p class="tip">설정·API 키·학습한 스타일을 <code>' + esc(gdata.dir || '~/.trader315') + '</code> 에 자동으로 백업합니다.<br>' +
      '새 버전 zip 을 다른 폴더에 풀어도, 앱을 켜면 이 폴더에서 <b>자동으로 다시 불러옵니다.</b> 더 이상 .env·config.json 을 손으로 복사하지 않아도 됩니다.</p>' +
      (gdata.config ? '<p class="tip">config 백업 있음 · .env ' + (gdata.env ? '백업 있음' : '없음') + ' · 스타일 ' + (gdata.styles || 0) + '개</p>' : '<p class="tip">아직 백업이 없습니다. 설정을 저장하면 바로 만들어집니다.</p>') +
      '</div>';
    var envSection = '<div class="sec env-sec">' +
      '<div class="sec-head"><h3>PC 이동용 설정 파일 (.env)</h3>' +
      '<span class="badge ' + (env.exists ? 'ok' : 'no') + '">' + (env.exists ? '파일 있음 · ' + (env.count || 0) + '개 값' : '아직 없음') + '</span></div>' +
      '<div class="row"><a class="btn sm" href="/api/env/export" download="trader315_blogstudio_keys.env">설정(.env) 내보내기</a>' +
      '<button class="btn sm ghost" id="btnEnvImport" type="button">설정(.env) 불러오기</button>' +
      '<input type="file" id="envFile" accept=".env,text/plain" hidden></div>' +
      '<p class="tip">집 PC ↔ 새 노트북 이동은 <b>이 파일 하나</b>로 끝납니다. 내보낸 파일에는 API 키가 들어 있으니 남에게 보내지 마세요.<br>' +
      '현재 파일: <code>' + esc(env.path || '.env') + '</code> · 값이 있는 항목만 <code>data/config.json</code> 보다 우선 적용됩니다. ' +
      '저장할 때 <code>data/config.json</code> 과 <code>.env</code> 에 함께 기록됩니다.</p></div>';
    body.innerHTML = envSection + pinnedSection + globalSection + SCHEMA.map(function (sec) {
      var conf = cfg[sec.key] || {};
      var isReady = sec.ready ? !!ready[sec.ready] : true;
      var badge = sec.ready
        ? '<span class="badge ' + (isReady ? 'ok' : 'no') + '">' + (isReady ? '연결됨' : '키 없음') + '</span>'
        : '';
      var fields = sec.fields.map(function (f) {
        var val = conf[f.k] == null ? '' : conf[f.k];
        var type = f.type || 'text';
        var extra = f.secret ? ' autocomplete="off" spellcheck="false"' : '';
        if (type === 'select') {
          return '<div class="f"><label>' + esc(f.label) + '</label>' +
            '<select class="input select" data-sec="' + sec.key + '" data-key="' + f.k + '">' +
            (f.options || []).map(function (o) {
              return '<option value="' + esc(o.value) + '"' +
                (String(val) === String(o.value) ? ' selected' : '') + '>' + esc(o.label) + '</option>';
            }).join('') + '</select></div>';
        }
        return '<div class="f"><label>' + esc(f.label) + '</label>' +
          '<input class="input" data-sec="' + sec.key + '" data-key="' + f.k + '" type="' + type + '"' + extra +
          ' value="' + esc(val) + '" placeholder="' + esc(f.ph || '') + '"></div>';
      }).join('');
      var hasSecret = sec.fields.some(function (f) { return f.secret && conf[f.k]; });
      var clear = hasSecret && sec.ready
        ? '<button class="btn xs ghost clear" type="button" data-clear="' + sec.key + '">저장된 키 지우기</button>'
        : '';
      return '<div class="sec"><div class="sec-head"><h3>' + esc(sec.title) + '</h3>' + badge + '</div>' +
        fields + '<p class="tip">' + sec.tip + '</p>' + clear + '</div>';
    }).join('') +
      '<div class="sec"><div class="sec-head"><h3>내부 링크 후보</h3><span class="badge">' +
      ((state.links || []).length) + '개</span></div>' +
      '<div class="f"><label>목록 (한 줄에 "제목 | URL")</label>' +
      '<textarea class="input" id="linksInput" rows="4" placeholder="강한 종목 4가지 기준 (3호) | https://blog.naver.com/trader315/224488296633">' +
      esc((state.links || []).map(function (l) { return (l.title || '') + ' | ' + (l.url || ''); }).join('\n')) +
      '</textarea></div><p class="tip">원고 중간에 들어갈 기존 글 링크입니다. 2~3개만 체크해서 쓰세요.<br>' +
      '여기에 직접 넣지 않아도 메인 화면의 <b>[내 블로그 글 지금 불러오기]</b> 를 누르면 ' +
      '내 블로그 최신 글이 자동으로 채워집니다(프로그램을 켜면 한 번은 자동으로 됩니다).</p></div>';
    $('settingsStatus').textContent = '저장하면 바로 적용됩니다.';
  }

  function openSettings() {
    try {
      buildSettings();
    } catch (e) {
      // 설정 화면을 그리다 문제가 생겨도 창은 열리고, 오류만 알린다
      $('settingsBody').innerHTML = '<p class="warnbox">설정 화면을 그리는 중 문제가 생겼습니다: ' + esc(e.message) + '</p>';
    }
    var modal = $('settingsModal');
    modal.hidden = false;
    modal.removeAttribute('aria-hidden');
    document.body.classList.add('modal-open');
  }

  function closeSettings() {
    var modal = $('settingsModal');
    modal.hidden = true;
    modal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
  }

  async function saveSettings() {
    var btn = $('btnSaveSettings');
    setBusy(btn, true, '저장 중…');
    try {
      var payload = {};
      SCHEMA.forEach(function (sec) {
        payload[sec.key] = {};
        sec.fields.forEach(function (f) {
          var el = document.querySelector('[data-sec="' + sec.key + '"][data-key="' + f.k + '"]');
          if (!el) return;
          var v = el.value;
          if (f.type === 'number') {
            var n = parseInt(v, 10);
            if (!isNaN(n)) payload[sec.key][f.k] = n;
          } else if (f.secret) {
            if (v && v.indexOf('••') !== 0) payload[sec.key][f.k] = v;
          } else {
            payload[sec.key][f.k] = v;
          }
        });
      });
      var linksEl = $('linksInput');
      if (linksEl) {
        var links = [];
        linksEl.value.split('\n').forEach(function (line) {
          line = line.trim();
          if (!line) return;
          var idx = line.lastIndexOf('|');
          if (idx > 0) {
            var title = line.slice(0, idx).trim();
            var url = line.slice(idx + 1).trim();
            if (/^https?:\/\//.test(url)) links.push({ title: title, url: url });
          } else if (/^https?:\/\//.test(line)) {
            links.push({ title: '', url: line });
          }
        });
        payload.links = links;
      }
      // v1.0.19) 테마 글 맨 하단 3대 칼럼 박스
      var pinnedInput = $('pinnedInput');
      if (pinnedInput) {
        var pinnedItems = [];
        pinnedInput.value.split('\n').forEach(function (line) {
          line = line.trim();
          if (!line) return;
          var parts = line.split('|').map(function (x) { return x.trim(); });
          var url = parts.length >= 3 ? parts[2] : (parts.length === 2 && /^https?:\/\//.test(parts[1]) ? parts[1] : parts[0]);
          if (!/^https?:\/\//.test(url)) return;
          pinnedItems.push({
            title: parts.length >= 3 ? parts[0] : (parts.length === 2 && !/^https?:\/\//.test(parts[1]) ? parts[0] : ''),
            desc: parts.length >= 3 ? parts[1] : (parts.length === 2 && !/^https?:\/\//.test(parts[1]) ? parts[1] : ''),
            url: url
          });
        });
        var pinnedToggle = $('pinnedEnabled');
        var pinnedTitleEl = $('pinnedTitle');
        payload.pinned_links = {
          enabled: pinnedToggle && pinnedToggle.checked ? 1 : 0,
          title: pinnedTitleEl ? pinnedTitleEl.value : '',
          items: pinnedItems
        };
      }
      var r = await api('/api/config', { method: 'POST', body: payload });
      state.config = r.config;
      var s = await api('/api/status');
      applyStatus(s);
      toast('설정을 저장했습니다.', 'good');
      closeSettings();    } catch (e) {
      toast(e.message, 'bad');
      $('settingsStatus').textContent = '저장하지 못했습니다: ' + e.message;
    } finally {
      setBusy(btn, false);
    }
  }

  async function importEnv(file) {
    var btn = $('btnEnvImport');
    setBusy(btn, true, '불러오는 중…');
    try {
      var b64 = await readBase64(file);
      var r = await api('/api/env/import', { method: 'POST', body: { contentBase64: b64, name: file.name } });
      var s = await api('/api/status');
      applyStatus(s);
      toast('.env 에서 ' + (r.imported || 0) + '개 항목을 불러왔습니다.', 'good');
      closeSettings();
    } catch (e) {
      toast(e.message, 'bad');
    } finally {
      setBusy(btn, false);
    }
  }

  async function clearSection(section) {
    if (!confirm('이 항목에 저장된 키를 지울까요?')) return;
    var payload = {};
    payload[section] = {};
    (SCHEMA.filter(function (s) { return s.key === section; })[0] || { fields: [] }).fields.forEach(function (f) {
      if (f.secret) payload[section][f.k] = null;
    });
    try {
      var r = await api('/api/config', { method: 'POST', body: payload });
      state.config = r.config;
      var s = await api('/api/status');
      applyStatus(s);
      toast('지웠습니다.');
    } catch (e) { toast(e.message, 'bad'); }
  }

  /* ------------------------------------------------------------------ */
  /* 안내 배너                                                          */
  /* ------------------------------------------------------------------ */

  function renderNotice(ready) {
    var missing = [];
    var have = [];
    if (ready.ai) have.push('AI 원고'); else missing.push('Gemini 또는 Groq(원고 생성)');
    if (ready.searchad) have.push('검색량'); else missing.push('검색광고(검색량)');
    if (ready.naver_open) have.push('상위 글·최신 뉴스'); else missing.push('네이버 검색 API(상위 글·뉴스)');
    if (ready.unsplash || ready.pexels) have.push('무료 사진'); else missing.push('Unsplash/Pexels(사진)');
    var bar = $('noticeBar');
    if (!missing.length) { bar.hidden = true; return; }
    bar.hidden = false;
    bar.innerHTML = '<b>지금 되는 것:</b> 1초 복붙 · 스타일 관리 · 종목 수치' +
      (have.length ? ' · ' + have.join(' · ') : '') +
      ' &nbsp;|&nbsp; <b>빠진 것:</b> ' + missing.join(' · ') +
      ' <button class="btn sm" type="button" data-open-settings="1">API 설정 열기</button>' +
      '<div class="mini" style="margin-top:4px">키가 없어도 앱은 죽지 않습니다. 있는 기능만 켜지고, 없는 기능은 이렇게 안내만 뜹니다.</div>';
  }

  /* ------------------------------------------------------------------ */
  /* 임시 저장                                                          */
  /* ------------------------------------------------------------------ */

  var saveDraft = debounce(function () {
    try {
      var data = {
        keyword: state.keyword,
        subKeywords: state.subKeywords,
        total: state.total,
        posts: state.posts,
        quotes: state.quotes,
        news: state.news,
        thumbs: state.thumbs,
        recommended: state.recommended,
        competitorSummary: state.competitorSummary,
        kwTopics: state.kwTopics,
        title: $('titleInput').value,
        body: $('bodyInput').value,
        tags: $('tagsInput').value,
        memo: $('memoInput').value,
        plan: state.plan,
        faq: faqValue(),
        planTitle: state.planTitle,
        planNote: ($('planNote') ? $('planNote').value : ''),
        photoQuery: $('photoQuery').value,
        savedAt: Date.now()
      };
      localStorage.setItem(DRAFT_KEY, JSON.stringify(data));
    } catch (e) { /* 저장 실패는 조용히 */ }
  }, 400);

  function restoreDraft() {
    var raw = null;
    try { raw = localStorage.getItem(DRAFT_KEY); } catch (e) { raw = null; }
    if (!raw) return;
    var d = null;
    try { d = JSON.parse(raw); } catch (e) { d = null; }
    if (!d) return;
    state.keyword = d.keyword || '';
    state.subKeywords = d.subKeywords || [];
    state.total = d.total || 0;
    state.posts = d.posts || [];
    state.recommended = d.recommended || null;
    state.competitorSummary = d.competitorSummary || null;
    state.kwTopics = d.kwTopics || [];
    state.quotes = d.quotes || [];
    state.news = d.news || [];
    state.thumbs = d.thumbs || [];
    if (state.keyword) $('kwInput').value = state.keyword;
    if (d.memo) $('memoInput').value = d.memo;
    if (d.photoQuery) $('photoQuery').value = d.photoQuery;
    if (d.planNote && $('planNote')) $('planNote').value = d.planNote;
    state.faq = d.faq || 'none';
    if ($('faqMode')) $('faqMode').value = state.faq;
    if (d.plan) { state.planTitle = d.planTitle || ''; renderPlan(d.plan); }
    if (d.title) $('titleInput').value = d.title;
    if (d.body) $('bodyInput').value = d.body;
    if (d.tags) $('tagsInput').value = d.tags;
    renderChips();
    renderTagChips();
    renderRecommended();
    renderKwAnalysis(state.competitorSummary);
    updateBodyMeta();
    if (state.posts.length) renderPosts();
    if (state.quotes.length) renderQuotes(state.quotes, []);
    renderNews();
    renderThumbs(state.thumbs);
    refreshChecklist();
    if (state.keyword) {
      $('kwSummary').textContent = '‘' + state.keyword + '’ · 이전 작업 불러옴 · 필요하면 [분석]을 다시 누르세요';
    }
  }

  /* ------------------------------------------------------------------ */
  /* 이벤트                                                             */
  /* ------------------------------------------------------------------ */

  /* ------------------------------------------------------------------ */
  /* 종목 차트 · 재무제표 (v1.0.18)                                      */
  /*   - 네이버 금융 실제 일봉 260개 + 13개 재무제표                      */
  /*   - 전부 브라우저 <canvas> 로 그려서 PNG 클립보드 복사 (외부 CDN 없음) */
  /* ------------------------------------------------------------------ */

  var SD = {
    data: null,
    code: '',
    query: '',
    lineMode: false,
    lines: [],
    hover: -1,
    geom: null,
    exportCanvas: { chart: null, finance: null },
    busy: false,
    searchTimer: null,
    seq: 0,
    raf: 0
  };

  var SD_C = {
    bg1: '#0d1728',
    bg2: '#0a1220',
    panel: '#0b1524',
    grid: '#1f2f47',
    txt: '#e9f1ff',
    dim: '#8f9eb8',
    dim2: '#6c7f9b',
    up: '#65e2b4',
    down: '#ff788e',
    ma: '#ffd68a',
    cross: '#8fb2d9',
    line: '#7fd4ff',
    lineSel: '#ffe39c',
    ebg: '#2a2317'
  };

  function sdNum(v) {
    var n = Number(v);
    return isFinite(n) ? n.toLocaleString('ko-KR') : '–';
  }

  function sdPct(v) {
    var n = Number(v);
    if (!isFinite(n)) return '–';
    return (n > 0 ? '+' : '') + n.toFixed(2) + '%';
  }

  function sdFinText(v, unit) {
    if (v === null || v === undefined) return '–';
    var n = Number(v);
    if (!isFinite(n)) return '–';
    if (unit === 'percent' || unit === 'multiple' || unit === 'ratio') {
      var s = n.toLocaleString('ko-KR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      if (unit === 'percent') return s + '%';
      if (unit === 'multiple') return s + '배';
      return s;
    }
    return n.toLocaleString('ko-KR');
  }

  function sdLoadLines() {
    var raw = null;
    try { raw = localStorage.getItem('trader315.sd.lines.' + (SD.code || '')); } catch (e) { raw = null; }
    var arr = [];
    try { arr = JSON.parse(raw || '[]'); } catch (e) { arr = []; }
    SD.lines = (Array.isArray(arr) ? arr : []).filter(function (v) { return isFinite(Number(v)); }).map(Number).slice(0, 12);
  }

  function sdSaveLines() {
    try { localStorage.setItem('trader315.sd.lines.' + (SD.code || ''), JSON.stringify(SD.lines)); } catch (e) {}
  }

  /* ---------------- 조회 ---------------- */

  async function sdLoad(query, opts) {
    var q = String(query || '').trim();
    if (!q) { toast('종목명 또는 6자리 코드를 넣어 주세요.', 'bad'); return; }
    opts = opts || {};
    var seq = ++SD.seq;
    var btn = $('btnSdSearch');
    setBusy(btn, true, '불러오는 중…');
    $('sdMeta').textContent = '‘' + q + '’ 실데이터를 네이버 금융에서 가져오는 중…';
    try {
      var r = await api('/api/stock-detail?q=' + encodeURIComponent(q) + (opts.refresh ? '&refresh=1' : ''));
      if (seq !== SD.seq) return;
      SD.data = r;
      SD.code = (r.stock || {}).code || '';
      SD.hover = -1;
      sdLoadLines();
      $('sdEmpty').hidden = true;
      $('sdBody').hidden = false;
      $('sdInput').value = (r.stock || {}).name || '';
      $('sdChips').innerHTML = '';
      renderStockDetail(r);
      $('cardStockDetail').scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (e) {
      if (seq !== SD.seq) return;
      $('sdMeta').textContent = '불러오지 못했습니다: ' + e.message;
      toast(e.message, 'bad');
    } finally {
      if (seq === SD.seq) setBusy(btn, false);
    }
  }

  var sdSearch = debounce(async function (qText) {
    var q = String(qText || '').trim();
    if (q.length < 1) { $('sdChips').innerHTML = ''; return; }
    try {
      var r = await api('/api/stock-search?q=' + encodeURIComponent(q));
      var items = r.items || [];
      $('sdChips').innerHTML = items.map(function (it) {
        return '<button type="button" class="sd-chip" data-sd-code="' + esc(it.code) + '">' +
          '<b>' + esc(it.name) + '</b><span>' + esc(it.code) + (it.market ? ' · ' + esc(it.market) : '') + '</span></button>';
      }).join('');
    } catch (e) { /* 검색 실패는 조용히 — 본 조회는 그대로 된다 */ }
  }, 260);

  /* ---------------- 화면 그리기 ---------------- */

  function renderStockDetail(r) {
    var s = r.stock || {}, c = r.chart || {}, f = r.finance || {};
    $('sdName').textContent = s.name || '';
    $('sdCode').textContent = s.code || '';
    $('sdMarket').textContent = s.market || '';
    $('sdMarket').hidden = !s.market;
    $('sdPrice').textContent = sdNum(c.last && c.last.c) + '원';
    var chg = Number(c.change || 0), pct = Number(c.change_pct || 0);
    var cls = chg > 0 ? 'up' : (chg < 0 ? 'down' : 'flat');
    $('sdChange').className = cls;
    $('sdChange').textContent = (chg > 0 ? '▲ ' : (chg < 0 ? '▼ ' : '')) + sdNum(Math.abs(chg)) + '원 (' + sdPct(pct) + ')';
    $('sdAsOf').textContent = ((c.last || {}).d || '') + ' 종가 기준';
    $('sdMeta').textContent = (s.name || '') + ' · 최근 1년 ' + (c.count || 0) + '거래일 · 13개 재무제표';

    renderSdStats(c);
    renderSdFinance(f, s, r);
    drawSdChart();
    SD.exportCanvas.chart = paintSdChart(document.createElement('canvas'), r, { export: true, w: SD_EXPORT_LAYOUT.chartW, h: SD_EXPORT_LAYOUT.chartH });
    SD.exportCanvas.finance = f && f.rows && f.rows.length ? paintSdFinance(document.createElement('canvas'), r) : null;
    $('sdDrawStatus').textContent = '수평선 모드에서 차트를 누르면 그 가격에 선이 그어집니다. 선을 다시 누르면 지워집니다.';

    var warn = (r.warnings || []).filter(Boolean);
    $('sdSource').textContent = '출처: 일봉 네이버 금융 fchart · 재무 네이버 금융 ' + (f.source || '기업실적분석') +
      (f.basis ? ' (' + f.basis + ')' : '') + ' · 조회 ' + (r.fetched_at || '') +
      (warn.length ? ' · 참고: ' + warn.join(' / ') : '');
  }

  function renderSdStats(c) {
    var vsHigh = Number(c.vs_high_pct || 0);
    var maGap = c.ma20_gap_pct === null || c.ma20_gap_pct === undefined ? null : Number(c.ma20_gap_pct);
    var vol = Number((c.last || {}).v || 0);
    var volAvg = Number(c.volume_avg20 || 0);
    var volRatio = volAvg ? vol / volAvg : null;
    var html = '';
    html += '<div class="sd-stat"><div class="n">1년 최고가</div><div class="v">' + sdNum((c.high || {}).price) + '원</div><div class="m">' + esc((c.high || {}).date || '') + '</div></div>';
    html += '<div class="sd-stat"><div class="n">현재가 · 고점 대비</div><div class="v ' + (vsHigh < 0 ? 'down' : 'up') + '">' + sdPct(vsHigh) + '</div><div class="m">' + sdNum((c.last || {}).c) + '원</div></div>';
    html += '<div class="sd-stat"><div class="n">20일 이동평균</div><div class="v">' + (c.ma20_last === null || c.ma20_last === undefined ? '–' : sdNum(Math.round(c.ma20_last)) + '원') + '</div><div class="m">' + (maGap === null ? '계산 전' : '현재가 ' + sdPct(maGap)) + '</div></div>';
    html += '<div class="sd-stat"><div class="n">거래량 (20일 평균)</div><div class="v">' + sdNum(vol) + '</div><div class="m">평균 ' + sdNum(volAvg) + (volRatio ? ' · ' + volRatio.toFixed(2) + '배' : '') + '</div></div>';
    $('sdStats').innerHTML = html;
  }

  function renderSdFinance(f, s, r) {
    if (!f || !f.rows || !f.rows.length) {
      $('sdPeriods').innerHTML = '';
      $('sdFinRows').innerHTML = '<tr><td colspan="9" class="sd-table-empty">재무제표를 읽지 못했습니다. [새로고침]을 눌러 다시 시도해 주세요.</td></tr>';
      $('sdFinNote').textContent = (r.warnings || []).join(' / ') || '재무제표 없음';
      return;
    }
    var cols = [];
    (f.annual || []).forEach(function (p) { cols.push({ label: p.label, consensus: !!p.consensus, kind: 'A' }); });
    (f.quarter || []).forEach(function (p) { cols.push({ label: p.label, consensus: !!p.consensus, kind: 'Q' }); });
    $('sdPeriods').innerHTML = cols.map(function (p, i) {
      var e = !!p.consensus;
      return '<th class="' + (e ? 'e-col' : '') + (i >= 4 ? ' q-col' : '') + '">' + esc(p.label) +
        (e ? '<span class="e-badge">E</span>' : '') + '</th>';
    }).join('');
    var sepAfter = { net: 1, debt: 1, roe_per: 1 };
    $('sdFinRows').innerHTML = f.rows.map(function (row) {
      var vals = (row.annual || []).concat(row.quarter || []);
      var cells = vals.map(function (v, i) {
        var e = !!(cols[i] && cols[i].consensus);
        var pass = false;
        if (v !== null && v !== undefined) {
          if (row.key === 'per' && v > 0 && v <= 10) pass = true;
          if (row.key === 'pbr' && v > 0 && v <= 1) pass = true;
          if (row.key === 'roe' && v >= 15) pass = true;
          if (row.key === 'roe_per' && v >= 1) pass = true;
        }
        var cls = [];
        if (e) cls.push('e-col');
        if (v === null || v === undefined) cls.push('dash');
        else if (Number(v) < 0) cls.push('neg');
        if (pass) cls.push('pass');
        return '<td class="' + cls.join(' ') + '">' + sdFinText(v, row.unit) + '</td>';
      }).join('');
      return '<tr class="' + (sepAfter[row.key] ? 'sd-sep' : '') + '"><th class="sd-rowname">' + esc(row.label) + '</th>' + cells + '</tr>';
    }).join('');
    $('sdFinCaption').textContent = '연간 4열 + 분기 4열 · (E)는 컨센서스 예상치';
    $('sdFinNote').textContent = (f.note || '– 는 미공시 · ROE/PER는 ROE÷PER 계산값') +
      (f.basis ? ' · ' + f.basis : '');
  }

  /* ---------------- 차트 (canvas) ---------------- */

  function sdRoundRect(ctx, x, y, w, h, r) {
    var rr = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.lineTo(x + w - rr, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rr);
    ctx.lineTo(x + w, y + h - rr);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rr, y + h);
    ctx.lineTo(x + rr, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rr);
    ctx.lineTo(x, y + rr);
    ctx.quadraticCurveTo(x, y, x + rr, y);
    ctx.closePath();
  }

  function sdFont(px, weight) {
    return (weight || 500) + ' ' + px + 'px Pretendard, "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans KR", sans-serif';
  }

  // v1.0.22) 네이버 블로그 모바일 가독성 — 복사용 PNG(1600px) 글자 크기 기준.
  //          블로그 모바일 본문은 이미지를 1/4 안팎으로 줄여 보여주므로, 24~26px 아래로는 쓰지 않는다.
  var SD_EXPORT_FONTS = {
    chartTitle: 52, chartSub: 28, chartSource: 24, chartLegend: 24, chartClose: 48,
    chartChange: 28, chartAxis: 24, chartHigh: 24, chartWatermark: 22, chartLineLabel: 24,
    finTitle: 52, finSub: 28, finPrice: 40, finMeta: 22, finHead: 25, finCell: 25, finFooter: 22
  };
  // v1.0.22) 커진 글자에 맞춘 캔버스·여백. 차트는 높이 1100 으로 늘려 그리기 영역을 지킨다.
  var SD_EXPORT_LAYOUT = {
    chartW: 1600, chartH: 1100, chartPadL: 48, chartPadR: 170, chartHeadH: 196,
    chartPadB: 108, chartMarginTop: 26, chartLegendH: 44,
    finW: 1600, finPadX: 28, finLabelW: 264, finRowH: 66, finSubH: 62,
    finHeadH: 200, finFootH: 84
  };

  // v1.0.22) 칸 폭에 맞춰 글자를 줄여 그린다 — '1,234.56배'·'-12.34%' 같은 긴 값도 칸을 넘지 않는다.
  function sdFitFont(ctx, text, maxW, px, weight, minPx) {
    var size = px;
    ctx.font = sdFont(size, weight);
    while (size > minPx && ctx.measureText(text).width > maxW) {
      size -= 1;
      ctx.font = sdFont(size, weight);
    }
    return size;
  }

  function paintSdChart(canvas, r, opt) {
    opt = opt || {};
    var isExport = !!opt.export;
    var W = opt.w || 800;
    var H = opt.h || 392;
    var dpr = isExport ? 1 : Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    if (!isExport) canvas.style.height = H + 'px';
    var ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);

    var c = (r || {}).chart || {};
    var bars = c.bars || [];
    var ma = c.ma20 || [];
    if (!bars.length) return canvas;
    var s = (r || {}).stock || {};
    var n = bars.length;

    // v1.0.22) export 는 글자를 1.6~1.7배 키운다 (화면 미리보기는 기존 비율 그대로)
    var FX = SD_EXPORT_FONTS;
    var LY = SD_EXPORT_LAYOUT;
    var F = isExport
      ? { title: FX.chartTitle, sub: FX.chartSub, source: FX.chartSource, close: FX.chartClose,
          change: FX.chartChange, axis: FX.chartAxis, legend: FX.chartLegend, high: FX.chartHigh,
          watermark: FX.chartWatermark, line: FX.chartLineLabel }
      : { title: 40, sub: 19, source: 15, close: 36, change: 20, axis: 10, legend: 9.5,
          high: 9.5, watermark: 15, line: 9.5 };

    // 배경
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#0d1b2e');
    g.addColorStop(1, '#0a1220');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);

    var padL = isExport ? LY.chartPadL : 10;
    var padR = isExport ? LY.chartPadR : (W < 520 ? 58 : 66);
    var headH = isExport ? LY.chartHeadH : 0;
    var padT = headH + (isExport ? LY.chartMarginTop : 14);
    var padB = isExport ? LY.chartPadB : 46;
    var axisLineY = isExport ? H - 96 : H - 38;
    var dateY = isExport ? H - 86 : H - 34;
    var legendY = isExport ? H - LY.chartLegendH / 2 : H - 12;
    var plotW = W - padL - padR;
    var bodyH = H - padT - padB;
    var priceH = Math.round(bodyH * 0.74);
    var volH = Math.max(24, bodyH - priceH - (isExport ? 22 : 14));
    var volTop = padT + priceH + (isExport ? 22 : 14);

    // 가격 범위 (수평선이 차트 밖이면 그리지 않는다)
    var hi = -Infinity, lo = Infinity;
    bars.forEach(function (b) { if (b.h > hi) hi = b.h; if (b.l < lo) lo = b.l; });
    var span = hi - lo || 1;
    hi += span * 0.03;
    lo -= span * 0.03;
    span = hi - lo;
    var cw = plotW / n;
    var yOf = function (p) { return padT + (hi - p) / span * priceH; };
    var xOf = function (i) { return padL + (i + 0.5) * cw; };

    // 가로 격자 + 가격 라벨
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    for (var k = 0; k < 5; k++) {
      var p = lo + span * k / 4;
      var yy = yOf(p);
      ctx.strokeStyle = SD_C.grid;
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 6]);
      ctx.beginPath();
      ctx.moveTo(padL, yy);
      ctx.lineTo(padL + plotW, yy);
      ctx.stroke();
      ctx.setLineDash([]);
      var pLabel = sdNum(Math.round(p));
      if (isExport) sdFitFont(ctx, pLabel, padR - 44, F.axis, 700, 18);
      else ctx.font = sdFont(F.axis, 600);
      ctx.fillStyle = isExport ? '#c6d6ea' : SD_C.dim2;
      ctx.fillText(pLabel, W - (isExport ? 24 : 6), yy);
    }

    // 캔들 + 거래량
    var maxVol = 0;
    bars.forEach(function (b) { if (b.v > maxVol) maxVol = b.v; });
    var bw = Math.max(isExport ? 1.6 : 1, Math.min(isExport ? 12 : 9, cw * 0.62));
    for (var i = 0; i < n; i++) {
      var b = bars[i];
      var up = b.c >= b.o;
      var col = up ? SD_C.up : SD_C.down;
      var x = xOf(i);
      ctx.strokeStyle = col;
      ctx.lineWidth = Math.max(1, Math.min(1.6, bw * 0.18));
      ctx.beginPath();
      ctx.moveTo(x, yOf(b.h));
      ctx.lineTo(x, yOf(b.l));
      ctx.stroke();
      var y1 = yOf(Math.max(b.o, b.c));
      var y2 = yOf(Math.min(b.o, b.c));
      ctx.fillStyle = col;
      ctx.fillRect(x - bw / 2, y1, bw, Math.max(isExport ? 1.6 : 1, y2 - y1));
      // 거래량
      var vh = maxVol ? (b.v / maxVol) * volH : 0;
      ctx.globalAlpha = 0.5;
      ctx.fillRect(x - bw / 2, volTop + (volH - vh), bw, Math.max(1, vh));
      ctx.globalAlpha = 1;
    }

    // 20일 이동평균
    ctx.strokeStyle = SD_C.ma;
    ctx.lineWidth = isExport ? 3 : 1.5;
    ctx.beginPath();
    var started = false;
    for (var mi = 0; mi < n; mi++) {
      var mv = ma[mi];
      if (mv === null || mv === undefined) { started = false; continue; }
      var mx = xOf(mi), my = yOf(Number(mv));
      if (!started) { ctx.moveTo(mx, my); started = true; } else { ctx.lineTo(mx, my); }
    }
    ctx.stroke();

    // 1년 최고가 수평 점선
    if (c.high && c.high.price) {
      var hy = yOf(c.high.price);
      ctx.strokeStyle = 'rgba(142,162,255,.75)';
      ctx.setLineDash([5, 5]);
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(padL, hy);
      ctx.lineTo(padL + plotW, hy);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.textAlign = 'left';
      ctx.font = sdFont(F.high, 800);
      var hLabel = '1년 최고 ' + sdNum(Math.round(c.high.price));
      var hw = ctx.measureText(hLabel).width + (isExport ? 18 : 8);
      var hAbove = hy - (isExport ? 42 : 18) > padT;
      var hBoxY = hAbove ? hy - (isExport ? 36 : 15) : hy + (isExport ? 6 : 3);
      var hBoxH = isExport ? 32 : 14;
      ctx.fillStyle = 'rgba(10,20,34,.84)';
      sdRoundRect(ctx, padL + 4, hBoxY, hw, hBoxH, isExport ? 6 : 3);
      ctx.fill();
      ctx.fillStyle = '#bfcbff';
      ctx.textBaseline = 'middle';
      ctx.fillText(hLabel, padL + (isExport ? 13 : 8), hBoxY + hBoxH / 2);
    }

    // 사용자가 그은 수평선
    SD.lines.forEach(function (price, idx) {
      var yy = yOf(price);
      if (yy < padT - 2 || yy > padT + priceH + 2) return;
      ctx.strokeStyle = SD_C.line;
      ctx.setLineDash([8, 4]);
      ctx.lineWidth = isExport ? 2.4 : 1.4;
      ctx.beginPath();
      ctx.moveTo(padL, yy);
      ctx.lineTo(padL + plotW, yy);
      ctx.stroke();
      ctx.setLineDash([]);
      var label = sdNum(Math.round(price));
      ctx.font = sdFont(F.line, 800);
      var tw = ctx.measureText(label).width + (isExport ? 26 : 10);
      var boxH = isExport ? 36 : 16;
      ctx.fillStyle = '#134b63';
      sdRoundRect(ctx, W - (isExport ? 32 : 4) - tw, yy - boxH / 2, tw, boxH, 6);
      ctx.fill();
      ctx.fillStyle = '#eafcff';
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillText(label, W - (isExport ? 19 : 8), yy);
    });

    // 현재가 점선 + 라벨
    var last = bars[n - 1];
    var ly = yOf(last.c);
    ctx.strokeStyle = 'rgba(118,169,255,.9)';
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(padL, ly);
    ctx.lineTo(padL + plotW, ly);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.beginPath();
    ctx.fillStyle = '#76a9ff';
    ctx.arc(xOf(n - 1), ly, isExport ? 5 : 2.6, 0, Math.PI * 2);
    ctx.fill();

    // 날짜 축
    var ticks = W < 520 ? [0, 0.5, 1] : [0, 0.25, 0.5, 0.75, 1];
    ctx.textBaseline = 'top';
    ticks.forEach(function (fr, idx) {
      var i2 = Math.round((n - 1) * fr);
      var label2 = String(bars[i2].d).slice(2, 7).replace('-', '.');
      if (isExport) sdFitFont(ctx, label2, plotW / ticks.length - 8, F.axis, 700, 18);
      else ctx.font = sdFont(F.axis, 600);
      ctx.fillStyle = isExport ? '#b4c6dd' : SD_C.dim2;
      ctx.textAlign = idx === 0 ? 'left' : (idx === ticks.length - 1 ? 'right' : 'center');
      ctx.fillText(label2, xOf(i2), dateY);
    });
    ctx.strokeStyle = '#2a3c56';
    ctx.beginPath();
    ctx.moveTo(padL, axisLineY);
    ctx.lineTo(padL + plotW, axisLineY);
    ctx.stroke();

    // 범례 (실제로 그린 계열만 — 상승봉 · 하락봉 · 20일선 · 거래량 · 내 수평선)
    var legend = [['상승봉', SD_C.up], ['하락봉', SD_C.down], ['20일선', SD_C.ma],
      ['거래량', '#6f8db3'], ['내 수평선', SD_C.line]];
    ctx.textBaseline = 'middle';
    var lx = padL + (isExport ? 2 : 2);
    legend.forEach(function (item) {
      var sw = isExport ? 14 : 7;
      ctx.font = sdFont(F.legend, isExport ? 700 : 600);
      ctx.fillStyle = item[1];
      ctx.fillRect(lx, legendY - sw / 2, sw, sw);
      ctx.fillStyle = isExport ? '#c1d1e6' : SD_C.dim2;
      ctx.textAlign = 'left';
      ctx.fillText(item[0], lx + sw + (isExport ? 8 : 4), legendY);
      lx += sw + ctx.measureText(item[0]).width + (isExport ? 40 : 18);
    });
    if (isExport) {
      ctx.textAlign = 'right';
      ctx.fillStyle = '#8fa3c0';
      ctx.font = sdFont(F.watermark, 700);
      ctx.fillText('blog.naver.com/trader315', W - padL, legendY);
    }

    // 헤더 (복사용 이미지)
    if (isExport) {
      ctx.fillStyle = '#0a1422';
      ctx.fillRect(0, 0, W, headH);
      ctx.strokeStyle = '#1d2d45';
      ctx.beginPath();
      ctx.moveTo(0, headH - 0.5);
      ctx.lineTo(W, headH - 0.5);
      ctx.stroke();
      ctx.textBaseline = 'alphabetic';
      ctx.textAlign = 'left';
      ctx.fillStyle = '#f3f8ff';
      ctx.font = sdFont(F.title, 900);
      ctx.fillText(s.name || '', padL, 80);
      ctx.fillStyle = '#9fb3cd';
      ctx.font = sdFont(F.sub, 700);
      ctx.fillText((s.code || '') + (s.market ? ' · ' + s.market : '') + ' · 최근 1년 일봉 ' + n + '거래일', padL + 2, 128);
      ctx.fillStyle = '#65e2b4';
      ctx.font = sdFont(F.source, 700);
      ctx.fillText('네이버 금융 실데이터 · ' + (last.d) + ' 종가 기준', padL + 2, 170);
      ctx.textAlign = 'right';
      ctx.fillStyle = '#f3f8ff';
      ctx.font = sdFont(F.close, 900);
      ctx.fillText(sdNum(last.c) + '원', W - padL, 78);
      ctx.fillStyle = Number(c.change) > 0 ? '#ff8899' : (Number(c.change) < 0 ? '#7fb0ff' : '#9fb3cd');
      ctx.font = sdFont(F.change, 800);
      ctx.fillText(sdPct(c.change_pct) + '  ·  고점 대비 ' + sdPct(c.vs_high_pct), W - padL, 124);
    }

    // 마우스 위치 정보 (화면 전용)
    if (!isExport && SD.hover >= 0 && SD.hover < n) {
      var hb = bars[SD.hover];
      var hx = xOf(SD.hover);
      ctx.strokeStyle = 'rgba(143,178,217,.55)';
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(hx, padT);
      ctx.lineTo(hx, volTop + volH);
      ctx.stroke();
      ctx.setLineDash([]);
      var boxW = 176, boxH = 56;
      var bx = Math.min(W - boxW - 6, Math.max(padL + 4, hx - boxW / 2));
      ctx.fillStyle = 'rgba(9,18,32,.92)';
      sdRoundRect(ctx, bx, padT + 4, boxW, boxH, 6);
      ctx.fill();
      ctx.strokeStyle = '#2b405d';
      ctx.stroke();
      ctx.textAlign = 'left';
      ctx.textBaseline = 'alphabetic';
      ctx.fillStyle = '#dbe7f5';
      ctx.font = sdFont(10, 800);
      ctx.fillText(hb.d, bx + 8, padT + 20);
      ctx.font = sdFont(9.5, 600);
      ctx.fillStyle = '#9fb3cd';
      ctx.fillText('시 ' + sdNum(hb.o) + ' · 고 ' + sdNum(hb.h), bx + 8, padT + 36);
      ctx.fillText('저 ' + sdNum(hb.l) + ' · 종 ' + sdNum(hb.c), bx + 8, padT + 52);
    }

    SD.geom = { W: W, H: H, padL: padL, padT: padT, plotW: plotW, priceH: priceH, hi: hi, lo: lo, n: n, cw: cw, volTop: volTop, volH: volH };
    return canvas;
  }

  function drawSdChart() {
    if (!SD.data) return;
    var canvas = $('sdChart');
    var wrap = $('sdCanvasWrap');
    var w = Math.max(320, Math.round((wrap && wrap.clientWidth) || 760));
    var h = Math.round(canvas.clientHeight || 392) || 392;
    paintSdChart(canvas, SD.data, { w: w, h: h });
  }

  function sdScheduleDraw() {
    if (SD.raf) return;
    SD.raf = requestAnimationFrame(function () {
      SD.raf = 0;
      drawSdChart();
    });
  }

  /* ---------------- 재무제표 이미지 (canvas) ---------------- */

  function paintSdFinance(canvas, r) {
    var f = (r || {}).finance;
    var s = (r || {}).stock || {};
    var ch = (r || {}).chart || {};
    if (!f || !f.rows || !f.rows.length) return null;
    var cols = [];
    (f.annual || []).forEach(function (p) { cols.push({ label: p.label, consensus: !!p.consensus }); });
    (f.quarter || []).forEach(function (p) { cols.push({ label: p.label, consensus: !!p.consensus }); });

    // v1.0.22) 블로그 모바일에서 읽히도록 표 글자를 25~26px 로, 행 높이·여백도 함께 키운다
    var FX = SD_EXPORT_FONTS;
    var LY = SD_EXPORT_LAYOUT;
    var W = LY.finW;
    var padX = LY.finPadX;
    var labelW = LY.finLabelW;
    var colW = Math.floor((W - padX * 2 - labelW) / Math.max(1, cols.length));
    var headH = LY.finHeadH;
    var subH = LY.finSubH;
    var rowH = LY.finRowH;
    var footH = LY.finFootH;
    var tableH = subH * 2 + f.rows.length * rowH;
    var H = headH + tableH + footH;
    canvas.width = W;
    canvas.height = H;
    var ctx = canvas.getContext('2d');
    ctx.setTransform(1, 0, 0, 1, 0, 0);

    // 배경
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#0d1a2b');
    g.addColorStop(1, '#0a1320');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);

    // 헤더 — 종목명·기준일·현재가
    ctx.textBaseline = 'alphabetic';
    ctx.textAlign = 'left';
    ctx.fillStyle = '#f3f8ff';
    ctx.font = sdFont(FX.finTitle, 900);
    ctx.fillText(s.name || '', padX, 78);
    ctx.fillStyle = '#9fb3cd';
    ctx.font = sdFont(FX.finSub, 700);
    ctx.fillText((s.code || '') + (s.market ? ' · ' + s.market : '') + ' · 주요 재무제표 ' + f.rows.length + '개', padX + 2, 128);
    ctx.fillStyle = '#65e2b4';
    ctx.font = sdFont(FX.finMeta, 700);
    ctx.fillText('네이버 금융 기업실적분석 · ' + (f.basis || 'K-IFRS 연결') + ' · 금액 억원 / 비율 % / PER·PBR 배 / DPS 원', padX + 2, 170);
    ctx.textAlign = 'right';
    ctx.fillStyle = '#f3f8ff';
    ctx.font = sdFont(FX.finPrice, 900);
    ctx.fillText(sdNum((ch.last || {}).c) + '원', W - padX, 76);
    var chg = Number(ch.change || 0);
    ctx.fillStyle = chg > 0 ? '#ff8899' : (chg < 0 ? '#7fb0ff' : '#9fb3cd');
    ctx.font = sdFont(FX.finMeta, 800);
    ctx.fillText((chg > 0 ? '▲ ' : (chg < 0 ? '▼ ' : '')) + sdNum(Math.abs(chg)) + '원 (' + sdPct(ch.change_pct) + ')', W - padX, 118);
    ctx.fillStyle = '#8fa3c0';
    ctx.font = sdFont(FX.finMeta, 700);
    ctx.fillText((r.basis_date || '') + ' 기준 · (E) = 컨센서스 예상치 · – = 미공시', W - padX, 164);

    var tableW = labelW + colW * cols.length;
    var x0 = padX + Math.max(0, Math.floor((W - padX * 2 - tableW) / 2));
    var y = headH;

    // 그룹 헤더
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#182741';
    ctx.fillRect(x0, y, tableW, subH);
    ctx.fillStyle = '#e6eefc';
    ctx.font = sdFont(FX.finHead, 800);
    ctx.textAlign = 'left';
    ctx.fillText('주요 재무정보', x0 + 18, y + subH / 2);
    var half = cols.length / 2;
    ctx.textAlign = 'center';
    for (var gi = 0; gi < 2; gi++) {
      var gx = x0 + labelW + gi * (colW * half);
      ctx.fillStyle = gi === 0 ? '#1d3350' : '#22314b';
      ctx.fillRect(gx, y, colW * half, subH);
      ctx.fillStyle = '#dbe7f5';
      ctx.font = sdFont(FX.finHead, 800);
      ctx.fillText(gi === 0 ? '연간' : '분기', gx + (colW * half) / 2, y + subH / 2);
    }
    ctx.strokeStyle = '#334966';
    ctx.strokeRect(x0 + 0.5, y + 0.5, tableW, subH);
    y += subH;

    // 기간 헤더
    ctx.fillStyle = '#15233a';
    ctx.fillRect(x0, y, tableW, subH);
    for (var ci = 0; ci < cols.length; ci++) {
      var cx = x0 + labelW + ci * colW;
      var isE = !!cols[ci].consensus;
      if (isE) {
        ctx.fillStyle = '#3a2f1d';
        ctx.fillRect(cx, y, colW, subH);
        ctx.fillStyle = '#ffd9a0';
      } else {
        ctx.fillStyle = '#c3d3ea';
      }
      var headText = cols[ci].label + (isE && String(cols[ci].label).indexOf('(E)') < 0 ? ' (E)' : '');
      sdFitFont(ctx, headText, colW - 16, FX.finHead, 800, 20);
      ctx.fillText(headText, cx + colW / 2, y + subH / 2);
    }
    ctx.strokeStyle = '#334966';
    ctx.strokeRect(x0 + 0.5, y + 0.5, tableW, subH);
    y += subH;

    // 본문 13줄
    var passRule = {
      per: function (v) { return v > 0 && v <= 10; },
      pbr: function (v) { return v > 0 && v <= 1; },
      roe: function (v) { return v >= 15; },
      roe_per: function (v) { return v >= 1; }
    };
    for (var ri = 0; ri < f.rows.length; ri++) {
      var row = f.rows[ri];
      var ry = y + ri * rowH;
      ctx.fillStyle = ri % 2 === 0 ? '#101c2e' : '#0d1828';
      ctx.fillRect(x0, ry, tableW, rowH);
      ctx.fillStyle = '#132139';
      ctx.fillRect(x0, ry, labelW, rowH);
      ctx.fillStyle = '#dce8fc';
      sdFitFont(ctx, String(row.label || ''), labelW - 34, FX.finCell, 800, 20);
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillText(row.label, x0 + 18, ry + rowH / 2);
      var vals = (row.annual || []).concat(row.quarter || []);
      for (var vi = 0; vi < cols.length; vi++) {
        var v = vals[vi];
        var vx = x0 + labelW + vi * colW;
        var eCell = !!cols[vi].consensus;
        if (eCell) {
          ctx.fillStyle = '#241e14';
          ctx.fillRect(vx, ry, colW, rowH);
        }
        ctx.textAlign = 'right';
        var cellText = sdFinText(v, row.unit);
        sdFitFont(ctx, cellText, colW - 26, FX.finCell, 700, 20);
        if (v === null || v === undefined) {
          ctx.fillStyle = '#55647c';
        } else if (Number(v) < 0) {
          ctx.fillStyle = '#ff788e';
        } else if (passRule[row.key] && passRule[row.key](Number(v))) {
          ctx.fillStyle = '#65e2b4';
        } else if (eCell) {
          ctx.fillStyle = '#ffe7bf';
        } else {
          ctx.fillStyle = '#dbe7f5';
        }
        ctx.fillText(cellText, vx + colW - 14, ry + rowH / 2);
      }
      ctx.strokeStyle = '#22324a';
      ctx.beginPath();
      ctx.moveTo(x0, ry + rowH - 0.5);
      ctx.lineTo(x0 + tableW, ry + rowH - 0.5);
      ctx.stroke();
    }
    // 표 테두리 + 열 구분
    ctx.strokeStyle = '#334966';
    ctx.strokeRect(x0 + 0.5, headH + 0.5, tableW, tableH);
    ctx.strokeStyle = '#22324a';
    for (var li = 0; li <= cols.length; li++) {
      var lx = x0 + labelW + li * colW;
      ctx.beginPath();
      ctx.moveTo(lx + 0.5, headH);
      ctx.lineTo(lx + 0.5, headH + tableH);
      ctx.stroke();
    }

    // 꼬리말 — 출처 · 워터마크
    var fy = H - footH + 52;
    ctx.textAlign = 'left';
    ctx.fillStyle = '#8ba0bd';
    ctx.font = sdFont(FX.finFooter, 700);
    ctx.fillText('출처: 네이버 금융 · ROE/PER = ROE ÷ PER 계산값 · 값이 없는 칸은 – (미공시)', padX, fy);
    ctx.textAlign = 'right';
    ctx.fillText('blog.naver.com/trader315', W - padX, fy);

    return canvas;
  }

  /* ---------------- 복사 / 저장 ---------------- */

  function sdCanvasBlob(canvas) {
    return new Promise(function (resolve) {
      if (!canvas) { resolve(null); return; }
      if (canvas.toBlob) {
        canvas.toBlob(function (b) { resolve(b || null); }, 'image/png');
        return;
      }
      try {
        var data = canvas.toDataURL('image/png').split(',')[1];
        var bin = atob(data);
        var arr = new Uint8Array(bin.length);
        for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
        resolve(new Blob([arr], { type: 'image/png' }));
      } catch (e) { resolve(null); }
    });
  }

  function sdFileName(kind) {
    var d = new Date();
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    var name = ((SD.data && SD.data.stock && SD.data.stock.name) || '종목').replace(/[\\/:*?"<>|\s]+/g, '');
    return 'Trader315_' + name + '_' + (kind === 'chart' ? '차트' : '재무제표') + '_' +
      d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + '_' + pad(d.getHours()) + pad(d.getMinutes()) + '.png';
  }

  function sdDownload(blob, kind) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = sdFileName(kind);
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
  }

  function sdFlash(kind) {
    var btn = document.querySelector('[data-sd-copy="' + kind + '"]');
    if (!btn) return;
    btn.classList.add('copied');
    setTimeout(function () { btn.classList.remove('copied'); }, 1200);
  }

  async function sdCopyImage(kind) {
    if (!SD.data) { toast('먼저 종목을 조회해 주세요.', 'bad'); return; }
    var btn = document.querySelector('[data-sd-copy="' + kind + '"]');
    var canvas = SD.exportCanvas[kind];
    if (!canvas) {
      // 아직 만들지 못했으면 지금 만든다
      canvas = kind === 'chart'
        ? paintSdChart(document.createElement('canvas'), SD.data, { export: true, w: SD_EXPORT_LAYOUT.chartW, h: SD_EXPORT_LAYOUT.chartH })
        : paintSdFinance(document.createElement('canvas'), SD.data);
      SD.exportCanvas[kind] = canvas;
    }
    if (!canvas) { toast('이미지를 만들 내용이 없습니다.', 'bad'); return; }
    var blob = await sdCanvasBlob(canvas);
    if (!blob) { toast('이미지를 만들지 못했습니다.', 'bad'); return; }
    var ok = false;
    try {
      if (navigator.clipboard && window.ClipboardItem && navigator.clipboard.write) {
        await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
        ok = true;
      }
    } catch (e) { ok = false; }
    if (ok) {
      sdFlash(kind);
      toast((kind === 'chart' ? '차트' : '재무제표') + ' 이미지를 복사했습니다. 네이버 에디터에서 Ctrl+V 하세요.', 'good');
      return;
    }
    sdDownload(blob, kind);
    toast('브라우저가 이미지 복사를 막아 PNG로 저장했습니다. 에디터에 끌어다 놓으세요.', 'bad');
  }

  async function sdSaveImage(kind) {
    if (!SD.data) { toast('먼저 종목을 조회해 주세요.', 'bad'); return; }
    var canvas = SD.exportCanvas[kind];
    if (!canvas) {
      canvas = kind === 'chart'
        ? paintSdChart(document.createElement('canvas'), SD.data, { export: true, w: SD_EXPORT_LAYOUT.chartW, h: SD_EXPORT_LAYOUT.chartH })
        : paintSdFinance(document.createElement('canvas'), SD.data);
      SD.exportCanvas[kind] = canvas;
    }
    var blob = await sdCanvasBlob(canvas);
    if (!blob) { toast('이미지를 만들지 못했습니다.', 'bad'); return; }
    sdDownload(blob, kind);
    toast('PNG로 저장했습니다: ' + sdFileName(kind), 'good');
  }

  /* ---------------- 차트 조작 (수평선) ---------------- */

  function sdPriceAtEvent(e) {
    var canvas = $('sdChart');
    var g = SD.geom;
    if (!canvas || !g) return null;
    var rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;
    var x = (e.clientX - rect.left) * (g.W / rect.width);
    var y = (e.clientY - rect.top) * (g.H / rect.height);
    if (y < g.padT || y > g.padT + g.priceH) return null;
    var price = g.hi - (y - g.padT) / g.priceH * (g.hi - g.lo);
    return { x: x, y: y, price: Math.round(price) };
  }

  function sdHoverIndex(e) {
    var g = SD.geom;
    if (!g) return -1;
    var canvas = $('sdChart');
    var rect = canvas.getBoundingClientRect();
    var x = (e.clientX - rect.left) * (g.W / rect.width);
    var idx = Math.floor((x - g.padL) / g.cw);
    return Math.max(0, Math.min(g.n - 1, idx));
  }

  function bindStockDetail() {
    if (!$('btnSdSearch')) return;
    $('btnSdSearch').addEventListener('click', function () { sdLoad($('sdInput').value); });
    $('sdInput').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); sdLoad($('sdInput').value); }
    });
    $('sdInput').addEventListener('input', function () { sdSearch($('sdInput').value); });
    $('btnSdRefresh').addEventListener('click', function () {
      sdLoad(($('sdInput').value || (SD.data && SD.data.stock && SD.data.stock.name) || SD.code), { refresh: true });
    });
    $('sdChips').addEventListener('click', function (e) {
      var chip = e.target.closest('[data-sd-code]');
      if (chip) sdLoad(chip.getAttribute('data-sd-code'));
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-sd-copy]'), function (btn) {
      btn.addEventListener('click', function () { sdCopyImage(btn.getAttribute('data-sd-copy')); });
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-sd-save]'), function (btn) {
      btn.addEventListener('click', function () { sdSaveImage(btn.getAttribute('data-sd-save')); });
    });

    // ③번 표에서 종목을 누르면 바로 열린다
    if ($('stockRows')) {
      $('stockRows').addEventListener('click', function (e) {
        var jump = e.target.closest('[data-sd-stock]');
        if (!jump) return;
        sdLoad(jump.getAttribute('data-sd-stock'));
      });
    }

    // 차트 조작
    var canvas = $('sdChart');
    canvas.addEventListener('mousemove', function (e) {
      var idx = sdHoverIndex(e);
      if (idx !== SD.hover) { SD.hover = idx; sdScheduleDraw(); }
    });
    canvas.addEventListener('mouseleave', function () {
      if (SD.hover !== -1) { SD.hover = -1; sdScheduleDraw(); }
    });
    canvas.addEventListener('click', function (e) {
      var pt = sdPriceAtEvent(e);
      if (!pt) return;
      if (SD.lineMode) {
        var tooClose = SD.lines.some(function (v) { return Math.abs(v - pt.price) < Math.max(2, (SD.geom.hi - SD.geom.lo) / SD.geom.priceH * 3); });
        if (tooClose) { toast('이미 그 가격에 선이 있습니다.', 'bad'); return; }
        if (SD.lines.length >= 12) { toast('수평선은 최대 12개까지 그릴 수 있습니다.', 'bad'); return; }
        SD.lines.push(pt.price);
        sdSaveLines();
        drawSdChart();
        toast(sdNum(pt.price) + '원 수평선을 그었습니다.', 'good');
      } else {
        // 선 근처를 누르면 지운다
        var g = SD.geom;
        var nearest = -1, nd = Infinity;
        SD.lines.forEach(function (price, i) {
          var yy = g.padT + (g.hi - price) / (g.hi - g.lo) * g.priceH;
          var d = Math.abs(yy - pt.y);
          if (d < nd) { nd = d; nearest = i; }
        });
        if (nearest >= 0 && nd <= 10) {
          var removed = SD.lines.splice(nearest, 1)[0];
          sdSaveLines();
          drawSdChart();
          toast(sdNum(removed) + '원 수평선을 지웠습니다.', 'good');
        }
      }
    });
    $('sdLineMode').addEventListener('click', function () {
      SD.lineMode = !SD.lineMode;
      $('sdLineMode').setAttribute('aria-pressed', SD.lineMode ? 'true' : 'false');
      $('sdChart').classList.toggle('line-mode', SD.lineMode);
      $('sdDrawStatus').textContent = SD.lineMode
        ? '수평선 모드: 차트를 누르면 그 가격에 선이 그어집니다. 다시 누르면 새 선이 추가됩니다.'
        : '수평선 모드 꺼짐 — 선을 누르면 지워집니다.';
    });
    $('sdLineClear').addEventListener('click', function () {
      if (!SD.lines.length) { toast('지울 수평선이 없습니다.', 'bad'); return; }
      SD.lines = [];
      sdSaveLines();
      drawSdChart();
      toast('수평선을 모두 지웠습니다.', 'good');
    });

    var rt = null;
    window.addEventListener('resize', function () {
      clearTimeout(rt);
      rt = setTimeout(function () { if (SD.data) drawSdChart(); }, 150);
    });
  }

  function bind() {
    bindStockDetail();
    $('btnAnalyze').addEventListener('click', analyze);
    $('kwInput').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); analyze(); }
    });

    $('btnStocks').addEventListener('click', loadStocks);
    $('btnRelatedStocks').addEventListener('click', findRelatedStocks);
    $('stockInput').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); loadStocks(); }
    });

    $('btnGenerate').addEventListener('click', generate);
    // v1.0.31) Gemini 웹에 붙여넣을 프롬프트 복사 + 돌아온 JSON 붙여넣기 인식
    if ($('btnCopyPrompt')) $('btnCopyPrompt').addEventListener('click', copyPrompt);
    bindPasteGenerationReply();
    if ($('faqMode')) {
      $('faqMode').addEventListener('change', function () {
        state.faq = faqValue();
        saveDraft();
        refreshChecklist();
      });
    }
    if ($('btnStyleDna')) $('btnStyleDna').addEventListener('click', extractStyleDna);
    if ($('btnDnaSave')) $('btnDnaSave').addEventListener('click', saveStyleDna);
    if ($('btnIssueNews')) $('btnIssueNews').addEventListener('click', loadIssueNews);
    if ($('btnPlan')) $('btnPlan').addEventListener('click', loadPlan);
    if ($('planTitles')) {
      $('planTitles').addEventListener('click', function (e) {
        var el = e.target.closest ? e.target.closest('[data-plan-title]') : null;
        if (el) pickPlan(el.getAttribute('data-plan-title'));
      });
    }
    $('btnFactCheck').addEventListener('click', verifyFacts);
    $('btnFactFix').addEventListener('click', fixFactSentences);
    $('btnPolish').addEventListener('click', polishDraft);
    $('factList').addEventListener('click', function (e) {
      var jump = e.target.closest('[data-fact-jump]');
      if (jump) jumpToFactSentence(Number(jump.getAttribute('data-fact-jump')));
    });
    $('btnLinkSync').addEventListener('click', syncLinks);
    $('btnHotIssues').addEventListener('click', function () { loadHotIssues(true); });
    $('btnMacroRefresh').addEventListener('click', function () { loadMacroNews(true); });
    $('macroGrid').addEventListener('click', function (e) {
      var kwBtn = e.target.closest('[data-macro-kw]');
      if (kwBtn) { analyzeMacroTopic(kwBtn.getAttribute('data-macro-kw')); return; }
      var memoBtn = e.target.closest('[data-macro-memo]');
      if (memoBtn) { fillMacroMemo(Number(memoBtn.getAttribute('data-macro-memo'))); return; }
    });
    // 프로그램이 켜져 있는 동안 15분마다 서버가 다시 모은다 → 화면은 5분마다 저장분을 다시 읽는다
    setInterval(function () {
      if (document.hidden) return;
      loadMacroNews(false);
    }, 5 * 60 * 1000);
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) loadMacroNews(false);
    });
    $('btnLearnUrl').addEventListener('click', function () { learnStyle($('learnUrl').value); });
    $('learnUrl').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); learnStyle($('learnUrl').value); }
    });
    $('btnCopy').addEventListener('click', copyNaver);
    $('btnCopyTags').addEventListener('click', copyTags);
    $('btnPreview').addEventListener('click', showPreview);
    $('btnSaveMd').addEventListener('click', saveMd);

    $('btnPhotos').addEventListener('click', function () { loadPhotos(false); });
    $('photoQuery').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); loadPhotos(false); }
    });

    $('bodyInput').addEventListener('input', function () {
      updateBodyMeta();
      saveDraft();
      refreshChecklist();
    });
    $('tagsInput').addEventListener('input', function () {
      renderTagChips();
      saveDraft();
      refreshChecklist();
    });
    $('titleInput').addEventListener('input', function () {
      saveDraft();
      refreshChecklist();
      refreshPrepublish();
    });
    $('memoInput').addEventListener('input', saveDraft);

    $('hotChips').addEventListener('click', function (e) {
      var chip = e.target.closest('[data-hot]');
      if (chip) pickHotIssue(chip.getAttribute('data-hot'));
    });

    // v1.0.7) 썸네일 카드 — 클릭 복사 / PNG 저장 / 문구만 / 문구 인라인 수정
    $('thumbOptions').addEventListener('click', function (e) {
      var copy = e.target.closest('[data-thumb-copy]');
      if (copy) { copyThumbImage(Number(copy.getAttribute('data-thumb-copy'))); return; }
      var png = e.target.closest('[data-thumb-png]');
      if (png) { saveThumbPng(Number(png.getAttribute('data-thumb-png'))); return; }
      var txt = e.target.closest('[data-thumb-text]');
      if (txt) { copyThumbText(Number(txt.getAttribute('data-thumb-text'))); return; }
    });
    $('thumbOptions').addEventListener('keydown', function (e) {
      var wrap = e.target.closest('.tc-canvas-wrap');
      if (wrap && (e.key === 'Enter' || e.key === ' ')) {
        e.preventDefault();
        copyThumbImage(Number(wrap.getAttribute('data-thumb-copy')));
      }
    });
    $('thumbOptions').addEventListener('input', function (e) {
      var el = e.target;
      var i;
      if (el.hasAttribute && el.hasAttribute('data-thumb-line1')) {
        i = Number(el.getAttribute('data-thumb-line1'));
        if (state.thumbs[i]) {
          state.thumbs[i].line1 = el.value;
          drawThumbCard(thumbCanvasAt(i), state.thumbs[i]);
          saveDraft();
        }
        return;
      }
      if (el.hasAttribute && el.hasAttribute('data-thumb-line2')) {
        i = Number(el.getAttribute('data-thumb-line2'));
        if (state.thumbs[i]) {
          state.thumbs[i].line2 = el.value;
          drawThumbCard(thumbCanvasAt(i), state.thumbs[i]);
          saveDraft();
        }
      }
    });

    // v1.0.7) 내 차트 배경 — 붙여넣기(Ctrl+V) · 파일 선택 · 끌어다 놓기 · 지우기
    var bgDrop = $('thumbBgDrop');
    var bgFile = $('thumbBgFile');
    if (bgDrop && bgFile) {
      bgDrop.addEventListener('click', function () { bgFile.click(); });
      bgDrop.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); bgFile.click(); }
      });
      bgFile.addEventListener('change', function () {
        if (bgFile.files && bgFile.files[0]) setThumbChartImage(bgFile.files[0]);
        bgFile.value = '';
      });
      ['dragenter', 'dragover'].forEach(function (ev) {
        bgDrop.addEventListener(ev, function (e) {
          e.preventDefault();
          e.stopPropagation();
          bgDrop.classList.add('over');
        });
      });
      ['dragleave'].forEach(function (ev) {
        bgDrop.addEventListener(ev, function (e) {
          e.preventDefault();
          e.stopPropagation();
          bgDrop.classList.remove('over');
        });
      });
      bgDrop.addEventListener('drop', function (e) {
        e.preventDefault();
        e.stopPropagation();
        bgDrop.classList.remove('over');
        var files = e.dataTransfer && e.dataTransfer.files;
        if (files && files.length) setThumbChartImage(files[0]);
      });
      $('btnThumbBgClear').addEventListener('click', function (e) {
        e.preventDefault();
        clearThumbChart();
      });
    }

    // 썸네일이 화면에 있는 동안에는 페이지 어디서든 Ctrl+V 로 차트를 얹는다
    document.addEventListener('paste', function (e) {
      var field = $('thumbField');
      if (!field || field.hidden) return;
      var data = e.clipboardData || window.clipboardData;
      if (!data) return;
      var file = thumbImageFromPaste(data.items, data.files);
      if (!file) return;
      e.preventDefault();
      setThumbChartImage(file);
    });

    $('kwSortRel').addEventListener('click', function () { setKwSort('rel'); });
    $('kwSortVol').addEventListener('click', function () { setKwSort('vol'); });
    $('kwToggleHidden').addEventListener('click', toggleKwHidden);
    $('btnUseKeyword').addEventListener('click', useRecommendedKeyword);
    $('btnCopyKeyword').addEventListener('click', copyRecommendedKeyword);

    $('kwRows').addEventListener('click', function (e) {
      var tr = e.target.closest('tr[data-kw]');
      if (tr) pickKeyword(tr.getAttribute('data-kw'));
    });

    $('pickChips').addEventListener('click', function (e) {
      var chip = e.target.closest('[data-sub]');
      if (chip) pickKeyword(chip.getAttribute('data-sub'));
    });

    $('titleOptions').addEventListener('click', function (e) {
      var btn = e.target.closest('.title-opt');
      if (!btn) return;
      Array.prototype.forEach.call($('titleOptions').querySelectorAll('.title-opt'), function (b) {
        b.classList.remove('on');
      });
      btn.classList.add('on');
      $('titleInput').value = btn.getAttribute('data-title');
      saveDraft();
      refreshPrepublish();
    });

    $('photoGrid').addEventListener('click', function (e) {
      var btn = e.target.closest('[data-insert]');
      if (btn) insertPlaceholder(btn.getAttribute('data-insert'));
    });

    // 스타일 업로드
    var drop = $('styleDrop');
    var file = $('styleFile');
    drop.addEventListener('click', function () { file.click(); });
    drop.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); file.click(); }
    });
    file.addEventListener('change', function () {
      uploadStyleFiles(file.files);
      file.value = '';
    });
    ['dragenter', 'dragover'].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add('over'); });
    });
    ['dragleave', 'drop'].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove('over'); });
    });
    drop.addEventListener('drop', function (e) {
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
        uploadStyleFiles(e.dataTransfer.files);
      }
    });
    window.addEventListener('dragover', function (e) { e.preventDefault(); });
    window.addEventListener('drop', function (e) {
      if (drop.contains(e.target)) return;
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
        e.preventDefault();
        uploadStyleFiles(e.dataTransfer.files);
      }
    });

    $('styleList').addEventListener('click', function (e) {
      var del = e.target.closest('[data-del]');
      if (del) deleteStyle(del.getAttribute('data-del'));
    });
    $('styleList').addEventListener('change', function () {
      checkedStyles(true);
      updateSummary();
    });
    $('linkList').addEventListener('change', function () {
      checkedLinks(true);
      updateSummary();
      saveDraft();
      refreshChecklist();
    });
    $('linkList').addEventListener('click', function (e) {
      var learn = e.target.closest('[data-learn]');
      if (!learn) return;
      e.preventDefault();
      learnStyle(learn.getAttribute('data-learn'), learn);
    });

    // 설정
    $('btnSettings').addEventListener('click', openSettings);
    $('btnCloseSettings').addEventListener('click', closeSettings);
    $('btnSaveSettings').addEventListener('click', saveSettings);
    // v1.0.19) 글 모드 토글
    Array.prototype.forEach.call(document.querySelectorAll('.mode-btn'), function (btn) {
      btn.addEventListener('click', function () {
        var next = btn.getAttribute('data-mode');
        if (next !== state.mode) setArticleMode(next, false);
      });
    });
    if ($('btnLmScan')) $('btnLmScan').addEventListener('click', function () { startLinkMapScan(false); });
    if ($('btnLmAnalyze')) $('btnLmAnalyze').addEventListener('click', analyzeLinkMapTarget);
    if ($('btnLmCopyBox')) $('btnLmCopyBox').addEventListener('click', lmCopyBox);
    if ($('btnLmAppendBox')) $('btnLmAppendBox').addEventListener('click', lmAppendBox);
    if ($('btnLmPick')) $('btnLmPick').addEventListener('click', function () {
      var pick = ($('lmPostSelect') || {}).value || '';
      if (!pick) { toast('위 목록에서 엮을 글을 먼저 고르세요.', 'bad'); return; }
      fillLmFromPost(pick);
    });
    if ($('lmPostSelect')) $('lmPostSelect').addEventListener('change', function () { if (this.value) fillLmFromPost(this.value); });
    if ($('btnLinkMapJump')) $('btnLinkMapJump').addEventListener('click', function () {
      $('cardLinkMap').scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    if ($('lmSrcBar')) $('lmSrcBar').addEventListener('click', function (e) {
      var btn = e.target.closest('[data-lm-src]');
      if (!btn) return;
      var mode = btn.getAttribute('data-lm-src');
      if (mode === 'editor') { fillLmFromEditor(); return; }
      setLmSource(mode);
      if (mode === 'list' && !((state.linkMap || {}).posts || []).length) {
        toast('[블로그 글 전체 스캔]을 먼저 누르면 내 글 목록이 나옵니다.', 'bad');
      }
    });
    if ($('lmRows')) $('lmRows').addEventListener('click', function (e) {
      var use = e.target.closest('[data-lm-use]');
      if (!use) return;
      setLmSource('list');
      fillLmFromPost(use.getAttribute('data-lm-use'));
      $('lmTitle').scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
    ['lmReverse', 'lmForward'].forEach(function (id) {
      if (!$(id)) return;
      $(id).addEventListener('click', function (e) {
        var btn = e.target.closest('[data-lm-copy]');
        if (!btn) return;
        lmCopy(btn.getAttribute('data-lm-copy'), Number(btn.getAttribute('data-i') || 0), btn.hasAttribute('data-lm-md'));
      });
    });

    $('settingsModal').addEventListener('click', function (e) {
      if (e.target === $('settingsModal')) closeSettings();
    });
    $('settingsBody').addEventListener('click', function (e) {
      var clr = e.target.closest('[data-clear]');
      if (clr) clearSection(clr.getAttribute('data-clear'));
      var imp = e.target.closest('#btnEnvImport');
      if (imp) {
        var f = $('envFile');
        if (f) f.click();
      }
    });
    $('settingsBody').addEventListener('change', function (e) {
      if (e.target && e.target.id === 'envFile' && e.target.files && e.target.files[0]) {
        importEnv(e.target.files[0]);
        e.target.value = '';
      }
    });
    $('noticeBar').addEventListener('click', function (e) {
      if (e.target.closest('[data-open-settings]')) openSettings();
    });

    document.addEventListener('keydown', function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        copyNaver();
      }
      if (e.key === 'Escape' && !$('settingsModal').hidden) closeSettings();
    });
  }
})();
