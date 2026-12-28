import fs from 'fs';import {geoOrthographic,geoMercator,geoPath,geoCircle,geoDistance} from 'd3-geo';import * as topo from 'topojson-client';
const sun=JSON.parse(fs.readFileSync('sun.json'));const R=f=>JSON.parse(fs.readFileSync('node_modules/world-atlas/'+f));
const f1=s=>s?s.replace(/-?\d+\.\d+/g,x=>(+x).toFixed(1)):'';
const night=k=>geoCircle().center([sun[k][0]+180,-sun[k][1]]).radius(90-.8333).precision(.5)();
const w=R('countries-110m.json');const C=[131,26],r=104,cx=196,cy=184;
const g=geoOrthographic().rotate([-C[0],-C[1]]).scale(r).translate([cx,cy]).clipAngle(90).precision(.3);const gp=geoPath(g);
const out={land:f1(gp(topo.feature(w,w.objects.land))),korea:f1(gp({type:'FeatureCollection',features:topo.feature(w,w.objects.countries).features.filter(d=>['410','408'].includes(d.id))})),
 night:f1(gp(night('726'))),dokdo:g([131.87,37.24]),seoul:g([126.98,37.57])};
// 화면에서 해가 오는 방향
const s=sun['726'].map(d=>d*Math.PI/180),c=C.map(d=>d*Math.PI/180);const dx=Math.cos(s[1])*Math.sin(s[0]-c[0]),dy=Math.cos(c[1])*Math.sin(s[1])-Math.sin(c[1])*Math.cos(s[1])*Math.cos(s[0]-c[0]);const L=Math.hypot(dx,dy);out.sunDir=[dx/L,-dy/L];
const h=R('countries-10m.json');const m=geoMercator().center([129.05,36.02]).scale(2760).translate([200,170]).clipExtent([[-6,-6],[406,346]]);const mp=geoPath(m);
const cs=topo.feature(h,h.objects.countries).features;const pick=id=>f1(mp({type:'FeatureCollection',features:cs.filter(d=>id.includes(d.id))}));
out.kr=f1(mp(topo.merge(h,h.objects.countries.geometries.filter(d=>['410','408'].includes(d.id)))));out.jp=pick(['392']);
for(const k of ['726','731','747'])out['n'+k]=f1(mp(night(k)));
out.pts=Object.fromEntries(Object.entries({독도:[131.87,37.24],간절곶:[129.36,35.36],서울:[126.98,37.57],인천:[126.6,37.45],울릉:[130.86,37.5],부산:[129.08,35.18]}).map(([k,v])=>[k,m(v).map(x=>+x.toFixed(1))]));
fs.writeFileSync('out.json',JSON.stringify(out));for(const k in out)console.log(k,typeof out[k]==='string'?out[k].length+' '+out[k].slice(0,60):JSON.stringify(out[k]));
