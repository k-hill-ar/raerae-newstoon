const night = (id) => sky(id, ['#0b1236', '#1c2b5a', '#46548f'], 26);
const mini = (x, y, c) => `<path d="M ${x - 5} ${y + 5} Q ${x - 5} ${y - 7} ${x} ${y - 7} Q ${x + 5} ${y - 7} ${x + 5} ${y + 5} Z" fill="${c}" stroke="${INK}" stroke-width="1.6"/>`;
const bells = (n, x0, y0, c, col = 11) => Array.from({ length: n }, (_, i) => mini(x0 + (i % col) * 15, y0 + Math.floor(i / col) * 19, c)).join('');
const COUNT = bells(28, 26, 126, '#c9d6ff') + bells(33, 226, 126, '#e8943a') + txt(100, 92, '인정 28번', 24, '#fff') + txt(300, 92, '파루 33번', 24, '#fff') + txt(100, 214, '별자리 28수', 18, '#fff3b0') + txt(300, 214, '불교의 33천', 18, '#fff3b0');
const PANELS = [
  { size: 'big', svg: night('b1') + halo(200, 150, 180, '#ffd98a', .55) + ground(262, '#3b3f5c', 340) + belfry(200, 168, 1.05, true) + crowd(262, 15, 7) + ryan({ x: 62, y: 262, s: .74, pose: 'cheer', expr: 'wow' }) + aiden({ x: 340, y: 262, s: .74, expr: 'happy', flip: true }),
    html: nar('12월 31일 밤 보신각 (상상한 장면)', 72) + R('댕~ 새해다!', 30, 13, 'shout t-br') },
  ryanShock('왜 하필<br>33번이야?', '#c9d6ff', '#8ea6e8', '#7d95dc', 'q'),
  pikaIn('시계가 귀하던<br>조선으로 출발!'),
  { svg: night('b4') + halo(352, 92, 60, '#fff3b0', .5) + `<circle cx="352" cy="92" r="18" fill="#ffe9a8" ${S}/>` + gate(200, 160, .92, false) + ground(212, '#4d4a5e') + gat({ x: 110, y: 214, s: .62, pose: 'run', expr: 'shock', mark: 'sweat' }) + `<g transform="translate(300 226)"><path d="M -14 -16 h 28 v 34 h -28 Z" fill="#ffd98a" ${S}/><path d="M 0 -30 V -16" stroke="${INK}" stroke-width="3"/></g>` + halo(300, 226, 60, '#ffd98a', .7),
    html: nar('밤 · 인정 28번', 34) + R('이제 성문 닫는다!', 44) },
  { svg: grad('b5', ['#1c2f7a', '#2f4fa8', '#5b7fc9']) + gate(200, 162, .92, true).replace('#ffe9a8', '#3d5fa8') + ground(214, '#6d6a86') + halo(352, 190, 60, '#ffd98a', .8) + `<g transform="translate(352 190)"><path d="M 0 46 V -26" stroke="${INK}" stroke-width="5"/><path d="M -12 -16 h 24 v 28 h -24 Z" fill="#ffd98a" ${S}/></g>` + gat({ x: 92, y: 216, s: .6, pose: 'cheer', expr: 'happy' }) + kid({ x: 306, y: 220, s: .6, jersey: '#7fb8a4', stripes: false, hair: 'long', pose: 'wave', expr: 'smile', flip: true }),
    html: nar('새벽 4시쯤 · 파루 33번', 48) + R('성문을 열어라!', 38) },
  { svg: `<rect width="200" height="300" fill="#2a3a78"/><rect x="200" width="200" height="300" fill="#ffd9a0"/><line x1="200" y1="0" x2="200" y2="300" stroke="${INK}" stroke-width="4"/>` + stars(14, 9, 200, 90) + COUNT + pika({ x: 200, y: 262, s: .6, expr: 'wink' }), over: COUNT,
    html: `<div class="b box t-bl" style="left:16%;top:2%;width:68%">숫자마다 하늘 이야기가 있어!</div>` },
  { svg: `<rect width="400" height="300" fill="#8fd0f5"/>` + sunny(200, 62, 20) + `<path d="M 0 170 Q 200 140 400 170 V 300 H 0 Z" fill="#5fae5a" ${S}/><path d="M 60 300 L 200 196 L 340 300 Z" fill="#d9a86c" ${S}/>` + kid({ x: 200, y: 186, s: .66, jersey: '#22242c', cap: '#22242c', stripes: false, pose: 'raise', expr: 'talk' }) + aiden({ x: 74, y: 222, s: .74, pose: 'pitch', expr: 'grin' }) + ryan({ x: 334, y: 222, s: .74, expr: 'happy', flip: true }),
    html: L('파루는 “플레이볼!”', 46) + R('인정은 “경기 끝!”', 45) },
  Object.assign(ending('N01', '파루', '#e8943a', '새해 종도 파루처럼 33번이네!'), { over: dexCard(200, 160, .8, 'N01', '파루', '#e8943a', -5) })
];
renderPanels(withImg('2026-12-29-ny', PANELS));
