"""렌더 그림에 번호를 찍고 아래에 한글 이름표를 큰 글씨로 쓴다(휴대폰용)."""
import os, json
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '_render')
F = lambda n, s: ImageFont.truetype(os.path.join(r'C:\Windows\Fonts', n), s)
B, T, S, N = F('malgunbd.ttf', 38), F('malgunbd.ttf', 52), F('malgun.ttf', 31), F('malgunbd.ttf', 34)
INFO = {'part_top': ('팔 받침: 위에서 본 모습', '124 x 100.5 x 30 mm, PLA 한 덩어리', '그림_팔받침_부품_위.png'),
        'part_bottom': ('팔 받침: 출력 방향(뒤집어 놓음)', '윗면을 판에 대고 출력. 서포트 필요 없음', '그림_팔받침_부품_밑_출력방향.png'),
        'asm': ('조립한 모습', '팔 바닥판의 원래 구멍 4개로 볼트 고정', '그림_팔받침_조립.png'),
        'explode': ('조립 순서(펼친 그림)', '받침을 막대에 먼저 달고, 팔을 얹어 위에서 볼트 4개', '그림_팔받침_조립_펼침.png')}
for key, (title, sub, fn) in INFO.items():
    p = os.path.join(R, key + '.png')
    if not os.path.exists(p): continue
    im = Image.open(p).convert('RGB'); W, H = im.size; top = 165
    pts = json.load(open(os.path.join(R, f'labels_{key}.json'), encoding='utf-8'))
    items = [(n, u * W, top + (1 - v) * H) for n, (u, v) in pts]
    bot = 30 + (len(items) + 1) * 58
    cv = Image.new('RGB', (W, H + top + bot), 'white'); cv.paste(im, (0, top)); d = ImageDraw.Draw(cv)
    d.text((30, 16), title, font=T, fill=(10, 60, 150)); d.text((32, 98), sub, font=S, fill=(40, 40, 40))
    for i, (n, x, y) in enumerate(items, 1):
        d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=(215, 30, 30), outline='white', width=4)
        t = str(i); d.text((x - d.textlength(t, font=N) / 2, y - 24), t, font=N, fill='white')
        yy = H + top + 16 + (i - 1) * 58
        d.ellipse((30, yy, 80, yy + 50), fill=(215, 30, 30)); d.text((55 - d.textlength(t, font=N) / 2, yy + 1), t, font=N, fill='white')
        d.text((98, yy - 1), n, font=B, fill=(0, 0, 0))
    d.text((30, H + top + 16 + len(items) * 58), '주황 = 출력 부품, 은색 = 2040 프로파일, 흰색·검정 = SO-101', font=S, fill=(60, 60, 60))
    cv.save(os.path.join(HERE, fn)); print('saved', fn)
