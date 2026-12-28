#!/usr/bin/env python3
"""래래 뉴스툰 목록 만들기

    python scripts/build_archive.py

docs/*/meta.json 을 모두 읽어서
  1) 각 meta.json 에 group(주제 묶음)·kind(regular/special/img)가 없으면 채워 넣고
  2) docs/archive.json (모아보기 화면이 읽는 전체 목록)을 만들고
  3) docs/index.html 의 '최근 7일' 목록을 다시 쓴다
     (<!-- 새 뉴스는 이 줄 아래 맨 위에 추가 --> 와 <!-- 목록 끝 --> 사이)

만화를 새로 만들거나 고친 뒤에는 이 스크립트만 돌리면 된다. index.html 목록을 손으로 고치지 않는다.
"""
import datetime as dt
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
RECENT_DAYS = 7
START = "<!-- 새 뉴스는 이 줄 아래 맨 위에 추가 -->"
END = "<!-- 목록 끝 -->"
WEEK = "월화수목금토일"

# 주제 묶음 (config/rules.md 2장과 같은 8개). 순서 = 화면에 보이는 순서
GROUPS = [
    ("야구·스포츠", "⚾", r"야구|축구|농구|배구|스포츠|올림픽|운동"),
    ("우주·천문", "🚀", r"우주|천문|별|행성|로켓|위성"),
    ("동물·식물", "🐾", r"동물|식물|생태|곤충|새"),
    ("날씨·계절", "⛅", r"날씨|계절|기후|절기"),
    ("과학·기술", "🔬", r"과학|기술|지구과학|로봇|발명|의학"),
    ("환경", "🌿", r"환경"),
    ("경제·생활", "💰", r"경제|생활|돈"),
    ("문화·세계", "🌏", r"문화|세계|역사|예술"),
]
GROUP_NAMES = [g[0] for g in GROUPS]
KIND_LABEL = {"special": "⭐ 특별편", "img": "🎨 이미지개선편"}
KIND_ORDER = {"img": 0, "special": 1, "regular": 2}  # 같은 날에는 나중에 만든 것이 위로


def kind_of(slug):
    if slug.endswith("-img"):
        return "img"
    if slug.endswith("-special"):
        return "special"
    return "regular"


def group_of(category):
    word = re.sub(r"[^\w·]", " ", category or "")
    for name, _, pat in GROUPS:
        if re.search(pat, word):
            return name
    return "문화·세계"


def date_label(d):
    day = dt.date.fromisoformat(d)
    return f"{day:%Y.%m.%d} ({WEEK[day.weekday()]})"


def load():
    items = []
    for meta_path in sorted(DOCS.glob("20*/meta.json")):
        slug = meta_path.parent.name
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if slug.endswith("-ny"):  # 새해 특별편 그림 폴더: 목록에 넣지 않는다
            continue
        changed = False
        if meta.get("group") not in GROUP_NAMES:
            meta["group"] = group_of(meta.get("category", ""))
            changed = True
        if meta.get("kind") != kind_of(slug):
            meta["kind"] = kind_of(slug)
            changed = True
        if changed:
            meta_path.write_text(json.dumps(meta, ensure_ascii=False) + "\n", encoding="utf-8")
        # 이미지개선편 그림은 페이지가 올라간 뒤 GitHub Actions(나노바나나)가 나중에 그려 넣으므로,
        # 지금 파일이 없어도 1컷 그림 주소를 적어 둔다 (그림이 생기면 모아보기에 바로 보인다)
        thumb = f"{slug}/img/p1.jpg" if meta["kind"] == "img" or (meta_path.parent / "img" / "p1.jpg").exists() else ""
        items.append({
            "slug": slug, "date": meta["date"], "title": meta.get("title", ""),
            "category": meta.get("category", ""), "group": meta["group"], "kind": meta["kind"], "thumb": thumb,
        })
    items.sort(key=lambda it: (it["date"], -KIND_ORDER[it["kind"]]), reverse=True)
    return items


def category_text(it):
    cat = it["category"].strip()
    if it["kind"] == "img":  # 이미지개선편은 분야가 '🎨 우주' 꼴이라 묶음 이모지로 바꿔 보여 준다
        emoji = dict((g[0], g[1]) for g in GROUPS)[it["group"]]
        cat = emoji + " " + re.sub(r"^\W+", "", cat)
    return cat


def item_html(it):
    head = f"{KIND_LABEL[it['kind']]} · " if it["kind"] in KIND_LABEL else ""
    title = it["title"].replace("&", "&amp;").replace("<", "&lt;")
    return (f'  <a class="item" href="{it["slug"]}/">\n'
            f'    <span><span class="date">{head}{date_label(it["date"])} · {category_text(it)}</span><br><span class="title">{title}</span></span>\n'
            f'    <span class="go">보기</span>\n'
            f'  </a>\n')


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    items = load()
    if not items:
        sys.exit("meta.json 이 하나도 없습니다.")
    (DOCS / "archive.json").write_text(json.dumps({
        "groups": [{"name": n, "emoji": e} for n, e, _ in GROUPS],
        "items": items,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    latest = dt.date.fromisoformat(items[0]["date"])
    since = (latest - dt.timedelta(days=RECENT_DAYS - 1)).isoformat()
    recent = [it for it in items if it["date"] >= since]

    index = DOCS / "index.html"
    html = index.read_text(encoding="utf-8")
    if START not in html or END not in html:
        sys.exit("docs/index.html 에 목록 표시줄(START/END)이 없습니다.")
    a = html.index(START) + len(START)
    b = html.index(END)
    html = html[:a] + "\n" + "".join(item_html(it) for it in recent) + "  " + html[b:]
    index.write_text(html, encoding="utf-8")
    print(f"전체 {len(items)}편 → archive.json, 메인 화면 최근 {RECENT_DAYS}일 {len(recent)}편 ({since} ~ {latest})")


if __name__ == "__main__":
    main()
