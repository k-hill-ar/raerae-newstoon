#!/usr/bin/env python3
"""Codex(ChatGPT 구독)로 이미지개선편 그림을 그릴 때 쓰는 도우미. API를 부르지 않는다.

  python scripts/codex_images.py prompts SLUG [p4 ...]   # 그릴 컷의 최종 프롬프트와 참고 그림 (이미 완성된 컷은 건너뜀, 컷을 적으면 그 컷만)
  python scripts/codex_images.py finish SLUG 원본폴더 저장폴더  # 비율 맞춰 자르고 줄여 JPEG 저장 + 빠진 컷 확인

  python scripts/codex_images.py publish SLUG 폴더       # (GitHub Actions 전용) 검사 후 docs/SLUG/img 에 넣기

원본폴더에는 p1.png 처럼 컷 이름으로 저장한다. stock 컷은 그리지 않는다.
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_images as g  # noqa: E402
import guard  # noqa: E402


def load(slug):
    if not guard.SLUG_RE.match(slug):
        sys.exit(f"⛔ 회차 이름 형식 오류: {slug}")
    spec = json.loads((g.DOCS / slug / "image-prompts.json").read_text(encoding="utf-8"))
    problems = guard.validate_prompts(spec, slug)
    if problems:
        sys.exit("⛔ 그림 설명서 검사 실패\n - " + "\n - ".join(problems))
    return spec


def ratio_of(panel):
    return panel.get("ratio") or g.RATIO.get(panel.get("size", "normal"), "4:3")


def digest_of(spec, panel):
    """gen_images.run 과 같은 값: 나노바나나로 돌려도 완성된 컷을 다시 그리지 않는다."""
    if panel.get("stock"):
        return "stock:" + panel["stock"]
    text, refs = g.build_prompt(spec, panel)
    return hashlib.sha256((text + ratio_of(panel) + "".join(r.name for r in refs)).encode("utf-8")).hexdigest()[:16]


def load_manifest(slug):
    f = g.DOCS / slug / "img" / "manifest.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def is_done(slug, spec, panel, man):
    pid = panel["id"]
    return (g.DOCS / slug / "img" / f"{pid}.jpg").exists() and man.get(pid, {}).get("hash") == digest_of(spec, panel)


def publish(slug, src):
    """받은 컷을 검사해서 docs/SLUG/img 에 넣는다. 하나라도 문제가 있으면 아무것도 바꾸지 않는다."""
    spec, src, man = load(slug), Path(src), load_manifest(slug)
    todo, bad, new = [], [], 0
    for p in spec["panels"]:
        pid, f = p["id"], src / f"{p['id']}.jpg"
        if p.get("stock"):
            todo.append((pid, (g.STOCK / f"{p['stock']}.jpg").read_bytes(), {"hash": digest_of(spec, p), "model": "stock", "stock": p["stock"]}))
        elif f.exists():
            try:
                im = Image.open(f)
                im.load()
            except Exception as e:  # noqa: BLE001
                bad.append(f"{pid}: 그림 파일을 열 수 없음 ({e})")
                continue
            w, h = map(int, ratio_of(p).split(":"))
            if im.format != "JPEG":
                bad.append(f"{pid}: JPEG가 아님")
            elif not 600 <= im.width <= 900 or f.stat().st_size > 1_000_000:
                bad.append(f"{pid}: 크기 문제 ({im.width}x{im.height}) — finish 를 거쳐야 함")
            elif abs(im.width / im.height / (w / h) - 1) > 0.03:
                bad.append(f"{pid}: 비율이 {w}:{h} 가 아님 ({im.width}x{im.height})")
            else:
                new += 1
                todo.append((pid, f.read_bytes(), {"hash": digest_of(spec, p), "model": "codex", "ratio": ratio_of(p)}))
        elif not is_done(slug, spec, p, man):
            bad.append(f"{pid}: 그림 없음")
    if not new and not bad:
        bad.append("새로 받은 그림이 없음")
    if bad:
        sys.exit("⛔ 그림 검사 실패: " + " / ".join(bad))
    out = g.DOCS / slug / "img"
    out.mkdir(exist_ok=True)
    for pid, raw, info in todo:
        (out / f"{pid}.jpg").write_bytes(raw)
        man[pid] = info
    (out / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"✅ {slug}: Codex 그림 {new}장 반영")


def prompts(slug, only=()):
    spec, man = load(slug), load_manifest(slug)
    for p in spec["panels"]:
        if only and p["id"] not in only:
            continue
        if not only and not p.get("stock") and is_done(slug, spec, p, man):
            print(f"===== {p['id']} : 이미 완성됨 (그리지 않음)\n")
            continue
        if p.get("stock"):
            print(f"===== {p['id']} : 그리지 않음 (저장된 그림 {p['stock']} 재사용)\n")
            continue
        text, refs = g.build_prompt(spec, p)
        print(f"===== {p['id']} | 비율 {ratio_of(p)} | 참고 그림: " +
              (", ".join(str(r.relative_to(g.ROOT)) for r in refs) or "없음"))
        print(text + "\n")


def finish(slug, src, out):
    spec, src, out, man = load(slug), Path(src), Path(out), load_manifest(slug)
    out.mkdir(parents=True, exist_ok=True)
    bad = []
    for p in spec["panels"]:
        pid, dest = p["id"], out / f"{p['id']}.jpg"
        if p.get("stock"):
            continue  # 저장된 그림은 GitHub Actions가 넣는다
        found = [f for e in ("png", "jpg", "jpeg", "webp") if (f := src / f"{pid}.{e}").exists()]
        if not found:
            if not is_done(slug, spec, p, man):
                bad.append(f"{pid}: 그림 없음")
            continue
        im = Image.open(found[0]).convert("RGB")
        w, h = map(int, ratio_of(p).split(":"))
        cw, ch = min(im.width, round(im.height * w / h)), min(im.height, round(im.width * h / w))
        lost = 1 - (cw * ch) / (im.width * im.height)
        if lost > 0.2:
            bad.append(f"{pid}: 비율이 많이 달라요 ({im.width}x{im.height}, 필요 {w}:{h}) → 다시 그리기")
            continue
        if cw < 600:
            bad.append(f"{pid}: 너무 작아요 (가로 {cw}px)")
            continue
        x, y = (im.width - cw) // 2, (im.height - ch) // 2
        im = im.crop((x, y, x + cw, y + ch))
        if im.width > 900:
            im = im.resize((900, round(900 * h / w)), Image.LANCZOS)
        im.save(dest, "JPEG", quality=84)
        print(f"✅ {pid} {im.width}x{im.height}")
    if bad:
        sys.exit("⚠️ 확인 필요\n - " + "\n - ".join(bad))
    print(f"모두 준비됨: {out}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["prompts"] and len(a) >= 2:
        prompts(a[1], a[2:])
    elif a[:1] == ["publish"] and len(a) == 3:
        publish(a[1], a[2])
    elif a[:1] == ["finish"] and len(a) == 4:
        finish(*a[1:])
    else:
        sys.exit(__doc__)
