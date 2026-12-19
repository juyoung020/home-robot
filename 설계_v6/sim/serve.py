# 폰이나 PC 의 브라우저에서 가상 로봇을 보고 모는 뷰어. 물리는 이 PC 에서 실제 시간으로 돌고 화면은 그림으로 흘려보낸다.
# 실행: python serve.py [집|문턱|빈바닥] [--port 7861]     -> http://127.0.0.1:7861   (멈추기: Ctrl+C 또는 그 파이썬 프로세스 종료)
import os, sys, io, json, time, threading, queue, mujoco
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import simlib as S, model as M, drive as D
from dims import *
a = sys.argv[1:]; WORLD = next((x for x in a if x in D.WORLDS), '집'); PORT = int(a[a.index('--port') + 1]) if '--port' in a else 7861
cmds = queue.Queue(); frame = [b'', 0]; cond = threading.Condition(); state = {}
def sim_loop():
    s = S.Sim(world=D.WORLDS[WORLD]); s.arm_speed = 1.5; r = mujoco.Renderer(s.m, 480, 640); cam = mujoco.MjvCamera(); cam.azimuth, cam.elevation, cam.distance = 135, -20, 2.6
    st = dict(v=0.0, w=0.0, until=0.0, h=H_LOW, grip=0.0, eye=False, stop=False); nxt = time.time(); shot = 0.0
    def pose(q, h=None):
        s.arms(dict(M.FOLD, **q))
        if h is not None: st['h'] = h; s.lift(h)
    while True:
        while not cmds.empty():
            c = cmds.get(); k = c.get('k')
            if k == 'drive': st.update(v=max(-0.5, min(1.0, float(c['v']))), w=max(-1.5, min(1.5, float(c['w']))), until=time.time() + 0.6)
            elif k == 'lift': st['h'] = max(H_LOW, min(H_HIGH, st['h'] + float(c['d']))); s.lift(st['h'])
            elif k == 'pose':
                n = c['n']
                if n == '접기': pose({})
                elif n == '뻗기': pose(D.STRETCH)
                elif n in D.POSES: pose(D.POSES[n]['q'], D.POSES[n]['h'])
            elif k == 'grip': st['grip'] = 0.0 if st['grip'] else 1.4; s.arms({'gripper': st['grip']})
            elif k == 'estop': st['stop'] = not st['stop']; s.power = not st['stop']
            elif k == 'reset': M.reset(s.m, s.d); st.update(v=0.0, w=0.0, h=H_LOW, grip=0.0, stop=False); s.power = True; s.lift(H_LOW); s.wi = [0.0, 0.0]; s.arm_goal = {}; s._v = s._w = 0.0
            elif k == 'cam': cam.azimuth += float(c.get('az', 0)); cam.distance = max(1.0, min(6.0, cam.distance + float(c.get('dist', 0)))); cam.elevation = max(-89, min(-5, cam.elevation + float(c.get('el', 0))))
            elif k == 'eye': st['eye'] = not st['eye']
        if time.time() > st['until']: st['v'] = st['w'] = 0.0          # 누르고 있는 동안만 달린다(연결이 끊기면 선다)
        s.go(st['v'], st['w'], 0.02, accel=1.0)
        if time.time() - shot >= 0.066:
            shot = time.time()
            if st['eye']: r.update_scene(s.d, 'd435')
            else: cam.lookat[:] = s.d.xpos[s.base] + (0.15, 0, 0.45); r.update_scene(s.d, cam)
            b = io.BytesIO(); Image.fromarray(r.render()).save(b, 'JPEG', quality=72)
            x, y, yaw, p, rl = s.pose(); L = s.loads()
            state.update(속도=round(s.speed(), 2), 승강=round(1000 * float(s.d.qpos[s.m.joint('lift').qposadr[0]])), 앞뒤기움=round(p, 1), 옆기움=round(rl, 1), 앞바퀴짐=round(L['caster_tire_L'] + L['caster_tire_R']), 넘어짐막이=round(L['antitip_L'] + L['antitip_R']),
                         비상정지=st['stop'], 닿은곳=[' / '.join(t) for t in s.touches()][:3], 팔힘=round(max(abs(v) for v in s.servo_load().values()) / 2.94 * 100))
            with cond: frame[0] = b.getvalue(); frame[1] += 1; cond.notify_all()
        nxt += 0.02; d = nxt - time.time()
        if d > 0: time.sleep(d)
        elif d < -0.5: nxt = time.time()
PAGE = '''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no"><title>집안일 로봇 v6 시뮬레이션</title>
<style>body{margin:0;background:#111;color:#eee;font:15px system-ui,sans-serif;-webkit-user-select:none;user-select:none;touch-action:manipulation}img{width:100%;max-width:720px;display:block;margin:0 auto}
.w{max-width:720px;margin:0 auto;padding:8px}#s{font-size:13px;line-height:1.5;min-height:3em;color:#bbb}.g{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:8px 0}
button{min-height:48px;border:0;border-radius:10px;background:#2b2f36;color:#eee;font-size:15px}button:active{background:#4a6}.d{background:#34506b}.r{background:#7a2b2b}h3{margin:12px 0 0;font-size:13px;color:#888;font-weight:500}</style>
<img src="/stream" alt="가상 로봇"><div class="w"><div id="s"></div>
<h3>주행 (누르고 있는 동안)</h3><div class="g"><span></span><button class="d" data-v="0.4" data-w="0">앞으로</button><span></span><button class="r" onclick="c('estop')">비상 정지</button>
<button class="d" data-v="0" data-w="0.8">왼쪽</button><button class="d" data-v="-0.3" data-w="0">뒤로</button><button class="d" data-v="0" data-w="-0.8">오른쪽</button><button onclick="c('reset')">처음으로</button>
<button class="d" data-v="0.8" data-w="0">빠르게</button><button class="d" data-v="0.3" data-w="0.6">앞 왼쪽</button><button class="d" data-v="0.3" data-w="-0.6">앞 오른쪽</button><span></span></div>
<h3>승강과 팔</h3><div class="g"><button onclick="c('lift&d=100')">올림</button><button onclick="c('lift&d=-100')">내림</button><button onclick="c('grip')">집게</button><button onclick="p('접기')">접기</button>
<button onclick="p('바닥 줍기')">바닥 줍기</button><button onclick="p('식탁')">식탁</button><button onclick="p('싱크대')">싱크대</button><button onclick="p('뻗기')">뻗기</button><button onclick="p('바구니에 넣기')">바구니</button></div>
<h3>보는 곳</h3><div class="g"><button onclick="c('cam&az=-30')">왼쪽으로</button><button onclick="c('cam&az=30')">오른쪽으로</button><button onclick="c('cam&dist=-0.4')">가까이</button><button onclick="c('cam&dist=0.4')">멀리</button>
<button onclick="c('cam&el=-10')">위에서</button><button onclick="c('cam&el=10')">옆에서</button><button onclick="c('eye')">로봇 카메라</button></div></div>
<script>function c(q){fetch('/cmd?k='+q,{method:'POST'})}function p(n){c('pose&n='+encodeURIComponent(n))}
let h=null;document.querySelectorAll('.d').forEach(b=>{const go=()=>c('drive&v='+b.dataset.v+'&w='+b.dataset.w);
b.addEventListener('pointerdown',e=>{e.preventDefault();go();clearInterval(h);h=setInterval(go,250)});['pointerup','pointerleave','pointercancel'].forEach(n=>b.addEventListener(n,()=>{clearInterval(h);c('drive&v=0&w=0')}))});
setInterval(()=>fetch('/state').then(r=>r.json()).then(s=>{document.getElementById('s').textContent='속도 '+s['속도']+' m/s · 승강 '+s['승강']+' mm · 기움 앞뒤 '+s['앞뒤기움']+'° 옆 '+s['옆기움']+'° · 앞바퀴 짐 '+s['앞바퀴짐']+' N · 넘어짐 막이 '+s['넘어짐막이']+' N · 팔 힘 '+s['팔힘']+' %'+(s['비상정지']?' · 비상 정지':'')+(s['닿은곳'].length?' · 닿음: '+s['닿은곳'].join(', '):'')}).catch(()=>{}),700)</script></html>'''
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/': self._send(200, 'text/html; charset=utf-8', PAGE.encode())
        elif u.path == '/state': self._send(200, 'application/json', json.dumps(state, ensure_ascii=False).encode())
        elif u.path == '/stream':
            self.send_response(200); self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=f'); self.send_header('Cache-Control', 'no-store'); self.end_headers(); last = -1
            try:
                while True:
                    with cond:
                        cond.wait_for(lambda: frame[1] != last, timeout=2); b, last = frame
                    self.wfile.write(b'--f\r\nContent-Type: image/jpeg\r\nContent-Length: ' + str(len(b)).encode() + b'\r\n\r\n' + b + b'\r\n')
            except (BrokenPipeError, ConnectionError, OSError): pass
        else: self._send(404, 'text/plain', b'')
    def do_POST(self):
        u = urlparse(self.path)
        if u.path == '/cmd': cmds.put({k: v[0] for k, v in parse_qs(u.query).items()}); self._send(200, 'text/plain', b'ok')
        else: self._send(404, 'text/plain', b'')
    def _send(self, code, ct, body):
        self.send_response(code); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)
if __name__ == '__main__':
    threading.Thread(target=sim_loop, daemon=True).start()
    print(f'뷰어 http://127.0.0.1:{PORT}  (장면: {WORLD})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
