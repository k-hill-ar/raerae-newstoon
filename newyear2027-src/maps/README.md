4화 4·5컷 지도 계산. 해안선은 Natural Earth(npm `world-atlas`), 햇빛 경계는 해 고도 −0.833°(해발 0m)를 기준으로 했다.
`sun.json`은 2027-01-01 7:26·7:31·7:47(한국 시각)에 해가 바로 위에 있는 곳의 경도·위도(PyEphem 계산).
다시 만들기: `npm i d3-geo topojson-client world-atlas` → `node gen.mjs` → `python3 thin.py` → `consts.js` 내용을 `../04.js`에 넣는다.
