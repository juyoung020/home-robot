"""SO-101 원본 URDF 와 메시를 읽어 관절 각도대로 놓는다 (순기구학).
출처: ref/arm/SO-ARM100/Simulation/SO101/so101_new_calib.urdf 와 assets/*.stl (TheRobotStudio, Apache-2.0)
단위: URDF 는 m. 이 모듈은 mm 로 돌려준다."""
import os, numpy as np, xml.etree.ElementTree as E
HERE = os.path.dirname(os.path.abspath(__file__))
SO101_DIR = os.path.normpath(os.path.join(HERE, '..', '..', 'ref', 'arm', 'SO-ARM100', 'Simulation', 'SO101'))
URDF = os.path.join(SO101_DIR, 'so101_new_calib.urdf')
CHAIN = ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 'wrist_flex', 'wrist_roll']

def _rpy(a):
    x, y, z = a; c, s = np.cos, np.sin
    return (np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]]) @ np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]])
            @ np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]]))

def _T(o):
    T = np.eye(4)
    if o is not None:
        T[:3, :3] = _rpy([float(v) for v in (o.get('rpy') or '0 0 0').split()])
        T[:3, 3] = [float(v) for v in (o.get('xyz') or '0 0 0').split()]
    return T

def _rz(q):
    T = np.eye(4); T[0, 0] = T[1, 1] = np.cos(q); T[1, 0] = np.sin(q); T[0, 1] = -np.sin(q); return T

class SO101:
    def __init__(self, urdf=URDF):
        r = E.parse(urdf).getroot()
        self.J = {j.get('name'): j for j in r.findall('joint')}
        self.L = {l.get('name'): l for l in r.findall('link')}
        self.lim = {n: (float(j.find('limit').get('lower')), float(j.find('limit').get('upper'))) for n, j in self.J.items() if j.find('limit') is not None}
        self.mass = {n: float(l.find('inertial/mass').get('value')) for n, l in self.L.items() if l.find('inertial/mass') is not None}
        self.com = {n: np.array([float(v) for v in l.find('inertial/origin').get('xyz').split()] + [1]) for n, l in self.L.items() if l.find('inertial/origin') is not None}
        self._mesh = {}

    def fk(self, q):
        """q: 관절 이름 -> rad. 돌려주는 값: 링크 이름 -> 4x4 (m, 팔 바닥판 기준)"""
        out = {'base_link': np.eye(4)}
        todo = list(self.J.values())
        while todo:
            rest = []
            for j in todo:
                p = j.find('parent').get('link')
                if p not in out: rest.append(j); continue
                T = out[p] @ _T(j.find('origin'))
                if j.get('type') == 'revolute': T = T @ _rz(q.get(j.get('name'), 0.0))
                out[j.find('child').get('link')] = T
            if len(rest) == len(todo): break
            todo = rest
        return out

    def link_meshes(self, kind='visual'):
        """링크 이름 -> [(stl 경로, 링크 기준 4x4)]"""
        res = {}
        for n, l in self.L.items():
            res[n] = [(os.path.join(SO101_DIR, v.find('geometry/mesh').get('filename')), _T(v.find('origin'))) for v in l.findall(kind) if v.find('geometry/mesh') is not None]
        return res

    def posed_mesh(self, q, base_T=np.eye(4), per_link=False):
        """관절 각도 q 로 놓은 실제 형상. mm 단위 trimesh. base_T 는 mm 단위 4x4 (팔 바닥판 원점의 세계 자세)"""
        import trimesh
        fk = self.fk(q); parts = {}
        S = np.diag([1000, 1000, 1000, 1.0])
        for n, items in self.link_meshes().items():
            ms = []
            for path, Tv in items:
                if path not in self._mesh: self._mesh[path] = trimesh.load(path, force='mesh')
                m = self._mesh[path].copy(); m.apply_transform(base_T @ S @ fk[n] @ Tv); ms.append(m)
            if ms: parts[n] = trimesh.util.concatenate(ms)
        return parts if per_link else trimesh.util.concatenate(list(parts.values()))

    def tip(self, q):
        return self.fk(q)['gripper_frame_link']

    def com_of(self, q):
        fk = self.fk(q); m = sum(self.mass.values())
        return sum(self.mass[n] * (fk[n] @ self.com[n])[:3] for n in self.mass if n in self.com) / m, m
