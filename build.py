#!/usr/bin/env python3
"""Import posts from the public Telegram preview of the channel into data.json.

Reads https://t.me/s/movies_4_u_news (public web preview, no bot, no credential),
walks the paginated archive from the newest post backwards, stops once it reaches
posts already stored, downloads the poster of each new post and rewrites data.json.

Idempotent: data.json is keyed by post id. A post already stored is skipped unless
its caption changed; a re-run imports nothing twice.
"""
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.request

CHANNEL = "movies_4_u_news"
BASE = f"https://t.me/s/{CHANNEL}"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124 Safari/537.36")
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data.json")
POSTERS = os.path.join(ROOT, "posters")
LOG = os.path.join(ROOT, "import-log.json")
MAX_PAGES = 80
STOP_AFTER_KNOWN_PAGES = 2

EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F'
                   '\u2190-\u21FF\u2700-\u27bf\u25A0-\u25FF\uFE0E]+')
LINKRE = re.compile(r'https?://t\.me/[^\s<>"]+')
LABEL = re.compile(r'^(?:الاسم|اسم\s+(?:الفيلم|المسلسل|العمل|الانمي|الأنمي)|التقييم|تقييم|تقيم|'
                   r'IMDB|imdb|النوع|نوع\s+العرض|تصنيف|التصنيف|القصة|القصه|قصة|من\s+إنتاج|حالة|'
                   r'عدد|الجودة|جودة|مستوى|سنة|مدة|توقيت|بطولة|دولة|بلد|لغة|للمشاهده|رابط|'
                   r'تفاصيل|مشاهدة)', re.I)
LATIN = re.compile(r"[A-Za-z][A-Za-z0-9'’&:.,!?()\-–:\s]*[A-Za-z0-9)!?.’']")
AD = re.compile(r'(?i)(Premium Subscript|قناة للبيع|تنضموا|الكرتون والأنميشن وجهتك|'
                r'مكتبة ضخمة ومتجددة|تفاعلكم يشجع|سيتم اضافة|سيتم تنزيل|تم رفع المسلسل|'
                r'تم تنزيل الحلقة|الفيلم المنتضر|الفيلم المطلوب|تفاعل على المنشور|فضلا و ليس امرا)')

GMAP = {
    'اكشن': 'أكشن', 'أكشن': 'أكشن', 'حركة': 'أكشن', 'action': 'أكشن',
    'دراما': 'دراما', 'drama': 'دراما',
    'مغامرة': 'مغامرة', 'مغامرات': 'مغامرة', 'adventure': 'مغامرة', 'adventures': 'مغامرة',
    'اثارة': 'إثارة', 'إثارة': 'إثارة', 'اثاره': 'إثارة', 'إثاره': 'إثارة',
    'thriller': 'إثارة', 'suspense': 'إثارة',
    'جريمة': 'جريمة', 'crime': 'جريمة', 'بوليسي': 'جريمة',
    'غموض': 'غموض', 'mystery': 'غموض',
    'رعب': 'رعب', 'horror': 'رعب',
    'خيال علمي': 'خيال علمي', 'خيال_علمي': 'خيال علمي', 'sci-fi': 'خيال علمي',
    'sci fi': 'خيال علمي', 'science fiction': 'خيال علمي', 'خيال': 'خيال علمي',
    'فانتازيا': 'فانتازيا', 'فانتازي': 'فانتازيا', 'fantasy': 'فانتازيا',
    'كوميدي': 'كوميديا', 'كوميديا': 'كوميديا', 'comedy': 'كوميديا',
    'رومانسي': 'رومانسي', 'رومانسية': 'رومانسي', 'romance': 'رومانسي', 'romantic': 'رومانسي',
    'أنيميشن': 'أنيميشن', 'انيميشن': 'أنيميشن', 'انميشن': 'أنيميشن', 'animation': 'أنيميشن',
    'عائلي': 'عائلي', 'family': 'عائلي',
    'وثائقي': 'وثائقي', 'documentary': 'وثائقي',
    'حربي': 'حربي', 'war': 'حربي', 'حرب': 'حربي',
    'موسيقي': 'موسيقي', 'music': 'موسيقي', 'musical': 'موسيقي',
    'رياضي': 'رياضي', 'sport': 'رياضي', 'sports': 'رياضي',
    'ابطال خارقين': 'أبطال خارقين', 'أبطال خارقين': 'أبطال خارقين', 'superhero': 'أبطال خارقين',
    'مصاص دماء': 'مصاصو دماء', 'vampire': 'مصاصو دماء', 'vampires': 'مصاصو دماء',
    'غربي': 'غربي', 'western': 'غربي',
    'تاريخي': 'تاريخي', 'history': 'تاريخي', 'historical': 'تاريخي',
    'انمي': 'أنمي', 'أنمي': 'أنمي', 'anime': 'أنمي',
    'خوارق': 'خوارق', 'supernatural': 'خوارق',
}


def se(s):
    s = EMOJI.sub(' ', s)
    s = re.sub(r'^[\s\-|•·:،,➡⬅_]+', '', s)
    s = re.sub(r'[\s\-|•·:،,_]+$', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def norm_genre(g):
    g = se(g).replace('#', '').replace('_', ' ').strip().lower()
    g = re.sub(r'\s+', ' ', g)
    if not g or len(g) > 30 or re.search(r'\d', g):
        return None
    if re.search(r'مسلسل|فيلم|اجنبي|أجنبي|عرض|قصة|القصه|تقيم|تقييم|مشاهده|مشاهدة', g):
        return None
    return GMAP.get(g)


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode('utf-8', 'replace')


def clean_text(raw):
    t = re.sub(r'<tg-emoji[^>]*>.*?</tg-emoji>',
               lambda m: re.sub(r'<[^>]+>', '', m.group(0)), raw, flags=re.S)
    t = re.sub(r'<br\s*/?>', '\n', t)
    t = re.sub(r'</?blockquote>', '\n', t)
    links = re.findall(r'href="([^"]+)"', t)
    t = re.sub(r'<[^>]+>', '', t)
    t = html.unescape(t).replace('\u200f', '').replace('\u200e', '')
    lines = [re.sub(r'[ \t]+', ' ', l).strip() for l in t.split('\n')]
    return '\n'.join(l for l in lines if l), links


def parse(post):
    pid = post['id']
    text, links = clean_text(post['text'])
    raw = text
    urls = []
    for u in links + LINKRE.findall(raw):
        u = u.strip().rstrip('.,')
        if u not in urls:
            urls.append(u)
    post_url = f'https://t.me/{CHANNEL}/{pid}'
    watch = next((u for u in urls if CHANNEL not in u), None) or (urls[-1] if urls else None) or post_url

    body = [l for l in raw.split('\n') if se(l) and not re.fullmatch(r'\s*https?://\S+', l)]

    rating = None
    for pat in (r'(?:التقييم|تقييم|تقيم)\s*:?\s*([0-9]+(?:[.,][0-9]+)?)\s*/\s*10',
                r'(?:التقييم|تقييم|تقيم)\s*:?\s*([0-9]+(?:[.,][0-9]+)?)',
                r'imdb\s*:?\s*([0-9]+(?:[.,][0-9]+)?)\s*/\s*10',
                r'imdb\s*:?\s*([0-9]+(?:[.,][0-9]+)?)',
                r'([0-9]+(?:[.,][0-9]+)?)\s*/\s*10'):
        m = re.search(pat, raw, re.I)
        if m:
            v = m.group(1).replace(',', '.')
            try:
                f = float(v)
            except ValueError:
                continue
            if 0 < f <= 10:
                rating = v
                break

    year = None
    title = None
    cands = []
    m = re.search(r'(?:^|\n)\s*(?:[^\w\n]{0,6})?(?:الاسم|اسم\s+(?:الفيلم|المسلسل|العمل|الانمي|الأنمي)|'
                  r'مسلسل|فيلم|سلسلة\s+افلام|سلسلة\s+أفلام)\s*:\s*([^\n]+)', raw)
    if m:
        cands.append(m.group(1))
    cands += body[:4]
    for c in cands:
        s = se(c)
        if not s:
            continue
        s = re.sub(r'^(?:الاسم|اسم\s+(?:الفيلم|المسلسل|العمل)|مسلسل|فيلم|سلسلة\s+افلام|'
                   r'سلسلة\s+أفلام)\s*:?\s*', '', s).strip()
        if LABEL.match(s) and len(s) < 40:
            continue
        my = re.search(r'\((\d{4})(?:\s*[-–]\s*(\d{4}))?(?:\s*[-–]\s*(\d{4}))?\)', s)
        if my:
            ys = [g for g in my.groups() if g]
            year = ys[0] if len(ys) == 1 else f'{ys[0]}–{ys[-1]}'
            s = s.replace(my.group(0), ' ')
        else:
            my = re.search(r'\b(19\d{2}|20\d{2})\b', s)
            if my:
                year = year or my.group(1)
                s = s[:my.start()] + ' ' + s[my.end():]
        runs = [x.strip() for x in LATIN.findall(s)]
        runs = [x for x in runs if len(x) >= 3 and not re.fullmatch(
            r'(?i)(imdb|web|dl|hd|1080p|720p|bluray)', x)]
        t = re.sub(r'\s+', ' ', max(runs, key=len)).strip(' -–:,.|') if runs else \
            re.sub(r'\s+', ' ', s).strip(' -–:,.|')
        if len(t) >= 2 and not LABEL.match(t):
            title = t
            break
    if not year:
        m = re.search(r'(?:سنة\s*(?:الانتاج|الإنتاج|الإصدار|العرض)?)\s*:\s*(\d{4})', raw)
        if m:
            year = m.group(1)

    genres = []
    for m in re.finditer(r'(?:النوع|نوع\s+العرض|نوع\s+الفيلم|تصنيف\s+الفيلم|تصنيفه|التصنيف|Genre)'
                         r'\s*:?\s*([^\n]+)', raw, re.I):
        for part in re.split(r'[-–,،/|•]|\s+و\s+', se(m.group(1))):
            g = norm_genre(part)
            if g and g not in genres:
                genres.append(g)
    if not genres:
        idx = None
        for i, l in enumerate(body):
            if re.match(r'^\s*(?:[^\w\n]{0,6})?(?:القصة|القصه|قصة\s+العرض|قصة\s+الفيلم|'
                        r'قصة\s+المسلسل)', se(l)):
                idx = i
                break
        scan = body[max(0, (idx if idx is not None else len(body)) - 6):
                    (idx if idx is not None else len(body))]
        for l in scan:
            s = se(l)
            if not s or len(s) > 40 or LABEL.match(s):
                continue
            parts = [p for p in re.split(r'[-–,،/|•]|\s+و\s+', s) if se(p)]
            got = [norm_genre(p) for p in parts]
            if got and all(got):
                for g in got:
                    if g not in genres:
                        genres.append(g)

    plot = None
    m = re.search(r'(?:^|\n)\s*(?:[^\w\n]{0,8})?(?:القصة|القصه|قصة\s+العرض|قصة\s+الفيلم|'
                  r'قصة\s+المسلسل)\s*:?\s*\n?(.+)', raw, re.S)
    if m:
        plot = m.group(1)
    if not plot:
        cands = [se(l) for l in body if len(se(l)) >= 40 and not LABEL.match(se(l))]
        if cands:
            plot = max(cands, key=len)
    if plot:
        plot = re.sub(r'\n+', ' ', plot)
        plot = re.split(r'(?:تفاصيل\s+العرض|🗂|🗄|📆|📸|🏁|⭐️\s*التقييم|https?://)', plot)[0]
        plot = se(plot).strip()
        if len(plot) < 25:
            plot = None

    kind = 'مسلسل' if re.search(r'مسلسل', raw[:300]) else (
        'فيلم' if re.search(r'فيلم', raw[:300]) else '')

    is_entry = bool(rating) or bool(genres) or bool(plot and len(plot) >= 80 and year)
    if AD.search(raw[:200]) and not (rating or genres):
        is_entry = False
    if not is_entry:
        first = [se(l) for l in raw.split('\n') if se(l)]
        title = first[0][:90] if first else f'منشور من القناة #{pid}'
        genres, rating, plot = [], None, None

    return {
        'id': pid, 't': title or '', 'y': year or '', 'r': rating or '',
        'g': genres, 'p': plot or '', 'w': watch, 'u': post_url, 'k': kind,
        'v': post.get('views', 0), 'img': False, 'e': is_entry,
        'd': (post.get('dt') or '')[:10], 'h': post.get('hash', ''),
    }


def page_posts(page_html):
    posts = []
    for chunk in re.split(r'(?=<div class="tgme_widget_message_wrap)', page_html)[1:]:
        m = re.search(r'data-post="%s/(\d+)"' % CHANNEL, chunk)
        if not m:
            continue
        pid = int(m.group(1))
        if 'tgme_widget_message_service' in chunk or 'service_message' in chunk:
            continue
        dt = re.search(r'<time datetime="([^"]+)"', chunk)
        txt = re.search(r'<div class="tgme_widget_message_text js-message_text" dir="auto">'
                        r'(.*?)</div>', chunk, re.S)
        photos = re.findall(r"class=\"tgme_widget_message_photo_wrap[^\"]*\"[^>]*"
                            r"background-image:url\('([^']+)'\)", chunk)
        views = re.search(r'tgme_widget_message_views">([^<]+)<', chunk)
        posts.append({
            'id': pid,
            'dt': dt.group(1) if dt else '',
            'text': txt.group(1) if txt else '',
            'photos': photos,
            'views': parse_views(views.group(1)) if views else 0,
            'hash': hashlib.sha1(((txt.group(1) if txt else '') + '|' + ''.join(photos))
                                 .encode('utf-8')).hexdigest()[:16],
        })
    return posts


def parse_views(v):
    v = v.replace('\u00a0', '').strip()
    mult = 1
    if v.endswith('K'):
        mult, v = 1000, v[:-1]
    elif v.endswith('M'):
        mult, v = 1000000, v[:-1]
    try:
        return int(float(v) * mult)
    except ValueError:
        return 0


def download_poster(url, path):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        blob = r.read()
    if len(blob) < 2000:
        raise ValueError('empty image')
    try:
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(blob)).convert('RGB')
        if im.width > 420:
            im = im.resize((420, int(im.height * 420 / im.width)), Image.LANCZOS)
        im.save(path, 'JPEG', quality=80, optimize=True, progressive=True)
    except ImportError:
        with open(path, 'wb') as f:
            f.write(blob)


def main():
    os.makedirs(POSTERS, exist_ok=True)
    existing = {}
    if os.path.exists(DATA):
        with open(DATA, encoding='utf-8') as f:
            for rec in json.load(f):
                existing[rec['id']] = rec
    known = set(existing)
    print(f'store: {len(known)} posts already imported')

    added, updated, seen = [], [], set()
    before, pages, quiet = None, 0, 0
    while pages < MAX_PAGES:
        url = BASE + (f'?before={before}' if before else '')
        try:
            page = fetch(url)
        except Exception as e:  # network hiccup: stop, keep what we have
            print(f'page {pages}: fetch failed ({e}); stopping')
            break
        posts = page_posts(page)
        if not posts:
            break
        pages += 1
        new_on_page = 0
        for post in posts:
            if post['id'] in seen:
                continue
            seen.add(post['id'])
            rec = parse(post)
            prev = existing.get(post['id'])
            if prev and prev.get('h') == rec['h']:
                continue
            new_on_page += 1
            rec['img'] = False
            if post['photos']:
                dest = os.path.join(POSTERS, f"{post['id']}.jpg")
                try:
                    download_poster(post['photos'][0], dest)
                    rec['img'] = True
                except Exception as e:
                    print(f"  poster {post['id']}: {e}")
            if prev:
                updated.append(rec)
            else:
                added.append(rec)
        print(f'page {pages}: {len(posts)} posts, {new_on_page} new/changed')
        if new_on_page == 0:
            quiet += 1
            if quiet >= STOP_AFTER_KNOWN_PAGES:
                print('reached posts already stored; stopping')
                break
        else:
            quiet = 0
        before = min(p['id'] for p in posts)
        time.sleep(0.8)

    records = dict(existing)
    for rec in added + updated:
        records[rec['id']] = rec
    out = [records[k] for k in sorted(records, reverse=True)]
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))

    log = []
    if os.path.exists(LOG):
        with open(LOG, encoding='utf-8') as f:
            log = json.load(f)
    stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    for rec in added + updated:
        log.append({'at': stamp, 'id': rec['id'], 'action': 'added' if rec not in updated else 'updated'})
    with open(LOG, 'w', encoding='utf-8') as f:
        json.dump(log[-5000:], f, ensure_ascii=False, indent=0)

    print(f'imported: {len(added)} new, {len(updated)} updated, store now {len(out)} posts')
    return 0


if __name__ == '__main__':
    sys.exit(main())
