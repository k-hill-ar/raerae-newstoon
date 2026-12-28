# 2027 새해 특별편

- 하루에 한 편씩 0시(한국 시간)에 열린다. 1화는 `docs/2026-12-28-img/`, 2~9화(12/29~1/5)는 이 폴더에서 만든다.
- **고칠 때는 이 폴더를 고치고 `python3 scripts/build_newyear2027.py`를 실행**한다. `docs/newyear2027/`은 손으로 고치지 않는다.
- `episodes.json` 회차 정보 · `NN.html` 본문 · `NN.js` 만화 · `shared.js` 공용 그림 도구 · `docs/assets/series.js` 잠금 화면
- 잠금과 부모 비밀번호는 영재원 특별편(`docs/assets/gifted.js`) 것을 함께 쓴다. 비밀번호 원문은 저장소에 두지 않는다.
- 만화는 움직임 없이 보여 준다(사용자 요청, 2026-12-28). `bob`·`hop` 등을 써도 멈춰 있다.
- 도감 번호는 날마다 올리는 뉴스와 겹치지 않게 `No.N##`를 쓴다.
- 메인 상단 고정(`#pinNewYear`)은 2027-01-11 0시에 저절로 내려간다. 이후에는 지난 뉴스 모아보기에서 본다.
- 이미지개선편: `episodes.json`에 `"img": "DATE-ny"`, `docs/DATE-ny/image-prompts.json`(그림 설명), 대본 끝을 `renderPanels(withImg('DATE-ny', PANELS))`로. 그림은 Codex가 그린다.
- 만들 때 출처 링크 도메인과 의심 문구를 `guard.py` 규칙으로 검사한다. 사실 확인일: 2026-12-28 (출처는 회차마다 맨 아래).
