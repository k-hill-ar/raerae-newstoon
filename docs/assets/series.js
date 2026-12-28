/* 묶음 특별편(날짜 잠금) 공용: gifted.js 다음에 불러온다. 잠금·비밀번호·재생 기능은 gifted.js 것을 그대로 쓴다. */
function seriesGate(cfg) {
  const app = document.getElementById('app');
  function reveal(early) {
    app.innerHTML = giftedDecode('ep-html');
    if (early) {
      const tag = document.createElement('div');
      tag.className = 'preview-badge';
      tag.textContent = `🔑 부모님 미리보기 · 아이에게는 ${giftedDateLabel(cfg.date)}에 열려요`;
      app.prepend(tag);
    }
    (new Function(giftedDecode('ep-js')))();
    initPlayer();
    if (document.getElementById('saveComic')) setupSave(cfg.slug);
  }
  if (giftedIsOpen(cfg.date)) return reveal(false);
  if (giftedPreview()) return reveal(true);
  app.innerHTML = `<section class="card lock">
      <div class="brand"><a href="../../"><b>래래 뉴스툰</b> · 2027 새해 특별편</a></div>
      <div class="lock-ico" aria-hidden="true">🎁</div>
      <h1>${cfg.no}화 <em>${cfg.topic}</em></h1>
      <p class="lock-when">${giftedDateLabel(cfg.date)}에 열려요!</p>
      <p class="lock-count" id="count"></p>
      <form id="pw" class="pw" autocomplete="off">
        <label for="pwInput">부모님 비밀번호로 미리 보기</label>
        <div class="pw-row"><input id="pwInput" type="password" inputmode="text" autocapitalize="off" spellcheck="false"><button type="submit">열기</button></div>
        <p class="pw-msg" id="pwMsg" role="status"></p>
      </form>
    </section>
    <footer><a href="../">← 2027 특별편 모아보기</a></footer>`;
  const tick = () => {
    const ms = giftedOpenAt(cfg.date) - Date.now();
    if (ms <= 0) { location.reload(); return; }
    const d = Math.floor(ms / 86400000), h = Math.floor(ms / 3600000) % 24, m = Math.floor(ms / 60000) % 60;
    document.getElementById('count').textContent = `열리기까지 ${d ? d + '일 ' : ''}${h}시간 ${m}분`;
  };
  tick(); setInterval(tick, 30000);
  document.getElementById('pw').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (await giftedCheck(document.getElementById('pwInput').value)) { giftedSetPreview(); location.reload(); }
    else document.getElementById('pwMsg').textContent = '비밀번호가 맞지 않아요. 날짜가 되면 저절로 열려요!';
  });
}
function seriesList() {
  const preview = giftedPreview();
  document.querySelectorAll('a.item[data-date]').forEach(a => {
    const open = giftedIsOpen(a.dataset.date);
    a.classList.toggle('locked', !open);
    a.querySelector('.title').textContent = (open || preview) ? a.dataset.title : '무엇이 나올까요?';
    a.querySelector('.go').textContent = open ? '보기' : (preview ? '미리보기' : '🎁 ' + giftedDateLabel(a.dataset.date));
  });
}
