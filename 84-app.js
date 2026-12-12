(function () {
  'use strict';
  var CH = 'movies_4_u_news';
  var DATA = [], ENTRIES = [], POSTS = [], view = document.getElementById('view');
  var q = document.getElementById('q');
  var top = document.querySelector('.top');


  var IC = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>',
    link: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10.6 13.4a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.66-5.66l-1.5 1.5 1.42 1.42 1.5-1.5a2 2 0 0 1 2.83 2.83l-3 3a2 2 0 0 1-2.83 0l-1.46 1.41Zm2.8-2.8a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.66 5.66l1.5-1.5-1.42-1.42-1.5 1.5a2 2 0 0 1-2.83-2.83l3-3a2 2 0 0 1 2.83 0l1.46-1.41Z"/></svg>'
  };

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function isLatin(s) {
    s = s || '';
    var lat = (s.match(/[A-Za-z0-9]/g) || []).length;
    var ar = (s.match(/[\u0600-\u06FF]/g) || []).length;
    return lat > ar;
  }
  function tdir(s) { return isLatin(s) ? 'ltr' : 'rtl'; }
  function tclass(s) { return isLatin(s) ? '' : ' ar'; }
  function hue(id) { return (id * 47) % 360; }
  function fmtNum(n) {
    if (n >= 1000) return (n / 1000).toFixed(1).replace('.0', '') + 'K';
    return String(n);
  }
  function rating(r) { return r ? '★ ' + r : ''; }
  var MONTHS = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];
  function fmtDate(d) {
    if (!d) return '';
    var p = d.split('-');
    if (p.length < 3) return d;
    var m = parseInt(p[1], 10);
    return parseInt(p[2], 10) + ' ' + (MONTHS[m - 1] || '') + ' ' + p[0];
  }

  function posterHTML(it, cls) {
    if (it.img) {
      return '<img loading="lazy" src="posters/' + it.id + '.jpg" alt="' + esc(it.t || 'ملصق') + '">';
    }
    return '<div class="ph-fallback" style="--h:' + hue(it.id) + '">' +
      '<b>' + esc((it.t || '').slice(0, 60) || 'منشور القناة') + '</b><i>MOVIEFLIX</i></div>';
  }

  function card(it) {
    var meta = [];
    if (it.y) meta.push(esc(it.y));
    if (it.g && it.g.length) meta.push(esc(it.g.slice(0, 2).join(' · ')));
    if (it.v) meta.push(fmtNum(it.v) + ' مشاهدة');
    return '<article class="card">' +
      '<a class="poster" href="#/f/' + it.id + '">' + posterHTML(it) +
        (it.r ? '<span class="rate" dir="ltr">★ ' + esc(it.r) + '</span>' : '') +
        (it.k ? '<span class="kind">' + esc(it.k) + '</span>' : '') +
      '</a>' +
      '<h3 class="ct' + tclass(it.t) + '" dir="' + tdir(it.t) + '">' + esc(it.t || 'منشور من القناة') + '</h3>' +
      (meta.length ? '<div class="cmeta">' + meta.join('<span class="sep"></span>') + '</div>' : '') +
      '<div class="cacts">' +
        '<a href="#/f/' + it.id + '">' + IC.play + 'تشغيل</a>' +
        '<a class="w" href="' + esc(it.w) + '" target="_blank" rel="noopener">' + IC.link + 'شاهد الآن</a>' +
      '</div>' +
    '</article>';
  }

  function row(title, items, count) {
    if (!items.length) return '';
    return '<section class="row"><h2>' + esc(title) +
      (count ? '<span class="count">' + items.length + ' عنوان</span>' : '') +
      '</h2><div class="rail">' + items.map(card).join('') + '</div></section>';
  }

  function heroHTML(it) {
    if (!it) return '';
    var bg = it.img ? 'posters/' + it.id + '.jpg' : '';
    var meta = [];
    if (it.y) meta.push('<span>' + esc(it.y) + '</span>');
    if (it.r) meta.push('<span class="stars" dir="ltr">★ ' + esc(it.r) + '/10</span>');
    if (it.k) meta.push('<span>' + esc(it.k) + '</span>');
    if (it.g && it.g.length) meta.push('<span>' + esc(it.g.slice(0, 3).join(' · ')) + '</span>');
    return '<section class="hero">' +
      (bg ? '<div class="hero-bg" style="background-image:url(' + bg + ')"></div>' : '') +
      '<div class="hero-in">' +
        '<p class="kicker">أحدث إضافة إلى الكتالوج</p>' +
        '<h1 class="' + tclass(it.t).trim() + '" dir="' + tdir(it.t) + '">' + esc(it.t) + '</h1>' +
        '<div class="meta">' + meta.join('<span class="sep"></span>') + '</div>' +
        (it.p ? '<p class="plot">' + esc(it.p) + '</p>' : '') +
        '<div class="acts">' +
          '<a class="btn primary" href="' + esc(it.w) + '" target="_blank" rel="noopener">' + IC.link + 'شاهد الآن</a>' +
          '<a class="btn ghost" href="#/f/' + it.id + '">' + IC.play + 'تشغيل داخل الموقع</a>' +
        '</div>' +
      '</div>' +
    '</section>';
  }

  function homeHTML() {
    var newest = ENTRIES.slice().sort(function (a, b) { return b.id - a.id; });
    var featured = newest.filter(function (x) { return x.img && x.p && x.r; })[0] || newest[0];
    var rows = [];
    rows.push(row('أحدث الإضافات', newest.slice(0, 20), 1));
    rows.push(row('الأكثر مشاهدة', newest.slice().sort(function (a, b) { return b.v - a.v; }).slice(0, 20)));
    var series = newest.filter(function (x) { return x.k === 'مسلسل'; });
    var films = newest.filter(function (x) { return x.k === 'فيلم'; });
    rows.push(row('مسلسلات', series, 1));
    rows.push(row('أفلام', films, 1));

    var gc = {};
    ENTRIES.forEach(function (x) { (x.g || []).forEach(function (g) { gc[g] = (gc[g] || 0) + 1; }); });
    Object.keys(gc).filter(function (g) { return gc[g] >= 18; })
      .sort(function (a, b) { return gc[b] - gc[a]; })
      .forEach(function (g) {
        rows.push(row(g, newest.filter(function (x) { return (x.g || []).indexOf(g) >= 0; }), 1));
      });

    var posts = POSTS.slice().sort(function (a, b) { return b.id - a.id; });
    rows.push(row('منشورات القناة', posts.slice(0, 40), 1));

    var chips = ['الكل'].concat(Object.keys(gc).sort(function (a, b) { return gc[b] - gc[a]; })).concat(['منشورات القناة']);
    var everything = DATA.slice().sort(function (a, b) { return b.id - a.id; });
    return heroHTML(featured) + rows.join('') +
      '<section class="grid-sec" id="all"><div class="row" style="padding-top:8px"><h2>كل ما في القناة' +
      '<span class="count">' + everything.length + ' منشور</span></h2></div>' +
      '<div class="chips" id="chips">' + chips.map(function (g, i) {
        return '<button class="chip' + (i === 0 ? ' on' : '') + '" data-g="' + esc(g) + '">' + esc(g) + '</button>';
      }).join('') + '</div>' +
      '<div class="grid" id="grid">' + everything.map(card).join('') + '</div></section>';
  }

  function searchHTML(term) {
    var t = term.trim().toLowerCase();
    var hits = DATA.filter(function (x) {
      return (x.t || '').toLowerCase().indexOf(t) >= 0 || String(x.y || '') === t;
    });
    hits.sort(function (a, b) { return b.id - a.id; });
    if (!hits.length) {
      return '<section class="grid-sec" style="padding-top:96px"><div class="grid-sec"><h2 class="emptyh" style="padding:0 var(--pad)">لا نتائج لـ «' +
        esc(term) + '»</h2><p style="padding:0 var(--pad);color:#8f8f9b;font-size:13px">جرّب اسم الفيلم بالإنجليزية كما هو في القناة.</p></div></section>';
    }
    return '<section class="grid-sec" style="padding-top:92px"><div class="row" style="padding-top:0"><h2>نتائج البحث «' +
      esc(term) + '»<span class="count">' + hits.length + ' نتيجة</span></h2></div>' +
      '<div class="grid">' + hits.map(card).join('') + '</div></section>';
  }

  function detailHTML(it) {
    var related = ENTRIES.filter(function (x) {
      return x.id !== it.id && (x.g || []).some(function (g) { return (it.g || []).indexOf(g) >= 0; });
    }).sort(function (a, b) { return b.id - a.id; }).slice(0, 14);

    var meta = [];
    if (it.y) meta.push('<span>' + esc(it.y) + '</span>');
    if (it.r) meta.push('<span class="stars" dir="ltr">★ ' + esc(it.r) + '/10</span>');
    if (it.k) meta.push('<span>' + esc(it.k) + '</span>');
    if (it.d) meta.push('<span>أضيف في ' + esc(fmtDate(it.d)) + '</span>');

    var embed = '<iframe src="https://t.me/' + CH + '/' + it.id + '?embed=1" loading="lazy" ' +
      'referrerpolicy="origin" allowfullscreen title="منشور القناة"></iframe>';

    return '<section class="detail">' +
      (it.img ? '<div class="dback" style="background-image:url(posters/' + it.id + '.jpg)"></div>' : '') +
      '<div class="dwrap">' +
        '<a class="back" href="#">→ رجوع إلى الكتالوج</a>' +
        '<div class="dgrid">' +
          '<div class="dposter">' + posterHTML(it) + '</div>' +
          '<div class="dinfo">' +
            '<h1 class="' + tclass(it.t).trim() + '" dir="' + tdir(it.t) + '">' + esc(it.t || 'منشور من القناة') + '</h1>' +
            '<div class="meta">' + meta.join('<span class="sep"></span>') + '</div>' +
            (it.g && it.g.length ? '<div class="gchips">' + it.g.map(function (g) { return '<span>' + esc(g) + '</span>'; }).join('') + '</div>' : '') +
            (it.p ? '<p class="plot">' + esc(it.p) + '</p>' : '') +
            '<div class="acts">' +
              '<a class="btn primary" href="' + esc(it.w) + '" target="_blank" rel="noopener">' + IC.link + 'شاهد الآن على تلغرام</a>' +
              '<a class="btn ghost" href="#play">' + IC.play + 'تشغيل داخل الموقع</a>' +
            '</div>' +
            '<p class="hint">زر «شاهد الآن» يفتح رابط المشاهدة الموجود في منشور القناة نفسه. والمشغّل تحت يعرض المنشور من تلغرام داخل هذه الصفحة.</p>' +
          '</div>' +
        '</div>' +
        '<div class="embedbox" id="play">' +
          '<h2>المشاهدة داخل الموقع</h2>' +
          '<div class="frame-wrap">' + embed + '</div>' +
          '<p class="frame-note">إذا لم يظهر المشغّل أو لم يشتغل، <a href="' + esc(it.u) + '" target="_blank" rel="noopener">افتح المنشور على تلغرام</a> — يفتح في تطبيق أو صفحة تلغرام.</p>' +
        '</div>' +
      '</div>' +
      (related.length ? '<div style="margin-top:26px">' + row('المزيد مثل هذا', related) + '</div>' : '') +
    '</section>';
  }

  function render() {
    var h = location.hash || '';
    var m = h.match(/^#\/f\/(\d+)/);
    if (m) {
      var it = DATA.filter(function (x) { return x.id === +m[1]; })[0];
      view.innerHTML = it ? detailHTML(it) : '<section class="grid-sec" style="padding-top:96px"><h2 style="padding:0 var(--pad)">لم أجد هذا العنوان</h2></section>';
      window.scrollTo(0, 0);
    } else {
      view.innerHTML = homeHTML();
      bindChips();
      if (h === '#all') {
        var sec = document.getElementById('all');
        if (sec) { window.scrollTo(0, sec.offsetTop - 60); return; }
      }
    }
    if (top) top.classList.toggle('solid', window.scrollY > 40);
  }

  function bindChips() {
    var grid = document.getElementById('grid');
    var chips = document.getElementById('chips');
    if (!grid || !chips) return;
    var all = DATA.slice().sort(function (a, b) { return b.id - a.id; });
    chips.addEventListener('click', function (e) {
      var b = e.target.closest('.chip');
      if (!b) return;
      [].forEach.call(chips.children, function (c) { c.classList.remove('on'); });
      b.classList.add('on');
      var g = b.getAttribute('data-g');
      var items = g === 'الكل' ? all
        : g === 'منشورات القناة' ? all.filter(function (x) { return !x.e; })
        : all.filter(function (x) { return (x.g || []).indexOf(g) >= 0; });
      grid.innerHTML = items.map(card).join('');
    });
  }

  q.addEventListener('input', function () {
    var v = q.value.trim();
    if (!v) { render(); return; }
    if (location.hash) { history.replaceState(null, '', location.pathname); }
    view.innerHTML = searchHTML(v);
  });

  window.addEventListener('hashchange', function () { q.value = ''; render(); });
  window.addEventListener('scroll', function () {
    if (top) top.classList.toggle('solid', window.scrollY > 40);
  });

  fetch('data.json').then(function (r) { return r.json(); }).then(function (d) {
    DATA = d;
    ENTRIES = d.filter(function (x) { return x.e; });
    POSTS = d.filter(function (x) { return !x.e; });
    var fs = document.getElementById('fstats');
    if (fs) fs.textContent = ENTRIES.length + ' عنوان · ' + POSTS.length + ' منشور آخر · محدّث ' + new Date().toISOString().slice(0, 10);
    render();
  }).catch(function (e) {
    view.innerHTML = '<div class="loading">تعذّر تحميل الكتالوج. أعد تحميل الصفحة.</div>';
  });
})();
