"""렌더 그림에 번호를 찍고 아래에 한글 이름표를 큰 글씨로 쓴다(휴대폰용). 실행: python -X utf8 label_v3.py [view ...]"""
import os, sys, json
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '..', 'out')); STL = os.path.join(OUT, 'stl')
F = lambda n, s: ImageFont.truetype(os.path.join(r'C:\Windows\Fonts', n), s)
B, T, S, N = F('malgunbd.ttf', 38), F('malgunbd.ttf', 54), F('malgun.ttf', 31), F('malgunbd.ttf', 34)
WIRE = [((217, 20, 20), '빨강 = 배터리 36 V·충전'), ((250, 107, 5), '주황 = 12 V 전원'), ((20, 90, 242), '파랑 = 신호(USB·서보 버스·통신)'), ((20, 158, 64), '초록 = 바퀴 모터 선')]
INFO = {
 'front': ('집안일 로봇 v3: 앞', '주행 자세. 키 약 107 cm, 폭 53 cm, 길이 64 cm', '그림_전체_앞.png', None),
 'rear': ('집안일 로봇 v3: 뒤', '덮개는 모두 검은 PLA 출력. 뚜껑은 자석이라 손으로 열림', '그림_전체_뒤.png', None),
 'floor': ('바닥 물건 줍기', '이동부를 맨 아래로 내림. 손끝이 바닥에 닿음(검사함)', '그림_바닥줍기.png', None),
 'table': ('식탁(75 cm) 물건 잡기', '이동부를 745 mm 로 올림', '그림_식탁잡기.png', None),
 'dock': ('충전대에 스스로 들어가 충전', '앞 가로대 끝 접점 2개가 충전대 스프링 접점에 닿음', '그림_충전대.png', None),
 'wiresA': ('전선 길: 뒤 오른쪽에서 (덮개 뗌)', '선은 색으로 구분. 오르내리는 선은 모두 케이블 체인 속', '그림_전선_뒤.png', WIRE),
 'wiresB': ('전선 길: 앞 왼쪽에서 (덮개 뗌)', '바퀴·충전 선은 가로대를 따라 몸통으로 들어감', '그림_전선_앞.png', WIRE),
 'j_base': ('이음새 1: 기둥 밑 (덮개 뗌)', '기둥은 밑(이음쇠 4개)과 허리(가로대+버팀대 2개) 두 높이에서 잡힘', '그림_이음새_기둥밑.png', None),
 'j_wheel': ('이음새 2: 바퀴 축 고정대', '가로대 밑면과 옆면 두 면을 물고 볼트 4개로 조임', '그림_이음새_바퀴.png', None),
 'j_sh': ('이음새 3: 이동부 (기둥 덮개 뗌)', '레일 블록 2개 → 맞춤판 → 등뼈·어깨 막대 → 팔 받침', '그림_이음새_이동부.png', None)}
for key in (sys.argv[1:] or INFO):
    title, sub, fn, legend = INFO[key]
    im = Image.open(os.path.join(OUT, f'_r_{key}.png')).convert('RGB'); W, H = im.size; top = 170
    pts = json.load(open(os.path.join(STL, f'labels_{key}.json'), encoding='utf-8'))
    items = sorted([(n, u * W, top + (1 - v) * H) for n, (u, v) in pts.items() if 0 < u < 1 and 0 < v < 1], key=lambda t: t[2])
    rows = len(items) + (len(legend) if legend else 0) + 2; bot = 30 + rows * 56
    cv = Image.new('RGB', (W, H + top + bot), 'white'); cv.paste(im, (0, top)); d = ImageDraw.Draw(cv)
    d.text((30, 18), title, font=T, fill=(10, 60, 150)); d.text((32, 100), sub, font=S, fill=(40, 40, 40))
    for i, (n, x, y) in enumerate(items, 1):
        d.ellipse((x - 25, y - 25, x + 25, y + 25), fill=(215, 30, 30), outline='white', width=4)
        t = str(i); d.text((x - d.textlength(t, font=N) / 2, y - 24), t, font=N, fill='white')
        yy = H + top + 16 + (i - 1) * 56
        d.ellipse((30, yy, 80, yy + 50), fill=(215, 30, 30)); d.text((55 - d.textlength(t, font=N) / 2, yy + 1), t, font=N, fill='white')
        d.text((98, yy - 1), n, font=B, fill=(0, 0, 0))
    yy = H + top + 16 + len(items) * 56
    for col, txt in (legend or []):
        d.rounded_rectangle((30, yy + 14, 80, yy + 36), 8, fill=col); d.text((98, yy - 1), txt, font=B, fill=(0, 0, 0)); yy += 56
    d.text((30, yy + 2), '검정 = 새로 출력하는 부품(덮개·받침)과 바퀴', font=S, fill=(60, 60, 60)); d.text((30, yy + 44), '은색 = 알루미늄, 회색 = 나사·이음쇠, 흰색 = SO-101 팔', font=S, fill=(60, 60, 60))
    cv.save(os.path.join(OUT, fn)); print('saved', fn)
