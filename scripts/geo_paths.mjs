#!/usr/bin/env node
/* 지도·지구 그림용 정확한 선 만들기 (Natural Earth 해안선 + 햇빛 경계 계산). 결과를 만화 SVG에 붙여 쓴다.
   준비(저장소 밖 폴더): mkdir -p /tmp/geo && cd /tmp/geo && npm init -y && npm i d3-geo topojson-client world-atlas
   지구: node scripts/geo_paths.mjs globe --lon 131 --lat 26 --r 104 --cx 196 --cy 184 [--sun 2026-12-31T22:26:00Z] [--hi 410,408] [--pt 131.87,37.24]
   지도: node scripts/geo_paths.mjs map --lon 129.05 --lat 36.02 --scale 2760 --w 400 --h 340 [--sun ...] [--hi 410,408] [--pt ...]
   출력(JSON): land(모든 땅), hi(고른 나라만), night(해가 아직 안 뜬 쪽), pts(그림 속 위치), sunDir(지구 그림에서 해가 있는 방향)
   --hi 는 나라 번호(ISO 3166 숫자: 한국 410, 북한 408, 일본 392, 미국 840 …). --pt 는 여러 번 쓸 수 있다. */
import { createRequire } from 'module'; import path from 'path';
const dir = process.env.GEO_DIR || '/tmp/geo', req = createRequire(path.join(dir, 'x.js')), a = { pt: [], margin: 6 };
const { geoOrthographic, geoMercator, geoPath, geoCircle, geoArea } = await import(req.resolve('d3-geo')), topo = await import(req.resolve('topojson-client'));
const mode = process.argv[2]; for (let i = 3; i < process.argv.length; i += 2) { const k = process.argv[i].slice(2), v = process.argv[i + 1]; k === 'pt' ? a.pt.push(v.split(',').map(Number)) : a[k] = isNaN(v) ? v : +v; }
/* 해가 바로 위에 있는 곳(경도, 위도): 미국 해군천문대 근사식, 오차 약 0.01도 */
export function subsolar(date) { const R = Math.PI / 180, d = (date - Date.UTC(2000, 0, 1, 12)) / 864e5, g = (357.529 + .98560028 * d) * R, q = 280.459 + .98564736 * d, L = (q + 1.915 * Math.sin(g) + .02 * Math.sin(2 * g)) * R, e = (23.439 - 3.6e-7 * d) * R, ra = Math.atan2(Math.cos(e) * Math.sin(L), Math.cos(L)) / R, gmst = 280.46061837 + 360.98564736629 * d; return [((ra - gmst) % 360 + 540) % 360 - 180, Math.asin(Math.sin(e) * Math.sin(L)) / R]; }
function thin(s, gap, min) { let out = ''; for (const sub of (s || '').match(/M[^M]*/g) || []) { const p = [...sub.matchAll(/(-?[\d.]+(?:e-?\d+)?),(-?[\d.]+(?:e-?\d+)?)/g)].map(m => [+m[1], +m[2]]); if (!p.length) continue; const xs = p.map(q => q[0]), ys = p.map(q => q[1]); if (Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) < min) continue; const k = [p[0]]; for (const q of p) if (Math.hypot(q[0] - k.at(-1)[0], q[1] - k.at(-1)[1]) >= gap) k.push(q); if (k.length > 2) out += 'M' + k.map(q => q.map(v => +v.toFixed(1)).join(' ')).join('L') + 'Z'; } return out; }
const globe = mode === 'globe', w = req(`world-atlas/countries-${globe ? 110 : 10}m.json`), W = a.w || 400, H = a.h || 300, m = a.margin;
const proj = globe ? geoOrthographic().rotate([-a.lon, -a.lat]).scale(a.r).translate([a.cx, a.cy]).clipAngle(90).precision(.3) : geoMercator().center([a.lon, a.lat]).scale(a.scale).translate([W / 2, H / 2]).clipExtent([[-m, -m], [W + m, H + m]]);
const p = geoPath(proj), geoms = w.objects.countries.geometries, hi = String(a.hi || '').split(',').filter(Boolean), g = globe ? [1.6, 2] : [2, 3.2], out = {};
const rest = geoms.filter(d => !hi.includes(d.id));
/* 자료 속 아주 작은 섬 하나가 안팎이 뒤집혀 지구 전체를 덮는다(넓이가 반구보다 큼) → 버린다 */
const near = f => (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates).filter(c => geoArea({ type: 'Polygon', coordinates: c }) < 2 * Math.PI);
out.land = globe ? thin(p(topo.merge(w, rest)), ...g) : rest.map(d => near(topo.feature(w, d)).map(c => thin(p({ type: 'Polygon', coordinates: c }), ...g)).join('')).join('');
if (hi.length) out.hi = thin(p(topo.merge(w, geoms.filter(d => hi.includes(d.id)))), globe ? .8 : 2, globe ? 1 : 3.2);
if (a.sun) { const s = subsolar(new Date(a.sun)); out.subsolar = s; out.night = thin(p(geoCircle().center([s[0] + 180, -s[1]]).radius(90 - .8333).precision(.5)()), 1, 1);
  if (globe) { const r = Math.PI / 180, dl = (s[0] - a.lon) * r, x = Math.cos(s[1] * r) * Math.sin(dl), y = Math.cos(a.lat * r) * Math.sin(s[1] * r) - Math.sin(a.lat * r) * Math.cos(s[1] * r) * Math.cos(dl), l = Math.hypot(x, y); out.sunDir = [x / l, -y / l]; } }
out.pts = a.pt.map(q => proj(q).map(v => +v.toFixed(1)));
console.log(JSON.stringify(out));
