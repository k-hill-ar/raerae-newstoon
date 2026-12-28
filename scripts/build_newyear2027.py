#!/usr/bin/env python3
"""2027 새해 특별편 페이지 만들기 (영재원 특별편과 같은 날짜 잠금).

newyear2027-src/episodes.json + NN.html(본문) + shared.js + NN.js(만화) → docs/newyear2027/
사용: python3 scripts/build_newyear2027.py   (고칠 때는 newyear2027-src/ 를 고친다)
게시 전 검사: 출처 링크 도메인과 의심 문구를 guard.py 로 확인하고, 걸리면 만들지 않는다.
"""
import html
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import guard  # noqa: E402
from build_gifted import SAVE, b64, date_label  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "newyear2027-src", ROOT / "docs" / "newyear2027"
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Jua&family=Gowun+Dodum&display=swap" rel="stylesheet">'


def check(name, body, js):
    cfg, bad = guard._cfg(), []
    domains = guard.news_domains() + cfg["page_link_extra_domains"]
    links = re.findall(r'href="(https?://[^"]+)"', body)
    for u in links:
        r = guard.check_url(html.unescape(u), domains, tuple(cfg["page_link_extra_suffixes"]))
        if r:
            bad.append(f"링크 {r}: {u}")
    if len(links) < 2:
        bad.append("출처가 2곳 미만")
    bad += [f"의심 문구[{k}]: {e}" for k, e in guard.scan_text(re.sub(r"<[^>]+>", " ", body + js))]
    if re.search(r"<(iframe|form|script|object|embed)\b", body):
        bad.append("본문에 허용 안 된 태그")
    if bad:
        sys.exit(f"⛔ {name}\n - " + "\n - ".join(bad))


def page(ep, body, js, nxt):
    foot = '<footer><a href="../">← 2027 특별편 모아보기</a>'
    if nxt:
        foot += f" · 다음 화는 {int(nxt['date'][5:7])}월 {int(nxt['date'][8:])}일"
    foot += ' · <a href="../../">아침 뉴스툰</a></footer>'
    assert '<section class="card src">' in body, ep["no"]
    body = body.replace('<section class="card src">', SAVE + '\n<section class="card src">', 1)
    head = f"""<div id="capture">
  <header class="card">
    <div class="brand"><a href="../"><b>래래 뉴스툰</b> · 2027 새해 특별편</a><span>{date_label(ep['date'])}</span></div>
    <span class="tag" style="background:#d9480f">🎍 새해 특별편 {ep['no']}화 · {ep['field']}</span>
    <h1>{ep['title']} <em>{ep['em']}</em></h1>
    <p class="sub">{ep['sub']}</p>
  </header>
  <section id="comic" aria-label="8컷 만화">
    <div class="comic-title">🎍 에이든 &amp; 라이언의 새해 특별편 ⚡</div>
    <div id="panels"></div>
    <div class="replay"><button type="button" class="alt" id="replay">▶ 만화 처음부터 다시 보기</button></div>
  </section>
</div>
"""
    cfg = json.dumps({"no": ep["no"], "date": ep["date"], "topic": ep["topic"], "slug": f"newyear2027-{ep['no']:02d}"}, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>래래 뉴스툰 2027 새해 특별편 {ep['no']}화</title>
{FONTS}
<link rel="stylesheet" href="../../assets/newstoon.css">
<link rel="stylesheet" href="../../assets/gifted.css">
<style>.nar,.b{{word-break:keep-all}}</style>
<script src="https://cdn.jsdelivr.net/npm/html-to-image@1.11.11/dist/html-to-image.js"></script>
<script src="../../assets/newstoon.js"></script>
<script src="../../assets/gifted.js"></script>
<script src="../../assets/series.js"></script>
</head>
<body>
<div class="wrap" id="app"><noscript>이 페이지를 보려면 자바스크립트를 켜 주세요.</noscript></div>
<script type="text/plain" id="ep-html">{b64(head + body + foot)}</script>
<script type="text/plain" id="ep-js">{b64(js)}</script>
<script>seriesGate({cfg});</script>
</body>
</html>
"""


def image_folder(ep, nn):
    """Codex 그림 폴더(docs/SLUG): 특별편으로 보내는 페이지와 디스코드 링크용 meta. `-ny` 폴더는 build_archive.py 가 목록에 넣지 않는다."""
    d = ROOT / "docs" / ep["img"]
    bad = guard.validate_prompts(json.loads((d / "image-prompts.json").read_text(encoding="utf-8")), ep["img"])
    if bad:
        sys.exit(f"⛔ {ep['img']} 그림 설명서\n - " + "\n - ".join(bad))
    meta = {"date": ep["date"], "title": f"{ep['title']} {ep['em']}", "category": "🎍 새해 특별편", "special": True}
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n", encoding="utf-8")
    to = f"../newyear2027/{nn}/"
    (d / "index.html").write_text(f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<title>래래 뉴스툰 2027 새해 특별편</title><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="../assets/newstoon.css"></head>
<!-- 만화 대사는 newyear2027-src/{nn}.js 에 있다 -->
<body><div class="wrap"><section class="card"><h1>🎍 새해 특별편 {ep['no']}화</h1><p><a href="{to}">👉 만화 보러 가기</a></p></section></div></body></html>
""", encoding="utf-8")


def index(eps):
    css = re.search(r"<style>.*?</style>", (ROOT / "docs/gifted/index.html").read_text(encoding="utf-8"), re.S).group(0)
    items = "\n".join(f"""  <a class="item" href="{ep.get('link') or format(ep['no'], '02d') + '/'}" data-date="{ep['date']}" data-title="{html.escape(ep['title'] + ' ' + ep['em'])}">
    <span><span class="date">{ep['no']}화 · {date_label(ep['date'])} · {ep['field']}</span><br><span class="title"></span></span>
    <span class="go"></span>
  </a>""" for ep in eps)
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>래래 뉴스툰 2027 새해 특별편</title>
{FONTS}
<script src="../assets/gifted.js"></script>
<script src="../assets/series.js"></script>
{css.replace('--purple:#7b4fd6', '--purple:#d9480f')}
</head>
<body>
<div class="wrap">
  <h1>🎍 2027 새해 특별편</h1>
  <p>하루에 하나씩, 새해 이야기 선물이 열려요 🎁<br>새 회차는 그날 0시에 열려요.</p>
{items}
  <a class="back" href="../">← 아침 뉴스툰으로</a>
</div>
<script>seriesList();</script>
</body>
</html>
"""


def main():
    eps = json.loads((SRC / "episodes.json").read_text(encoding="utf-8"))
    shared = (SRC / "shared.js").read_text(encoding="utf-8")
    n = 0
    for i, ep in enumerate(eps):
        if ep.get("link"):
            continue
        nn = f"{ep['no']:02d}"
        body = (SRC / f"{nn}.html").read_text(encoding="utf-8")
        js = (SRC / f"{nn}.js").read_text(encoding="utf-8")
        check(nn, body, js)
        d = OUT / nn
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page(ep, body, shared + "\n" + js, eps[i + 1] if i + 1 < len(eps) else None), encoding="utf-8")
        if ep.get("img"):
            image_folder(ep, nn)
        n += 1
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(index(eps), encoding="utf-8")
    print(f"✅ 새 회차 {n}편과 모아보기를 만들었어요.")


if __name__ == "__main__":
    main()
