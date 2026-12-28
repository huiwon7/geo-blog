"""search4050 연재 블로그 빌더 (연재 2종).

content/*.md            →  GEO 연재
  docs/posts/NN/        회차별 글           docs/about/   일러두기
content/classics/*.md   →  고전에서 찾은 호텔경영 혁신전략
  docs/classics/        연재 소개           docs/classics/NN/  회차별 글
  docs/classics/prologue/ · epilogue/ · appendix/
docs/index.html (두 연재 목록) · rss.xml · sitemap.xml · robots.txt · llms.txt

새 회차는 해당 폴더에 NN.md(front matter: no, title, summary)를 넣고 `python build.py`.
"""
import html, json, pathlib, re, shutil
import markdown
from markdown.extensions.toc import slugify_unicode

SITE_URL = "https://search4050.com/"
CUSTOM_DOMAIN = "search4050.com"   # GitHub Pages 커스텀 도메인 (docs/CNAME)
BRAND = "search4050"
SITE_TITLE = "생성형 엔진 최적화(GEO)와 호텔경영 연재"
SITE_DESC = "AI가 인용하는 콘텐츠를 만드는 생성형 엔진 최적화(GEO) 연재와, 네 권의 고전으로 호텔 경영의 의사결정을 다시 읽는 연재를 처음부터 차례로 읽는 블로그"
UPDATED = "2026-12-28"

ROOT = pathlib.Path(__file__).parent
SRC, OUT = ROOT / "content", ROOT / "docs"
esc = lambda s: html.escape(s, quote=True)

GEO = dict(
    key="geo", name="생성형 엔진 최적화(GEO) 연재", short="GEO 연재",
    sub="글로벌 학술·실증 데이터와 한국 디지털 마케팅 시장(네이버·구글·AI) 실무 통합본",
    author="송희", date="2026-12-24", date_ko="2026년 12월 24일", rss_day="Thu, 24 Dec 2026",
    src=SRC, url="", intro=("about/", "연재 소개", "일러두기와 2026년 12월 반영 요약"),
    section="GEO 마케팅", edition="2026 한국형 개정판",
    foot="본문의 수치는 각 글에 밝힌 1차 출처를 따릅니다. 기준 시점은 2026년 12월입니다.",
    path=lambda n: f"posts/{n:02d}/",
)
CLS = dict(
    key="classics", name="고전에서 찾은 호텔경영 혁신전략", short="호텔경영 고전",
    sub="사마천·손자·한비자·마르쿠스 아우렐리우스의 네 고전으로 가상의 500실 지역 리조트가 보낸 100일의 의사결정을 따라가는 연재",
    author="AI크리에이터", date="2026-12-28", date_ko="2026년 12월 28일", rss_day="Mon, 28 Dec 2026",
    src=SRC / "classics", url="classics/", intro=("classics/", "연재 소개", "고전에서 찾은 호텔경영 혁신전략"),
    section="호텔경영", edition="블로그 연재 완성 원고",
    foot="솔재리조트와 그 인물·사건·실적은 복합 시뮬레이션입니다. 고전의 한국어 풀이는 필자의 의역과 경영적 해석입니다.",
    path=lambda n: f"classics/{n:02d}/",
)
THEMES = [("人", "사람을 읽는다", 1, 3), ("勢", "판을 바꾼다", 4, 6),
          ("法", "시스템을 만든다", 7, 9), ("心", "나를 다스린다", 10, 12)]


# ---------- 원고 읽기 ----------
def read(path):
    raw = path.read_text(encoding="utf-8")
    _, fm, body = raw.split("---\n", 2)
    meta = dict(l.split(": ", 1) for l in fm.strip().splitlines())
    return meta, body


def fix_lists(md):
    """문단 바로 뒤에 붙은 목록 앞에 빈 줄을 넣는다(Python-Markdown은 빈 줄이 필요)."""
    out, prev = [], ""
    item = re.compile(r"^(\* |- |\d+\. )")
    for line in md.splitlines():
        if item.match(line) and prev.strip() and not item.match(prev) and not prev.startswith(" "):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def render(md):
    m = markdown.Markdown(
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify_unicode, "toc_depth": "2"}},
    )
    body = m.convert(fix_lists(md))
    body = re.sub(r"<table>", '<div class="scroll"><table>', body)
    body = body.replace("</table>", "</table></div>")
    toc = [(t["id"], t["name"]) for t in m.toc_tokens]
    return body, toc


def plain(htm):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", htm))).strip()


def minutes(htm):
    return max(1, round(len(plain(htm)) / 500))   # 한국어 약 500자/분


# ---------- 공통 틀 ----------
CSS = (ROOT / "assets" / "style.css")


def page(*, title, desc, path, root, body, ld, series=None, author=None, og_type="article"):
    url = SITE_URL + path
    full = f"{title} | {series['name'] if series else BRAND}" if title != SITE_TITLE else f"{SITE_TITLE} | {BRAND}"
    author = author or (series["author"] if series else "송희")
    if series:
        foot = f"<p><b>{esc(series['name'])}</b> · {esc(series['edition'])} · 글 {esc(series['author'])}</p><p>{esc(series['foot'])}</p>"
    else:
        foot = f"<p><b>{BRAND}</b> · {esc(GEO['name'])} 글 {GEO['author']} · {esc(CLS['name'])} 글 {CLS['author']}</p><p>각 글의 수치와 사례는 본문에 밝힌 출처와 기준 시점을 따릅니다.</p>"
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="{esc(author)}">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="{esc(BRAND)}" href="{SITE_URL}rss.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(BRAND)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@700;800&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="{root}assets/style.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<header class="top"><div class="bar">
  <a class="brand" href="{root}">{BRAND}</a>
  <nav><a href="{root}#geo">GEO 연재</a><a href="{root}classics/">호텔경영 고전</a><a href="{root}rss.xml">RSS</a></nav>
</div></header>
{body}
<footer class="foot"><div class="bar">
  {foot}
</div></footer>
</body>
</html>
"""


def person(name):
    return {"@type": "Person", "name": name}


def series_ld(s):
    return {"@type": "CreativeWorkSeries", "name": s["name"], "url": SITE_URL + s["url"]}


# ---------- 연재 읽기 ----------
def load(s):
    items = []
    for p in sorted(s["src"].glob("[0-9][0-9].md")):
        meta, md = read(p)
        n = int(meta["no"])
        items.append(dict(meta, no=n, kind=None, path=s["path"](n), label=f"{n}회"))
    if s is CLS:
        def extra(name):
            meta, md = read(s["src"] / f"{name}.md")
            return dict(meta, no=None, path=f"classics/{name}/", label=meta["kind"])
        items = [extra("prologue")] + items + [extra("epilogue"), extra("appendix")]
    for q in items:
        _, md = read(s["src"] / (f"{q['no']:02d}.md" if q["no"] else q["path"].split("/")[1] + ".md"))
        q["body"], q["toc"] = render(md)
        q["min"] = minutes(q["body"])
    return items


def theme_of(n):
    return next((t for t in THEMES if t[2] <= n <= t[3]), None)


# ---------- 회차 페이지 ----------
def write_posts(s, items):
    eps = [q for q in items if q["no"]]
    total = len(eps)
    for i, q in enumerate(items):
        prev = items[i - 1] if i else None
        nxt = items[i + 1] if i + 1 < len(items) else None
        root = "../../"
        side = "".join(
            f'<li{" aria-current=\"page\" class=\"on\"" if r is q else ""}>'
            f'<a href="{root}{r["path"]}"><span class="n">{esc(r["label"])}</span>{esc(r["title"])}</a></li>'
            for r in items)
        toc = "".join(f'<li><a href="#{esc(a)}">{esc(t)}</a></li>' for a, t in q["toc"])
        ipath, ismall, ititle = s["intro"]
        pn = ""
        if prev:
            pn += f'<a class="pn prev" href="{root}{prev["path"]}"><small>이전 글 · {esc(prev["label"])}</small><b>{esc(prev["title"])}</b></a>'
        else:
            pn += f'<a class="pn prev" href="{root}{ipath}"><small>{ismall}</small><b>{esc(ititle)}</b></a>'
        if nxt:
            pn += f'<a class="pn next" href="{root}{nxt["path"]}"><small>다음 글 · {esc(nxt["label"])}</small><b>{esc(nxt["title"])}</b></a>'
        else:
            pn += f'<a class="pn next" href="{root}{s["url"]}"><small>연재 완결</small><b>전체 목록으로 돌아가기</b></a>'
        if q["no"]:
            th = theme_of(q["no"]) if s is CLS else None
            kicker = f'연재 {q["no"]}회 / 전 {total}회' + (f' · {th[0]} {th[1]}' if th else "")
            steps = "".join(f'<i class="{"on" if r["no"] <= q["no"] else ""}"></i>' for r in eps)
            steps = f'<div class="steps" style="--n:{total}" aria-hidden="true">{steps}</div>'
            headline = f'[연재 {q["no"]}회] {q["title"]}'
        else:
            kicker, steps = f'{s["name"]} · {q["kind"]}', ""
            headline = f'[{q["kind"]}] {q["title"]}'
        log = f' · {esc(q["log"])}' if q.get("log") else ""
        body = f"""
<div class="post bar">
  <aside class="side"><p class="side-h">{esc(s["short"])} 목록</p><ol>{side}</ol></aside>
  <main>
    <article>
      <header class="ph">
        <p class="kicker">{esc(kicker)}</p>
        {steps}
        <h1>{esc(q["title"])}</h1>
        <p class="lead">{esc(q["summary"])}</p>
        <p class="meta">{esc(s["author"])} · <time datetime="{s["date"]}">{s["date_ko"]}</time> · 약 {q["min"]}분{log}</p>
      </header>
      {f'<nav class="toc" aria-label="이 글의 목차"><p>이 글의 목차</p><ul>{toc}</ul></nav>' if toc else ''}
      <div class="prose">{q["body"]}</div>
    </article>
    <nav class="pager" aria-label="이전·다음 글">{pn}</nav>
  </main>
</div>"""
        crumbs = [{"@type": "ListItem", "position": 1, "name": BRAND, "item": SITE_URL}]
        crumbs.append({"@type": "ListItem", "position": 2, "name": s["name"], "item": SITE_URL + s["url"]})
        crumbs.append({"@type": "ListItem", "position": 3, "name": q["label"], "item": SITE_URL + q["path"]})
        post = {
            "@context": "https://schema.org", "@type": "BlogPosting",
            "headline": headline, "description": q["summary"],
            "datePublished": s["date"], "dateModified": s["date"], "inLanguage": "ko-KR",
            "author": person(s["author"]), "url": SITE_URL + q["path"],
            "mainEntityOfPage": SITE_URL + q["path"], "isPartOf": series_ld(s),
            "articleSection": s["section"], "wordCount": len(plain(q["body"])),
        }
        if q["no"]:
            post["position"] = q["no"]
        out = OUT / q["path"]; out.mkdir(parents=True)
        (out / "index.html").write_text(
            page(title=headline, desc=q["summary"], path=q["path"], root=root, body=body, series=s,
                 ld=[post, {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs}]),
            encoding="utf-8")


def rows(items, root=""):
    out = []
    for q in items:
        ep = f'{q["no"]}<small>회</small>' if q["no"] else f'<em>{esc(q["kind"])}</em>'
        out.append(f"""<li><a href="{root}{q["path"]}">
  <span class="ep">{ep}</span>
  <span class="tx"><b>{esc(q["title"])}</b><span>{esc(q["summary"])}</span><small>약 {q["min"]}분</small></span>
</a></li>""")
    return "".join(out)


# ---------- 빌드 ----------
def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    shutil.copy(CSS, OUT / "assets" / "style.css")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "CNAME").write_text(CUSTOM_DOMAIN + "\n", encoding="utf-8")

    geo, cls = load(GEO), load(CLS)
    geo_eps, cls_eps = geo, [q for q in cls if q["no"]]
    write_posts(GEO, geo)
    write_posts(CLS, cls)

    # GEO 일러두기
    meta, md = read(SRC / "about.md")
    abody, _ = render(md)
    about_summary = meta["summary"]
    body = f"""
<main class="bar narrow">
  <article>
    <header class="ph"><p class="kicker">{esc(GEO["name"])} · 연재 소개</p><h1>일러두기</h1>
    <p class="lead">{esc(about_summary)}</p>
    <p class="meta">{GEO["author"]} · <time datetime="{GEO["date"]}">{GEO["date_ko"]}</time></p></header>
    <div class="prose">{abody}</div>
  </article>
  <nav class="pager"><a class="pn next" href="../{geo[0]["path"]}"><small>첫 글 · 1회</small><b>{esc(geo[0]["title"])}</b></a></nav>
</main>"""
    (OUT / "about").mkdir()
    (OUT / "about" / "index.html").write_text(
        page(title="일러두기", desc=about_summary, path="about/", root="../", body=body, series=GEO,
             ld={"@context": "https://schema.org", "@type": "WebPage", "name": "일러두기",
                 "description": about_summary, "inLanguage": "ko-KR", "author": person(GEO["author"]),
                 "isPartOf": series_ld(GEO)}), encoding="utf-8")

    # 고전 연재 소개 페이지
    nmeta, nmd = read(CLS["src"] / "_series.md")
    note, _ = render(nmd)
    pro, epi, app = cls[0], cls[-2], cls[-1]
    groups = "".join(
        f'<h3 class="grp"><span>{t}</span>{esc(name)} <small>{a}~{b}회</small></h3>'
        f'<ol class="list">{rows([q for q in cls_eps if a <= q["no"] <= b], "../")}</ol>'
        for t, name, a, b in THEMES)
    cmin = sum(q["min"] for q in cls)
    body = f"""
<section class="hero"><div class="bar hero-in">
  <div class="hero-tx">
    <p class="kicker">블로그 연재 · 전 {len(cls_eps)}회 · 프롤로그·에필로그·부록 포함</p>
    <h1>{esc(CLS["name"])}</h1>
    <p class="lead"><b>인·세·법·심(人·勢·法·心)</b> — 사람을 읽고, 판을 바꾸고, 시스템을 만들고, 나를 다스린다. {esc(CLS["sub"])}입니다.</p>
    <p class="cta"><a class="btn" href="prologue/">프롤로그부터 읽기</a><a class="lnk" href="01/">1회로 바로 가기</a></p>
    <p class="meta">글 {CLS["author"]} · {CLS["date_ko"]} · 전체 약 {cmin}분</p>
  </div>
  <aside class="fig note"><p class="fig-h">독자께</p><div>{note}</div></aside>
</div></section>
<main class="bar" id="list">
  <h2 class="sec">연재 목록</h2>
  <ol class="list">{rows([pro], "../")}</ol>
  {groups}
  <h3 class="grp"><span>+</span>맺으며</h3>
  <ol class="list">{rows([epi, app], "../")}</ol>
</main>"""
    (OUT / "classics").mkdir(exist_ok=True)
    (OUT / "classics" / "index.html").write_text(
        page(title=CLS["name"], desc=CLS["sub"], path="classics/", root="../", body=body, series=CLS,
             og_type="website",
             ld={"@context": "https://schema.org", "@type": "CreativeWorkSeries", "name": CLS["name"],
                 "description": CLS["sub"], "url": SITE_URL + "classics/", "inLanguage": "ko-KR",
                 "author": person(CLS["author"]),
                 "hasPart": [{"@type": "BlogPosting", "headline": q["title"], "url": SITE_URL + q["path"],
                              **({"position": q["no"]} if q["no"] else {})} for q in cls]}),
        encoding="utf-8")

    # 홈
    gmin = sum(q["min"] for q in geo)
    body = f"""
<section class="hero"><div class="bar hero-in">
  <div class="hero-tx">
    <p class="kicker">{BRAND} · 블로그 연재 2편</p>
    <h1>처음부터 차례로 읽는 연재</h1>
    <p class="lead">AI가 인용하는 콘텐츠를 만드는 방법과, 네 권의 고전으로 다시 읽는 호텔 경영의 의사결정. 한 회씩 이어 읽도록 쓴 두 연재를 모았습니다.</p>
    <p class="cta"><a class="btn" href="classics/prologue/">새 연재 프롤로그 읽기</a><a class="lnk" href="{geo[0]["path"]}">GEO 연재 1회</a></p>
  </div>
  <div class="cards">
    <a class="card" href="classics/"><small>새 연재 · 전 {len(cls_eps)}회 · {CLS["date_ko"]}</small><b>{esc(CLS["name"])}</b><span>{esc(CLS["sub"])}</span></a>
    <a class="card alt" href="#geo"><small>연재 · 전 {len(geo_eps)}회 · {GEO["edition"]}</small><b>{esc(GEO["name"])}</b><span>{esc(GEO["sub"])}. 프린스턴 GEO 논문부터 네이버 AI 브리핑·ADVoost까지.</span></a>
  </div>
</div></section>
<main class="bar">
  <section id="classics">
    <h2 class="sec">{esc(CLS["name"])}</h2>
    <p class="meta">글 {CLS["author"]} · 전 {len(cls_eps)}회 · 전체 약 {cmin}분 · <a href="classics/">연재 소개</a></p>
    <ol class="list">{rows(cls)}</ol>
  </section>
  <section id="geo">
    <h2 class="sec">{esc(GEO["name"])}</h2>
    <p class="meta">글 {GEO["author"]} · 전 {len(geo_eps)}회 · 전체 약 {gmin}분 · <a href="about/">일러두기</a></p>
    <ol class="list">{rows(geo)}</ol>
  </section>
</main>"""
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": BRAND,
          "description": SITE_DESC, "url": SITE_URL, "inLanguage": "ko-KR",
          "blogPost": [{"@type": "BlogPosting", "headline": q["title"], "url": SITE_URL + q["path"],
                        "author": person(s["author"]), "datePublished": s["date"],
                        "isPartOf": series_ld(s), **({"position": q["no"]} if q["no"] else {})}
                       for s, items in ((CLS, cls), (GEO, geo)) for q in items]}
    (OUT / "index.html").write_text(
        page(title=SITE_TITLE, desc=SITE_DESC, path="", root="", body=body, ld=ld, og_type="website"),
        encoding="utf-8")

    # RSS (본문 전체 포함 — 네이버 Yeti 수집 안정화, GEO 2회 참조)
    def item(s, q, k):
        t = f'[연재 {q["no"]}회] {q["title"]}' if q["no"] else f'[{q["kind"]}] {q["title"]}'
        return f"""
<item><title>{esc(f'{s["short"]} · {t}')}</title><link>{SITE_URL}{q["path"]}</link>
<guid isPermaLink="true">{SITE_URL}{q["path"]}</guid><pubDate>{s["rss_day"]} 09:{k:02d}:00 +0900</pubDate>
<description>{esc(q["summary"])}</description><content:encoded><![CDATA[{q["body"]}]]></content:encoded></item>"""
    items = "".join(item(CLS, q, k) for k, q in reversed(list(enumerate(cls, 1))))
    items += "".join(item(GEO, q, q["no"]) for q in reversed(geo))
    (OUT / "rss.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<title>{esc(BRAND)} — {esc(SITE_TITLE)}</title><link>{SITE_URL}</link><description>{esc(SITE_DESC)}</description><language>ko-KR</language>{items}
</channel></rss>
""", encoding="utf-8")

    urls = [("", UPDATED), ("about/", GEO["date"]), ("classics/", CLS["date"])]
    urls += [(q["path"], GEO["date"]) for q in geo] + [(q["path"], CLS["date"]) for q in cls]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{SITE_URL}{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls)
        + "</urlset>\n", encoding="utf-8")

    # robots.txt — 검색·인용용 봇 명시 허용 (GEO 2회·10회 체크리스트)
    bots = ["Googlebot", "Yeti", "OAI-SearchBot", "ChatGPT-User", "GPTBot", "PerplexityBot",
            "ClaudeBot", "Claude-SearchBot", "Google-Extended", "Bingbot"]
    (OUT / "robots.txt").write_text(
        "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
        + f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n", encoding="utf-8")

    def llm(q):
        lab = f'{q["no"]}회' if q["no"] else q["kind"]
        return f'- [{lab} {q["title"]}]({SITE_URL}{q["path"]}): {q["summary"]}\n'
    (OUT / "llms.txt").write_text(
        f"# {BRAND}\n\n> {SITE_DESC}.\n\n"
        f"## {GEO['name']}\n\n{GEO['sub']}. 글 {GEO['author']}, {GEO['date_ko']} 개정판.\n\n"
        + "".join(llm(q) for q in geo)
        + f"- [일러두기]({SITE_URL}about/): {about_summary}\n"
        + f"\n## {CLS['name']}\n\n{CLS['sub']}. 글 {CLS['author']}, {CLS['date_ko']}. "
          "솔재리조트와 인물·사건·실적은 복합 시뮬레이션이다.\n\n"
        + f"- [연재 소개]({SITE_URL}classics/): {CLS['sub']}\n"
        + "".join(llm(q) for q in cls), encoding="utf-8")

    print(f"built GEO {len(geo)} + classics {len(cls)} pages → {OUT}")


if __name__ == "__main__":
    build()
