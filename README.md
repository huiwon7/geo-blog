# search4050 연재 블로그

연재 두 편을 차례로 읽는 정적 사이트.

- 「생성형 엔진 최적화(GEO)」 1~10회(2026 한국형 개정판, 글 송희) — `/posts/NN/`, `/about/`
- 「고전에서 찾은 호텔경영 혁신전략」 프롤로그·1~12회·에필로그·부록(글 AI크리에이터) — `/classics/`
GitHub Pages로 `docs/`를 배포한다 — <https://search4050.com/> (Cloudflare 등록 도메인 → GitHub Pages, `docs/CNAME`)

## 구조

- `content/01.md` ~ `10.md` — 회차 원고 (front matter: `no`, `title`, `summary`)
- `content/about.md` — 일러두기
- `content/classics/` — 호텔경영 연재: `prologue.md`, `01.md`~`12.md`(front matter에 `theme`·`log` 추가), `epilogue.md`, `appendix.md`, 소개 페이지의 「독자께」 `_series.md`. summary는 원고에 없어 따로 쓴 요약이다.
- `assets/style.css` — 사이트 스타일
- `build.py` — `content/` → `docs/` 생성 (`pip install markdown==3.7` 후 `python build.py`)
- `docs/` — 배포본 (직접 고치지 말고 빌드로 다시 만든다)

## 새 회차 추가

1. `content/11.md`(GEO) 또는 `content/classics/13.md`를 만들고 front matter를 붙인다.
2. `python build.py`
3. 커밋·푸시

## GEO 적용 사항

글마다 `BlogPosting`·`BreadcrumbList` 구조화 데이터, 연재 순서(`isPartOf`·`position`),
본문 전체를 담은 `rss.xml`, `sitemap.xml`, 검색·인용용 AI 봇을 명시 허용한 `robots.txt`,
`llms.txt`를 생성한다. 본문은 모두 정적 HTML이라 JavaScript 없이 읽힌다.
