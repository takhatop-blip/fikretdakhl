#!/usr/bin/env python3
"""تحديث الصفحة الرئيسية (index.html) بفيديوهات قناة فكرة دخل من خلاصة RSS.

الاستخدام:
    python3 gen.py [index.html] [rss.xml أو رابط الخلاصة]
"""
import html
import re
import sys
import urllib.error
import urllib.request

CHANNEL_ID = "UC09NcYA1wGX_7agon0m9b1A"
RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID

LABELS = {
    "home": "شغل من البيت",
    "maharat": "مهارات",
    "money": "فلوس وتسعير",
    "client": "أول عميل",
}
# ترتيب المطابقة مهم: أول قسم بيطابق هو اللي بيتحسب
RULES = [
    ("client", ["عميل"]),
    ("maharat", ["مهارة", "مهارات", "cv", "سيرة", "إكسل", "اكسل", "كورس", "تعلم"]),
    ("money", ["سعر", "تسعير", "فلوس", "غلطة", "غلطات", "تكلفة", "مصاريف", "ميزانية"]),
]
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
          "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

PLAY_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="#12B886">'
            '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm-1.6 6.4 5 3.6-5 3.6V8.4Z"/></svg>')
BADGE_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="#EFE3CE">'
             '<path d="M8 5v14l11-7z"/></svg>')
HERO_SVG = ('<svg viewBox="0 0 24 24" fill="#101727" aria-hidden="true">'
            '<path d="M8 5v14l11-7z"/></svg>')


_VERTICAL = {}


def is_vertical(vid):
    """الفيديوهات القصيرة (Shorts) ليها صورة رأسية oar2، الفيديوهات الطويلة لأ."""
    if vid in _VERTICAL:
        return _VERTICAL[vid]
    url = "https://i.ytimg.com/vi/%s/oar2.jpg" % vid
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            ok = r.status == 200
    except urllib.error.HTTPError as e:
        ok = e.code != 404
    except Exception:
        ok = True
    _VERTICAL[vid] = ok
    return ok


def category(title):
    low = title.lower()
    for key, words in RULES:
        for w in words:
            if w in low:
                return key
    return "home"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def entries(xml):
    out = []
    for block in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
        vid = re.search(r"<yt:videoId>(.*?)</yt:videoId>", block)
        title = re.search(r"<title>(.*?)</title>", block, re.S)
        pub = re.search(r"<published>(.*?)</published>", block)
        if not (vid and title and pub):
            continue
        out.append({
            "id": vid.group(1).strip(),
            "title": html.unescape(title.group(1)).strip(),
            "date": pub.group(1)[:10],
        })
    return out


def card(v):
    cat = category(v["title"])
    label = LABELS[cat]
    y, m, d = (int(x) for x in v["date"].split("-"))
    when = "%d %s" % (d, MONTHS[m - 1])
    url = "https://www.youtube.com/watch?v=" + v["id"]
    title = html.escape(v["title"], quote=True)
    vertical = is_vertical(v["id"])
    if vertical:
        thumb = ('<a class="vthumb" href="%s" target="_blank" rel="noopener" aria-label="%s">\n'
                 '            <img src="https://i.ytimg.com/vi/%s/oar2.jpg" alt="%s" loading="lazy" width="1080" height="1920"'
                 ' onerror="this.src=\'https://i.ytimg.com/vi/%s/hqdefault.jpg\'">\n') % (url, title, v["id"], title, v["id"])
    else:
        thumb = ('<a class="vthumb vthumb--h" href="%s" target="_blank" rel="noopener" aria-label="%s">\n'
                 '            <img class="vthumb-bg" src="https://i.ytimg.com/vi/%s/maxresdefault.jpg" alt="" aria-hidden="true" loading="lazy">\n'
                 '            <img class="vthumb-fg" src="https://i.ytimg.com/vi/%s/maxresdefault.jpg" alt="%s" loading="lazy" width="1280" height="720">\n') % (url, title, v["id"], v["id"], title)
    return (
        '<article class="vcard" data-cat="%s">\n'
        '          %s'
        '            <span class="vbadge">%s</span>\n'
        '            <span class="vplay">%s</span>\n'
        '          </a>\n'
        '          <div class="vbody">\n'
        '            <div class="vtop"><span class="vcat">%s</span><time datetime="%s">%s</time></div>\n'
        '            <h3 class="vtitle"><a href="%s" target="_blank" rel="noopener">%s</a></h3>\n'
        '          </div>\n'
        '        </article>'
    ) % (cat, thumb, BADGE_SVG, PLAY_SVG, label, v["date"], when, url, title)


def hero(v):
    url = "https://www.youtube.com/watch?v=" + v["id"]
    title = html.escape(v["title"], quote=True)
    vertical = is_vertical(v["id"])
    src = "oar2" if vertical else "maxresdefault"
    dims = 'width="1080" height="1920"' if vertical else 'width="1280" height="720"'
    return (
        '<a class="phone-screen" href="%s" target="_blank" rel="noopener" aria-label="شوف أحدث فكرة على يوتيوب: %s">\n'
        '            <img src="https://i.ytimg.com/vi/%s/%s.jpg" alt="%s" %s>\n'
        '            <span class="poster-cta">%sشوف الفيديو على يوتيوب</span>\n'
        '          </a>'
    ) % (url, title, v["id"], src, title, dims, HERO_SVG)


def replace_between(text, name, value):
    pattern = re.compile(r"(<!--%s:START-->)(.*?)(<!--%s:END-->)" % (name, name), re.S)
    if not pattern.search(text):
        raise SystemExit("marker not found: " + name)
    return pattern.sub(lambda m: m.group(1) + value + m.group(3), text)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    source = sys.argv[2] if len(sys.argv) > 2 else RSS_URL
    if source.endswith(".xml"):
        xml = open(source, encoding="utf-8").read()
    else:
        xml = fetch(source)
    vids = entries(xml)
    if not vids:
        raise SystemExit("no videos parsed; leaving file untouched")
    doc = open(path, encoding="utf-8").read()
    cards = "\n".join("        " + card(v) for v in vids)
    doc = replace_between(doc, "VIDEOS", "\n" + cards + "\n      ")
    doc = replace_between(doc, "COUNT", str(len(vids)))
    doc = replace_between(doc, "LATEST", "\n          " + hero(vids[0]) + "\n          ")
    open(path, "w", encoding="utf-8").write(doc)
    print("videos: %d, latest: %s" % (len(vids), vids[0]["id"]))


if __name__ == "__main__":
    main()
