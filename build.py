"""GEO 연재 블로그 빌더.

content/*.md  →  docs/ (GitHub Pages 배포 폴더)
  docs/index.html            연재 목록
  docs/posts/NN/index.html   회차별 글
  docs/about/index.html      일러두기
  docs/rss.xml · sitemap.xml · robots.txt · llms.txt

새 회차는 content/11.md 처럼 front matter(no, title, summary)를 붙여 넣고 `python build.py`.
"""
import html, json, pathlib, re, shutil
import markdown
from markdown.extensions.toc import slugify_unicode

SITE_URL = "https://search4050.com/"
CUSTOM_DOMAIN = "search4050.com"   # GitHub Pages 커스텀 도메인 (docs/CNAME)
SITE_NAME = "생성형 엔진 최적화(GEO) 연재"
SITE_SUB = "글로벌 학술·실증 데이터와 한국 디지털 마케팅 시장(네이버·구글·AI) 실무 통합본"
AUTHOR = "송희"
DATE = "2026-12-24"          # 2026 한국형 개정판 발행일
DATE_KO = "2026년 12월 24일"

ROOT = pathlib.Path(__file__).parent
SRC, OUT = ROOT / "content", ROOT / "docs"
esc = lambda s: html.escape(s, quote=True)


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


def page(*, title, desc, path, root, body, ld, og_type="article"):
    url = SITE_URL + path
    full = title if title == SITE_NAME else f"{title} | {SITE_NAME}"
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="{AUTHOR}">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE_NAME)}" href="{SITE_URL}rss.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(SITE_NAME)}">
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
  <a class="brand" href="{root}">{esc(SITE_NAME)}</a>
  <nav><a href="{root}#series">연재 목록</a><a href="{root}about/">일러두기</a><a href="{root}rss.xml">RSS</a></nav>
</div></header>
{body}
<footer class="foot"><div class="bar">
  <p><b>{esc(SITE_NAME)}</b> · 2026 한국형 개정판 · 글 {AUTHOR}</p>
  <p>본문의 수치는 각 글에 밝힌 1차 출처를 따릅니다. 기준 시점은 2026년 12월입니다.</p>
</div></footer>
</body>
</html>
"""


def person():
    return {"@type": "Person", "name": AUTHOR}


# ---------- 빌드 ----------
def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    shutil.copy(CSS, OUT / "assets" / "style.css")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "CNAME").write_text(CUSTOM_DOMAIN + "\n", encoding="utf-8")

    posts = []
    for p in sorted(SRC.glob("[0-9][0-9].md")):
        meta, md = read(p)
        n = int(meta["no"])
        body, toc = render(md)
        posts.append(dict(no=n, title=meta["title"], summary=meta["summary"],
                          body=body, toc=toc, min=minutes(body), path=f"posts/{n:02d}/"))
    total = len(posts)
    series = {"@type": "CreativeWorkSeries", "name": SITE_NAME, "url": SITE_URL}

    # 회차 페이지
    for i, q in enumerate(posts):
        prev = posts[i - 1] if i else None
        nxt = posts[i + 1] if i + 1 < total else None
        root = "../../"
        side = "".join(
            f'<li{" aria-current=\"page\" class=\"on\"" if r is q else ""}>'
            f'<a href="{root}{r["path"]}"><span class="n">{r["no"]}회</span>{esc(r["title"])}</a></li>'
            for r in posts)
        steps = "".join(f'<i class="{"on" if r["no"] <= q["no"] else ""}"></i>' for r in posts)
        toc = "".join(f'<li><a href="#{esc(a)}">{esc(t)}</a></li>' for a, t in q["toc"])
        pn = ""
        if prev:
            pn += f'<a class="pn prev" href="{root}{prev["path"]}"><small>이전 글 · {prev["no"]}회</small><b>{esc(prev["title"])}</b></a>'
        else:
            pn += f'<a class="pn prev" href="{root}about/"><small>연재 소개</small><b>일러두기와 2026년 12월 반영 요약</b></a>'
        if nxt:
            pn += f'<a class="pn next" href="{root}{nxt["path"]}"><small>다음 글 · {nxt["no"]}회</small><b>{esc(nxt["title"])}</b></a>'
        else:
            pn += f'<a class="pn next" href="{root}"><small>연재 완결</small><b>전체 목록으로 돌아가기</b></a>'
        body = f"""
<div class="post bar">
  <aside class="side"><p class="side-h">연재 목록</p><ol>{side}</ol></aside>
  <main>
    <article>
      <header class="ph">
        <p class="kicker">연재 {q["no"]}회 / 전 {total}회</p>
        <div class="steps" aria-hidden="true">{steps}</div>
        <h1>{esc(q["title"])}</h1>
        <p class="lead">{esc(q["summary"])}</p>
        <p class="meta">{AUTHOR} · <time datetime="{DATE}">{DATE_KO}</time> · 약 {q["min"]}분</p>
      </header>
      {f'<nav class="toc" aria-label="이 글의 목차"><p>이 글의 목차</p><ul>{toc}</ul></nav>' if toc else ''}
      <div class="prose">{q["body"]}</div>
    </article>
    <nav class="pager" aria-label="이전·다음 글">{pn}</nav>
  </main>
</div>"""
        ld = [{
            "@context": "https://schema.org", "@type": "BlogPosting",
            "headline": f'[연재 {q["no"]}회] {q["title"]}', "description": q["summary"],
            "datePublished": DATE, "dateModified": DATE, "inLanguage": "ko-KR",
            "author": person(), "url": SITE_URL + q["path"],
            "mainEntityOfPage": SITE_URL + q["path"],
            "isPartOf": series, "position": q["no"],
            "articleSection": "GEO 마케팅", "wordCount": len(plain(q["body"])),
        }, {
            "@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL},
                {"@type": "ListItem", "position": 2, "name": f'{q["no"]}회', "item": SITE_URL + q["path"]}],
        }]
        out = OUT / q["path"]; out.mkdir(parents=True)
        (out / "index.html").write_text(
            page(title=f'[연재 {q["no"]}회] {q["title"]}', desc=q["summary"], path=q["path"],
                 root=root, body=body, ld=ld), encoding="utf-8")

    # 일러두기
    meta, md = read(SRC / "about.md")
    abody, _ = render(md)
    body = f"""
<main class="bar narrow">
  <article>
    <header class="ph"><p class="kicker">연재 소개</p><h1>일러두기</h1>
    <p class="lead">{esc(meta["summary"])}</p>
    <p class="meta">{AUTHOR} · <time datetime="{DATE}">{DATE_KO}</time></p></header>
    <div class="prose">{abody}</div>
  </article>
  <nav class="pager"><a class="pn next" href="../{posts[0]["path"]}"><small>첫 글 · 1회</small><b>{esc(posts[0]["title"])}</b></a></nav>
</main>"""
    (OUT / "about").mkdir()
    (OUT / "about" / "index.html").write_text(
        page(title="일러두기", desc=meta["summary"], path="about/", root="../", body=body,
             ld={"@context": "https://schema.org", "@type": "WebPage", "name": "일러두기",
                 "description": meta["summary"], "inLanguage": "ko-KR", "author": person(),
                 "isPartOf": series}), encoding="utf-8")

    # 목록(홈)
    rows = "".join(f"""<li><a href="{q["path"]}">
  <span class="ep">{q["no"]}<small>회</small></span>
  <span class="tx"><b>{esc(q["title"])}</b><span>{esc(q["summary"])}</span><small>약 {q["min"]}분</small></span>
</a></li>""" for q in posts)
    allmin = sum(q["min"] for q in posts)
    body = f"""
<section class="hero"><div class="bar hero-in">
  <div class="hero-tx">
    <p class="kicker">블로그 연재 · 2026 한국형 개정판 · 전 {total}회</p>
    <h1>AI가 인용하는 콘텐츠는 어떻게 만들어지는가</h1>
    <p class="lead">{esc(SITE_SUB)}. 프린스턴 GEO 논문부터 네이버 AI 브리핑·ADVoost까지, 2026년 12월 기준으로 처음부터 차례로 읽는 생성형 엔진 최적화(GEO) 연재입니다.</p>
    <p class="cta"><a class="btn" href="{posts[0]["path"]}">1회부터 읽기</a><a class="lnk" href="about/">일러두기</a></p>
    <p class="meta">글 {AUTHOR} · {DATE_KO} · 전체 약 {allmin}분</p>
  </div>
  <figure class="fig" aria-label="AI 요약 노출 여부에 따른 웹 링크 클릭률">
    <p class="fig-h">AI 요약이 뜨면 웹 링크 클릭이 절반 가까이 줄어든다</p>
    <div class="cmp">
      <div class="col"><div class="pillar" style="--h:100%"><span>15%</span></div><p>AI 요약 없음</p></div>
      <div class="col hot"><div class="pillar" style="--h:53.3%"><span>8%</span></div><p>AI 요약 노출</p></div>
    </div>
    <figcaption>구글 검색의 전통적 웹 링크 클릭률. AI 요약 안의 출처 링크 클릭률은 약 1%. 출처: Pew Research Center, 2025.07.22 (미국 성인 900명, 검색 68,879건)</figcaption>
  </figure>
</div></section>
<main class="bar" id="series">
  <h2 class="sec">연재 목록</h2>
  <ol class="list">{rows}</ol>
</main>"""
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": SITE_NAME,
          "description": SITE_SUB, "url": SITE_URL, "inLanguage": "ko-KR", "author": person(),
          "blogPost": [{"@type": "BlogPosting", "headline": q["title"], "url": SITE_URL + q["path"],
                        "position": q["no"], "datePublished": DATE} for q in posts]}
    (OUT / "index.html").write_text(
        page(title=SITE_NAME, desc=SITE_SUB, path="", root="", body=body, ld=ld, og_type="website"),
        encoding="utf-8")

    # RSS (본문 전체 포함 — 네이버 Yeti 수집 안정화, 2회 참조)
    items = "".join(f"""
<item><title>{esc(f'[연재 {q["no"]}회] {q["title"]}')}</title><link>{SITE_URL}{q["path"]}</link>
<guid isPermaLink="true">{SITE_URL}{q["path"]}</guid><pubDate>Thu, 24 Dec 2026 09:{q["no"]:02d}:00 +0900</pubDate>
<description>{esc(q["summary"])}</description><content:encoded><![CDATA[{q["body"]}]]></content:encoded></item>""" for q in reversed(posts))
    (OUT / "rss.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<title>{esc(SITE_NAME)}</title><link>{SITE_URL}</link><description>{esc(SITE_SUB)}</description><language>ko-KR</language>{items}
</channel></rss>
""", encoding="utf-8")

    urls = [""] + ["about/"] + [q["path"] for q in posts]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{SITE_URL}{u}</loc><lastmod>{DATE}</lastmod></url>\n" for u in urls)
        + "</urlset>\n", encoding="utf-8")

    # robots.txt — 검색·인용용 봇 명시 허용 (2회·10회 체크리스트)
    bots = ["Googlebot", "Yeti", "OAI-SearchBot", "ChatGPT-User", "GPTBot", "PerplexityBot",
            "ClaudeBot", "Claude-SearchBot", "Google-Extended", "Bingbot"]
    (OUT / "robots.txt").write_text(
        "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
        + f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n", encoding="utf-8")

    (OUT / "llms.txt").write_text(
        f"# {SITE_NAME}\n\n> {SITE_SUB}. 글 {AUTHOR}, {DATE_KO} 개정판.\n\n## 연재\n\n"
        + "".join(f'- [{q["no"]}회 {q["title"]}]({SITE_URL}{q["path"]}): {q["summary"]}\n' for q in posts)
        + f"\n## 소개\n\n- [일러두기]({SITE_URL}about/): {meta['summary']}\n", encoding="utf-8")

    print(f"built {total} posts → {OUT}")


if __name__ == "__main__":
    build()
