# 바퀴 자리에 다리를 다는 구상(v6 뼈대 그대로). 다리 부품을 만들고, 다리를 단 조립품 두 가지(선 자세, 앉은 자세)를 만들고, 검사한다.
# 실행(다리 폴더에서): C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 legs.py [부품] [선자세] [앉은자세] [검사]   (없으면 전부)
# 솔리드웍스가 켜져 있어야 한다(../cad/_sw_pid.txt). v6 부품과 이동부 조립품(../parts, ../asm/이동부.SLDASM)이 먼저 있어야 한다.
# 결과: parts/*.SLDPRT, asm/로봇_v6_다리.SLDASM, asm/다리_앉은자세.SLDASM, out/다리_검사.txt, out/그림_*.png
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); CAD = os.path.normpath(os.path.join(HERE, '..', 'cad')); sys.path.insert(0, CAD)
from swlib import *
from dims import *
import build_asm as BA

PARTS_L, ASM_L, OUT_L = os.path.join(HERE, 'parts'), os.path.join(HERE, 'asm'), os.path.join(HERE, 'out')

# ---- 다리 치수 (mm). 구동기는 아직 설계 전이라 바깥 치수만 잡은 자리다 ----
HIP_X = (0.0, 300.0)            # 엉덩이 축 x: 뒤(바퀴 축이 있던 자리), 앞
HIP_DROP = 60.0                 # 옆 세로대 밑면에서 엉덩이 축까지
L1, L2 = 150.0, 150.0           # 허벅지(엉덩이 축 ~ 무릎 축), 정강이(무릎 축 ~ 발 가운데)
ACT_D, ACT_L, SHAFT_D, SHAFT_L = 100.0, 56.0, 70.0, 14.0     # 구동기 자리: 몸통 지름·길이, 출력축 지름·길이
M_ACT = 0.55                    # 구동기 한 개 무게(추정)
FOOT_D, FOOT_W = 40.0, 20.0     # 발(고무): 지름, 폭
MP_X, MP_T, MP_BOLT_X = 75.0, 8.0, 62.0     # 접속판: 윗판 반길이, 두께, M5 볼트 x(±). 볼트는 구동기 몸통(반지름 50) 바깥이라 구동기를 단 채로 조인다
Y_WALL = (116.0, 124.0)         # 접속판의 벽(구동기 뒷면이 붙는다). 배터리 걸이 벽(y 111~115) 바로 바깥
Y_HIP = Y_WALL[1]               # 엉덩이 구동기 뒷면 y (몸통 124~180, 출력축 180~194)
Y_TH = (Y_HIP + ACT_L + 4.0, Y_HIP + ACT_L + SHAFT_L)        # 허벅지 판 y 184~194
Y_KNEE = Y_TH[0] - ACT_L        # 무릎 구동기 뒷면 y 128 (몸통 128~184 가 허벅지 안쪽 면에 붙고 출력축 184~198 이 허벅지를 지나 정강이를 돌린다)
Y_SH = (Y_TH[1] + 1.0, Y_TH[1] + 13.0)                       # 정강이 판 y 195~207
TH_W, SH_W = 96.0, 30.0         # 허벅지 폭, 정강이 막대 폭
STAND_A = 20.0                  # 선 자세: 허벅지와 정강이가 세로에서 벌어진 각(도). 발이 엉덩이 바로 밑
ZH0 = ZB - HIP_DROP             # 뼈대가 바퀴 때 높이일 때의 엉덩이 축 높이 66.75
C_ACT = (0.35, 0.37, 0.42); C_RUB = (0.05, 0.05, 0.05)

# 다리를 달 때 떼는 것
DRIVE = {'허브모터바퀴_8인치', '축받침_2040_L80', '축누름틀', '축깔판', '이음판_2구멍', '넘어짐막이', '뒤롤러', '캐스터_100', '구동보드_2축', '제동저항'}
# 앉은 자세 검사에 넣는 뼈대 밑 부품
LOW = {'옆세로대_2040_L530', '앞가로대_2040_L400', '기둥받침대_2040_L230', '뒤가로대_2040_L230', '배터리걸이_왼', '배터리걸이_오른', '전장판_왼', '전장판_오른',
       '뒤덮개_왼', '뒤덮개_오른', '배터리_12V20Ah', '배터리막이', '조작판', '앞범퍼', '브래킷_2020'}


def pose(name):
    """자세 -> (엉덩이 축 높이, 허벅지 방향, 정강이 방향). 방향은 xz 면의 단위 벡터. 무릎은 뒤로 굽는다"""
    if name == '선':
        a = math.radians(STAND_A); zh = FOOT_D / 2 + (L1 + L2) * math.cos(a)
        return zh, (-math.sin(a), -math.cos(a)), (math.sin(a), -math.cos(a))
    # 앉음: 뼈대가 바퀴 때와 같은 높이. 허벅지는 수평으로 뒤, 정강이는 앞으로 접혀 발이 엉덩이 밑으로 온다
    zh = ZH0; dz = zh - FOOT_D / 2; b = math.acos(dz / L2)
    return zh, (-1.0, 0.0), (math.sin(b), -math.cos(b))


# ================= 부품 =================
def mk_mount():
    p = Part('다리접속판', PARTS_L, define=True); zh = ZH0; y0, y1 = Y_WALL
    p.box('윗판', -MP_X, MP_X, y0, SR_Y + 20, ZB - MP_T, ZB)
    p.add('벽', 'y', y0, y1, [('rect', -ACT_D / 2, ACT_D / 2, zh, ZB)])
    p.add('벽_둥근밑', 'y', y0, y1, [('circle', 0, zh, ACT_D)])
    for sx, tag in ((1, '앞'), (-1, '뒤')):
        xa, xb = sorted((sx * ACT_D / 2, sx * (ACT_D / 2 + 6)))
        p.add('살_' + tag, 'x', xa, xb, [('poly', [(y0, ZB - MP_T), (SR_Y + 20, ZB - MP_T), (y0, ZB - MP_T - 39)])])
    p.sub('볼트구멍_M5', 'z', ZB - MP_T, ZB, [('circle', sx * MP_BOLT_X, y, 5.5) for sx in (1, -1) for y in SLOT_Y])
    c = 40 * math.cos(math.pi / 4)
    p.sub('구동기구멍', 'y', y0, y1, [('circle', 0, zh, 24)] + [('circle', sx * c, zh + sz * c, 4.5) for sx in (1, -1) for sz in (1, -1)])
    info = p.finish(C_PLA, density=1270.0 * 0.8, expect=(-MP_X, MP_X, y0, SR_Y + 20, zh - ACT_D / 2, ZB),
                    props={'설명': '다리 접속판: 옆 세로대 밑면 홈 두 줄에 M5 4개로 붙고, 벽에 엉덩이 구동기의 뒷면을 문다. 바퀴 축 받침이 있던 자리에 단다', '구분': '출력', '재질': 'PETG 검정'})
    return p, info


def mk_act():
    p = Part('다리_구동기자리', PARTS_L, define=True)
    p.add('몸통', 'y', 0, ACT_L, [('circle', 0, 0, ACT_D)]); p.add('출력축', 'y', ACT_L, ACT_L + SHAFT_L, [('circle', 0, 0, SHAFT_D)])
    info = p.finish(C_ACT, mass=M_ACT, expect=(-ACT_D / 2, ACT_D / 2, 0, ACT_L + SHAFT_L, -ACT_D / 2, ACT_D / 2),
                    props={'설명': '구동기 자리: 사이클로이드 감속 구동기가 들어갈 바깥 치수(지름 100, 길이 56, 출력축 지름 70). 구동기를 설계하면 이 부품을 바꾼다. 무게는 추정', '구분': '제작 예정'})
    return p, info


def mk_thigh():
    p = Part('다리_허벅지', PARTS_L, define=True); t = Y_TH[1] - Y_TH[0]
    p.add('판', 'y', 0, t, [('slot', 0, 0, L1, 0, TH_W)])
    c = 43 * math.cos(math.pi / 4)
    p.sub('구멍', 'y', 0, t, [('circle', 0, 0, SHAFT_D), ('circle', L1, 0, SHAFT_D + 2)] + [('circle', L1 + sx * c, sz * c, 4.5) for sx in (1, -1) for sz in (1, -1)])
    info = p.finish(C_PLA, density=1270.0 * 0.8, props={'설명': '허벅지(자리 잡기용 모양): 엉덩이 구동기의 출력축에 물리고, 무릎 쪽 안면에 무릎 구동기의 몸통을 문다', '구분': '출력', '재질': 'PETG 검정'})
    return p, info


def mk_shank():
    p = Part('다리_정강이', PARTS_L, define=True); t = Y_SH[1] - Y_SH[0]
    p.add('무릎원판', 'y', 0, t, [('circle', 0, 0, 90)]); p.add('막대', 'y', 0, t, [('slot', 0, 0, L2, 0, SH_W)])
    p.sub('축구멍', 'y', 0, t, [('circle', 0, 0, SHAFT_D)])
    info = p.finish(C_PLA, density=1270.0 * 0.8, props={'설명': '정강이(자리 잡기용 모양): 무릎 구동기의 출력축에 물린다. 끝에 고무 발을 씌운다', '구분': '출력', '재질': 'PETG 검정'})
    return p, info


def mk_foot():
    p = Part('다리_발', PARTS_L, define=True); t = Y_SH[1] - Y_SH[0]
    p.add('몸', 'y', 0, FOOT_W, [('circle', 0, 0, FOOT_D)])
    p.sub('끼움홈', 'y', 0, t + 0.2, [('slot', -30, 0, 0, 0, SH_W + 0.4)])
    info = p.finish(C_RUB, density=1100.0, props={'설명': '발(자리 잡기용 모양): 정강이 끝에 씌우는 고무 덧신, 지름 40', '구분': '구매 예정'})
    return p, info


def mk_floor():
    p = Part('다리_바닥', PARTS_L, define=True)
    p.box('바닥', -300, 600, -300, 300, -5, 0)
    info = p.finish((0.75, 0.75, 0.72), density=1000.0, expect=(-300, 600, -300, 300, -5, 0), props={'설명': '검사용 바닥(두께 5, 윗면 z 0). 앉은 자세에서 바닥을 파고드는 부품을 간섭 탐지로 찾는다', '구분': '검사용'})
    return p, info


MAKE = {'다리_바닥': mk_floor, '다리접속판': mk_mount, '다리_구동기자리': mk_act, '다리_허벅지': mk_thigh, '다리_정강이': mk_shank, '다리_발': mk_foot}


def build_parts():
    os.makedirs(PARTS_L, exist_ok=True); os.makedirs(OUT_L, exist_ok=True); rec = {}
    for n, fn in MAKE.items():
        p, info = fn(); info['features'] = p.log; rec[n] = info; p.close()
    json.dump(rec, open(os.path.join(OUT_L, '부품_기록.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bad = [n for n, i in rec.items() if i['bodies'] != 1 or not i['saved'] or not i['bbox_ok']]
    print('부품 끝. 문제', bad, flush=True)


# ================= 조립 =================
class LegAsm(BA.Asm):
    """v6 로봇 조립 순서(build_asm.build_robot)를 그대로 쓰되 바퀴 쪽 부품을 빼고, 몸을 dz 만큼 올리고, 다리 네 개를 단다"""
    def __init__(self, name, pose_name, only=None):
        BA.ASM, keep = ASM_L, BA.ASM
        try: super().__init__(name)
        finally: BA.ASM = keep
        self.pose_name, self.only = pose_name, only
        self.zh, self.u1, self.u2 = pose(pose_name); self.dz = self.zh - ZH0

    def add(self, part, t=(0, 0, 0), R=BA.I3, label=None, path=None, group=None):
        if part in DRIVE: return None
        if self.only is not None and (part not in self.only or (part == '브래킷_2020' and not (label or '').startswith('뼈대이음쇠'))): return None
        return super().add(part, (t[0], t[1], t[2] + self.dz), R, label, path, group)

    def put(self, part, t, R, label):
        """기준면과 나란하지 않은 부품(기운 다리 링크)을 자리에 놓고 고정한다"""
        path = os.path.join(PARTS_L, part + '.SLDPRT'); self._open(path)
        c = self.m.AddComponent5(path, 0, '', False, '', 0, 0, 0)
        if c is None: raise RuntimeError('부품 넣기 실패 ' + part)
        self.m.ClearSelection2(True); c.Select4(False, NIL, False); self.m.UnfixComponent()
        cols = {'x': R[0], 'y': R[1], 'z': R[2]}; arr = []
        for a in ('y', 'z', 'x'):
            v = cols[a]; arr += [v[1], v[2], v[0]]
        arr += [t[1] * MM, t[2] * MM, t[0] * MM, 1.0, 0.0, 0.0, 0.0]
        try: self.mu._FlagAsMethod('CreateTransform')
        except Exception: pass
        c.Transform2 = self.mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, tuple(float(x) for x in arr)))
        self.m.ClearSelection2(True); c.Select4(False, NIL, False); self.m.FixComponent()
        self.items.append({'comp': c.Name2, 'part': part, 't': list(t), 'R': [list(v) for v in R], 'mates': 0, 'group': label})
        print(f'  {c.Name2}: 자리에 고정 ({label})', flush=True)
        return c

    def legs(self):
        zh, u1, u2 = self.zh, self.u1, self.u2
        lp = lambda n: os.path.join(PARTS_L, n + '.SLDPRT')
        for hx, pos in zip(HIP_X, ('뒤', '앞')):
            kx, kz = hx + L1 * u1[0], zh + L1 * u1[1]; fx, fz = kx + L2 * u2[0], kz + L2 * u2[1]
            for s, side in ((1, '왼'), (-1, '오른')):
                tag = f'다리_{pos}{side}'; Rb = BA.I3 if s > 0 else BA.RZ180
                BA.Asm.add(self, '다리접속판', (hx, 0, self.dz), Rb, label=tag + '_접속판', path=lp('다리접속판'))        # 접속판은 뼈대 높이에 그린 부품이라 몸과 함께 dz 올린다
                BA.Asm.add(self, '다리_구동기자리', (hx, s * Y_HIP, zh), Rb, label=tag + '_엉덩이구동기', path=lp('다리_구동기자리'))
                BA.Asm.add(self, '다리_구동기자리', (kx, s * Y_KNEE, kz), Rb, label=tag + '_무릎구동기', path=lp('다리_구동기자리'))
                link = lambda u: BA.rot((u[0], 0.0, u[1]), (-u[1] * s, 0.0, u[0] * s))
                self.put('다리_허벅지', (hx, s * Y_TH[0], zh), link(u1), tag + '_허벅지')
                self.put('다리_정강이', (kx, s * Y_SH[0], kz), link(u2), tag + '_정강이')
                self.put('다리_발', (fx, s * Y_SH[0], fz), link(u2), tag + '_발')

    def finish(self):
        self.legs()
        if self.only is not None: BA.Asm.add(self, '다리_바닥', label='바닥', path=os.path.join(PARTS_L, '다리_바닥.SLDPRT'))      # 앉은 자세 검사에만 바닥을 깐다
        return super().finish()


def build(name, pose_name, only=None):
    os.makedirs(ASM_L, exist_ok=True)
    r = BA.build_robot(lambda _: LegAsm(name, pose_name, only))
    rp = os.path.join(OUT_L, '조립_기록.json'); rec = json.load(open(rp, encoding='utf-8')) if os.path.exists(rp) else {}
    rec[name] = r; json.dump(rec, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return r


# ================= 검사 =================
def check():
    import check_asm as CA
    L = []
    def P(*a):
        t = ' '.join(str(x) for x in a); print(t, flush=True); L.append(t)
    CA.P = P; g = 9.81
    def shots(m, tag):
        for nm, view, turn in (('앞왼쪽', 7, 0.0), ('뒤오른쪽', 7, math.pi), ('옆', 3, 0.0)):
            m.ShowNamedView2('', view); v = m.ActiveView
            try: v.DisplayMode = 5
            except Exception: pass
            if turn: v.RotateAboutAxis(turn, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
            m.ViewZoomtofit2(); b = os.path.join(OUT_L, f'그림_{tag}_{nm}.bmp'); ok = m.SaveBMP(b, 1800, 1400)
            try:
                from PIL import Image
                Image.open(b).save(b[:-4] + '.png'); os.remove(b)
            except Exception as e: print('  PNG 로 못 바꿈', repr(e)[:80], flush=True)
            print('  그림', tag, nm, ok, flush=True)
    # ---- 앉은 자세: 뼈대가 바퀴 때 높이(밑면 126.75)까지 내려가는가 ----
    P('== 앉은 자세 (뼈대 밑면 %.2f = 바퀴 때와 같음) ==' % ZB)
    m = CA.opendoc(os.path.join(ASM_L, '다리_앉은자세.SLDASM'))
    acts = [(c.GetBox(False, False)[1] * 1e3, c.Name2) for c in m.GetComponents(True) if '구동기자리' in c.Name2]
    P(f'구동기 몸통의 바닥 틈: {min(acts)[0]:.2f} mm')
    r = CA.interference(m, '앉은 자세, 바닥 판 포함(발은 바닥에 닿기만 하고, 파고든 부품이 있으면 여기에 나온다)'); shots(m, '앉은자세'); app().CloseDoc(os.path.basename(call(m, 'GetPathName')))

    # ---- 선 자세: 무게, 무게중심, 넘어짐 각, 간섭 ----
    zh, u1, u2 = pose('선'); dz = zh - ZH0
    P(''); P('== 선 자세 (엉덩이 축 높이 %.1f, 뼈대 밑면 %.1f, 바퀴 때보다 %.1f 높음) ==' % (zh, ZB + dz, dz))
    m = CA.opendoc(os.path.join(ASM_L, '로봇_v6_다리.SLDASM'))
    fy = (Y_SH[0] + FOOT_W / 2); fx = HIP_X
    out = {}
    for tag, h in (('승강 맨 아래', H_LOW), ('승강 맨 위', H_HIGH)):
        CA.set_h(m, h + dz); mass, c = CA.massprop(m); M = mass + 1.0          # 나사·홈 너트·전선 1 kg 은 무게중심을 바꾸지 않는다고 본다
        fr, re_, sd = math.degrees(math.atan((fx[1] - c[0]) / c[2])), math.degrees(math.atan((c[0] - fx[0]) / c[2])), math.degrees(math.atan((fy - abs(c[1])) / c[2]))
        P(f'[{tag}] 무게 {M:.2f} kg (모델 {mass:.2f} + 1.0), 무게중심 x {c[0]:.1f} y {c[1]:.1f} z {c[2]:.1f}')
        P(f'   넘어짐 각(발 네 개가 엉덩이 밑, 발 x {fx[0]:g}/{fx[1]:g}, y ±{fy:g}): 앞 {fr:.1f} / 뒤 {re_:.1f} / 옆 {sd:.1f} 도')
        out[tag] = (M, c)
        if tag == '승강 맨 아래': rs = CA.interference(m, '선 자세, 승강 맨 아래')
    shots(m, '선자세'); CA.set_h(m, H_LOW + dz)
    app().CloseDoc(os.path.basename(call(m, 'GetPathName')))

    # ---- 무릎 토크(정지 상태) ----
    M, c = out['승강 맨 아래']; W = M * g; share_f = (c[0] - fx[0]) / (fx[1] - fx[0])
    arm_s = L2 * math.sin(math.radians(STAND_A)) / 1e3; b = math.acos((ZH0 - FOOT_D / 2) / L2); arm_c = L2 * math.sin(b) / 1e3
    P(''); P('== 무릎 토크 (정지, 발이 엉덩이 밑) ==')
    P(f'앞발 둘이 지는 몫 {share_f * 100:.0f} %, 앞발 하나 {W * share_f / 2:.0f} N, 뒷발 하나 {W * (1 - share_f) / 2:.0f} N')
    P(f'네 발로 선 자세(무릎에서 발까지 가로 {arm_s * 1e3:.0f} mm): 앞 무릎 {W * share_f / 2 * arm_s:.1f} N·m')
    P(f'네 발로 앉은 자세에서 일어날 때(가로 {arm_c * 1e3:.0f} mm): 앞 무릎 {W * share_f / 2 * arm_c:.1f} N·m, 뒷 무릎 {W * (1 - share_f) / 2 * arm_c:.1f} N·m')
    P(f'한 발에 몸무게가 다 실릴 때(두 다리 걷기): 선 자세 {W * arm_s:.1f} N·m, 앉았다 일어날 때 {W * arm_c:.1f} N·m')
    P('견줄 값: Berkeley Humanoid Lite 논문은 같은 급(3D 출력 사이클로이드, 6512 모터) 구동기를 20 N·m 까지 올려 시험했다')
    open(os.path.join(OUT_L, '다리_검사.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    todo = sys.argv[1:] or ['부품', '선자세', '앉은자세', '검사']
    if '부품' in todo: build_parts()
    if '앉은자세' in todo: build('다리_앉은자세', '앉음', LOW)
    if '선자세' in todo: build('로봇_v6_다리', '선')
    if '검사' in todo: check()
