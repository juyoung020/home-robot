"""배선 설명서 HTML 만들기. draw_wiring.py 가 만든 img/w_*.png 와 img/wires.json 을 읽어 배선_설명서.html 을 쓴다."""
import html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, 'img', 'wires.json'), encoding='utf-8'))
SRC = open(os.path.join(HERE, 'draw_wiring.py'), encoding='utf-8').read()
TITLE = dict(re.findall(r"d = D\('([^']+)', '([^']+)'\)", SRC))  # 제목 → 한 줄 설명
ORDER = [t for t in re.findall(r"d = D\('([^']+)'", SRC)]
esc = html.escape


def card(i, key, title):
    e = W[key]
    sub = TITLE.get(title, '')
    parts = ''.join(f'<li><b>{esc(str(q))}</b> {esc(n)}</li>' for n, q in e['parts'])
    rows = ''.join(f'<tr><td>{r["n"]}</td><td>{esc(r["from"])}</td><td>{esc(r["to"])}</td><td>{esc(r["spec"])}</td></tr>' for r in e['rows'])
    todo = ''.join(f'<li><label><input type="checkbox" data-k="{key}-{j}"><span>{esc(t)}</span></label></li>' for j, t in enumerate(e['steps']))
    no, name = title.split('. ', 1)
    return f'''<section class="step" id="{key}"><div class="no">{no.replace('배선 ', '')}</div><h2>{esc(name)}</h2><p class="sub">{esc(sub)}</p>
<div class="pic"><a href="img/{key}.png"><img src="img/{key}.png" alt="{esc(title)}" loading="lazy"></a><p class="tap">그림을 누르면 크게 열립니다. 회색 핀은 이 단계에서 쓰지 않습니다.</p></div>
<div class="body"><div><h3>순서</h3><ol class="todo">{todo}</ol><p class="warn">{esc(e['warn'])}</p></div>
<aside><h3>이 단계에 쓰는 것</h3><ul class="pl">{parts}</ul></aside></div>
<details><summary>선 표 ({len(e['rows'])}가닥)</summary><table><tr><th>선</th><th>출발</th><th>도착</th><th>선 굵기·색</th></tr>{rows}</table></details></section>'''


cards = [card(i, f'w_{i + 1:02d}', t) for i, t in enumerate(ORDER)]
toc = ''.join(f'<li><a href="#w_{i + 1:02d}">{esc(t)}</a></li>' for i, t in enumerate(ORDER))
doc = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>집안일 로봇 v6 배선 설명서</title>
<style>
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:#f4f3ef;color:#1b1d21;font:16px/1.55 "Pretendard","Malgun Gothic",system-ui,sans-serif;word-break:keep-all}}
.wrap{{max-width:1100px;margin:0 auto;padding:0 14px}}
header{{padding:28px 0 10px}} h1{{font-size:clamp(26px,5vw,42px);margin:0 0 6px;letter-spacing:-.02em}}
.lead{{color:#5d6470;margin:0}} a{{color:#1d5fa8}}
.box{{background:#fff;border:1px solid #e2e2dd;border-radius:12px;padding:16px;margin:0 0 16px}}
.legend{{display:flex;flex-wrap:wrap;gap:14px;font-size:14px}} .legend i{{display:inline-block;width:22px;height:4px;margin-inline-end:6px;vertical-align:4px}}
section.step{{background:#fff;border:1px solid #e2e2dd;border-radius:14px;margin:0 0 18px;padding:18px}}
.no{{font-size:56px;font-weight:800;line-height:1;float:left;margin:-4px 14px 0 0}}
h2{{margin:6px 0 4px;font-size:21px}} .sub{{color:#5d6470;margin:0 0 12px;font-size:15px}} h3{{font-size:13px;color:#5d6470;margin:0 0 6px;font-weight:600}}
.pic{{clear:both}} .pic img{{width:100%;display:block;border:1px solid #eee;border-radius:8px}} .tap{{font-size:12.5px;color:#5d6470;margin:4px 0 12px}}
.body{{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:16px;align-items:start}}
@media(max-width:760px){{.body{{grid-template-columns:1fr}}.no{{font-size:44px}}}}
.pl{{margin:0;padding-inline-start:18px;font-size:14.5px}} .pl b{{margin-inline-end:4px}}
.warn{{border-inline-start:5px solid #c0392b;background:#fdf0ee;padding:9px 12px;border-radius:0 8px 8px 0;margin:12px 0 4px;font-size:15px}}
.warn::before{{content:"주의  ";font-weight:700;color:#c0392b}}
ol.todo{{margin:0;padding:0;list-style:none}}
ol.todo li{{border-top:1px solid #eee}} ol.todo label{{display:grid;grid-template-columns:26px 1fr;gap:8px;padding:9px 0;cursor:pointer}}
ol.todo input{{width:20px;height:20px;margin:2px 0 0;accent-color:#2f8f5b}} ol.todo input:checked+span{{color:#999;text-decoration:line-through}}
details{{margin-top:12px}} summary{{cursor:pointer;color:#1d5fa8;font-size:15px}}
table{{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:8px}} td,th{{text-align:start;padding:5px 7px;border-bottom:1px solid #eee;vertical-align:top}} th{{color:#5d6470;font-weight:600}}
footer{{color:#5d6470;font-size:13px;padding:10px 0 40px}}
@media print{{body{{background:#fff}}section.step{{break-inside:avoid;border:0}}ol.todo input{{display:none}}}}
</style></head><body><div class="wrap">
<header><h1>집안일 로봇 v6 배선 설명서</h1><p class="lead">부품마다 데이터시트·판매 사진에 있는 핀을 판 위 실제 자리 그대로 모두 그렸습니다. 선마다 번호가 있고, 아래 선 표에 출발 핀과 도착 핀이 있습니다.</p>
<p class="lead"><a href="../설명서/조립_설명서.html">← 조립 설명서</a></p></header>
<div class="box"><div class="legend"><span><i style="background:#d62728"></i>+ 전원</span><span><i style="background:#111"></i>GND, -</span><span><i style="background:#e6b800"></i>변환기 출력(노랑 선) · 홀 노랑</span><span><i style="background:#1f5fbf"></i>신호</span><span><i style="background:#8e44ad"></i>신호 둘째</span><span><i style="background:#999"></i>USB 선</span></div></div>
<div class="box" id="all"><h3>전체 배선도(한 장)</h3><a href="img/w_all.png"><img src="img/w_all.png" alt="전체 배선도" style="width:100%;display:block;border:1px solid #eee;border-radius:8px"></a><p class="tap">모든 부품·모든 핀·선 97가닥을 한 장에 그렸습니다. 선 번호 "3-8" 은 아래 배선 3 의 선 8 입니다. 누르면 원본 크기(4300 × 3700)로 열려 확대해 볼 수 있습니다.</p></div>
<div class="box"><h3>순서</h3><ol style="margin:0;padding-inline-start:20px">{toc}</ol></div>
<div class="box"><h3>준비할 공구</h3><p style="margin:0">납땜 인두 · 열풍기 또는 라이터(열수축) · 와이어 스트리퍼 · 압착기 · 작은 일자 드라이버(단자대) · 멀티미터.</p></div>
<div class="box"><h3>시작 전에</h3><ol style="margin:0;padding-inline-start:20px">
<li>배터리 XT90 은 배선 1~8 을 다 마칠 때까지 꽂지 않습니다.</li>
<li>그림에서 "확인" 이 붙은 핀은 판매 글·사진으로 자리를 못 정한 것입니다. 부품의 실크 글자나 멀티미터로 먼저 확인합니다.</li>
<li>선은 순서 목록의 선 번호대로 하나씩 잇고 체크합니다. 체크는 이 기기에 저장됩니다.</li></ol></div>
{''.join(cards)}
<footer>그림은 배선/draw_wiring.py 로 만들었습니다. <button id="rs" style="font:inherit;font-size:13px">체크 모두 지우기</button></footer>
</div>
<script>
const K='home-robot-v6-wiring';let S={{}};try{{S=JSON.parse(localStorage.getItem(K)||'{{}}')||{{}}}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(K,JSON.stringify(S))}}catch(e){{}}}};
document.querySelectorAll('input[data-k]').forEach(c=>{{c.checked=!!S[c.dataset.k];c.onchange=()=>{{if(c.checked)S[c.dataset.k]=1;else delete S[c.dataset.k];save()}}}});
document.getElementById('rs').onclick=()=>{{S={{}};save();document.querySelectorAll('input[data-k]').forEach(c=>c.checked=false)}};
</script></body></html>'''
open(os.path.join(HERE, '배선_설명서.html'), 'w', encoding='utf-8').write(doc)
print('배선_설명서.html', len(cards), '단계')
