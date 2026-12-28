import json,re
o=json.load(open('out.json'))
def thin(s,d,minr):
    res=''
    for sub in re.findall(r'M[^M]*',s):
        pts=[tuple(map(float,p)) for p in re.findall(r'(-?[\d.]+),(-?[\d.]+)',sub)]
        if not pts: continue
        w=max(p[0] for p in pts)-min(p[0] for p in pts);h=max(p[1] for p in pts)-min(p[1] for p in pts)
        if max(w,h)<minr: continue
        k=[pts[0]]
        for p in pts[1:]:
            if (p[0]-k[-1][0])**2+(p[1]-k[-1][1])**2>=d*d:k.append(p)
        if len(k)<3: continue
        n=lambda v:('%.1f'%v).rstrip('0').rstrip('.')
        res+='M'+'L'.join(n(a)+' '+n(b) for a,b in k)+'Z'
    return res
r={'LAND':thin(o['land'],1.6,2),'KOREA':thin(o['korea'],.8,1),'NIGHT':thin(o['night'],4,1),'KR':thin(o['kr'],2.0,3.2),'JP':thin(o['jp'],2.4,4),'N726':thin(o['n726'],1,1),'N731':thin(o['n731'],1,1),'N747':thin(o['n747'],1,1)}
for k in r: print(k,len(r[k]))
open('consts.js','w').write("/* 4·5컷 지도: scripts/sunrise_map 계산 결과 (Natural Earth 해안선, 2027-01-01 7:26·7:31·7:47 KST 햇빛 경계) */\n"+"\n".join(f"const {k} = '{v}';" for k,v in r.items())+"\n")
