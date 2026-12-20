# 집안일 로봇 v6 조립품을 솔리드웍스에 만든다(부품 넣기 + 기준면 메이트). build_parts.py 를 먼저 돌려 둔다.
# 실행: C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 build_asm.py [이동부] [로봇] [충전대]   (없으면 전부)
# 결과: ../asm/이동부.SLDASM, ../asm/로봇_v6.SLDASM, ../asm/충전대_조립.SLDASM, ../out/조립_기록.json
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from swlib import *
from dims import *

ROOT = os.path.normpath(os.path.join(HERE, '..')); PARTS = os.path.join(ROOT, 'parts'); ASM = os.path.join(ROOT, 'asm'); OUT = os.path.join(ROOT, 'out')
SEAT = os.path.normpath(os.path.join(ROOT, '..', 'cad_solidworks', '팔받침.SLDPRT'))
I3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))          # 로봇 좌표에서의 회전: 열 = 부품 x, y, z 축이 가는 방향
RZ180 = ((-1, 0, 0), (0, -1, 0), (0, 0, 1))     # z 축으로 반 바퀴


def rot(ex, ez):
    """부품 x 축과 z 축이 갈 방향(로봇 좌표 단위 벡터) -> 회전(열 벡터 3개)"""
    ey = (ez[1] * ex[2] - ez[2] * ex[1], ez[2] * ex[0] - ez[0] * ex[2], ez[0] * ex[1] - ez[1] * ex[0])
    return (ex, ey, ez)


def byref(): return VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)


class Asm:
    def __init__(self, name):
        s = app(); self.s = s; self.name = name
        self.m = s.NewDocument(s.GetUserPreferenceStringValue(9), 0, 0, 0)
        if self.m is None: raise RuntimeError('새 조립품 문서를 만들지 못함')
        self.ext = self.m.Extension; self.path = os.path.join(ASM, name + '.SLDASM'); os.makedirs(ASM, exist_ok=True)
        e, w = byref(), byref()
        self.ext.SaveAs(self.path, 0, 1, NIL, e, w)          # 이름이 정해져야 메이트에서 부품을 이름으로 고를 수 있다
        self.title = os.path.splitext(call(self.m, 'GetTitle'))[0]
        self.items, self.bad, self.opened, self.retries = [], [], set(), 0
        self.mu = call(s, 'GetMathUtility')

    def _open(self, path):
        if path in self.opened: return
        typ = 2 if path.upper().endswith('.SLDASM') else 1
        e, w = byref(), byref()
        d = self.s.OpenDoc6(path, typ, 1, '', e, w)
        if d is None: raise RuntimeError(f'열기 실패 {path} 오류 {e.value}')
        self.opened.add(path)
        a = byref(); self.s.ActivateDoc3(call(self.m, 'GetTitle'), False, 0, a)

    def add(self, part, t=(0, 0, 0), R=I3, label=None, path=None, group=None):
        """부품을 넣고 로봇 좌표 위치 t(mm), 회전 R 로 놓은 뒤 기준면 메이트 3개로 묶는다"""
        path = path or os.path.join(PARTS, part + '.SLDPRT'); self._open(path)
        c = self.m.AddComponent5(path, 0, '', False, '', 0, 0, 0)
        if c is None: raise RuntimeError('부품 넣기 실패 ' + part)
        nm = c.Name2
        self.m.ClearSelection2(True); c.Select4(False, NIL, False); self.m.UnfixComponent()
        # 솔리드웍스 변환: 앞 9칸은 부품 X, Y, Z 축이 가는 방향(솔리드웍스 좌표), 다음 3칸은 원점 위치(m)
        cols = {'x': R[0], 'y': R[1], 'z': R[2]}                       # 부품 로봇축 -> 로봇 좌표 방향
        arr = []
        for a in ('y', 'z', 'x'):                                      # 솔리드웍스 X, Y, Z = 로봇 y, z, x
            v = cols[a]; arr += [v[1], v[2], v[0]]
        arr += [t[1] * MM, t[2] * MM, t[0] * MM, 1.0, 0.0, 0.0, 0.0]
        try: self.mu._FlagAsMethod('CreateTransform')
        except Exception: pass
        c.Transform2 = self.mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, tuple(float(x) for x in arr)))
        want = tuple(arr[:12]); n_ok = 0
        for a in ('x', 'y', 'z'):
            v = cols[a]; b = max(range(3), key=lambda i: abs(v[i])); sign = 1 if v[b] > 0 else -1; bax = 'xyz'[b]
            d = t[b]; ok = False; al = 0 if sign > 0 else 1
            tries = ((al, False), (1 - al, False)) if abs(d) < 1e-9 else ((al, False), (al, True), (1 - al, False), (1 - al, True))
            for al2, flip in tries:
                self.m.ClearSelection2(True)
                s1 = self.ext.SelectByID2(f'{BASE[a]}@{nm}@{self.title}', 'PLANE', 0, 0, 0, False, 1, NIL, 0)
                s2 = self.ext.SelectByID2(BASE[bax], 'PLANE', 0, 0, 0, True, 1, NIL, 0)
                if not (s1 and s2): self.bad.append(f'{nm}: 기준면 고르기 실패 {a}'); break
                er = byref(); dist = abs(d) * MM
                mate = self.m.AddMate5(0 if abs(d) < 1e-9 else 5, al2, flip, dist, dist, dist, 1, 1, 0, 0, 0, False, False, 0, er)
                if mate is None: self.bad.append(f'{nm}: 메이트 실패 {a} 오류 {er.value}'); break
                call(self.m, 'EditRebuild3')
                got = c.Transform2.ArrayData
                if max(abs(got[i] - want[i]) for i in range(12)) < 1e-6:
                    try:
                        f = call(self.ext, 'GetLastFeatureAdded'); f.Name = f'{label or part}_{a}'
                    except Exception as ex: self.noname = getattr(self, 'noname', 0) + 1
                    ok = True; break
                ff = call(self.ext, 'GetLastFeatureAdded')             # 반대쪽으로 붙었으면 그 메이트를 지우고 다른 쪽으로 다시
                self.m.ClearSelection2(True); ff.Select2(False, 0); self.ext.DeleteSelection2(0); self.retries += 1
                c.Transform2 = self.mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, tuple(float(x) for x in arr)))
            n_ok += ok
        if n_ok < 3:
            self.bad.append(f'{nm}: 메이트 {n_ok}/3 -> 고정으로 둠')
            c.Transform2 = self.mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, tuple(float(x) for x in arr)))
            self.m.ClearSelection2(True); c.Select4(False, NIL, False); self.m.FixComponent()
        self.items.append({'comp': nm, 'part': part, 't': list(t), 'R': [list(v) for v in R], 'mates': n_ok, 'group': group or self.name})
        print(f'  {nm}: 메이트 {n_ok}/3', flush=True)
        return c

    def finish(self):
        self.m.ClearSelection2(True); call(self.m, 'EditRebuild3')
        try: self.m.ForceRebuild3(False)
        except Exception: pass
        n, err = 0, []                                               # 메이트 수와 오류 확인
        f = call(self.m, 'FirstFeature')
        while f is not None:
            if call(f, 'GetTypeName2') == 'MateGroup':
                q = call(f, 'GetFirstSubFeature')
                while q is not None:
                    n += 1
                    if q.GetErrorCode2(VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BOOL, False)) != 0: err.append(q.Name)
                    q = call(q, 'GetNextSubFeature')
            f = call(f, 'GetNextFeature')
        want = 3 * sum(1 for it in self.items if it['mates'] == 3)
        if n != want: self.bad.append(f'메이트 수 {n} (있어야 할 수 {want})')
        if err: self.bad.append(f'오류 난 메이트 {err[:10]}')
        mesh = [c for c in (self.m.GetComponents(False) or []) if '팔_SO101' in c.Name2]     # 메시 부품은 모서리 없는 음영으로(삼각형 모서리가 까맣게 덮는다)
        if mesh:
            if not shade_without_edges(self.m, mesh): self.bad.append('팔 표시 방식을 못 바꿈')
        self.m.ShowNamedView2('*Isometric', 7); self.m.ViewZoomtofit2()
        e, w = byref(), byref()
        ok = self.ext.SaveAs(self.path, 0, 1, NIL, e, w)
        print(f'{"OK" if ok and not self.bad else "!!"} {self.name}: 부품 {len(self.items)}, 문제 {self.bad}, 다시 붙인 메이트 {self.retries}, 이름 못 붙인 메이트 {getattr(self, "noname", 0)}, 저장 {ok} (오류 {e.value})', flush=True)
        return {'name': self.name, 'path': self.path, 'items': self.items, 'bad': self.bad, 'saved': bool(ok)}

    def close(self, also_parts=True):
        self.s.CloseDoc(call(self.m, 'GetTitle'))
        if also_parts:
            for p in self.opened: self.s.CloseDoc(os.path.basename(p))


class Dry:
    """솔리드웍스 없이 배치만 모아 무게와 무게중심을 어림한다(부품 상자의 가운데를 무게중심으로 봄)"""
    def __init__(self, name): self.name = name; self.items = []
    def add(self, part, t=(0, 0, 0), R=I3, label=None, path=None, group=None):
        self.items.append({'part': part, 't': list(t), 'R': [list(v) for v in R], 'label': label or part})
    def finish(self): return {'name': self.name, 'items': self.items}
    def close(self): pass


def build_carriage(A=None):
    """이동부: 승강하는 묶음. 높이 기준 = 팔 바닥판 밑면(z 0)"""
    a = (A or Asm)('이동부')
    a.add('이동판')
    for i, (sy, zc) in enumerate(((1, BLK_Z[0]), (1, BLK_Z[1]), (-1, BLK_Z[0]), (-1, BLK_Z[1]))):
        a.add('블록_MGN12H', (0, 0 if sy > 0 else -2 * UP_Y, zc - BLK_Z[0]), label=f'블록{i + 1}')
    a.add('너트받침'); a.add('나사너트_T8')
    for k, tag in enumerate(('뒤', '앞')): a.add('어깨막대_2040_L420', (40 * k, 0, 0), label='어깨막대_' + tag)      # 2040 두 줄. 이음매 x = BAR_X[0] + 40
    # 두 줄을 잇는 것: 팔 받침 2개(받침마다 M5 8개가 두 줄의 윗면 홈 4줄에 물린다). 뒤 줄은 이동판과 세로 살에 조인다
    for sy, nm in ((1, '왼'), (-1, '오른')):       # 세로 살과 살 밑동 이음쇠 3개: 살 옆면 홈(세로)과 막대 윗면 홈(가로)에 물린다
        a.add('이동부살_2040_L160', (0, 0 if sy > 0 else -2 * RIB_Y, 0), label='살_' + nm)
        for k, bx in enumerate(RIB_BKT_IN):
            a.add('브래킷_2020', (bx, sy * (RIB_Y - 10), BAR_Z[1]), rot((0, -sy, 0), (0, 0, 1)), label=f'살이음쇠_안{k + 1}_{nm}')
        a.add('브래킷_2020', (RIB_BKT_OUT, sy * (RIB_Y + 10), BAR_Z[1]), rot((0, sy, 0), (0, 0, 1)), label=f'살이음쇠_바깥_{nm}')
    for sy, nm in ((1, '왼'), (-1, '오른')):
        d = 0 if sy > 0 else 1
        a.add('팔받침', (SEAT_X, sy * ARM_Y, 0), label='팔받침_' + nm, path=SEAT)
        a.add('팔_SO101', (0, -2 * ARM_Y * d, 0), label='팔_' + nm)
        a.add('보드받침', (0, -(BRD_Y[0] + BRD_Y[1]) * d, 0), label='보드받침_' + nm)        # 서보 보드: 세로 살 바깥 면, 팔 바로 뒤
        a.add('서보보드', (0, -(BRD_BOX[2] + BRD_BOX[3]) * d, 0), label='서보보드_' + nm)
    a.add('카메라대_2020_L260')
    for sy, nm in ((1, '왼'), (-1, '오른')):       # 카메라 대 밑동 이음쇠: 막대 윗면과 대 옆면
        a.add('브래킷_2020', ((MAST_X[0] + MAST_X[1]) / 2, sy * 10, BAR_Z[1]), rot((0, sy, 0), (0, 0, 1)), label='대이음쇠_' + nm)
    a.add('카메라머리받침'); a.add('서보_STS3215'); a.add('카메라요람'); a.add('카메라_D435'); a.add('USB허브'); a.add('체인팔')
    r = a.finish(); a.close(); return r


def build_robot(A=None):
    a = (A or Asm)('로봇_v6'); zm = (ZB + ZT) / 2
    for k, tag in enumerate(('뒤', '앞')):           # 폭 80 자리는 2040 두 줄
        a.add('앞가로대_2040_L400', (40 * k, 0, 0), label='앞가로대_' + tag); a.add('기둥받침대_2040_L230', (40 * k, 0, 0), label='기둥받침대_' + tag)
    a.add('뒤가로대_2040_L230')
    for sy, nm in ((1, '왼'), (-1, '오른')):
        d = 0 if sy > 0 else 1; ty = (0, -2 * SR_Y * d, 0)
        a.add('옆세로대_2040_L530', ty, label='옆세로대_' + nm)
        # 뼈대 이음쇠(눕힘): 앞 가로대 뒷면 + 옆 세로대 안쪽·바깥쪽, 기둥 받침대 앞·뒷면 + 옆 세로대 안쪽, 뒤 가로대 앞면 + 옆 세로대 안쪽
        a.add('브래킷_2020', (FB_X[0], sy * (SR_Y - 20), zm), rot((-1, 0, 0), (0, -sy, 0)), label=f'뼈대이음쇠_앞안_{nm}')
        a.add('브래킷_2020', (FB_X[0], sy * (SR_Y + 20), zm), rot((-1, 0, 0), (0, sy, 0)), label=f'뼈대이음쇠_앞밖_{nm}')
        a.add('브래킷_2020', (MB_X[0], sy * MB_Y, zm), rot((-1, 0, 0), (0, -sy, 0)), label=f'뼈대이음쇠_받침대뒤_{nm}')
        a.add('브래킷_2020', (MB_X[1], sy * MB_Y, zm), rot((1, 0, 0), (0, -sy, 0)), label=f'뼈대이음쇠_받침대앞_{nm}')
        a.add('브래킷_2020', (RB_X[1], sy * MB_Y, zm), rot((1, 0, 0), (0, -sy, 0)), label=f'뼈대이음쇠_뒤가로대_{nm}')
        # 구동 바퀴와 축 고정: 축의 깎인 면을 축 받침 밑면에 대고 누름틀로 조인다. 받침은 세로대 밑에 붙고 안쪽 면에서 이음판 2장으로 잇는다
        a.add('허브모터바퀴_8인치', (0, 0, 0), I3 if sy > 0 else RZ180, label='구동바퀴_' + nm)
        a.add('축받침_2040_L80', ty, label='축받침_' + nm); a.add('축누름틀', ty, label='축누름틀_' + nm); a.add('축깔판', ty, label='축깔판_' + nm)
        for j, tag in enumerate(('앞', '뒤')):
            a.add('이음판_2구멍', (-2 * LINK_X * j, -(2 * SR_Y - 40 - AXP_T) * d, 0), label=f'축받침이음판_{nm}{tag}')
        a.add('넘어짐막이', ty, label='넘어짐막이_' + nm); a.add('뒤롤러', ty, label='뒤롤러_' + nm)
        a.add('캐스터_100', (0, -2 * CAS_Y * d, 0), label='캐스터_' + nm)
        # 기둥, 레일, 기둥 밑동 이음쇠(뒤 1 + 바깥 2)
        a.add('기둥_2040_L800', (0, -2 * UP_Y * d, 0), label='기둥_' + nm)
        a.add('레일_MGN12_L800', (0, -2 * UP_Y * d, 0), label='레일_' + nm)
        a.add('브래킷_2020', (UP_X[0], sy * UP_Y, ZT), rot((-1, 0, 0), (0, 0, 1)), label=f'기둥이음쇠_뒤_{nm}')
        for x in (UP_X[0] + 10, UP_X[0] + 30):
            a.add('브래킷_2020', (x, sy * (UP_Y + 10), ZT), rot((0, sy, 0), (0, 0, 1)), label=f'기둥이음쇠_밖{int(x)}_{nm}')
        a.add('배터리걸이_' + nm); a.add('전장판_' + nm); a.add('뒤덮개_' + nm)
    for i in range(4): a.add('기둥뒤판', (0, 0, 193.0 * i), label=f'기둥뒤판{i + 1}')
    for p in ('기둥머리', '베어링_608', '축칼라_8', '나사덮개', '비상정지버튼', '스위치팔', '끝스위치_위', '승강모터받침', '승강모터_NEMA17_폐루프', '커플러_5-8', '승강나사_T8_L750',
              '스위치받침', '끝스위치_아래', '케이블체인_10x15', '배터리_12V20Ah', '배터리막이', '컴퓨터_Pi5_NPU', '구동보드_2축', '강압기_12V', '강압기_5V', '승압기_24V', '제동저항',
              '퓨즈릴레이', '관성센서', '팬_4010', '조작판', '전원스위치', '전압계', '충전단자', '바구니', '앞범퍼'):
        a.add(p)
    a.add('접점볼트', label='접점볼트_왼'); a.add('접점볼트', (2 * (BUMP[1] - ROD_IN), 0, 0), RZ180, label='접점볼트_오른')
    a.add('축칼라_8', (0, 0, -15.5), label='축칼라_아래')          # 베어링 안 고리 밑에서 나사가 위로 들리지 않게 막는다(사이에 심 와셔 0.5)
    a.add('이동부', (0, 0, H_LOW), label='승강높이', path=os.path.join(ASM, '이동부.SLDASM'))
    r = a.finish(); a.close(); return r


def build_dock(A=None):
    a = (A or Asm)('충전대_조립')
    a.add('충전대'); a.add('충전핀', label='충전핀_왼'); a.add('충전핀', (0, -2 * PIN_Y, 0), label='충전핀_오른'); a.add('충전대스위치'); a.add('스위치캠')
    r = a.finish(); a.close(); return r


if __name__ == '__main__':
    todo = sys.argv[1:] or ['이동부', '로봇', '충전대']
    rp = os.path.join(OUT, '조립_기록.json'); rec = json.load(open(rp, encoding='utf-8')) if os.path.exists(rp) else {}
    for k, fn in (('이동부', build_carriage), ('로봇', build_robot), ('충전대', build_dock)):
        if k in todo:
            rec[k] = fn(); json.dump(rec, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
