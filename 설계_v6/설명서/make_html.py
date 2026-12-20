# 조립 설명서 HTML 을 만든다: 단계마다 그림(img/step_XX.jpg) + 이번에 쓰는 부품(낱개 그림과 수) + 나사(실제 길이 비율 그림과 수) + 짧은 설명.
# 실행: python -X utf8 make_html.py   -> 조립_설명서.html (img/ 와 같은 폴더에서 연다)
import os, re, json, collections, html
HERE = os.path.dirname(os.path.abspath(__file__))
SP = json.load(open(os.path.join(HERE, 'img', 'steps_parts.json'), encoding='utf-8'))
KIND = {k: v.get('kind') for k, v in json.load(open(os.path.join(HERE, '..', 'out', '부품_기록.json'), encoding='utf-8')).items()}
KIND['팔받침'] = '출력'

NAME = {'옆세로대_2040_L530': '옆 세로대 (2040, 530)', '앞가로대_2040_L400': '앞 가로대 (2040, 400)', '뒤가로대_2040_L230': '뒤 가로대 (2040, 230)',
        '기둥받침대_2040_L230': '기둥 받침대 (2040, 230)', '브래킷_2020': 'ㄴ자 브래킷', '캐스터_100': '캐스터 100', '축받침_2040_L80': '축 받침 (2040, 80)',
        '이음판_2구멍': '일자 이음판', '허브모터바퀴_8인치': '허브 모터 바퀴', '축깔판': '알루미늄 깔판(이음판)', '축누름틀': '축 누름틀', '넘어짐막이': '넘어짐 막이',
        '뒤롤러': '굴림 바퀴', '기둥_2040_L800': '기둥 (2040, 800)', '레일_MGN12_L800': '레일 MGN12 800', '블록_MGN12H': '블록 MGN12H', '이동판': '이동판',
        '기둥머리': '기둥 머리', '승강모터받침': '승강 모터 받침', '승강모터_NEMA17_폐루프': '승강 모터', '커플러_5-8': '커플러 5-8', '승강나사_T8_L750': '승강 나사 T8',
        '축칼라_8': '축 칼라', '베어링_608': '베어링 608', '나사덮개': '나사 덮개', '나사너트_T8': '황동 너트 T8', '너트받침': '너트 받침',
        '스위치받침': '아래 스위치 받침', '끝스위치_아래': '끝 스위치', '스위치팔': '위 스위치 팔', '끝스위치_위': '끝 스위치', '기둥뒤판': '기둥 뒤판',
        '이동부살_2040_L160': '세로 살 (2040, 160)', '어깨막대_2040_L420': '어깨 막대 (2040, 420)', '팔받침': '팔 받침', '카메라대_2020_L260': '카메라 대 (2020, 260)',
        '카메라머리받침': '카메라 머리 받침', '서보_STS3215': '끄덕임 서보', '카메라요람': '카메라 요람', '카메라_D435': 'D435', '보드받침': '보드 받침',
        '서보보드': '서보 보드', 'USB허브': 'USB 허브', '체인팔': '체인 팔', '케이블체인_10x15': '케이블 체인', '팔_SO101': 'SO-101 팔',
        '배터리걸이_왼': '배터리 걸이 (왼)', '배터리걸이_오른': '배터리 걸이 (오른)', '전장판_왼': '전장판 (왼)', '전장판_오른': '전장판 (오른)',
        '컴퓨터_Pi5_NPU': '라즈베리파이 5 + NPU', '구동보드_2축': '구동 보드 ODESC', '강압기_12V': '12 V 정전압기', '강압기_5V': '5 V 강압기', '승압기_24V': '24 V 승압기',
        '제동저항': '제동 저항', '퓨즈릴레이': '퓨즈·릴레이', '관성센서': '관성 센서', '배터리_12V20Ah': '배터리 12.8 V', '배터리막이': '배터리 막이',
        '조작판': '조작판', '전원스위치': '전원 스위치', '비상정지버튼': '비상 정지 버튼', '뒤덮개_왼': '뒤 덮개 (왼)', '뒤덮개_오른': '뒤 덮개 (오른)', '바구니': '짐칸 상자',
        '앞범퍼': '앞 범퍼', '접점볼트': '황동 접점 볼트', '충전대': '충전대', '충전핀': '황동 접점 볼트', '충전대스위치': '마이크로 스위치', '스위치캠': '스위치 캠'}

# 단계마다: 나사 [(종류, 규격, 수)], 할 일, 주의. 종류: bolt(머리 모양 'cap'|'button'|'flat'|'hex'), nut, tnut(홈 너트), washer, spring, screw(나사못)
STEP = [
 ([('tnut', 'M5 사각 너트', 20), ('bolt:button', 'M5 × 8', 20)],
  ['평평한 바닥에 프로파일 7개를 엎어 놓는다. 기둥 받침대는 두 줄을 붙여 놓는다.',
   '브래킷 10개를 M5 × 8 로 문다. 직각자로 네 귀를 맞춘 뒤 조인다.'],
  '사각 너트는 홈 끝에서만 들어간다. 프로파일을 맞대기 전에, 그 홈에 조일 볼트 수만큼 너트를 먼저 밀어 넣는다(뒤 단계에서 쓸 너트까지). 빠뜨리면 홈 앞에서 넣는 스프링 너트를 쓴다.'),
 ([('bolt:button', 'M5 × 8', 8), ('washer', 'M5 와셔', 8)], ['뼈대를 뒤집어 캐스터 2개를 앞 가로대 밑면에 단다.'], None),
 ([('bolt:button', 'M5 × 8', 8)], ['축 받침을 옆 세로대 밑면의 축 자리에 겹쳐 놓는다.', '안쪽 면에서 이음판 2장으로 세로대와 잇는다.'], None),
 ([('bolt:hex', 'M5 × 50', 8), ('washer', '스프링 와셔 + 큰 와셔', 8)],
  ['축 누름틀의 홈 바닥에 알루미늄 깔판을 깐다.', '바퀴 축의 깎인 면을 위로 해서 축 받침 밑면에 대고, 누름틀을 밑에서 받친다. 모터 선은 안쪽으로.',
   'M5 × 50 4개를 대각선 순서로 0.75 N·m 까지 조인다. 누름틀과 축 받침 사이에 2 mm 틈이 고르게 남아야 한다.', '바퀴를 손으로 돌려 축이 따라 돌지 않는지 본다.'], None),
 ([('bolt:hex', 'M5 × 10', 4), ('washer', 'M5 와셔', 4), ('bolt:button', '황동 M5 × 50', 2), ('nut', 'M5 너트', 4)],
  ['굴림 바퀴를 황동 볼트로 넘어짐 막이에 끼운다. 머리는 안쪽, 너트 두 개를 서로 맞조인다(바퀴는 손으로 돌 만큼).', '넘어짐 막이를 세로대 뒤끝 밑면에 단다.',
   '뼈대를 바로 세웠을 때 굴림 바퀴가 바닥에서 30 mm 떠 있는지 본다.'], None),
 ([('tnut', 'M3 홈 너트', 32), ('bolt:cap', 'M3 × 8', 32), ('bolt:button', 'M5 × 8', 12)],
  ['기둥 앞면에 레일을 M3 로 살짝 문다(구멍 하나 건너 하나).', '기둥을 기둥 받침대 위에 세우고 브래킷 3개씩으로 잡는다.'], '레일 볼트는 아직 끝까지 조이지 않는다. 7단계에서 이동판을 움직여 자리를 잡은 뒤 조인다.'),
 ([('bolt:cap', 'M3 × 10', 16)],
  ['블록 4개를 이동판 뒷면에 살짝 물고, 이동판째 레일 위에서 끼워 내린다.', '위아래로 몇 번 움직이며 레일 볼트를 밑에서부터 조이고, 그다음 블록 볼트를 조인다.'],
  '블록을 레일에서 빼면 쇠구슬이 쏟아진다. 레일 끝에서 블록이 빠지지 않게 손으로 막는다.'),
 ([('bolt:hex', 'M5 × 10', 4)], ['기둥 머리를 두 기둥 위에 씌워 간격을 잡는다.', '비상 정지 버튼을 기둥 머리 윗면 구멍에 꽂고 뒤에서 링 너트로 조인다.'], '비상 정지 버튼은 주행·승강 모터 전원만 끊는다. 팔과 컴퓨터는 켜진 채로 남아 든 물건을 떨어뜨리지 않는다.'),
 ([('bolt:cap', 'M3 × 10', 4), ('bolt:hex', 'M5 × 10', 4)],
  ['작업대에서 먼저: 승강 모터에 24 V 를 넣고 화면과 버튼으로 통신 주소, 전류, 끝 스위치 입력을 정한다.', '모터를 받침에 달고, 받침을 기둥 받침대에 단다. 커플러를 끼운다.'],
  '로봇에 단 뒤에는 모터 버튼에 손이 닿지 않는다. 설정을 먼저 한다.'),
 ([('bolt:cap', 'M3 × 10', 2)],
  ['나사를 위에서 넣는다: 아래 칼라 → 기둥 머리의 베어링 → 위 칼라.', '칼라가 베어링 바깥 고리에 닿지 않는지 손으로 돌려 본다. 나사 덮개를 덮는다.'], None),
 ([('bolt:cap', 'M3 × 25', 4), ('nut', 'M3 너트', 4), ('bolt:hex', 'M4 × 25', 4), ('washer', 'M4 와셔', 4), ('nut', 'M4 너트', 4)],
  ['황동 너트를 너트 받침에 달고, 너트 받침을 이동판 뒷면에 단다.', '나사를 돌려 너트를 문 뒤 커플러를 조인다.'], None),
 ([('bolt:button', 'M5 × 8', 2), ('bolt:cap', 'M2 × 14', 2), ('nut', 'M2 너트', 2)],
  ['끝 스위치를 받침의 벽에 M2 로 물린다(긴 구멍, 지렛대는 앞, 경첩은 위).', '받침을 기둥 받침대 윗면 왼쪽에 단다.'], None),
 ([('bolt:hex', 'M5 × 10', 2), ('bolt:cap', 'M2 × 14', 2), ('nut', 'M2 너트', 2)],
  ['끝 스위치를 팔의 벽에 M2 로 물린다(지렛대는 앞, 경첩은 아래).', '팔을 왼쪽 기둥 바깥 홈, 높이 775 쯤에 단다.',
   '나사를 손으로 돌려 이동판을 끝에서 끝까지 보내며 두 스위치가 눌리는지 본다. 위 것은 785 쯤에서 눌리게 팔을 홈 따라 민다.'], None),
 ([('bolt:button', 'M5 × 8', 16)], ['기둥 뒤판 4장을 기둥 뒷면에 단다.'], None),
 ([('bolt:button', 'M5 × 8', 16), ('bolt:hex', 'M5 × 16', 26), ('washer', 'M5 와셔', 26)],
  ['어깨 막대 두 줄을 나란히 붙이고 팔 받침 2개를 얹어 M5 × 16 8개씩으로 조인다. 양 끝면이 한 평면이 되게.',
   '세로 살 2개를 브래킷으로 어깨 막대에 묶고, 이 덩어리를 이동판 앞면에 단다.'], None),
 ([('bolt:hex', 'M5 × 10', 2), ('bolt:cap', 'M3 × 6', 2)], ['카메라 대를 세우고 머리 받침, 끄덕임 서보, 요람, D435 를 차례로 단다.'], 'D435 의 나사 구멍은 3 mm 까지만 들어간다. M3 × 6 보다 긴 나사를 쓰지 않는다.'),
 ([('bolt:button', 'M5 × 8', 4)], ['보드 받침을 세로 살 바깥 면에 달고 서보 보드를 얹는다.', 'USB 허브를 카메라 대 뒷면에 단다.'], None),
 ([('bolt:cap', 'M3 × 20', 2), ('bolt:cap', 'M3 × 10', 2), ('bolt:cap', 'M3 × 6', 2), ('nut', 'M3 너트', 4)],
  ['체인 팔을 이동판 뒷면에 단다.', '체인의 한 끝은 체인 팔에, 다른 끝은 밑에서 둘째 뒤판(높이 530)에 단다. 체인에는 USB 3 선 하나와 12 V 선 한 쌍만 지난다.',
   '이동판을 끝에서 끝까지 움직여 체인이 당겨지지 않는지 본다.'], None),
 ([('bolt:flat', 'M4 × 25 접시', 8)], ['팔 2개를 팔 받침에 단다.', '서보 선은 바로 뒤의 서보 보드로, 보드 USB 와 카메라 USB 는 허브로.'], None),
 ([('bolt:hex', 'M5 × 12', 12)], ['배터리 걸이 2개를 옆 세로대 위에 얹고, 전장판 2장을 그 위에 겹쳐 함께 조인다.'], None),
 ([('bolt:cap', 'M3 × 8', 24), ('nut', 'M3 너트', 24)],
  ['전장판에 전기 부품을 단다. 관성 센서는 구동 축 가운데 위에, 화살표를 앞으로.', '배선은 전원 그림(README)대로. 선은 납땜하고 열수축 튜브를 씌운다.'],
  '배선하는 동안 배터리를 꽂지 않는다.'),
 ([('bolt:hex', 'M5 × 12', 2)], ['배터리를 뒤에서 걸이 사이로 밀어 넣는다(단자가 앞).', '배터리 막이를 뒤 가로대 밑면에 단다.'], None),
 ([('bolt:button', 'M5 × 8', 4), ('washer', 'M5 와셔', 4)], ['조작판에 전원 스위치를 꽂고, 뒤 가로대 위에 단다.'], None),
 ([('bolt:hex', 'M5 × 10', 2)], ['뒤 덮개의 뒤 갈고리를 전장판 뒤끝 밑에 걸고 앞을 내린 뒤 옆 귀의 볼트를 조인다.', '짐칸 상자를 덮개 위에 벨크로로 붙인다.'], None),
 ([('bolt:hex', 'M5 × 12', 2), ('nut', 'M5 너트', 2)],
  ['황동 볼트 2개를 범퍼 양 끝에서 가로 홈으로 밀어 넣고, 안쪽 끝에 충전 선 고리 단자를 너트로 조인다.', '범퍼를 앞 가로대에 단다.'], None),
 ([('spring', '압축 스프링', 2), ('nut', 'M5 너트', 4)],
  ['황동 볼트에 스프링을 끼워 충전대 앞 구멍에 넣는다. 볼트 머리가 앞면에서 15 mm 나오게 멈춤 너트를 맞춘다.',
   '오른쪽 볼트: 고리 단자 + 둘째 너트. 왼쪽 볼트: 고리 단자 → 스위치 캠 → 둘째 너트.', '볼트를 눌렀다 놓아 끝까지 돌아오는지 본다.'], None),
 ([('bolt:cap', 'M3 × 16', 2), ('screw', '지름 4 나사못', 4)],
  ['마이크로 스위치를 스위치대 윗면에 눕혀 단다. 볼트를 4~5 mm 누르면 딸깍하게 맞춘다.', '충전대를 벽에 나사못 4개로 단다.',
   '충전기 + 선은 스위치(COM-NO)를 거쳐 왼쪽 볼트에, - 선은 오른쪽 볼트에. 볼트가 눌리지 않을 때 0 V 인지 멀티미터로 잰다.'], None),
]
assert len(STEP) == len(SP), (len(STEP), len(SP))

def part_of(c): return re.sub(r'-\d+$', '', c.split(' ')[-1])

def icon(kind, spec):
    """나사 그림(SVG). 볼트는 길이(mm)를 그대로 비율로 그린다: 1 mm = 2.2 px"""
    k, _, head = kind.partition(':'); s = 2.2
    if k == 'bolt':
        m = re.search(r'M(\d+) × (\d+)', spec); d, L = (int(m.group(1)), int(m.group(2))) if m else (5, 10)
        w = d * s; hl = L * s; hw = d * 1.8 * s; hh = d * 0.8 * s; x0 = 6
        H = {'flat': f'<path d="M{x0} {14-hw/2} L{x0+hh} {14-w/2} L{x0+hh} {14+w/2} L{x0} {14+hw/2}Z"/>',
             'button': f'<path d="M{x0+hh} {14-hw/2} Q{x0-hh*0.4} 14 {x0+hh} {14+hw/2}Z"/>',
             'hex': f'<rect x="{x0}" y="{14-hw/2}" width="{hh}" height="{hw}"/>',
             'cap': f'<rect x="{x0}" y="{14-hw*0.42}" width="{hh*1.2}" height="{hw*0.84}" rx="1.5"/>'}[head or 'hex']
        sx = x0 + hh * (1.2 if head == 'cap' else 1); thr = ''.join(f'<line x1="{sx+i}" y1="{14-w/2}" x2="{sx+i-2}" y2="{14+w/2}"/>' for i in range(4, int(hl), 4))
        return f'<svg width="{sx+hl+8}" height="28" viewBox="0 0 {sx+hl+8} 28">{H}<rect x="{sx}" y="{14-w/2}" width="{hl}" height="{w}" fill="#fff"/><g stroke-width=".7">{thr}</g></svg>'
    if k == 'nut': return '<svg width="28" height="28" viewBox="0 0 28 28"><path d="M8 4h12l6 10-6 10H8L2 14z" fill="#fff"/><circle cx="14" cy="14" r="5" fill="#fff"/></svg>'
    if k == 'tnut': return '<svg width="30" height="28" viewBox="0 0 30 28"><path d="M3 9h24v10H3z" fill="#fff"/><circle cx="15" cy="14" r="3.5" fill="#fff"/></svg>'
    if k == 'washer': return '<svg width="28" height="28" viewBox="0 0 28 28"><circle cx="14" cy="14" r="11" fill="#fff"/><circle cx="14" cy="14" r="5" fill="#fff"/></svg>'
    if k == 'spring': return '<svg width="56" height="28" viewBox="0 0 56 28"><path d="M3 14 L7 5 L13 23 L19 5 L25 23 L31 5 L37 23 L43 5 L49 23 L53 14" fill="none"/></svg>'
    return '<svg width="60" height="28" viewBox="0 0 60 28"><path d="M4 14 L12 8 L12 20Z"/><path d="M12 11h44v6H12z" fill="#fff"/></svg>'

def esc(s): return html.escape(s)

# 전체 부품표(그림 있는 것만)
total = collections.Counter(part_of(c) for st in SP for c in st['new'])
cards = []
for i, (st, (hw, todo, warn)) in enumerate(zip(SP, STEP), 1):
    cnt = collections.Counter(part_of(c) for c in st['new'])
    parts = ''.join(f'<figure class="pt"><img src="img/part_{esc(p)}.png" alt="" loading="lazy"><figcaption><b>× {n}</b>{esc(NAME.get(p, p))}</figcaption></figure>' for p, n in cnt.items())
    hws = ''.join(f'<div class="hw">{icon(k, s)}<span><b>× {n}</b>{esc(s)}</span></div>' for k, s, n in hw)
    lis = ''.join(f'<li><label><input type="checkbox" data-k="s{i}-{j}"><span>{esc(t)}</span></label></li>' for j, t in enumerate(todo))
    w = f'<p class="warn">{esc(warn)}</p>' if warn else ''
    if st['title'] in ('전기 부품', '충전대: 스위치와 캠'):
        w += '<p class="wl">선 잇기는 <a href="../배선/배선_설명서.html">배선 설명서</a>(모든 핀을 실제 자리대로 그린 그림 8장)를 따릅니다.</p>'
    cards.append(f'''<section class="step" id="s{i}"><div class="no">{i}</div><h2>{esc(st["title"])}</h2>
<div class="body"><div class="pic"><img src="img/step_{i:02d}.jpg" alt="{esc(st["title"])} 조립 그림"></div>
<aside><h3>부품</h3><div class="pts">{parts}</div>{f"<h3>나사·너트</h3><div class='hws'>{hws}</div>" if hw else ""}</aside></div>
{w}<ol class="todo">{lis}</ol></section>''')

inv = ''.join(f'<figure class="pt"><img src="img/part_{esc(p)}.png" alt="" loading="lazy"><figcaption><b>× {n}</b>{esc(NAME.get(p, p))}</figcaption></figure>'
              for p, n in total.items())          # 처음 쓰는 단계 순서

doc = f'''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>집안일 로봇 v6 조립 설명서</title>
<style>
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:#f4f3ef;color:#1b1d21;font:16px/1.55 "Pretendard","Malgun Gothic",system-ui,sans-serif;word-break:keep-all}}
.wrap{{max-width:1100px;margin:0 auto;padding:0 14px}}
header{{padding:28px 0 10px}} h1{{font-size:clamp(26px,5vw,42px);margin:0 0 6px;letter-spacing:-.02em}}
.lead{{color:#5d6470;margin:0}}
.cover{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:16px 0}}
.cover img{{width:100%;background:#fff;border-radius:12px;border:1px solid #e2e2dd}}
.box{{background:#fff;border:1px solid #e2e2dd;border-radius:12px;padding:16px;margin:0 0 16px}}
.legend{{display:flex;flex-wrap:wrap;gap:14px;font-size:14px}} .legend i{{display:inline-block;width:14px;height:14px;border-radius:3px;margin-inline-end:5px;vertical-align:-2px;border:1px solid #0003}}
.pts{{display:grid;grid-template-columns:repeat(auto-fill,minmax(112px,1fr));gap:8px}}
.pt{{margin:0;background:#fafaf8;border:1px solid #ecebe6;border-radius:8px;padding:6px;text-align:center}}
.pt img{{width:100%;height:76px;object-fit:contain}}
.pt figcaption{{font-size:12.5px;line-height:1.3}} .pt b{{display:block;font-size:15px}}
.hws{{display:flex;flex-direction:column;gap:6px}}
.hw{{display:flex;align-items:center;gap:10px;font-size:13.5px}} .hw svg{{flex:none;fill:#d9dde3;stroke:#222;stroke-width:1.4;overflow:visible}} .hw b{{margin-inline-end:6px;font-size:15px}}
section.step{{background:#fff;border:1px solid #e2e2dd;border-radius:14px;margin:0 0 18px;padding:18px;position:relative}}
.no{{font-size:56px;font-weight:800;line-height:1;color:#1b1d21;float:left;margin:-4px 14px 0 0}}
h2{{margin:6px 0 12px;font-size:22px}} h3{{font-size:13px;color:#5d6470;margin:0 0 6px;font-weight:600}}
.body{{clear:both;display:grid;grid-template-columns:minmax(0,2.1fr) minmax(0,1fr);gap:16px;align-items:start}}
.pic img{{width:100%;display:block}}
aside h3+.hws{{margin-bottom:0}} aside .pts+h3{{margin-top:14px}}
@media(max-width:760px){{.body,.cover{{grid-template-columns:1fr}}.no{{font-size:44px}}}}
.warn{{border-inline-start:5px solid #c0392b;background:#fdf0ee;padding:9px 12px;border-radius:0 8px 8px 0;margin:12px 0 4px;font-size:15px}}
.warn::before{{content:"주의  ";font-weight:700;color:#c0392b}}
ol.todo{{margin:12px 0 0;padding:0;list-style:none;counter-reset:t}}
ol.todo li{{border-top:1px solid #eee}} ol.todo label{{display:grid;grid-template-columns:26px 1fr;gap:8px;padding:9px 0;cursor:pointer}}
ol.todo input{{width:20px;height:20px;margin:2px 0 0;accent-color:#2f8f5b}} ol.todo input:checked+span{{color:#999;text-decoration:line-through}}
table{{width:100%;border-collapse:collapse;font-size:14px}} td,th{{text-align:start;padding:6px 8px;border-bottom:1px solid #eee;vertical-align:top}} th{{color:#5d6470;font-weight:600;font-size:13px}}
a{{color:#1d5fa8}} .wl{{background:#eef4fb;border-radius:8px;padding:9px 12px;margin:12px 0 4px;font-size:15px}}
footer{{color:#5d6470;font-size:13px;padding:10px 0 40px}}
@media print{{body{{background:#fff}}section.step{{break-inside:avoid;border:0}}ol.todo input{{display:none}}}}
</style></head><body><div class="wrap">
<header><h1>집안일 로봇 v6 조립 설명서</h1><p class="lead"><a href="../배선/배선_설명서.html">배선 설명서 →</a></p><p class="lead">그림마다 이번에 붙일 부품만 색이 있고, 이미 붙인 부품은 옅은 회색입니다. 파란 점선과 화살표는 부품이 들어가는 방향입니다.</p></header>
<div class="cover"><img src="img/cover_front.jpg" alt="완성 모습 앞"><img src="img/cover_side.jpg" alt="완성 모습 옆"></div>
<div class="box"><div class="legend"><span><i style="background:#8cadd9"></i>알루미늄·금속 기성품</span><span><i style="background:#f59e38"></i>3D 출력 부품(실물은 검정)</span><span><i style="background:#54ad99"></i>전기 부품</span><span><i style="background:#6b7079"></i>모터·바퀴</span><span><i style="background:#e6e6e6"></i>이미 붙인 부품</span></div></div>
<div class="box"><h3>준비할 공구</h3><p style="margin:0">육각 렌치 2, 2.5, 3, 4 · 십자 드라이버 · 직각자 · 버니어 캘리퍼스 · 납땜 인두 · 멀티미터. 드릴과 톱은 쓰지 않습니다.</p></div>
<div class="box"><h3>시작 전에</h3><ol style="margin:0;padding-inline-start:20px">
<li>상자를 열어 아래 부품 목록과 수량을 맞춥니다. 프로파일은 줄자로 길이를 잽니다.</li>
<li>받은 부품을 재서 그림의 값과 맞는지 봅니다: 허브 모터 축 깎인 면 6.75, 타이어 지름 200, 캐스터 높이 126.75, 배터리 181 × 77 × 170, 이음판 두께 4. 다르면 출력 부품을 고친 뒤에 뽑습니다.</li>
<li>출력 부품 27종을 뽑습니다(놓는 방향·설정은 출력_안내.md). 축 누름틀·배터리 걸이·배터리 막이·전장판·뒤 덮개는 2번을 잰 뒤에 뽑습니다.</li>
<li>나사는 종류별로 통에 나눠 둡니다. 단계마다 오른쪽에 쓰는 나사와 수, 실제 길이 비율의 그림이 있습니다.</li></ol></div>
<div class="box"><h3>전체 부품</h3><div class="pts">{inv}</div></div>
{''.join(cards)}
<section class="step" id="first"><div class="no">✓</div><h2>첫 전원 넣기</h2>
<p class="warn" style="clear:both">바퀴를 바닥에서 띄우고 넣습니다. 이상한 냄새나 열이 나면 바로 배터리 커넥터(XT90)를 뽑습니다.</p>
<ol class="todo">{''.join(f'<li><label><input type="checkbox" data-k="f-{j}"><span>{esc(t)}</span></label></li>' for j, t in enumerate([
 '주 퓨즈를 뺀 채 XT90 을 꽂고, 퓨즈 자리에서 극성과 전압을 잰다.', '퓨즈를 꽂고 전원 스위치를 켠다. 5 V, 12 V, 24 V 출력을 각각 잰다.',
 '라즈베리파이가 켜지고 USB 장치(허브, 카메라, 서보 보드, RS485, 구동 보드)가 다 잡히는지 본다.', '구동 보드에 바퀴당 전류 제한 10 A, 저전압 차단 10.5 V 를 넣는다.',
 '비상 정지 버튼을 20번 눌렀다 풀며, 누른 상태에서 구동 보드 전원 단자가 0 V 인지 잰다.', '비상 정지를 누른 채 바퀴를 손으로 돌려 무겁게 도는지 본다(제동 릴레이).',
 '승강을 천천히 움직여 끝 스위치에서 서는지 본다.', '바퀴를 띄운 채 느리게 돌려 방향을 확인한 뒤 바닥에 내린다.', '충전대에 밀어 붙여 충전 전류가 흐르는지 본다.']))}</ol></section>
<footer>그림은 솔리드웍스 모델에서 바로 만들었습니다(설명서/render.py). 나사 그림은 길이 비율을 맞췄고 굵기는 그림용입니다. <button id="rs" style="font:inherit;font-size:13px">체크 모두 지우기</button></footer>
</div>
<script>
const K='home-robot-v6-manual';let S={{}};try{{S=JSON.parse(localStorage.getItem(K)||'{{}}')||{{}}}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(K,JSON.stringify(S))}}catch(e){{}}}};
document.querySelectorAll('input[data-k]').forEach(c=>{{c.checked=!!S[c.dataset.k];c.onchange=()=>{{if(c.checked)S[c.dataset.k]=1;else delete S[c.dataset.k];save()}}}});
document.getElementById('rs').onclick=()=>{{S={{}};save();document.querySelectorAll('input[data-k]').forEach(c=>c.checked=false)}};
</script></body></html>'''
open(os.path.join(HERE, '조립_설명서.html'), 'w', encoding='utf-8').write(doc)
print('조립_설명서.html', len(cards), '단계')
