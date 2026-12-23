"""래래 뉴스툰 디스코드 봇 (서버 없이 동작)

상시 대기하지 않고, 필요할 때 한 번씩 실행되는 방식입니다.
PC에서도, Claude 클라우드 예약 작업에서도 똑같이 동작합니다.

사용법:
  python scripts/discord_bot.py test                     # 연결 확인 메시지 보내기
  python scripts/discord_bot.py today                    # 한국 시간 기준 오늘 날짜 출력 (YYYY-MM-DD)
  python scripts/discord_bot.py candidates 2026-11-07    # 후보 5개 보내기 + 1~5 반응 달기
  python scripts/discord_bot.py candidates 2026-11-07 --special   # 이미 만화가 있는 날: 특별편 후보로 보내기
  python scripts/discord_bot.py choice 2026-11-07        # 부모님이 누른 번호 확인 (없으면 종료코드 2)
  python scripts/discord_bot.py choice-img 2026-11-07    # 🎨 이미지개선편 메시지에서 누른 번호 확인 (없으면 종료코드 2)
  python scripts/discord_bot.py link 2026-11-07          # 웹페이지 반영을 기다린 뒤 링크 보내기
  python scripts/discord_bot.py link 2026-11-07-special  # 특별편 링크 보내기
  python scripts/discord_bot.py codex-request 2026-11-07-img   # 이미지개선편 원고 완성: Codex에 붙여 넣을 문구 보내기
  python scripts/discord_bot.py notify "메시지"           # 알림 보내기 (실패 알림 등)

설정:
  - 채널 ID와 사이트 주소: config/settings.json (공개해도 되는 값)
  - 봇 토큰: 환경 변수 또는 .env 의 DISCORD_BOT_TOKEN
    클라우드에서는 토큰을 '네트워크 시크릿'으로 등록하면, 토큰 없이 실행해도
    클라우드 프록시가 discord.com 요청에 자동으로 붙여 줍니다.
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard  # noqa: E402  외부 텍스트 검증 (게시 단계는 검증된 데이터만)

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
STATE = ROOT / "state"
API = "https://discord.com/api/v10"
KST = datetime.timezone(datetime.timedelta(hours=9))
NUM_EMOJI = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]
UA = "DiscordBot (https://github.com/k-hill-ar/raerae-newstoon, 1.1)"


def load_config():
    cfg = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    env_file = ROOT / ".env"
    if not token and env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line.startswith("DISCORD_BOT_TOKEN="):
                token = line.split("=", 1)[1].strip().strip('"')
    # 붙여 넣을 때 흔한 실수(이름·Bot·따옴표까지 복사)를 걷어 낸다
    token = token.removeprefix("DISCORD_BOT_TOKEN=").strip().strip("\"'").removeprefix("Bot ").strip()
    # 웹훅 주소(보내기 전용)를 DISCORD_WEBHOOK_URL 또는 토큰 자리에 넣어도 된다
    hook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip().strip("\"'")
    if not hook and token.startswith("http"):
        hook, token = token, ""
    if hook and not WEBHOOK_RE.match(hook):
        sys.exit("⛔ 웹훅 주소 형식이 아닙니다 (https://discord.com/api/webhooks/숫자/글자 모양이어야 함).")
    cfg["webhook"] = hook
    cfg["token"] = token  # 비어 있으면 클라우드 프록시가 붙여 준다고 가정
    return cfg


CFG = None
# 웹훅 주소는 비밀값이다: 화면·로그에 출력하지 않는다
WEBHOOK_RE = re.compile(r"^https://(?:(?:ptb|canary)\.)?discord(?:app)?\.com/api(?:/v\d+)?/webhooks/\d+/[\w-]+$")
WEBHOOK_CMDS = {"link", "codex-request", "notify"}  # 보내기만 하는 명령 (번호 반응은 봇만 할 수 있다)


def api(method, path, body=None):
    url = API + path
    if isinstance(body, dict) and method == "POST":
        body = {**body, "allowed_mentions": {"parse": []}}  # @everyone·사용자 멘션이 글에 섞여도 울리지 않게
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json", "User-Agent": UA}
    if CFG.get("use_webhook"):
        url = CFG["webhook"] + "?wait=true"
    elif CFG["token"]:
        headers["Authorization"] = f"Bot {CFG['token']}"
    for _ in range(5):
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = json.loads(e.read() or b"{}").get("retry_after", 1)
                time.sleep(float(wait) + 0.2)
                continue
            detail = e.read().decode("utf-8", "replace")
            # 토큰 값은 절대 출력하지 않고 모양만 알려 준다 (봇 토큰은 점 2개로 나뉜 세 부분)
            shape = ("" if not CFG["token"] else " 모양은 봇 토큰이 맞음: 재발급되어 끊긴 옛 토큰이거나 일부가 잘렸을 수 있음."
                     if CFG["token"].count(".") == 2 else " 봇 토큰 모양이 아님: 다른 값(Application ID, Public Key, Client Secret 등)을 넣은 듯함.")
            if CFG.get("use_webhook"):
                sys.exit(f"디스코드 웹훅 오류 {e.code}: 웹훅이 지워졌거나 주소가 틀렸을 수 있습니다.")
            hint = {401: "봇 토큰이 없거나 틀렸습니다 (클라우드라면 네트워크 시크릿 확인)." + shape,
                    403: "봇에게 이 채널 권한이 없습니다.",
                    404: "채널 ID가 틀렸습니다."}.get(e.code, "")
            sys.exit(f"디스코드 오류 {e.code}: {hint}\n{detail}")
        except urllib.error.URLError as e:
            sys.exit(f"디스코드에 접속하지 못했습니다 (네트워크 허용 설정 확인): {e.reason}")
    sys.exit("디스코드가 계속 '잠시 후 다시' 응답을 보냅니다. 나중에 다시 실행해 주세요.")


def channel():
    return CFG["discord_channel_id"]


def candidates_header(date):
    return f"☀️ **{date} 래래 뉴스툰 후보**"


def img_header(date):
    return f"🎨 **{date} 이미지개선편 고르기**"


def _find_message(date, state_key, header):
    p = STATE / f"{date}.json"
    if p.exists():
        mid = json.loads(p.read_text(encoding="utf-8")).get(state_key)
        if mid:
            return mid
    me = api("GET", "/users/@me")
    for m in api("GET", f"/channels/{channel()}/messages?limit=50") or []:
        if m["author"]["id"] == me["id"] and m.get("content", "").startswith(header):
            return m["id"]
    return None


def find_candidates_message(date):
    """오늘 보낸 (일반) 후보 메시지를 찾는다. 로컬 기록이 없으면 디스코드에서 직접 찾는다."""
    return _find_message(date, "candidates_message_id", candidates_header(date))


def find_img_message(date):
    """오늘 보낸 🎨 이미지개선편 고르기 메시지를 찾는다."""
    return _find_message(date, "img_message_id", img_header(date))


def picked_numbers(mid):
    """메시지에서 사람(봇 제외)이 누른 번호들"""
    picked = []
    for i, e in enumerate(NUM_EMOJI):
        users = api("GET", f"/channels/{channel()}/messages/{mid}/reactions/{urllib.parse.quote(e)}")
        if any(not u.get("bot") for u in users or []):
            picked.append(i + 1)
    return picked


def save_state(date, **kv):
    STATE.mkdir(exist_ok=True)
    p = STATE / f"{date}.json"
    st = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    st.update(kv)
    p.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_today():
    print(datetime.datetime.now(KST).strftime("%Y-%m-%d"))


def cmd_test():
    me = api("GET", "/users/@me")
    api("POST", f"/channels/{channel()}/messages", {"content": "⚡ 피카 연결 완료! 래래 뉴스툰 봇이 준비됐어요."})
    print(f"연결 성공: 봇 이름 {me['username']}")


def cmd_candidates(date, *flags):
    special = "--special" in flags
    try:  # 파일에 적힌 검사 결과를 믿지 않고 보내기 직전에 다시 검사한다
        items = guard.load_checked_candidates(date)["candidates"]
    except guard.GuardError as e:
        sys.exit(f"⛔ 후보 파일 형식 오류라 보내지 않습니다: {e}")
    if find_candidates_message(date):
        print(f"{date} 후보는 이미 보냈습니다. 다시 보내지 않습니다.")
    else:
        send_main_candidates(date, items, special)
    if find_img_message(date):
        print(f"{date} 이미지개선편 고르기는 이미 보냈습니다.")
    else:
        send_img_candidates(date, items)


def shown(c):
    """디스코드에 보여 줄 (제목, 설명). 지시문이 의심되는 후보는 내용을 숨긴다."""
    g = c.get("guard", {})
    if g.get("status") == "blocked":
        return "⛔ 확인 필요 (자동 검사에서 걸림)", "AI를 겨냥한 지시문이 의심돼 내용을 숨겼어요. 이 번호는 자동으로 만들지 않아요."
    tag = " ⚠️출처 확인" if g.get("status") == "review" else ""
    return f"{c['emoji']} {c['title']}{tag}", f"{c['summary']}\n└ 흥미 포인트: {c['hook']}"


def send_main_candidates(date, items, special):
    fields = [{
        "name": f"{NUM_EMOJI[i]} {shown(c)[0]}",
        "value": shown(c)[1],
        "inline": False,
    } for i, c in enumerate(items[:5])]
    guide = ("\n⭐ 오늘 만화는 이미 준비되어 있어요. **특별편**을 원하면 번호를 눌러 주세요! "
             "(안 누르면 준비된 만화만 08:07에 보내요)") if special else \
        ("\n만화로 만들 뉴스의 번호 반응을 눌러 주세요! (08:07에 만화 제작 시작)"
         "\n두 개를 누르면 앞 번호는 **일반편**, 뒤 번호는 **특별편**으로 만들어요. 안 누르면 1번으로 만들어요."
         "\n🎨 **이미지개선편**은 아래 보라색 메시지에서 따로 골라요.")
    msg = api("POST", f"/channels/{channel()}/messages", {
        "content": candidates_header(date) + guide,
        "embeds": [{"color": 0xFFE14D, "fields": fields}],
    })
    for e in NUM_EMOJI[:len(fields)]:
        api("PUT", f"/channels/{channel()}/messages/{msg['id']}/reactions/{urllib.parse.quote(e)}/@me")
        time.sleep(0.3)
    save_state(date, candidates_message_id=msg["id"])
    print(f"후보 {len(fields)}개 전송 완료 (메시지 {msg['id']})")


def send_img_candidates(date, items):
    """🎨 이미지개선편은 따로 고르는 두 번째 메시지 (같은 후보 5개, 번호만 누르면 된다)"""
    lines = "\n".join(f"{NUM_EMOJI[i]} {shown(c)[0]}" for i, c in enumerate(items[:5]))
    msg = api("POST", f"/channels/{channel()}/messages", {
        "content": img_header(date) + "\n그림을 **AI**가 그리는 이미지개선편으로 만들 뉴스 번호를 눌러 주세요."
                   "\n위 일반 만화와 **같은 번호를 골라도 되고, 다른 번호를 골라도 돼요.** 안 누르면 만들지 않아요. (08:37에 원고 제작 → Codex에 붙여 넣을 문구를 보내 드려요)",
        "embeds": [{"color": 0x7B4FD6, "description": lines}],
    })
    for e in NUM_EMOJI[:min(5, len(items))]:
        api("PUT", f"/channels/{channel()}/messages/{msg['id']}/reactions/{urllib.parse.quote(e)}/@me")
        time.sleep(0.3)
    save_state(date, img_message_id=msg["id"])
    print(f"이미지개선편 고르기 전송 완료 (메시지 {msg['id']})")


def cmd_choice(date):
    mid = find_candidates_message(date)
    if not mid:
        print(f"{date} 후보 메시지를 찾지 못했습니다.")
        sys.exit(3)
    picked = picked_numbers(mid)
    if not picked:
        print("아직 선택 없음")
        sys.exit(2)
    save_state(date, choice=picked[0], special_choice=picked[1] if len(picked) > 1 else None)
    print(f"선택: {picked[0]}")
    if len(picked) > 1:
        # 두 개를 고르면 앞 번호는 일반편, 뒤 번호는 특별편
        print(f"특별편: {picked[1]}")
    if len(picked) > 2:
        print(f"참고: {len(picked)}개가 눌려 있어 앞의 두 개({picked[0]}, {picked[1]})만 씁니다.")


def wait_for_pages_build(timeout=300):
    """GitHub API로 최신 커밋의 Pages 빌드가 끝났는지 확인한다.
    클라우드에서는 github.io 접속이 막혀 있지만 gh(GitHub API)는 쓸 수 있다.
    확인할 수 없으면 None."""
    import subprocess
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
        repo = "k-hill-ar/raerae-newstoon"
        deadline = time.time() + timeout
        while time.time() < deadline:
            r = subprocess.run(["gh", "api", f"repos/{repo}/pages/builds/latest"], capture_output=True, text=True, timeout=30)
            if r.returncode != 0:
                return None
            b = json.loads(r.stdout)
            if b.get("commit") == head and b.get("status") == "built":
                return True
            if b.get("commit") == head and b.get("status") == "errored":
                return False
            time.sleep(10)
        return False
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def wait_for_page(url, timeout=300):
    """GitHub Pages 반영을 기다린다. GitHub API로 먼저 확인하고, 안 되면 페이지를 직접 열어 본다."""
    built = wait_for_pages_build(timeout)
    if built is not None:
        return built
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=15) as r:
                if r.status == 200:
                    return True
        except urllib.error.HTTPError as e:
            if e.code != 404:
                return None  # 프록시가 막는 등 확인 불가
        except (urllib.error.URLError, OSError):
            return None  # 네트워크 정책으로 막힘: 확인 불가
        time.sleep(10)
    return False


def cmd_link(slug):
    """slug: 날짜(2026-11-08) 또는 특별편 폴더(2026-11-08-special)"""
    if not guard.SLUG_RE.match(slug):
        sys.exit(f"⛔ 폴더 이름 형식 오류: {slug}")
    meta_path = DOCS / slug / "meta.json"
    if not meta_path.exists():
        sys.exit(f"{meta_path} 가 없습니다. 만화를 먼저 만들어 주세요.")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    title = guard.clean_discord_text(f"{meta.get('category', '')} {meta.get('title', '오늘의 뉴스툰')}".strip())[:120]
    head = "⭐ **특별편 완성!**" if meta.get("special") else "🎉 **오늘의 만화 완성!**"
    url = f"{CFG['site_base_url'].rstrip('/')}/{slug}/"
    ok = wait_for_page(url)
    if ok is None:  # 확인할 방법이 없는 환경(클라우드): 보통 1분 안에 반영되므로 넉넉히 기다린다
        time.sleep(90)
    note = "\n(웹페이지 반영이 늦어지고 있어요. 링크가 안 열리면 1~2분 뒤 다시 눌러 주세요.)" if ok is False else ""
    api("POST", f"/channels/{channel()}/messages", {
        "content": f"{head}\n{title}\n{url}{note}\n\n👉 이 링크를 아이들에게 보내 주세요. 키즈폰에서 안 열리면 페이지 아래 '이미지로 저장'을 눌러 이미지를 보내면 돼요.",
    })
    print(f"링크 전송 완료: {url} (반영 확인: {ok})")


def cmd_choice_img(date):
    """🎨 이미지개선편 메시지에서 누른 번호. 여러 개면 앞 번호 하나만 쓴다 (그림 비용·시간 때문)."""
    mid = find_img_message(date)
    if not mid:
        print(f"{date} 이미지개선편 고르기 메시지를 찾지 못했습니다.")
        sys.exit(3)
    picked = picked_numbers(mid)
    if not picked:
        print("이미지개선편 선택 없음")
        sys.exit(2)
    save_state(date, img_choice=picked[0])
    print(f"이미지개선편: {picked[0]}")
    if len(picked) > 1:
        print(f"참고: {len(picked)}개가 눌려 있어 앞 번호({picked[0]})만 씁니다.")


def cmd_codex_request(slug):
    """이미지개선편 원고가 올라간 뒤, 그림을 그려 달라고 Codex에 붙여 넣을 문구를 보낸다."""
    if not guard.SLUG_RE.match(slug):
        sys.exit(f"⛔ 폴더 이름 형식 오류: {slug}")
    meta = json.loads((DOCS / slug / "meta.json").read_text(encoding="utf-8"))
    title = guard.clean_discord_text(meta.get("title", ""))[:120]
    url = f"{CFG['site_base_url'].rstrip('/')}/{slug}/"
    api("POST", f"/channels/{channel()}/messages", {
        "content": f"🎨 **이미지개선편 원고 완성, 그림을 기다리고 있어요**\n{title}\n{url}\n"
                   "(지금은 기본 그림으로 보여요)\n\n편할 때 아래 문구를 Codex에 붙여 넣어 주세요. 그림이 올라오면 완성 링크를 보내 드려요."
                   f"\n```\nk-hill-ar/raerae-newstoon 저장소의 최신 main에서 config/codex-images.md를 읽고, 그대로 {slug} 회차의 그림을 그려서 올려줘.\n```",
    })
    print(f"Codex 요청 문구 전송 완료: {slug}")


def cmd_notify(text):
    api("POST", f"/channels/{channel()}/messages", {"content": guard.clean_discord_text(text)})
    print("알림 전송 완료")


def main():
    global CFG
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "today":
        return cmd_today()
    CFG = load_config()
    CFG["use_webhook"] = bool(CFG["webhook"]) and cmd in WEBHOOK_CMDS
    if cmd == "test":
        cmd_test()
    elif cmd == "candidates" and args:
        cmd_candidates(args[0], *args[1:])
    elif cmd in ("choice", "choice-img", "link", "codex-request", "notify") and args:
        {"choice": cmd_choice, "choice-img": cmd_choice_img, "link": cmd_link, "codex-request": cmd_codex_request, "notify": cmd_notify}[cmd](args[0])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
