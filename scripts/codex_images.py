#!/usr/bin/env python3
"""Codex(ChatGPT 구독)로 이미지개선편 그림을 그릴 때 쓰는 도우미. API를 부르지 않는다.

  python scripts/codex_images.py prompts SLUG            # 컷마다 그릴 내용(최종 프롬프트)과 참고 그림 출력
  python scripts/codex_images.py finish SLUG 원본폴더 저장폴더  # 비율 맞춰 자르고 줄여 JPEG 저장 + 빠진 컷 확인

원본폴더에는 p1.png 처럼 컷 이름으로 저장한다. stock 컷은 finish 가 저장된 그림을 복사한다.
"""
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


def prompts(slug):
    spec = load(slug)
    for p in spec["panels"]:
        if p.get("stock"):
            print(f"===== {p['id']} : 그리지 않음 (저장된 그림 {p['stock']} 재사용)\n")
            continue
        text, refs = g.build_prompt(spec, p)
        print(f"===== {p['id']} | 비율 {ratio_of(p)} | 참고 그림: " +
              (", ".join(str(r.relative_to(g.ROOT)) for r in refs) or "없음"))
        print(text + "\n")


def finish(slug, src, out):
    spec, src, out = load(slug), Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    bad = []
    for p in spec["panels"]:
        pid, dest = p["id"], out / f"{p['id']}.jpg"
        if p.get("stock"):
            dest.write_bytes((g.STOCK / f"{p['stock']}.jpg").read_bytes())
            print(f"♻️ {pid} ← stock/{p['stock']}")
            continue
        found = [f for e in ("png", "jpg", "jpeg", "webp") if (f := src / f"{pid}.{e}").exists()]
        if not found:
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
    if a[:1] == ["prompts"] and len(a) == 2:
        prompts(a[1])
    elif a[:1] == ["finish"] and len(a) == 4:
        finish(*a[1:])
    else:
        sys.exit(__doc__)
