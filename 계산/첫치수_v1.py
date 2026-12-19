# 첫 치수 계산: 팔 닿는 범위, 넘어짐, 꺾는 힘, 문턱, 승강. 좌표: x 앞, z 위, 원점 = 앞바퀴 축 바로 아래 바닥
import numpy as np, xml.etree.ElementTree as E, sys
g=9.81
r=E.parse(sys.argv[1]).getroot(); J={j.get('name'):j for j in r.findall('joint')}
M={l.get('name'):float(l.find('inertial/mass').get('value')) for l in r.findall('link') if l.find('inertial/mass') is not None}
Cg={l.get('name'):np.array([float(v) for v in l.find('inertial/origin').get('xyz').split()]+[1]) for l in r.findall('link') if l.find('inertial/origin') is not None}
print('팔 무게(설계 파일)',round(sum(M.values()),3),'kg')
def rpy(a):
    x,y,z=a;c,s=np.cos,np.sin
    return np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]])@np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])@np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]])
def T0(n):
    o=J[n].find('origin');T=np.eye(4);T[:3,:3]=rpy([float(v) for v in o.get('rpy').split()]);T[:3,3]=[float(v) for v in o.get('xyz').split()];return T
def Rz(q):
    T=np.tile(np.eye(4),(len(q),1,1));T[:,0,0]=T[:,1,1]=np.cos(q);T[:,1,0]=np.sin(q);T[:,0,1]=-np.sin(q);return T
lim=lambda n:[float(J[n].find('limit').get(k)) for k in('lower','upper')]
A=[np.linspace(*lim(n),61) for n in('shoulder_lift','elbow_flex','wrist_flex')]
q=np.stack(np.meshgrid(*A,indexing='ij'),-1).reshape(-1,3); N=len(q); z=np.zeros(N)
T=np.tile(np.eye(4),(N,1,1)); P={}; mom=M['base_link']*(T@Cg['base_link'])[:,0] if 'base_link' in M else 0
ch=[('shoulder_pan',z),('shoulder_lift',q[:,0]),('elbow_flex',q[:,1]),('wrist_flex',q[:,2]),('wrist_roll',z),('gripper_frame_joint',None)]
for n,a in ch:
    T=T@T0(n)
    if a is not None: T=T@Rz(a)
    P[n]=T[:,:3,3].copy(); c=J[n].find('child').get('link')
    if c in M: mom=mom+M[c]*(T@Cg[c])[:,0]
tip=P['gripper_frame_joint']; down=-T[:,2,2]; comx=mom/sum(M.values())
print('최대 앞으로 뻗기(어깨 기준 아래판 원점에서)',round(tip[:,0].max(),3),'m, 그때 팔 무게중심',round(comx[tip[:,0].argmax()],3))
# 배치
front=.10; deck=.17; col=-.10; arm=col+.075
for nm,ztip in(('바닥',.01),('식탁 75cm 위 5cm',.80),('싱크대 85cm 위 5cm',.90)):
    best=[]
    for h in np.arange(.18,1.11,.01):
        zt=tip[:,2]+h; x=tip[:,0]+arm; ok=(abs(zt-ztip)<.012)&(down>np.cos(np.radians(35)))
        if nm=='바닥':
            ok&=x>front+.03
            for k in('elbow_flex','wrist_flex','wrist_roll'): ok&=~((P[k][:,0]+arm<front+.03)&(P[k][:,2]+h<deck+.03))
        if ok.any(): best.append((h,x[ok].min(),x[ok].max()))
    print(nm,[f'판 {h:.2f} m: 축 앞 {a*100:.0f}~{b*100:.0f} cm' for h,a,b in best[::max(1,len(best)//5)]][:7])
# 넘어짐
def tipcalc(h,ext,pay,axle=0,cast=-.40,track=.43,mA=1.,body=None,txt=''):
    b=body or [(5.4,0,.0825),(3,-.15,.10),(3,-.28,.11),(1.5,-.12,.12),(1.5,-.24,.15),(3.2,col,.62),(1.2,col+.04,h-.05),(.3,col+.05,h+.19)]
    ca=.20 if ext else .08; L=b+[(2*mA,arm+ca,h+.08)]+([(2*pay,arm+(.42 if ext else .2),h)] if pay else [])
    m=sum(a[0] for a in L); X=sum(a[0]*a[1] for a in L)/m; Z=sum(a[0]*a[2] for a in L)/m
    fwd=-X; back=X-cast; e=np.array([0-cast,track/2]); side=(X-cast)*e[1]/np.hypot(*e)
    print(f'{txt}: 총 {m:.1f} kg, 무게중심 높이 {Z*100:.0f} cm, 앞여유 {fwd*100:.1f} cm, 기울기 한계 앞 {np.degrees(np.arctan(fwd/Z)):.0f}° 옆 {np.degrees(np.arctan(side/Z)):.0f}° 뒤 {np.degrees(np.arctan(back/Z)):.0f}°, 급정거 한계 {g*fwd/Z:.1f} m/s²')
tipcalc(.31,False,.15,txt='팔 내림·접음(주행)'); tipcalc(.95,False,.15,txt='팔 올림·접음'); tipcalc(.95,True,.15,txt='팔 올림·양팔 뻗음'); tipcalc(.95,True,.5,txt='팔 올림·뻗음·각 0.5kg')
print('그림 v0 배치(기둥이 축보다 1 cm 앞):'); col=.01; arm=.13
tipcalc(.95,True,.15,cast=-.30,body=[(5.4,0,.0825),(3,-.10,.10),(3,-.10,.11),(1.5,-.10,.12),(1.5,-.23,.15),(3.2,.01,.62),(1.2,.05,.9),(.3,.06,1.14)],txt='v0')
# 꺾는 힘, 블록, 볼트, 판
Mo=2*(1*g*(.12+.20)+.15*g*(.12+.42)); D=2*Mo
print(f'판을 꺾는 힘 정지 {Mo:.1f}, 2배 {D:.1f} N·m; 블록 4개, 간격 10 cm: 블록당 {D/.1/2:.0f} N; 팔 볼트(간격 5 cm, 2개): {D/2/.05/2:.0f} N; 알루미늄 5 mm 판(폭 10 cm) 응력 {6*D/2/(.10*.005**2)/1e6:.0f} MPa')
W=21*g*.65
for R,n in((.0825,'호버보드 16.5cm'),):
    for h in(.02,.03,.04,.05): x=np.sqrt(R*R-(R-h)**2); print(n,f'문턱 {h*100:.0f} cm: 바퀴당 {W*x/2:.1f} N·m')
F=4.7*g; print(f'승강 {F:.0f} N, T8x2 필요 토크 {F*.002/(2*np.pi*.25):.3f} N·m, 600rpm 70cm {700/20:.0f} 초; 리드각 {np.degrees(np.arctan(2/(np.pi*7))):.1f}°, 마찰각 μ0.10~0.15 {np.degrees(np.arctan(.1)):.1f}~{np.degrees(np.arctan(.15)):.1f}°')
