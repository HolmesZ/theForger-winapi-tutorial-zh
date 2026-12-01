/* theForger's Win32 API 教程 — 交互脚本
   1) 亮/暗主题切换  2) 目录抽屉/收起  3) 全文搜索  4) 代码复制
   （无外部依赖，file:// 直接打开亦可用） */
(function () {
  'use strict';

  var root = document.documentElement;
  var mqMobile = window.matchMedia('(max-width: 960px)');

  /* ---------------- 主题 ---------------- */
  var THEME_KEY = 'wp-theme';

  function applyTheme(theme, persist) {
    root.setAttribute('data-theme', theme);
    if (persist) { try { localStorage.setItem(THEME_KEY, theme); } catch (e) {} }
    var btn = document.getElementById('themeToggle');
    if (btn) {
      btn.setAttribute('aria-label', theme === 'dark' ? '切换到亮色主题' : '切换到暗色主题');
      btn.setAttribute('title', theme === 'dark' ? '切换到亮色主题' : '切换到暗色主题');
    }
  }

  var themeBtn = document.getElementById('themeToggle');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      applyTheme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark', true);
    });
  }

  /* ---------------- 目录 ---------------- */
  var body = document.body;
  var navBtn = document.getElementById('navToggle');
  var backdrop = document.getElementById('backdrop');

  function isCollapsed() { return root.getAttribute('data-nav') === 'collapsed'; }

  function setNav(mode) {
    if (mode === 'open') {
      root.setAttribute('data-nav', 'open');
      if (backdrop) { backdrop.hidden = false; requestAnimationFrame(function () { backdrop.classList.add('is-open'); }); }
      if (navBtn) navBtn.setAttribute('aria-expanded', 'true');
      body.style.overflow = 'hidden';
      requestAnimationFrame(function () {
        var el = document.querySelector('.toc');
        var act = el && el.querySelector('.toc-item.is-active');
        if (el && act && el.clientHeight) {
          el.scrollTop = Math.max(0, el.scrollTop + (act.getBoundingClientRect().top - el.getBoundingClientRect().top) - (el.clientHeight - act.getBoundingClientRect().height) / 2);
        }
      });
    } else if (mode === 'collapsed') {
      root.setAttribute('data-nav', 'collapsed');
      if (backdrop) { backdrop.classList.remove('is-open'); backdrop.hidden = true; }
      if (navBtn) navBtn.setAttribute('aria-expanded', 'false');
      body.style.overflow = '';
    } else {
      root.removeAttribute('data-nav');
      if (backdrop) { backdrop.classList.remove('is-open'); backdrop.hidden = true; }
      if (navBtn) navBtn.setAttribute('aria-expanded', 'false');
      body.style.overflow = '';
    }
  }

  if (navBtn) {
    navBtn.addEventListener('click', function () {
      if (mqMobile.matches) {
        setNav(root.getAttribute('data-nav') === 'open' ? 'close' : 'open');
      } else {
        setNav(isCollapsed() ? 'expanded' : 'collapsed');
      }
    });
  }

  if (backdrop) {
    backdrop.addEventListener('click', function () { setNav('close'); });
  }

  if (mqMobile.matches) {
    // 移动端不使用桌面收起状态
    root.removeAttribute('data-nav');
  }
  mqMobile.addEventListener('change', function () {
    if (!mqMobile.matches) { setNav('close'); }
    else { root.removeAttribute('data-nav'); }
  });

  // 移动端点击章节后关闭抽屉
  document.querySelectorAll('.toc-item').forEach(function (a) {
    a.addEventListener('click', function () { if (mqMobile.matches) setNav('close'); });
  });

  // 让当前章节在侧栏中居中显示（进入页面、窗口尺寸变化、抽屉打开时各算一次）
  var tocEl = document.querySelector('.toc');

  function centerActiveInToc() {
    if (!tocEl) return;
    var active = tocEl.querySelector('.toc-item.is-active');
    if (!active || !tocEl.clientHeight) return;

    var box = tocEl.getBoundingClientRect();
    var rect = active.getBoundingClientRect();
    var offset = (rect.top - box.top) - (tocEl.clientHeight - rect.height) / 2;
    var max = tocEl.scrollHeight - tocEl.clientHeight;
    if (max <= 0) return;

    tocEl.scrollTop = Math.max(0, Math.min(tocEl.scrollTop + offset, max));
  }

  centerActiveInToc();
  requestAnimationFrame(centerActiveInToc);
  window.addEventListener('load', centerActiveInToc);
  window.addEventListener('pageshow', centerActiveInToc);
  window.addEventListener('resize', function () {
    window.clearTimeout(centerActiveInToc._t);
    centerActiveInToc._t = window.setTimeout(centerActiveInToc, 120);
  });


  /* ---------------- 页内小目录：高亮当前小节 ---------------- */
  var ptoc = document.getElementById('pageToc');
  if (ptoc) {
    var ptocLinks = Array.prototype.slice.call(ptoc.querySelectorAll('.pagetoc-list a'));
    var ptocTargets = ptocLinks.map(function (a) {
      return document.getElementById(a.getAttribute('href').slice(1));
    });
    var ptocTick = false;

    function syncPageToc() {
      ptocTick = false;
      if (!ptocTargets.length) return;
      var current = 0;
      for (var i = 0; i < ptocTargets.length; i++) {
        var el = ptocTargets[i];
        if (el && el.getBoundingClientRect().top + window.pageYOffset - 140 <= window.pageYOffset) current = i;
      }
      for (var j = 0; j < ptocLinks.length; j++) {
        ptocLinks[j].classList.toggle('is-current', j === current);
      }
    }

    window.addEventListener('scroll', function () {
      if (!ptocTick) { ptocTick = true; requestAnimationFrame(syncPageToc); }
    }, { passive: true });
    window.addEventListener('resize', syncPageToc);
    syncPageToc();
  }

  /* ---------------- 代码复制 ---------------- */
  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var block = btn.closest('.code-block');
      var code = block ? block.querySelector('code') : null;
      if (!code) return;
      var text = code.textContent;
      var done = function () {
        var old = btn.textContent;
        btn.textContent = '已复制';
        btn.classList.add('is-done');
        setTimeout(function () { btn.textContent = old; btn.classList.remove('is-done'); }, 1600);
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(done, fallback);
      } else {
        fallback();
      }
      function fallback() {
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.cssText = 'position:fixed;top:-1000px;opacity:0';
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); done(); } catch (e) {}
        document.body.removeChild(ta);
      }
    });
  });

  /* ---------------- 全文搜索 ---------------- */
  var modal = document.getElementById('searchModal');
  var input = document.getElementById('searchInput');
  var resultsEl = document.getElementById('searchResults');
  var hintEl = document.getElementById('searchHint');
  var openBtn = document.getElementById('searchOpen');
  var closeBtn = document.getElementById('searchClose');
  var INDEX = window.WP_SEARCH_INDEX || [];
  var selected = -1;
  var currentHits = [];

  // 预构建小写匹配串
  var DATA = INDEX.map(function (p) {
    return {
      page: p,
      sections: p.s.map(function (s) {
        return {
          a: s.a, h: s.h, x: s.x || '', c: s.c || '',
          hay: (p.t + ' ' + s.h + ' ' + s.x + ' ' + s.c).toLowerCase()
        };
      })
    };
  });

  function esc(s) {
    return s.replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  function highlight(text, terms) {
    var out = esc(text);
    terms.forEach(function (t) {
      if (!t) return;
      var safe = t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      out = out.replace(new RegExp('(' + safe + ')', 'gi'), '<mark>$1</mark>');
    });
    return out;
  }

  function makeSnippet(section, terms) {
    var src = section.x.trim();
    var lower = src.toLowerCase();
    var pos = -1;
    for (var i = 0; i < terms.length; i++) {
      var p = lower.indexOf(terms[i]);
      if (p >= 0 && (pos === -1 || p < pos)) pos = p;
    }
    if (pos === -1) {
      src = section.c.trim();
      lower = src.toLowerCase();
      for (var j = 0; j < terms.length; j++) {
        var q = lower.indexOf(terms[j]);
        if (q >= 0) { pos = q; break; }
      }
      if (pos === -1) return esc(src.slice(0, 120));
    }
    var start = Math.max(0, pos - 48);
    var end = Math.min(src.length, pos + 96);
    var frag = (start > 0 ? '…' : '') + src.slice(start, end) + (end < src.length ? '…' : '');
    return highlight(frag, terms);
  }

  function search(query) {
    var q = query.trim().toLowerCase();
    if (!q) return [];
    var terms = q.split(/\s+/).filter(Boolean);
    var hits = [];

    DATA.forEach(function (p) {
      p.sections.forEach(function (s, si) {
        var ok = terms.every(function (t) { return s.hay.indexOf(t) >= 0; });
        if (!ok) return;
        var score = 0;
        var titleLow = p.page.t.toLowerCase();
        terms.forEach(function (t) {
          if (titleLow.indexOf(t) >= 0) score += 12;
          if (s.h.toLowerCase().indexOf(t) >= 0) score += 6;
          if (s.x.toLowerCase().indexOf(t) >= 0) score += 2;
          if (s.c.toLowerCase().indexOf(t) >= 0) score += 1;
        });
        if (si === 0) score += 3;
        if (s.h === p.page.t) score -= 2;
        hits.push({ page: p.page, section: s, score: score });
      });
    });

    hits.sort(function (a, b) { return b.score - a.score || a.page.n - b.page.n; });
    return hits.slice(0, 24);
  }

  function render(hits, terms) {
    selected = -1;
    currentHits = hits;
    if (!hits.length) {
      resultsEl.innerHTML = '<li class="search-empty">没有匹配的内容，试试“窗口”“消息循环”“WM_PAINT”。</li>';
      hintEl.hidden = true;
      return;
    }
    var html = hits.map(function (h, i) {
      var url = h.page.u + (h.section.a ? '#' + h.section.a : '');
      var sectionLabel = (h.section.a ? esc(h.section.h) : '');
      return '<li role="option" aria-selected="false">' +
        '<a class="result" data-idx="' + i + '" href="' + url + '">' +
        '<span class="result-top">' +
        '<span class="result-chapter">' + ('0' + h.page.n).slice(-2) + '</span>' +
        '<span class="result-title">' + highlight(h.page.t, terms) + '</span>' +
        (sectionLabel ? '<span class="result-section">› ' + highlight(h.section.h, terms) + '</span>' : '') +
        '</span>' +
        '<span class="result-snippet">' + makeSnippet(h.section, terms) + '</span>' +
        '</a></li>';
    }).join('');
    resultsEl.innerHTML = html;
    hintEl.hidden = true;
  }

  function moveSelection(delta) {
    var items = resultsEl.querySelectorAll('.result');
    if (!items.length) return;
    if (selected >= 0 && items[selected]) {
      items[selected].classList.remove('is-selected');
      items[selected].setAttribute('aria-selected', 'false');
    }
    selected = (selected + delta + items.length) % items.length;
    items[selected].classList.add('is-selected');
    items[selected].setAttribute('aria-selected', 'true');
    items[selected].scrollIntoView({ block: 'nearest' });
  }

  function openSearch() {
    if (!modal) return;
    modal.hidden = false;
    body.style.overflow = 'hidden';
    setTimeout(function () { input.focus(); input.select(); }, 20);
    if (input.value.trim()) { render(search(input.value), input.value.trim().toLowerCase().split(/\s+/)); }
  }

  function closeSearch() {
    if (!modal) return;
    modal.hidden = true;
    body.style.overflow = '';
    if (input) input.value = '';
    resultsEl.innerHTML = '';
    hintEl.hidden = false;
  }

  if (openBtn) openBtn.addEventListener('click', openSearch);
  if (closeBtn) closeBtn.addEventListener('click', closeSearch);

  if (modal) {
    modal.addEventListener('click', function (e) { if (e.target === modal) closeSearch(); });
  }

  if (input) {
    input.addEventListener('input', function () {
      var q = input.value.trim();
      if (!q) { resultsEl.innerHTML = ''; hintEl.hidden = false; return; }
      render(search(q), q.toLowerCase().split(/\s+/));
    });

    input.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); moveSelection(1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); moveSelection(-1); }
      else if (e.key === 'Enter') {
        e.preventDefault();
        if (selected >= 0) {
          var item = resultsEl.querySelectorAll('.result')[selected];
          if (item) window.location.href = item.getAttribute('href');
        } else if (currentHits.length) {
          window.location.href = resultsEl.querySelector('.result').getAttribute('href');
        }
      } else if (e.key === 'Escape') { closeSearch(); }
    });
  }

  document.addEventListener('keydown', function (e) {
    var tag = (e.target.tagName || '').toLowerCase();
    var typing = tag === 'input' || tag === 'textarea' || e.target.isContentEditable;
    if (e.key === '/' && !typing && !e.metaKey && !e.ctrlKey) {
      e.preventDefault(); openSearch();
    } else if (e.key === 'Escape') {
      if (modal && !modal.hidden) closeSearch();
      else if (mqMobile.matches && root.getAttribute('data-nav') === 'open') setNav('close');
    }
  });

  /* 初始化主题按钮文案 */
  applyTheme(root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light', false);
})();
