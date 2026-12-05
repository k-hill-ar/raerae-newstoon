/* 래래 뉴스툰 조회수: 누적 / 오늘(한국 시간) — 무료 카운터 Abacus 사용.
   같은 창에서 같은 페이지를 새로고침하면 다시 세지 않는다(sessionStorage).
   #viewTotal, #viewToday 가 있는 페이지(메인)에는 숫자를 보여 준다. */
(function () {
  if (!/github\.io$/.test(location.hostname)) return; // 실제 사이트에서만 센다 (검수용 로컬 화면은 제외)
  var API = 'https://abacus.jasoncameron.dev', NS = 'raerae-newstoon';
  var kst = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10).replace(/-/g, '');
  var seenKey = 'rv:' + location.pathname, seen = false;
  try { seen = sessionStorage.getItem(seenKey) === '1'; } catch (e) {}
  var act = seen ? 'get' : 'hit';
  function call(key) {
    return fetch(API + '/' + act + '/' + NS + '/' + key)
      .then(function (r) { return r.ok ? r.json() : { value: 0 }; })
      .then(function (j) { return typeof j.value === 'number' && j.value > 0 ? j.value : 0; })
      .catch(function () { return null; });
  }
  function show(id, v) {
    var el = document.getElementById(id);
    if (el) el.textContent = v == null ? '-' : v.toLocaleString('ko-KR');
  }
  Promise.all([call('total'), call('d' + kst)]).then(function (v) {
    if (v[0] != null) { try { sessionStorage.setItem(seenKey, '1'); } catch (e) {} }
    show('viewTotal', v[0]); show('viewToday', v[1]);
  });
})();
