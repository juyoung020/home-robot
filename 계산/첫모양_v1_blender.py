import bpy,math,json,sys
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as w2c
which=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(n,c,r=.5,m=0):
    k=bpy.data.materials.new(n); k.use_nodes=True; b=next(x for x in k.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m; return k
W=mat('w',(.85,.86,.88)); K=mat('k',(.03,.03,.035),.7); A=mat('a',(.55,.58,.62),.3,.9); O=mat('o',(.95,.35,.05)); B=mat('b',(.05,.25,.7)); G=mat('g',(.1,.5,.25)); T=mat('t',(.55,.33,.16)); F=mat('f',(.78,.78,.76),.9); R=mat('r',(.8,.05,.05)); Y=mat('y',(.95,.7,.1))
def fin(m,bev=0):
    o=bpy.context.object; o.data.materials.append(m)
    if bev: d=o.modifiers.new('b','BEVEL'); d.width=bev; d.segments=3
    return o
def box(x,y,z,sx,sy,sz,m,bev=.004):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z)); o=bpy.context.object; o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,scale=True); return fin(m,bev)
def cyl(a,b,r,m):
    a,b=V(a),V(b); d=b-a; bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d.length,vertices=48,location=(a+b)/2); o=bpy.context.object; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return fin(m,.003 if r>.02 else 0)
def bar(a,b,w,m):
    a,b=V(a),V(b); d=b-a; bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)/2); o=bpy.context.object; o.scale=(w,w,d.length+w*.5); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return fin(m,.005)
def wheel(x,y,s=1,z=.0825):
    cyl((x,y-.026,z),(x,y+.026,z),.0825,K); cyl((x,y-.029,z),(x,y+.029,z),.056,A)
def arm(x,y,z,tx,tz):
    L1,L2=.116,.135; wx,wz=tx,tz+.16; dx,dz=wx-x,wz-z; d=math.hypot(dx,dz)
    a=math.atan2(dz,dx)+math.acos(max(-1,min(1,(L1*L1+d*d-L2*L2)/(2*L1*d))))
    e=(x+L1*math.cos(a),y,z+L1*math.sin(a)); w=(wx,y,wz)
    box(x,y,z-.035,.07,.07,.06,K); bar((x,y,z),e,.038,W); bar(e,w,.034,W)
    for p in ((x,y,z),e,w): cyl((p[0],p[1]-.027,p[2]),(p[0],p[1]+.027,p[2]),.021,K)
    bar(w,(wx,y,wz-.06),.036,K); box(wx-.018,y,tz+.045,.01,.022,.09,O,.002); box(wx+.018,y,tz+.045,.01,.022,.09,O,.002)
def robot(h,tz):
    box(.05,0,.115,.52,.36,.11,W,.015); box(-.03,0,.065,.24,.24,.02,G)
    for s in (1,-1): wheel(.21,s*.215)
    cyl((-.19,-.015,.055),(-.19,.015,.055),.055,K); box(-.2,0,.09,.05,.05,.02,A)
    c=.11; box(c,0,.62,.04,.04,.90,A,.002)
    for s in (1,-1): box(c,s*.026,.62,.012,.01,.86,K,.001)
    cyl((c+.034,0,.18),(c+.034,0,1.06),.005,A); box(c,0,1.085,.06,.06,.05,K)
    box(c+.055,0,h-.07,.03,.34,.10,B); box(c+.10,0,h-.075,.09,.32,.015,B)
    for s in (1,-1): arm(c+.12,s*.12,h,.43,tz)
    bar((c+.055,0,h),(c+.055,0,h+.17),.018,A); box(c+.065,0,h+.19,.025,.09,.025,K); 
    for s in (-.028,0,.028): cyl((c+.077,s,h+.19),(c+.082,s,h+.19),.007,B)
    box(-.13,0,.18,.2,.28,.012,Y); 
    for s in (1,-1): box(-.13,s*.14,.225,.2,.008,.09,Y,.002); box(-.13+s*.1,0,.225,.008,.28,.09,Y,.002)
    cyl((-.02,.13,.17),(-.02,.13,.195),.016,R)
L={}
if which=='hover':
    for s in (1,-1):
        wheel(0,s*.29); box(0,s*.14,.10,.17,.22,.05,B,.02); box(0,s*.14,.128,.14,.17,.008,K,.003)
    cyl((0,-.05,.10),(0,.05,.10),.03,A)
    wheel(.55,-.12); wheel(.55,.12); cyl((.55,-.2,.0825),(.55,-.14,.0825),.008,A); cyl((.55,.14,.0825),(.55,.2,.0825),.008,A)
    L={'발판':(0,.14,.135),'바퀴 (모터가 안에 있음)':(0,-.32,.12),'이 바퀴 2개만 꺼내 씀':(.55,-.12,.165)}
    cam,tgt,fl=(1.9,-1.5,1.15),(.24,0,.07),52
else:
    hi=which=='high'; h,tz=(.95,.77) if hi else (.31,.02); robot(h,tz)
    if hi: box(.60,0,.735,.46,.9,.03,T); [box(.79,s*.4,.36,.04,.04,.72,T) for s in (1,-1)]; cyl((.43,.12,.75),(.43,.12,.83),.016,G); cyl((.43,-.12,.75),(.43,-.12,.83),.016,O)
    else: box(.43,.12,.018,.03,.03,.036,R); box(.43,-.12,.018,.03,.03,.036,G)
    L={'기둥':(.11,0,.62 if not hi else .45),'팔 2개 (SO-101)':(.25,-.12,h+.06),'D435 카메라':(.175,-.045,h+.19),'호버보드 바퀴':(.10,-.245,.08),'배터리·컴퓨터 (몸체 안)':(-.1,-.18,.12),'바구니':(-.2,-.14,.24),'보조 바퀴':(-.2,-.015,.03)}
    if not hi: L['승강 모터']=(.11,-.03,1.09)
    cam,tgt,fl=(2.0,-2.55,1.45),(.14,0,.53),52
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0)); fin(F)
def light(p,e,s):
    bpy.ops.object.light_add(type='AREA',location=p); o=bpy.context.object; o.data.energy=e; o.data.size=s; o.rotation_euler=(V((.1,0,.4))-V(p)).to_track_quat('-Z','Y').to_euler()
light((2,-2,3),130,2); light((-2.5,-1.5,2.5),60,2); light((0,3,3),60,2)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; n=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND'); n.inputs[0].default_value=(1,1,1,1); n.inputs[1].default_value=.45
bpy.ops.object.camera_add(location=cam); c=bpy.context.object; c.rotation_euler=(V(tgt)-V(cam)).to_track_quat('-Z','Y').to_euler(); c.data.lens=fl; sc.camera=c
sc.render.engine='CYCLES'; sc.cycles.samples=40; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.view_settings.view_transform='Standard'
sc.render.resolution_x,sc.render.resolution_y=(1000,560) if which=='hover' else (900,1100); sc.render.filepath=sys.argv[-2]+'/v1_'+which+'.png'
bpy.context.view_layer.update(); json.dump({k:[w2c(sc,c,V(p)).x,1-w2c(sc,c,V(p)).y] for k,p in L.items()},open(which+'.json','w',encoding='utf-8'),ensure_ascii=False)
bpy.ops.render.render(write_still=True)
