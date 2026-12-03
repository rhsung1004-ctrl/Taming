# 사령술사 3D 배경 소품 제작 공통 도구 (Blender 4.0, 배경 실행)
#
# 과정
#   1. 도형 조립 (box, cyl, sphere, prism ...)
#   2. 깎기: chip() — 모서리를 평평한 면으로 쳐낸다 (둥근 구멍이 아니라 정으로 친 자국)
#   3. 리메시: 한 덩어리로 합친다
#   4. 조각: surface() — 금, 판처럼 갈라진 면, 패인 자국, 결, 층리를 실제 형태로 새긴다 (지오메트리 노드)
#   5. 저폴리 복사본 → 고폴리의 색·굴곡을 텍스처로 굽는다 (finish)
#   6. FBX 내보내기: 이름_LOD0, 이름_LOD1 (Unity가 LOD 그룹을 자동으로 만든다)
#
# 재질 이름 규칙 (Unity 도구가 이름으로 머티리얼을 바꿔 끼운다)
#   Main        굽기 텍스처 (이름_albedo.jpg, 이름_normal.png)
#   Glow_Soul   보랏빛 영혼 발광      Glow_Spirit 창백한 청록 발광      Glow_Toxic 독기 어린 초록 발광      Glow_Ember 잿불
#   Foliage     잎·풀·덩굴·이끼·거미줄 (foliage_atlas.png, 정점 색 = 색, 정점 알파 = 바람에 흔들리는 정도)
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, Euler

sc = None
OUT = None
LOWS = {}
R = math.radians

def init(out, samples=24):
    global sc, OUT
    OUT = out
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.threads_mode = 'AUTO'

# ───────────────────────── 기본 조작 ─────────────────────────
def act(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o

def xf(o):
    act(o)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return o

def xf_all(o):
    act(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o

def origin0(o):
    """원점을 월드 (0,0,0)으로 (바닥 중심 = 0 이 되도록 모델링한다)"""
    act(o)
    sc.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    return o

def apply_all(o):
    act(o)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    return o

def delete(o):
    if o is not None and o.name in bpy.data.objects:
        bpy.data.objects.remove(o, do_unlink=True)

def box(sx, sy, sz, loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = (sx, sy, sz)
    return xf(o)

def cyl(r, h, loc=(0, 0, 0), verts=24, r2=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r if r2 is None else r2, depth=h, location=loc, rotation=rot)
    return xf(bpy.context.object)

def sphere(r, loc=(0, 0, 0), scale=(1, 1, 1), sub=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale
    return xf(o)

def torus(R_, r, loc=(0, 0, 0), rot=(0, 0, 0), seg=40, minor=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r, major_segments=seg, minor_segments=minor, location=loc, rotation=rot)
    return xf(bpy.context.object)

def link(o):
    """새로 만든 객체를 장면에 넣는다 (kit.sc 는 init() 뒤에 생기므로 from kit import * 로 가져온 sc 를 쓰지 말 것)"""
    sc.collection.objects.link(o)
    return o

def mesh_from(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update(calc_edges=True)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return o

def prism(poly, y0, y1):
    """XZ 평면의 다각형을 Y 방향으로 늘인 기둥 (박공 지붕, 뾰족 아치 등)"""
    n = len(poly)
    verts = [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return mesh_from("prism", verts, faces)

def pointed_arch(w, h_spring, rise, steps=12):
    """뾰족 아치 윤곽 (XZ). 바닥 폭 w, 수직 부분 높이 h_spring, 그 위 뾰족 부분 높이 rise"""
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, h_spring)]
    r = (w * w / 4 + rise * rise) / w            # 두 원호의 반지름
    for i in range(1, steps):
        t = i / steps
        # 오른쪽 원호: 중심 (w/2 - r, h_spring)
        a = math.asin(min(1, rise / r)) * t
        pts.append((w / 2 - r + r * math.cos(a), h_spring + r * math.sin(a)))
    pts.append((0, h_spring + rise))
    for i in range(steps - 1, 0, -1):
        t = i / steps
        a = math.asin(min(1, rise / r)) * t
        pts.append((-(w / 2 - r + r * math.cos(a)), h_spring + r * math.sin(a)))
    pts.append((-w / 2, h_spring))
    return pts

def join(objs):
    objs = [o for o in objs if o is not None]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    return bpy.context.object

def copy(o):
    c = o.copy()
    c.data = o.data.copy()
    sc.collection.objects.link(c)
    return c

def _bool(a, cutters, op):
    col = bpy.data.collections.new("cutters")
    sc.collection.children.link(col)
    for c in cutters:
        for uc in list(c.users_collection):
            uc.objects.unlink(c)
        col.objects.link(c)
    m = a.modifiers.new('bool', 'BOOLEAN')
    m.operation = op
    m.operand_type = 'COLLECTION'
    m.collection = col
    m.solver = 'EXACT'
    act(a)
    bpy.ops.object.modifier_apply(modifier=m.name)
    for c in list(col.objects):
        bpy.data.objects.remove(c, do_unlink=True)
    bpy.data.collections.remove(col)
    return a

def cut(a, *cutters):
    """a 에서 cutters 를 파낸다"""
    flat = []
    for c in cutters:
        flat += list(c) if isinstance(c, (list, tuple)) else [c]
    return _bool(a, flat, 'DIFFERENCE')

def union(a, *others):
    flat = []
    for c in others:
        flat += list(c) if isinstance(c, (list, tuple)) else [c]
    return _bool(a, flat, 'UNION')

# ───────────────────────── 깎기: 평평한 면으로 쳐낸 자국 ─────────────────────────
def edge_points(o, n, rng, sharp_deg=30.0, zmin=-1e9, zmax=1e9):
    """날카로운 모서리 위의 무작위 점과 그 자리의 바깥 방향"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.normal_update()
    cands, weights = [], []
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        ang = e.calc_face_angle(0.0)
        if ang < R(sharp_deg):
            continue
        out = (e.link_faces[0].normal + e.link_faces[1].normal).normalized()
        cands.append((e.verts[0].co.copy(), e.verts[1].co.copy(), out))
        weights.append(e.calc_length())
    bm.free()
    pts = []
    if not cands:
        return pts
    mw = o.matrix_world
    for _ in range(n * 4):
        if len(pts) >= n:
            break
        a, b, out = rng.choices(cands, weights)[0]
        p = mw @ a.lerp(b, rng.uniform(0.05, 0.95))
        if zmin <= p.z <= zmax:
            pts.append((p, (mw.to_3x3() @ out).normalized()))
    return pts

def chip(o, rng, n=12, size=(0.03, 0.09), sharp_deg=30.0, bite=0.45, zmin=-1e9, zmax=1e9):
    """모서리를 정으로 친 것처럼 평평한 면으로 쳐낸다. bite: 클수록 깊게."""
    cutters = []
    for p, out in edge_points(o, n, rng, sharp_deg, zmin, zmax):
        s = rng.uniform(*size)
        c = box(s * rng.uniform(0.8, 1.6), s * rng.uniform(0.8, 1.4), s * rng.uniform(0.6, 1.2),
                rot=(rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)))
        c.location = p + out * (s * (0.55 - bite))
        cutters.append(c)
    if cutters:
        cut(o, cutters)
    return o

def slice_rock(o, rng, planes=14, depth=(0.05, 0.25)):
    """여러 각도의 평면으로 잘라 깎아낸 바위 덩어리 (볼록한 각진 형태)"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(planes):
        nrm = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 1))).normalized()
        # 이 방향으로 물체가 차지하는 두께 중 depth 비율만큼 바깥쪽을 잘라낸다
        proj = [v.co.dot(nrm) for v in bm.verts]
        mx, mn = max(proj), min(proj)
        co = nrm * (mx - (mx - mn) * rng.uniform(*depth))
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=nrm, clear_outer=True)
        edges = [g for g in r['geom_cut'] if isinstance(g, bmesh.types.BMEdge)]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bm.to_mesh(o.data); bm.free()
    o.data.update()
    return o

# ───────────────────────── 리메시와 조각 ─────────────────────────
def remesh(o, voxel):
    m = o.modifiers.new('remesh', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    m.adaptivity = 0.0
    apply_all(o)
    return o

def _ng_link(ng, a, b):
    ng.links.new(a, b)

def surface(o, layers, seed=0, guide=None, store=None, mask=None):
    """지오메트리 노드로 표면을 실제로 조각한다 (법선 방향으로 밀고 당김).
    layers: dict 목록
      {'t':'lumps',  'scale':1.5, 'amp':0.02}                         완만한 굴곡
      {'t':'plates', 'scale':4,   'amp':0.012, 'cover':0.6}            판처럼 들뜨고 갈라진 면 (칸마다 높이가 달라 날카로운 턱이 생김)
      {'t':'cracks', 'scale':3,   'width':0.03, 'depth':0.02, 'cover':0.55}  금 (가늘고 깊은 홈)
      {'t':'pits',   'scale':18,  'depth':0.006, 'cover':0.5}          잔 구멍
      {'t':'grain',  'scale':60,  'amp':0.0015}                        잔 결
      (k10a) terrace 에 'rise' (0~0.3): 턱 벽을 띠의 마지막 그 비율 동안 비스듬히 (수직 턱 대신 깎은 비탈)
      {'t':'strata', 'freq':6,    'amp':0.02, 'warp':0.4}              가로 층리 (절벽)
      {'t':'bark',   'scale':5,   'width':0.12, 'depth':0.025, 'stretch':0.12}   나무껍질 세로 균열 (guide 필요)
                     (v3b) 'ridge': 판 위 잔 물결 비율(기본 0.25, 크면 구겨진 천), 'plate': 판마다 높이 차, 'warp': 골 휘어짐
      {'t':'chisel', 'scale':9,   'amp':0.003, 'tilt':0.9, 'jitter':0.7}  (v3) 평면 끌 자국: 칸마다 기울기가 다른 평면으로 얕게 깎은 면
      terrace 에 'soft' (기본 0.35): 턱 위를 굴리는 정도. v3 는 0.08~0.12 로 또렷하게
      (v3b) 어느 층이든 'face': (x,y,z) 를 주면 그 방향을 향한 면에만 (face_lo~face_hi 로 부드럽게)
    guide: 나무 뼈대 메쉬 (각 점에 'dir' 속성 = 가지 방향). 껍질 결을 가지 방향으로 늘이는 데 쓴다.
    mask (k10a): (속성 이름, d0, d1, lo) — 그 정점 속성이 d0 이하면 밀고 당긴 양에 lo 를, d1 이상이면 1 을 곱한다
      (sculpt_a(edge_fade=…) 가 꺾인 모서리까지 거리 'edist2' 로 모서리 둘레 조각을 덜어 깎은 모서리를 살린다)
    store (k6): 이름을 주면 이 층들의 밀고 당긴 양(m, 음수 = 파인 곳)을 정점 속성으로 남긴다 → paint3(hcav=...) 가
      금·껍질 골을 AO 표본 잡음 없이 정확히 어둡게 칠한다 (결 따라 어두운 금)"""
    ng = bpy.data.node_groups.new("surface", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes
    gin = N.new('NodeGroupInput'); gout = N.new('NodeGroupOutput')
    pos = N.new('GeometryNodeInputPosition')
    nrm = N.new('GeometryNodeInputNormal')
    rnd = random.Random(seed)
    # 씨앗별로 좌표를 옮겨 같은 무늬가 반복되지 않게
    off = N.new('ShaderNodeVectorMath'); off.operation = 'ADD'
    off.inputs[1].default_value = (rnd.uniform(-50, 50), rnd.uniform(-50, 50), rnd.uniform(-50, 50))
    _ng_link(ng, pos.outputs[0], off.inputs[0])
    P = off.outputs[0]

    def math(op, a, b=None, c=None):
        m = N.new('ShaderNodeMath'); m.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if hasattr(v, 'is_linked') or hasattr(v, 'links'):
                _ng_link(ng, v, m.inputs[i])
            else:
                m.inputs[i].default_value = v
        return m.outputs[0]

    def maprange(v, a, b, c, d, clamp=True):
        m = N.new('ShaderNodeMapRange'); m.clamp = clamp
        _ng_link(ng, v, m.inputs['Value'])
        m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b
        m.inputs['To Min'].default_value = c; m.inputs['To Max'].default_value = d
        return m.outputs['Result']

    def noise(vec, scale, detail=4.0, rough=0.5):
        t = N.new('ShaderNodeTexNoise')
        _ng_link(ng, vec, t.inputs['Vector'])
        t.inputs['Scale'].default_value = scale
        t.inputs['Detail'].default_value = detail
        t.inputs['Roughness'].default_value = rough
        return t.outputs['Fac']

    def voronoi(vec, scale, feature='F1', rand=1.0):
        t = N.new('ShaderNodeTexVoronoi'); t.feature = feature
        _ng_link(ng, vec, t.inputs['Vector'])
        t.inputs['Scale'].default_value = scale
        t.inputs['Randomness'].default_value = rand
        return t

    def warp(vec, scale, amt):
        t = N.new('ShaderNodeTexNoise')
        _ng_link(ng, vec, t.inputs['Vector'])
        t.inputs['Scale'].default_value = scale
        t.inputs['Detail'].default_value = 2.0
        sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'
        _ng_link(ng, t.outputs['Color'], sub.inputs[0]); sub.inputs[1].default_value = (0.5, 0.5, 0.5)
        sca = N.new('ShaderNodeVectorMath'); sca.operation = 'SCALE'
        _ng_link(ng, sub.outputs[0], sca.inputs[0]); sca.inputs['Scale'].default_value = amt
        add = N.new('ShaderNodeVectorMath'); add.operation = 'ADD'
        _ng_link(ng, vec, add.inputs[0]); _ng_link(ng, sca.outputs[0], add.inputs[1])
        return add.outputs[0]

    def cover(vec, amount, scale=1.2):
        """amount(0~1)만큼의 영역에만 효과가 나타나게 하는 가리개"""
        n = noise(vec, scale, 2.0)
        return maprange(n, 0.5 - (amount - 0.5) * 0.35 - 0.04, 0.5 - (amount - 0.5) * 0.35 + 0.04, 0.0, 1.0) if amount < 0.999 else None

    def masked(v, m):
        return v if m is None else math('MULTIPLY', v, m)

    # 껍질 결 방향: 뼈대에서 가장 가까운 점의 'dir'
    Pbark = None
    if guide is not None:
        oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = guide; oi.transform_space = 'RELATIVE'
        near = N.new('GeometryNodeSampleNearest'); near.domain = 'POINT'
        _ng_link(ng, oi.outputs['Geometry'], near.inputs['Geometry'])
        _ng_link(ng, pos.outputs[0], near.inputs['Sample Position'])
        na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT_VECTOR'; na.inputs['Name'].default_value = 'dir'
        si = N.new('GeometryNodeSampleIndex'); si.data_type = 'FLOAT_VECTOR'; si.domain = 'POINT'
        _ng_link(ng, oi.outputs['Geometry'], si.inputs['Geometry'])
        _ng_link(ng, na.outputs['Attribute'], si.inputs['Value'])
        _ng_link(ng, near.outputs['Index'], si.inputs['Index'])
        D = si.outputs['Value']
        Pbark = (D, P)

    total = None
    for L in layers:
        t = L['t']
        v = None
        if t == 'lumps':
            n = noise(P, L.get('scale', 1.5), L.get('detail', 3.0))
            v = maprange(n, 0.25, 0.75, -L['amp'], L['amp'], clamp=False)
        elif t == 'grain':
            n = noise(P, L.get('scale', 60), 2.0)
            v = maprange(n, 0.3, 0.7, -L['amp'], L['amp'])
        elif t == 'plates':
            vo = voronoi(warp(P, L['scale'] * 0.6, L.get('warp', 0.25) / L['scale']), L['scale'])   # v3: warp 0.05 안팎 = 곧은 경계(각진 판)
            sep = N.new('ShaderNodeSeparateXYZ'); _ng_link(ng, vo.outputs['Color'], sep.inputs[0])
            h = maprange(sep.outputs['X'], 0.0, 1.0, -L['amp'], L['amp'] * 0.35)
            v = masked(h, cover(P, L.get('cover', 0.6), L.get('cover_scale', 1.3)))
        elif t == 'terrace':
            # 잡음의 등고선을 따라 계단처럼 깨진 턱 (자연스럽게 겹겹이 떨어져 나간 돌)
            n = noise(warp(P, L['scale'] * 0.5, 0.2 / L['scale']), L['scale'], L.get('detail', 3.0), 0.55)
            st = L.get('steps', 5)
            q = math('DIVIDE', math('FLOOR', math('MULTIPLY', n, st)), st)
            # 턱 바로 위를 살짝 둥글게 (완전 수직이면 굽기에서 계단 현상). v3 는 'soft' 를 0.1 안팎으로 줄여 턱을 또렷하게
            fr = math('FRACT', math('MULTIPLY', n, st))
            soft = maprange(fr, 0.0, 0.25, -L.get('soft', 0.35) / st, 0.0)
            if L.get('rise', 0.0) > 0:
                # (k10a) 턱 벽을 띠의 마지막 rise 비율 동안 비스듬히 오르게 (값이 끊기지 않음 = 깎은 비탈 벽). 0 이면 예전처럼 수직 턱.
                # 큰 턱(바위 4~5 cm)이 수직이면 노멀이 70 도 넘게 누워 굽기 steep 이 커진다 (rock_b 5.6%)
                soft = math('ADD', soft, maprange(fr, 1.0 - L['rise'], 1.0, 0.0, 1.0 / st))
            v = masked(maprange(math('ADD', q, soft), 0.2, 0.8, -L['amp'], L['amp']), cover(P, L.get('cover', 1.0), L.get('cover_scale', 1.2)))
        elif t == 'fissure':
            # 잡음 등고선 위의 가늘고 구불구불한 금 (그물 모양이 아니라 자연스러운 금)
            n = noise(warp(P, L['scale'] * 0.7, 0.25 / L['scale']), L['scale'], L.get('detail', 4.0), 0.6)
            line = math('ABSOLUTE', math('SUBTRACT', n, 0.5))
            d = maprange(line, 0.0, L['width'], -L['depth'], 0.0)
            v = masked(d, cover(P, L.get('cover', 0.6), L.get('cover_scale', 1.4)))
        elif t == 'chisel':
            # (v3) 평면 끌 자국: 칸(보로노이)마다 바닥이 평평하고 벽이 비스듬한 얕은 홈 (정으로 쳐낸 면).
            # 깊이 = 경계까지 거리(0 → 경계에서 0) × 칸마다 다른 깊이·기울기 → 경계에서 이어져(값이 튀지 않아) 복셀 계단이 생기지 않고,
            # 칸 안은 평면, 칸 사이는 또렷한 능선이 된다 (plates·terrace 처럼 값이 뚝 끊기는 층은 리메시 격자에 톱니가 생긴다)
            sc_ = L['scale']
            Wp = warp(P, sc_ * 0.5, L.get('warp', 0.08) / sc_)
            ve = voronoi(Wp, sc_, 'DISTANCE_TO_EDGE')
            vo = voronoi(Wp, sc_)
            loc = N.new('ShaderNodeVectorMath'); loc.operation = 'SUBTRACT'
            _ng_link(ng, Wp, loc.inputs[0]); _ng_link(ng, vo.outputs['Position'], loc.inputs[1])
            g = N.new('ShaderNodeVectorMath'); g.operation = 'SUBTRACT'
            _ng_link(ng, vo.outputs['Color'], g.inputs[0]); g.inputs[1].default_value = (0.5, 0.5, 0.5)
            dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
            _ng_link(ng, loc.outputs[0], dot.inputs[0]); _ng_link(ng, g.outputs[0], dot.inputs[1])
            sep = N.new('ShaderNodeSeparateXYZ'); _ng_link(ng, vo.outputs['Color'], sep.inputs[0])
            # 칸 바닥: 0.55~1 사이 깊이 + 칸 안 위치에 따른 기울기 (평면)
            lin = math('MULTIPLY', dot.outputs['Value'], sc_ * L.get('tilt', 0.9))
            base_ = math('ADD', math('MULTIPLY', sep.outputs['X'], L.get('jitter', 0.6)), 1.0 - L.get('jitter', 0.6))
            floor_ = maprange(math('ADD', base_, lin), 0.0, 1.4, 0.15, 1.0)
            # 벽: 경계에서 칸 반지름의 'wall' 비율까지 비스듬히
            wall = maprange(ve.outputs['Distance'], 0.0, L.get('wall', 0.12), 0.0, 1.0)     # 보로노이 거리는 칸 크기 단위 (0~0.5)
            v = masked(math('MULTIPLY', math('MULTIPLY', wall, floor_), -L['amp']), cover(P, L.get('cover', 1.0), L.get('cover_scale', 1.3)))
        elif t == 'cracks':
            vo = voronoi(warp(P, L['scale'] * 0.8, L.get('warp', 0.3) / L['scale']), L['scale'], 'DISTANCE_TO_EDGE')   # v3: warp 0.08 = 곧게 꺾인 금
            d = maprange(vo.outputs['Distance'], 0.0, L['width'], -L['depth'], 0.0)
            v = masked(d, cover(P, L.get('cover', 0.55), L.get('cover_scale', 1.6)))
        elif t == 'pits':
            vo = voronoi(P, L['scale'], 'F1')
            d = maprange(vo.outputs['Distance'], 0.0, 0.32, -L['depth'], 0.0)
            v = masked(d, cover(P, L.get('cover', 0.5), 2.5))
        elif t == 'strata':
            sep = N.new('ShaderNodeSeparateXYZ'); _ng_link(ng, warp(P, 0.7, L.get('warp', 0.4)), sep.inputs[0])
            z = math('MULTIPLY', sep.outputs['Z'], L['freq'])
            fr = math('FRACT', z)
            step = maprange(fr, 0.0, 0.12, -L['amp'], 0.0)        # 층마다 아래쪽이 움푹 들어간 턱
            jag = math('MULTIPLY', noise(P, L['freq'] * 1.7, 3.0), L['amp'] * 0.8)
            v = math('ADD', step, jag)
        elif t == 'bark':
            if Pbark is None:
                raise ValueError("bark 층은 guide(나무 뼈대)가 필요합니다")
            D, PP = Pbark
            # 결을 가지 방향으로 늘인다: q = p - d*(p·d)*(1-stretch)
            dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
            _ng_link(ng, PP, dot.inputs[0]); _ng_link(ng, D, dot.inputs[1])
            k = math('MULTIPLY', dot.outputs['Value'], 1.0 - L.get('stretch', 0.12))
            sc_ = N.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'
            _ng_link(ng, D, sc_.inputs[0]); _ng_link(ng, k, sc_.inputs['Scale'])
            sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'
            _ng_link(ng, PP, sub.inputs[0]); _ng_link(ng, sc_.outputs[0], sub.inputs[1])
            Q = warp(sub.outputs[0], L['scale'] * 0.5, L.get('warp', 0.15) / L['scale'])
            vo = voronoi(Q, L['scale'], 'DISTANCE_TO_EDGE')
            groove = maprange(vo.outputs['Distance'], 0.0, L['width'], -L['depth'], 0.0)
            rg = L.get('ridge', 0.25)
            ridges = maprange(noise(Q, L['scale'] * 3.0, 3.0), 0.3, 0.7, -L['depth'] * rg, L['depth'] * rg)
            v = math('ADD', groove, ridges)
            if L.get('plate', 0.0) > 0:
                # (v3b) 껍질판마다 높이가 다르다 (판 사이 턱). 골 바닥(경계)에서 0 이 되게 곱해 값이 끊기지 않는다
                vc = voronoi(Q, L['scale'])
                sepc = N.new('ShaderNodeSeparateXYZ'); _ng_link(ng, vc.outputs['Color'], sepc.inputs[0])
                ph = maprange(sepc.outputs['X'], 0.0, 1.0, -L['depth'] * L['plate'], L['depth'] * L['plate'] * 0.4)
                v = math('ADD', v, math('MULTIPLY', ph, maprange(vo.outputs['Distance'], 0.0, L['width'] * 1.5, 0.0, 1.0)))
        if v is None:
            continue
        if 'face' in L:
            # (v3b) 그 방향을 향한 면에만: 'face': (x,y,z), 'face_lo'/'face_hi': 법선·방향 내적이 lo→hi 에서 0→1
            # 예: 묘비 뒷면(+Y)만 거친 다듬 자국, 앞면은 매끈하게
            fd = N.new('ShaderNodeVectorMath'); fd.operation = 'DOT_PRODUCT'
            _ng_link(ng, nrm.outputs[0], fd.inputs[0]); fd.inputs[1].default_value = tuple(Vector(L['face']).normalized())
            v = math('MULTIPLY', v, maprange(fd.outputs['Value'], L.get('face_lo', 0.3), L.get('face_hi', 0.7), 0.0, 1.0))
        total = v if total is None else math('ADD', total, v)

    if mask and total is not None:
        mna = N.new('GeometryNodeInputNamedAttribute'); mna.data_type = 'FLOAT'; mna.inputs['Name'].default_value = mask[0]
        total = math('MULTIPLY', total, maprange(mna.outputs['Attribute'], mask[1], mask[2], mask[3], 1.0))
    setp = N.new('GeometryNodeSetPosition')
    _ng_link(ng, gin.outputs[0], setp.inputs['Geometry'])
    if store and total is not None:
        # (k6) 밀고 당긴 양을 속성으로 (위치를 바꾸기 전 값)
        sna = N.new('GeometryNodeStoreNamedAttribute'); sna.data_type = 'FLOAT'; sna.domain = 'POINT'
        _ng_link(ng, gin.outputs[0], sna.inputs['Geometry'])
        sna.inputs['Name'].default_value = store
        vin = [i for i in sna.inputs if i.name == 'Value' and i.type == 'VALUE' and i.enabled]
        _ng_link(ng, total, (vin[0] if vin else sna.inputs['Value']))
        _ng_link(ng, sna.outputs['Geometry'], setp.inputs['Geometry'])
    if total is not None:
        sca = N.new('ShaderNodeVectorMath'); sca.operation = 'SCALE'
        _ng_link(ng, nrm.outputs[0], sca.inputs[0]); _ng_link(ng, total, sca.inputs['Scale'])
        _ng_link(ng, sca.outputs[0], setp.inputs['Offset'])
    _ng_link(ng, setp.outputs[0], gout.inputs[0])
    mod = o.modifiers.new('surface', 'NODES'); mod.node_group = ng
    apply_all(o)
    bpy.data.node_groups.remove(ng)
    for p in o.data.polygons:
        p.use_smooth = True
    return o

def sculpt(o, voxel, layers, seed=0):
    """리메시 + 조각을 한 번에"""
    origin0(o)
    remesh(o, voxel)
    return surface(o, layers, seed)

# 자주 쓰는 조각 묶음
def STONE_LAYERS(k=1.0, wear=1.0, cracks=0.5):
    """다듬은 돌 (묘비·기둥·벽). k: 물체 크기 배율 (1 = 사람 키 정도의 물체), wear: 풍화 정도"""
    return [
        {'t': 'lumps', 'scale': 1.4 / k, 'amp': 0.005 * k * wear},
        {'t': 'terrace', 'scale': 2.2 / k, 'steps': 4, 'amp': 0.006 * k * wear, 'cover': 0.55 * wear, 'cover_scale': 1.6 / k},
        {'t': 'terrace', 'scale': 6.0 / k, 'steps': 3, 'amp': 0.0025 * k * wear},
        {'t': 'fissure', 'scale': 1.6 / k, 'width': 0.012, 'depth': 0.01 * k, 'cover': cracks, 'cover_scale': 1.2 / k},
        {'t': 'fissure', 'scale': 4.5 / k, 'width': 0.01, 'depth': 0.004 * k, 'cover': cracks * 0.9},
        {'t': 'pits', 'scale': 26.0 / k, 'depth': 0.0025 * k * wear, 'cover': 0.6},
        {'t': 'grain', 'scale': 80.0 / k, 'amp': 0.0006 * k},
    ]

def ROCK_LAYERS(k=1.0, cracks=0.6):
    """자연석 (바위·절벽). 평면으로 깎은 형태(slice_rock) 위에 겹겹이 떨어져 나간 턱과 금"""
    return [
        {'t': 'lumps', 'scale': 0.8 / k, 'amp': 0.015 * k},
        {'t': 'terrace', 'scale': 1.1 / k, 'steps': 5, 'amp': 0.035 * k, 'cover': 0.8, 'cover_scale': 0.9 / k},
        {'t': 'terrace', 'scale': 3.5 / k, 'steps': 4, 'amp': 0.01 * k},
        {'t': 'fissure', 'scale': 0.9 / k, 'width': 0.014, 'depth': 0.03 * k, 'cover': cracks},
        {'t': 'fissure', 'scale': 3.0 / k, 'width': 0.012, 'depth': 0.008 * k, 'cover': cracks},
        {'t': 'pits', 'scale': 16.0 / k, 'depth': 0.005 * k, 'cover': 0.6},
        {'t': 'grain', 'scale': 50.0 / k, 'amp': 0.0012 * k},
    ]

def decimated(o, tris):
    c = copy(o)
    n = sum(len(p.vertices) - 2 for p in c.data.polygons)
    if n > tris:
        m = c.modifiers.new('dec', 'DECIMATE')
        m.ratio = tris / n
        m.use_collapse_triangulate = True
        apply_all(c)
    for p in c.data.polygons:
        p.use_smooth = True
    return c

def shade_auto(o, angle=40):
    for p in o.data.polygons:
        p.use_smooth = True
    try:
        o.data.use_auto_smooth = True
        o.data.auto_smooth_angle = R(angle)
    except AttributeError:
        pass

def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

# ───────────────────────── 굽기용 재질 (손으로 칠한 듯한 색) ─────────────────────────
def _ramp(nt, src, p0, c0, p1, c1, interp='LINEAR'):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.interpolation = interp
    e = r.color_ramp.elements
    e[0].position, e[0].color = p0, c0
    e[1].position, e[1].color = p1, c1
    nt.links.new(src, r.inputs['Fac'])
    return r.outputs['Color']

def _mix(nt, mode, fac, a, b):
    m = nt.nodes.new('ShaderNodeMixRGB')
    m.blend_type = mode
    for sock, v in ((m.inputs['Fac'], fac), (m.inputs['Color1'], a), (m.inputs['Color2'], b)):
        if hasattr(v, 'links'):
            nt.links.new(v, sock)
        else:
            sock.default_value = v
    return m.outputs['Color']

def _mul(nt, a, b, op='MULTIPLY'):
    m = nt.nodes.new('ShaderNodeMath')
    m.operation = op
    for sock, v in ((m.inputs[0], a), (m.inputs[1], b)):
        if hasattr(v, 'links'):
            nt.links.new(v, sock)
        else:
            sock.default_value = v
    return m.outputs[0]

def _noise(nt, vec, scale, detail=5.0, rough=0.55):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs['Fac']

def W(c):
    return (c[0], c[1], c[2], 1.0)

# 색 묶음: (어두운 색, 밝은 색, 닳은 모서리 색)
PAL = {
    'stone':      ((0.055, 0.058, 0.09), (0.25, 0.25, 0.34), (0.66, 0.68, 0.86)),
    'stone_pale': ((0.085, 0.085, 0.12), (0.36, 0.35, 0.44), (0.78, 0.78, 0.92)),
    'stone_warm': ((0.07, 0.06, 0.07), (0.3, 0.27, 0.29), (0.7, 0.66, 0.7)),
    'stone_dark': ((0.03, 0.03, 0.05), (0.13, 0.13, 0.19), (0.42, 0.43, 0.58)),
    'marble':     ((0.2, 0.2, 0.26), (0.62, 0.62, 0.7), (0.92, 0.92, 1.0)),
    'iron':       ((0.012, 0.012, 0.018), (0.055, 0.05, 0.065), (0.2, 0.2, 0.26)),
    'rust':       ((0.03, 0.015, 0.015), (0.16, 0.07, 0.05), (0.32, 0.2, 0.16)),
    'bark':       ((0.022, 0.017, 0.025), (0.1, 0.08, 0.09), (0.24, 0.2, 0.24)),
    'bark_pale':  ((0.05, 0.045, 0.055), (0.22, 0.2, 0.22), (0.45, 0.42, 0.46)),
    'wood':       ((0.03, 0.02, 0.02), (0.14, 0.09, 0.07), (0.32, 0.24, 0.2)),
    'bone':       ((0.2, 0.18, 0.15), (0.62, 0.58, 0.48), (0.9, 0.88, 0.8)),
    'earth':      ((0.025, 0.022, 0.03), (0.09, 0.075, 0.08), (0.18, 0.16, 0.17)),
    'cloth':      ((0.04, 0.02, 0.05), (0.16, 0.08, 0.18), (0.3, 0.2, 0.32)),
}
MOSS = (0.07, 0.13, 0.095)
MOSS_DEAD = (0.12, 0.12, 0.07)

def paint(name, pal='stone', moss=0.6, moss_color=MOSS, dirt=0.6, streaks=0.5, ao=0.35, edge=0.85, cavity=0.85,
          grain_bump=1.0, cracks=0.6, streak_dir='z', hue_var=0.5, grit=0.0, grit_scale=140.0, moss_ao=(0.35, 0.7), streak_xy=14.0, grit_detail=2.0, grit_c=0.18):
    """굽기 원본 재질. 색 → Base Color(굽기: DIFFUSE 색), 잔 굴곡 → Normal(굽기: NORMAL).
    pal: PAL 이름 또는 (어두운, 밝은, 모서리) 튜플
    (k10a) grit: 잔 알갱이 얼룩 세기 (OVERLAY, 0 = 예전과 같다). grit_scale: 잡음 크기 (물체 좌표, 140 ≈ 7 mm 알갱이).
      텍셀을 올린(1024 → 2048) 판에서 칠이 흐려 보이지 않게 텍셀 크기 결을 낮은 대비로 더한다.
      grit_c: 잡음 문턱 반폭 (작을수록 알갱이 대비가 세다. 잡음 값이 0.5 둘레에 몰려 0.18 이면 대비가 약하다).
      grit_detail 4 + grit_scale = 32 × (새 텍셀 / 옛 텍셀) 이면 옛 'fine' 얼룩(32, 0.4)을 새 텍셀 크기로 한 옥타브 더 내린 것
    (k10a) moss_ao: 틈 이끼가 붙는 AO 문턱 (AO 가 앞 값 이하면 이끼, 뒤 값 이상이면 없음). 면을 평면으로 쳐낸 판은 AO 가 덜 어두워
      예전(울렁이는 면) 만큼 이끼가 붙지 않는다 → (0.5, 0.85) 처럼 올린다
    (k10a) streak_xy: 빗물 자국 가로 잡음 크기 (14 = 예전, 작을수록 굵고 드문 줄). 평면으로 쳐낸 블록 면에서는 14 가 모든 블록에
      나란한 빗금으로 읽힌다"""
    dark, light, edgec = PAL[pal] if isinstance(pal, str) else pal
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    P = tc.outputs['Object']
    PS = P
    if streak_dir == 'grain':      # 나무: 세로로 길게 늘인 결
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (8, 8, 0.8)
        nt.links.new(P, mp.inputs['Vector']); PS = mp.outputs['Vector']
    # 바탕: 큰 얼룩 → 중간 얼룩 → 붓 자국
    col = _ramp(nt, _noise(nt, PS, 1.4, 8, 0.6), 0.28, W(dark), 0.74, W(light))
    if hue_var > 0:   # 차가운/따뜻한 쪽으로 살짝 갈리는 색
        col = _mix(nt, 'OVERLAY', 0.55 * hue_var, col, _ramp(nt, _noise(nt, P, 0.55, 2), 0.35, W((0.3, 0.36, 0.6)), 0.65, W((0.62, 0.5, 0.48))))
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 4.5
    nt.links.new(P, vor.inputs['Vector'])
    col = _mix(nt, 'OVERLAY', 0.45, col, _ramp(nt, vor.outputs['Distance'], 0.0, W((0.18, 0.18, 0.24)), 0.8, W((0.82, 0.8, 0.88))))
    fine = _noise(nt, PS, 32, 4)
    col = _mix(nt, 'OVERLAY', 0.4, col, _ramp(nt, fine, 0.3, W((0.25, 0.25, 0.25)), 0.7, W((0.75, 0.75, 0.75))))
    if grit > 0:
        gn = _noise(nt, P, grit_scale, grit_detail, 0.5)
        col = _mix(nt, 'OVERLAY', grit, col, _ramp(nt, gn, 0.5 - grit_c, W((0.2, 0.2, 0.2)), 0.5 + grit_c, W((0.8, 0.8, 0.8))))
    # 빗물 자국: 위에서 아래로 흘러내린 어두운 줄
    if streaks > 0:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (streak_xy, streak_xy, 0.6)
        nt.links.new(P, mp.inputs['Vector'])
        st = _ramp(nt, _noise(nt, mp.outputs['Vector'], 3.0, 3), 0.45, W((1, 1, 1)), 0.7, W((0.45, 0.42, 0.55)))
        col = _mix(nt, 'MULTIPLY', streaks, col, st)
    # 틈·구석: 깊은 보랏빛 그늘 (손으로 칠한 듯 진하게)
    aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = ao; aon.samples = 12
    col = _mix(nt, 'MULTIPLY', cavity, col, _ramp(nt, aon.outputs['AO'], 0.15, W((0.16, 0.12, 0.26)), 0.88, W((1, 1, 1))))
    aon2 = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon2.inputs['Distance'].default_value = ao * 0.12; aon2.samples = 8
    col = _mix(nt, 'MULTIPLY', cavity, col, _ramp(nt, aon2.outputs['AO'], 0.3, W((0.2, 0.16, 0.3)), 0.95, W((1, 1, 1))))
    # 닳아서 밝아진 모서리 (볼록한 곳)
    pt = geo.outputs['Pointiness']
    col = _mix(nt, 'MIX', _mul(nt, _ramp(nt, pt, 0.51, W((0, 0, 0)), 0.58, W((1, 1, 1))), edge), col, W(edgec))
    # 이끼: 윗면 + 틈에 고인 곳
    if moss > 0:
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
        up = _ramp(nt, sep.outputs['Z'], 0.35, W((0, 0, 0)), 0.85, W((1, 1, 1)))
        crev = _ramp(nt, aon.outputs['AO'], moss_ao[0], W((1, 1, 1)), moss_ao[1], W((0, 0, 0)))
        where = _mul(nt, _mul(nt, up, crev, 'MAXIMUM'), _ramp(nt, _noise(nt, P, 2.8, 6), 0.42, W((0, 0, 0)), 0.56, W((1, 1, 1))))
        mc = _ramp(nt, _noise(nt, P, 18, 4), 0.3, W(tuple(c * 0.55 for c in moss_color)), 0.72, W(tuple(c * 1.6 for c in moss_color)))
        col = _mix(nt, 'MIX', _mul(nt, where, moss), col, mc)
    # 땅에 닿는 아래쪽: 흙물
    if dirt > 0:
        sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
        low = _ramp(nt, sp.outputs['Z'], 0.0, W((1, 1, 1)), 0.35, W((0, 0, 0)))
        lowm = _mul(nt, low, _ramp(nt, _noise(nt, P, 5, 3), 0.3, W((0.6, 0.6, 0.6)), 0.7, W((1, 1, 1))))
        col = _mix(nt, 'MIX', _mul(nt, lowm, dirt), col, W((0.035, 0.03, 0.045)))
    nt.links.new(col, bsdf.inputs['Base Color'])
    # 잔 굴곡 (노멀에 함께 굽힌다)
    hgt = _mul(nt, _noise(nt, PS, 90, 3), 0.6)
    if cracks > 0:
        cn = _noise(nt, P, 5.0, 5, 0.6)
        ln = _ramp(nt, _mul(nt, _mul(nt, cn, 0.5, 'SUBTRACT'), 0.0, 'ABSOLUTE'), 0.0, W((0, 0, 0)), 0.012, W((1, 1, 1)))
        msk = _ramp(nt, _noise(nt, P, 2.2, 2), 0.5, W((1, 1, 1)), 0.56, W((0, 0, 0)))
        crack_h = _mul(nt, _mul(nt, _mul(nt, 1.0, ln, 'SUBTRACT'), msk), cracks)
        hgt = _mul(nt, hgt, crack_h, 'SUBTRACT')
        col2 = _mix(nt, 'MIX', _mul(nt, crack_h, 0.9), col, W((0.02, 0.015, 0.035)))
        nt.links.new(col2, bsdf.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6 * grain_bump
    bump.inputs['Distance'].default_value = 0.004
    nt.links.new(hgt, bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return m

def set_mat(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    return o

# ───────────────────────── 발광·잎 재질 ─────────────────────────
GLOW = {
    'Glow_Soul':   ((0.55, 0.28, 1.0), 9.0),
    'Glow_Spirit': ((0.45, 0.85, 1.0), 7.0),
    'Glow_Toxic':  ((0.45, 1.0, 0.35), 7.0),
    'Glow_Ember':  ((1.0, 0.42, 0.12), 8.0),
}

def glow(o, name='Glow_Soul'):
    """발광 부품: 재질을 입히고 UV를 맞춰 둔다 (합칠 때 UV가 어긋나지 않게)"""
    set_uv(o, lambda fi, k, co: (0.5, 0.5))
    return set_mat(o, glow_mat(name))

def glow_mat(name='Glow_Soul'):
    m = bpy.data.materials.get(name)
    if m:
        return m
    c, s = GLOW[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Emission Color"].default_value = (*c, 1)
    b.inputs["Emission Strength"].default_value = s
    return m

# 잎 아틀라스 (4x4 칸, 칸마다 256px). 회색조 + 알파. 색은 정점 색으로 입힌다.
ATLAS = {
    'solid': (0, 0), 'ivy_a': (1, 0), 'ivy_b': (2, 0), 'leaf_dead': (3, 0),
    'fern': (0, 1), 'grass_card': (1, 1), 'moss_hang': (2, 1), 'petal': (3, 1),
    'web': (0, 2), 'cloth': (1, 2), 'thorn_leaf': (2, 2), 'stem': (3, 2),
    'lily': (0, 3), 'mushroom_gill': (1, 3), 'reed': (2, 3), 'web_corner': (3, 3),
}

def atlas_uv(cell, u, v, pad=0.02):
    """칸 안의 (u,v) 0~1 → 아틀라스 UV"""
    cx, cy = ATLAS[cell]
    s = 0.25
    return (cx * s + s * (pad + u * (1 - 2 * pad)), cy * s + s * (pad + v * (1 - 2 * pad)))

def foliage_mat():
    m = bpy.data.materials.get("Foliage")
    if m:
        return m
    m = bpy.data.materials.new("Foliage")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.8
    path = os.path.join(OUT, "foliage_atlas.png")
    if os.path.exists(path):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = "Col"
        mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1
        nt.links.new(t.outputs['Color'], mul.inputs['Color1']); nt.links.new(vc.outputs['Color'], mul.inputs['Color2'])
        nt.links.new(mul.outputs['Color'], b.inputs['Base Color'])
        nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        m.blend_method = 'CLIP'
        m.shadow_method = 'CLIP'
        m.alpha_threshold = 0.5
    m.use_backface_culling = False
    return m

def vcolor(o, fn):
    """정점 색 칠하기. fn(위치, 법선, 정점 인덱스) → (r,g,b,a). a = 바람에 흔들리는 정도 (0 뿌리 ~ 1 끝)"""
    me = o.data
    if "Col" not in me.color_attributes:
        me.color_attributes.new("Col", 'BYTE_COLOR', 'CORNER')
    attr = me.color_attributes["Col"]
    vcache = {}
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            if vi not in vcache:
                v = me.vertices[vi]
                vcache[vi] = fn(o.matrix_world @ v.co, v.normal, vi)
            attr.data[li].color = vcache[vi]
    return o

def set_uv(o, fn, name="UVMap"):
    """UV 직접 지정: fn(면 인덱스, 면 안의 꼭짓점 순번, 정점 위치) → (u, v)"""
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new(name=name)
    # 합칠 때 UV가 이름으로 맞춰지므로 항상 "UVMap" 하나만 쓴다
    me.uv_layers.active.name = name
    while len(me.uv_layers) > 1:
        other = next(l for l in me.uv_layers if l.name != name)
        me.uv_layers.remove(other)
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for k, li in enumerate(poly.loop_indices):
            uv[li].uv = fn(poly.index, k, me.vertices[me.loops[li].vertex_index].co)
    return o

def card_uv(cell, flip=False):
    """사각 카드 면(꼭짓점 순서 0-1-2-3 = 왼아래·오른아래·오른위·왼위)에 아틀라스 칸을 붙인다"""
    corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
    def fn(fi, k, co):
        u, v = corners[k % 4]
        if flip:
            u = 1 - u
        return atlas_uv(cell, u, v)
    return fn

# ───────────────────────── 덩굴 (IvyGen) ─────────────────────────
def ivy(target, start, seed=0, length=1.2, size=0.02, leaf=0.05, leaf_prob=0.35, branch=0.05, gravity=1.0,
        adhesion=0.1, float_len=0.5, adhesion_dist=1.0, stem_radius=0.006, color=(0.2, 0.32, 0.24), dead=0.25):
    """target 표면을 따라 start에서 덩굴이 자란다. 줄기 메쉬와 잎 메쉬를 Foliage 재질로 돌려준다."""
    import sys
    sys.path.append(bpy.utils.user_resource('SCRIPTS') or "")
    import add_curve_ivygen as ig
    ig.rand_seed(seed)
    act(target)
    bvh = ig.bvhtree_from_object(target)
    IVY = ig.Ivy(primaryWeight=0.5, randomWeight=0.2, gravityWeight=gravity, adhesionWeight=adhesion,
                 branchingProbability=branch, leafProbability=leaf_prob, ivySize=size, ivyLeafSize=leaf,
                 ivyBranchSize=0.001, maxFloatLength=float_len, maxAdhesionDistance=adhesion_dist)
    IVY.seed(Vector(start))
    guard = 0
    while any(r.alive for r in IVY.ivyRoots) and IVY.maxLength < length and guard < 4000:
        IVY.grow(target, bvh)
        guard += 1
    before = set(bpy.data.objects.keys())
    ig.createIvyGeometry(IVY, True)
    new = [bpy.data.objects[k] for k in set(bpy.data.objects.keys()) - before]
    curve = next((o for o in new if o.type == 'CURVE'), None)
    leaves = next((o for o in new if o.type == 'MESH'), None)
    parts = []
    rng = random.Random(seed)
    fm = foliage_mat()
    if curve is not None:
        curve.data.bevel_depth = stem_radius
        curve.data.bevel_resolution = 1
        curve.data.resolution_u = 2
        act(curve)
        bpy.ops.object.convert(target='MESH')
        stem = bpy.context.object
        set_uv(stem, lambda fi, k, co: atlas_uv('stem', 0.5, 0.5))
        vcolor(stem, lambda p, n, i: (color[0] * 0.55, color[1] * 0.45, color[2] * 0.45, 0.05))
        set_mat(stem, fm)
        parts.append(stem)
    if leaves is not None and len(leaves.data.polygons):
        cells = ['ivy_a', 'ivy_b', 'ivy_a', 'leaf_dead']
        pick = {}
        def leaf_uv(fi, k, co):
            if fi not in pick:
                pick[fi] = cells[3] if rng.random() < dead * 0.5 else cells[rng.randrange(3)]
            u, v = [(0, 0), (1, 0), (1, 1), (0, 1)][k % 4]
            return atlas_uv(pick[fi], u, v)
        set_uv(leaves, leaf_uv)
        tint = {}
        def leaf_col(p, n, i):
            f = i // 4
            if f not in tint:
                d = rng.random() < dead
                base = (0.45, 0.4, 0.22) if d else color
                j = rng.uniform(0.75, 1.2)
                tint[f] = (min(1, base[0] * j), min(1, base[1] * j), min(1, base[2] * j), 0.25)
            return tint[f]
        vcolor(leaves, leaf_col)
        set_mat(leaves, fm)
        parts.append(leaves)
    return parts

# ───────────────────────── 굽기와 내보내기 ─────────────────────────
def _bake(low, highs, img, kind, extr, cage=None, margin=16, margin_type='EXTEND', use_clear=True):
    """cage: 굽기 우리 객체 (make_cage). 있으면 extr 대신 우리에서 저폴리 쪽으로 광선을 쏜다"""
    bpy.ops.object.select_all(action='DESELECT')
    for h in highs:
        h.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    kw = dict(use_selected_to_active=True, max_ray_distance=0.0, margin=margin, margin_type=margin_type, use_clear=use_clear)
    if cage is not None:
        kw.update(use_cage=True, cage_object=cage.name)
    else:
        kw.update(cage_extrusion=extr)
    if kind == 'DIFFUSE':
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, **kw)
    else:
        bpy.ops.object.bake(type=kind, **kw)

def _save_jpg(img, path, quality=92, keep_view=False):
    """(k10a) keep_view=True 면 예전(v2, kit_out) 처럼 장면 보기 변환(AgX)을 입혀 저장한다 — v2 칠(paint)의 색·밝기는 이 변환을 거친 결과로
    맞춰져 있어, 옛 판을 다듬을 때 칠 성격을 그대로 두려면 이렇게 저장한다.
    굽힌 색을 그대로(sRGB) 저장한다. save_render 는 장면의 보기 변환(4.0 기본 AgX, 미리보기 뒤에는 Filmic)을
    입혀 색이 바래고 어두워지므로 저장하는 동안만 Standard 로 바꾼다 (v3 에서 고침: 예전 albedo 는 AgX 가 입혀져 있었다)"""
    scn = bpy.context.scene
    s = scn.render.image_settings
    vs = scn.view_settings
    old = (vs.view_transform, vs.look, vs.exposure, vs.gamma)
    if not keep_view:
        vs.view_transform = 'Standard'; vs.look = 'None'; vs.exposure = 0.0; vs.gamma = 1.0
    else:
        vs.view_transform = 'AgX'; vs.look = 'None'; vs.exposure = 0.0; vs.gamma = 1.0
    s.file_format = 'JPEG'; s.quality = quality; s.color_mode = 'RGB'
    try:
        img.save_render(path)
    finally:
        vs.view_transform, vs.look, vs.exposure, vs.gamma = old

def png_max(path):
    """PNG 를 무손실 최대 압축으로 다시 저장한다 (PIL optimize + compress_level 9. Blender 기본 압축보다 15~20% 작다).
    저장소 용량 규칙(LFS 1 GB) 때문에 노멀맵은 이걸 거친다. PIL 이 없으면 그대로 둔다"""
    try:
        from PIL import Image
    except ImportError:
        return os.path.getsize(path)
    im = Image.open(path)
    im.load()
    if im.mode not in ('RGB', 'RGBA', 'L'):
        im = im.convert('RGB')
    im.save(path, optimize=True, compress_level=9)
    return os.path.getsize(path)

def save_png(img, path):
    """굽힌 Non-Color 그림(노멀맵)을 PNG 로 저장하고 최대 압축한다"""
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    return png_max(path)

def tex_size(dims, size='auto'):
    """텍스처 크기 규칙 (저장소 용량): 가장 긴 변 1.5 m 미만 1024, 그 밖 2048. 4096 은 쓰지 않는다 (2048 로 낮추고 WARN)"""
    if size in (None, 'auto'):
        return 1024 if max(dims) < 1.5 else 2048
    if size > 2048:
        print("WARN tex", size, "→ 2048 (4096 금지: 저장소 용량 규칙)")
        return 2048
    return size

SENTINEL = (1.0, 0.0, 1.0)      # 굽기 전에 albedo 를 이 색(자홍)으로 채워 두면, 굽힌 뒤 남은 자홍 = UV 밖, 검정 = 광선이 빗나간 곳

def _pushpull(rgb, valid):
    """빈 화소를 둘레 색으로 메운다 (밉맵 피라미드로 내려가며 평균 → 올라오며 빈 곳만 채움)"""
    import numpy as np
    levels = []
    c = np.where(valid[..., None], rgb, 0.0).astype(np.float32)
    w = valid.astype(np.float32)
    while min(c.shape[:2]) > 1:
        levels.append((c, w))
        h2, w2 = c.shape[0] // 2, c.shape[1] // 2
        c = c[:h2 * 2, :w2 * 2].reshape(h2, 2, w2, 2, 3).sum(axis=(1, 3))
        w = w[:h2 * 2, :w2 * 2].reshape(h2, 2, w2, 2).sum(axis=(1, 3))
    cur = c / np.maximum(w[..., None], 1e-8)
    for cl, wl in reversed(levels):
        up = np.repeat(np.repeat(cur, 2, axis=0), 2, axis=1)[:cl.shape[0], :cl.shape[1]]
        cur = np.where((wl > 0)[..., None], cl / np.maximum(wl[..., None], 1e-8), up)
    return cur

def _grow_fill(rgb, valid, iters):
    """(v3b) 섬마다 자기 가장자리 색을 바깥으로 한 화소씩 넓힌다 (8 이웃 평균). 두 섬 사이 틈은 가운데서 만난다.
    pushpull 만 쓰면 거친 단계에서 이웃 섬(다른 방향으로 놓인 섬의 노멀)이 섞여 이음매에 흰 보풀·검은 점이 생긴다"""
    import numpy as np
    c = np.where(valid[..., None], rgb, 0.0).astype(np.float32)
    v = valid.copy()
    for _ in range(iters):
        if v.all():
            break
        cs = np.zeros_like(c); ws = np.zeros(v.shape, np.float32)
        vf = v.astype(np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if not dy and not dx:
                    continue
                ys, yd = (slice(0, -dy or None), slice(dy, None)) if dy >= 0 else (slice(-dy, None), slice(0, dy))
                xs, xd = (slice(0, -dx or None), slice(dx, None)) if dx >= 0 else (slice(-dx, None), slice(0, dx))
                cs[yd, xd] += c[ys, xs] * vf[ys, xs, None]
                ws[yd, xd] += vf[ys, xs]
        new = (~v) & (ws > 0)
        c[new] = cs[new] / ws[new][:, None]
        v = v | new
    return c, v

def fill_holes(img, misses=True, grow=None):
    """굽힌 그림의 빈 곳을 메운다: 여백 밖(자홍 또는 검정) + [misses] 광선이 빗나가 검게 남은 화소. 빗나간 비율을 돌려준다.
    (v3b) 먼저 섬마다 grow 화소(기본 그림 크기/256)만큼 자기 색으로 넓히고, 나머지 빈 곳만 pushpull 로 메운다"""
    import numpy as np
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    rgb = a[..., :3]
    sent = (rgb[..., 0] > 0.995) & (rgb[..., 1] < 0.005) & (rgb[..., 2] > 0.995)
    miss = (rgb.max(axis=2) <= 0.0) & ~sent
    if not misses:
        miss[:] = False
    cov = int((~sent).sum())
    valid = ~(sent | miss)
    if valid.any() and not valid.all():
        n = grow if grow is not None else max(4, w // 256)
        grown, gv = _grow_fill(rgb, valid, n)
        rgb[gv] = grown[gv]
        if not gv.all():
            filled = _pushpull(rgb, gv)
            rgb[~gv] = filled[~gv]
        a[..., :3] = rgb
        img.pixels.foreach_set(a.ravel())
    return float(miss.sum()) / max(1, cov)

def despeckle(img, thr=0.08):
    """(v3b) 굽힌 albedo 의 외딴 점(둘레 3x3 의 중앙값과 밝기가 thr 넘게 다른 화소)을 중앙값 이웃 색으로 바꾼다.
    paint3 의 AO 는 표본이 적어, 깊은 틈 바로 옆 입술(반쯤 가려진 곳)에서 밝은 모서리 띠 위에 검은 점(소금·후추)이 생긴다.
    중앙값이라 모서리·글자 경계는 그대로 남는다. 바꾼 비율을 돌려준다"""
    import numpy as np
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    rgb = a[..., :3]
    L = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    P = np.pad(L, 1, mode='edge')
    offs = [(dy, dx) for dy in (0, 1, 2) for dx in (0, 1, 2)]
    st = np.stack([P[dy:dy + h, dx:dx + w] for dy, dx in offs])
    med = np.partition(st, 4, axis=0)[4]
    bad = np.abs(L - med) > thr
    n = int(bad.sum())
    if n:
        k = np.abs(st[:, bad] - med[bad]).argmin(axis=0)          # 밝기가 중앙값인 이웃
        ys, xs = np.nonzero(bad)
        dy = np.array([o[0] for o in offs])[k] - 1
        dx = np.array([o[1] for o in offs])[k] - 1
        rgb[ys, xs] = rgb[np.clip(ys + dy, 0, h - 1), np.clip(xs + dx, 0, w - 1)]
        a[..., :3] = rgb
        img.pixels.foreach_set(a.ravel())
    return n / float(w * h)

RIM_PX = 4          # UV 섬 경계에서 몇 화소까지를 '테두리'로 볼지
RIM_Z = 0.6         # 테두리에서 이보다 누운 법선(z<0.6, 약 53도)은 비스듬히 스친 광선 흔적 = 흰 보풀·검은 톱니 테두리
WARN_STEEP = 2.0    # steep(%) 이 넘으면 WARN
WARN_RIM = 5.0      # rim_soft(%) 가 이보다 크고 섬 안쪽(inner) 의 1.5 배보다도 크면 WARN
                    # (v3 시범 rim: 벽 0.6, 묘비 6.3, 바위 26 — 바위의 흰·검은 테두리. v3b: 벽 0.2, 묘비 0, 바위 1.9)

def _sharp_uv_segments(o):
    """단단한(sharp) 모서리의 UV 선분들 (섬 경계 띠에서 빼려고). 양쪽 면의 UV 를 모두 넣는다"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    uvl = bm.loops.layers.uv.active
    segs = []
    for e in bm.edges:
        if e.smooth or len(e.link_loops) != 2:
            continue
        for l in e.link_loops:
            a, b = l[uvl].uv, l.link_loop_next[uvl].uv
            segs.append((a.x, a.y, b.x, b.y))
    bm.free()
    return segs

def normal_stats(img, hard_segs=None):
    """굽은 직후(자홍으로 채워 둔 노멀맵, 메우기 전) 법선 통계: (rim, rim_soft, steep, 덮인 비율, inner).
    rim  = UV 섬 경계 RIM_PX 화소 띠 안에서 z < RIM_Z 인 비율 — 'miss 0%' 가 못 잡는, 비스듬히 스친 광선의 테두리 결함
           (폭이 16 화소도 안 되는 잔 섬은 뺀다: 잔가지 관처럼 섬 전체가 띠라 비율만 부풀린다)
    rim_soft = 그 가운데 단단한 모서리(hard_segs) 둘레를 뺀 것. 단단한 모서리에서는 원본의 둥근 모서리가 띠 안에서
    눕는 것이 정상(모서리 빛)이라 rim 을 부풀린다 → WARN 은 rim_soft 로 판단한다
    steep = 덮인 화소 가운데 z < 0.35 (70도 넘게 누운 것, clamp_normals 가 세운다) 비율
    inner = 테두리 띠 밖(섬 안쪽)의 z < RIM_Z 비율 — 깊은 껍질 골처럼 원래 누운 면이 많으면 rim 도 그만큼 높다 (WARN 은 둘을 견준다)"""
    import numpy as np
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    rgb = a[..., :3]
    sent = (rgb[..., 0] > 0.995) & (rgb[..., 1] < 0.005) & (rgb[..., 2] > 0.995)
    cov = ~sent
    if not cov.any():
        return 0.0, 0.0, 0.0, 0.0, 0.0
    def grow(m, n):
        for _ in range(n):
            e = m.copy()
            e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
            m = e
        return m
    d = grow(sent, RIM_PX)
    # 폭이 4 RIM_PX 보다 좁은 섬(잔가지 관·작은 조각)은 통째로 '테두리'라 비율을 부풀린다 → 속이 있는 섬의 테두리만 센다
    inner = ~grow(sent, 2 * RIM_PX)
    rim = cov & d & grow(inner, 2 * RIM_PX + 1)
    nz = rgb[..., 2] * 2.0 - 1.0
    r = float((nz[rim] < RIM_Z).mean()) if rim.any() else 0.0
    rs = r
    if hard_segs:
        try:
            from PIL import Image, ImageDraw
            ex = Image.new('L', (w, h), 0)
            dr = ImageDraw.Draw(ex)
            for x0, y0, x1, y1 in hard_segs:      # 그림 배열의 줄 = v*h (Blender 는 아래에서 위로)
                dr.line([(x0 * w, y0 * h), (x1 * w, y1 * h)], fill=255, width=2 * RIM_PX + 3)
            soft = rim & ~(np.asarray(ex) > 0)
            rs = float((nz[soft] < RIM_Z).mean()) if soft.any() else 0.0
        except ImportError:
            pass
    s = float((nz[cov] < 0.35).mean())
    # 테두리 밖(섬 안쪽) 같은 비율: 껍질 골처럼 원래 누운 면이 많은 소품은 rim 이 높아도 결함이 아니다 → 안쪽과 견준다
    core = cov & ~d
    ins = float((nz[core] < RIM_Z).mean()) if core.any() else 0.0
    return r, rs, s, float(cov.mean()), ins

def clamp_normals(img, zmin=0.35):
    """굽힌 노멀맵에서 너무 누운 법선(z < zmin, 약 70도 넘게 꺾인 것)을 zmin 까지 세운다.
    깊은 골의 벽·부품이 겹친 곳에서 생기는 극단 법선은 빛 반대쪽에서 검은 점으로 보인다. 돌려주는 값: 고친 비율"""
    import numpy as np
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    n = a[..., :3] * 2.0 - 1.0
    bad = n[..., 2] < zmin
    if bad.any():
        xy = n[..., :2]
        ln = np.sqrt((xy ** 2).sum(axis=2)) + 1e-8
        k = np.sqrt(1.0 - zmin * zmin) / ln
        n[..., 0] = np.where(bad, xy[..., 0] * k, n[..., 0])
        n[..., 1] = np.where(bad, xy[..., 1] * k, n[..., 1])
        n[..., 2] = np.where(bad, zmin, n[..., 2])
        a[..., :3] = n * 0.5 + 0.5
        img.pixels.foreach_set(a.ravel())
    return float(bad.mean())

def regrow_hard_band(img, segs, px, sent, normal=False, smooth=0):
    """(v3c) 단단한 모서리(= UV 이음매) 둘레 px 화소 띠를 그 섬 안쪽 색으로 다시 메운다.
    원본의 둥근 모서리를 광선이 비스듬히 스쳐 띠 안에 빗살(밝은 보풀 + 검은 톱니)이 생긴다. 저폴리는 단단한 모서리라
    띠를 안쪽 값으로 바꿔도 모서리는 또렷하다. 키우기는 띠 화소로만 번지고(빈 곳 sent 는 건너지 않는다) 이웃 섬 색이 섞이지 않는다.
    섬 전체가 띠인 좁은 섬은 노멀은 평평하게, 색은 그 섬 안에서 평균 낸 고른 톤으로. normal: 노멀맵이면 바꾼 화소의 법선 길이를 1 로.
    smooth (k6): 다시 메운 띠를 3x3 평균으로 그만큼 더 고른다 (안쪽 값을 한 화소씩 밀어 넓히면 비스듬한 섬 경계를 따라
      잔 무늬가 계단 빗살로 번진다 — k1r '섬 테두리 빗살'). 빈 곳(sent)은 섞지 않는다
    돌려주는 값: 바꾼 비율(덮인 화소 대비)"""
    import numpy as np
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return 0.0
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    rgb = a[..., :3]
    ex = Image.new('L', (w, h), 0)
    dr = ImageDraw.Draw(ex)
    for x0, y0, x1, y1 in segs:
        dr.line([(x0 * w, y0 * h), (x1 * w, y1 * h)], fill=255, width=2 * px + 1)
    band = (np.asarray(ex) > 0) & ~sent
    v = ~(band | sent)
    c = np.where(v[..., None], rgb, 0.0).astype(np.float32)
    for _ in range(px + 3):
        cs = np.zeros_like(c); ws = np.zeros(v.shape, np.float32)
        vf = v.astype(np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if not dy and not dx:
                    continue
                ys, yd = (slice(0, -dy or None), slice(dy, None)) if dy >= 0 else (slice(-dy, None), slice(0, dy))
                xs, xd = (slice(0, -dx or None), slice(dx, None)) if dx >= 0 else (slice(-dx, None), slice(0, dx))
                cs[yd, xd] += c[ys, xs] * vf[ys, xs, None]
                ws[yd, xd] += vf[ys, xs]
        new = band & (~v) & (ws > 0)
        if not new.any():
            break
        c[new] = cs[new] / ws[new][:, None]
        v = v | new
    sel = band & v
    if smooth:
        okf = (~sent).astype(np.float32)
        cur = np.where(sel[..., None], c, rgb).astype(np.float32)
        for _ in range(smooth):
            cs = np.zeros_like(cur); ws = np.zeros(sel.shape, np.float32)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ys, yd = (slice(0, -dy or None), slice(dy, None)) if dy >= 0 else (slice(-dy, None), slice(0, dy))
                    xs, xd = (slice(0, -dx or None), slice(dx, None)) if dx >= 0 else (slice(-dx, None), slice(0, dx))
                    cs[yd, xd] += cur[ys, xs] * okf[ys, xs, None]
                    ws[yd, xd] += okf[ys, xs]
            cur[sel] = cs[sel] / np.maximum(ws[sel], 1e-6)[:, None]
        c[sel] = cur[sel]
    if normal:
        n = c[sel] * 2.0 - 1.0
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        c[sel] = n * 0.5 + 0.5
    rgb[sel] = c[sel]
    # 섬 전체가 띠인 좁은 섬(떨어진 자국의 좁은 벽 등)은 안쪽 값이 없다: 노멀은 평평하게(저폴리 면 그대로), 색은 그 좁은 섬 안에서만
    # 평균 내어(7x7, 섬 사이 여백 4 화소보다 좁게) 빗살 줄무늬를 고른 한 톤으로
    rest = band & ~v
    if rest.any():
        if normal:
            rgb[rest] = (0.5, 0.5, 1.0)
        else:
            m = rest.astype(np.float32)
            for _ in range(2):
                cs = np.zeros_like(rgb); ws = np.zeros(m.shape, np.float32)
                for dy in range(-3, 4):
                    for dx in range(-3, 4):
                        ys, yd = (slice(0, -dy or None), slice(dy, None)) if dy >= 0 else (slice(-dy, None), slice(0, dy))
                        xs, xd = (slice(0, -dx or None), slice(dx, None)) if dx >= 0 else (slice(-dx, None), slice(0, dx))
                        cs[yd, xd] += rgb[ys, xs] * m[ys, xs, None]
                        ws[yd, xd] += m[ys, xs]
                rgb[rest] = cs[rest] / np.maximum(ws[rest], 1e-6)[:, None]
    a[..., :3] = rgb
    img.pixels.foreach_set(a.ravel())
    return float(band.sum()) / max(1, int((~sent).sum()))

def repair_blobs(img_a, img_n, sent, ratio=0.45, med=15, max_px=400):
    """(k6) albedo 가 둘레(med x med 중앙값)의 ratio 배보다 어두운 작은 덩어리(max_px 화소 이하, 한 화소 넓힌 것)를
    albedo·노멀 두 그림 모두 둘레 값으로 메운다 (빈 곳 sent 는 건드리지 않는다). 긴 골처럼 넓게 이어진 어두운 곳은 덩어리가 커서 남는다.
    돌려주는 값: (덩어리 수, 화소 수)"""
    import numpy as np
    try:
        from PIL import Image, ImageFilter
    except ImportError:
        return 0, 0
    w, h = img_a.size
    a = np.empty(w * h * 4, np.float32); img_a.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    L = (a[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32))
    Li = Image.fromarray((np.clip(L, 0, 1) * 255).astype(np.uint8))
    M = np.asarray(Li.filter(ImageFilter.MedianFilter(med))).astype(np.float32) / 255.0
    bad = (L < M * ratio) & (M > 0.08) & ~sent
    if not bad.any():
        return 0, 0
    g = bad.copy()
    g[1:] |= bad[:-1]; g[:-1] |= bad[1:]; g[:, 1:] |= bad[:, :-1]; g[:, :-1] |= bad[:, 1:]
    g &= ~sent
    # 연결 성분 (4 이웃) — 작은 것만
    lab = np.zeros(g.shape, np.int32)
    keep = np.zeros(g.shape, bool)
    ys, xs = np.nonzero(g)
    nb = 0
    cur = 0
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        cur += 1
        st = [(y0, x0)]; lab[y0, x0] = cur; comp = []
        while st:
            y, x = st.pop(); comp.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and g[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur; st.append((yy, xx))
        if len(comp) <= max_px:
            nb += 1
            cy, cx = zip(*comp)
            keep[list(cy), list(cx)] = True
    if not keep.any():
        return 0, 0
    for img, is_n in ((img_a, False), (img_n, True)):
        b = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(b); b = b.reshape(h, w, 4)
        rgb = b[..., :3]
        valid = ~(keep | sent)
        grown, gv = _grow_fill(rgb, valid, 24)
        sel = keep & gv
        if is_n:
            n = grown[sel] * 2.0 - 1.0
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
            grown[sel] = n * 0.5 + 0.5
        rgb[sel] = grown[sel]
        b[..., :3] = rgb
        img.pixels.foreach_set(b.ravel())
    return nb, int(keep.sum())

def despeckle_normal(img, thr=0.18, k=5, passes=3):
    """(v3c) 노멀맵의 외딴 점·가는 줄(깊고 좁은 골 바닥에서 광선이 벽을 번갈아 맞아 생긴 1~2 화소 포화 점)을 둘레 k x k 의
    중앙값 법선으로 바꾼다. 3x3 평균과 thr 넘게 다른 화소만 본다 (넓은 골 벽·모서리처럼 고르게 누운 면은 그대로).
    렌더에서 골을 따라 생기는 흰 보풀 줄 + 검은 점. 2~3 화소 뭉치는 한 번에 다 안 잡혀 passes 번 되풀이한다
    (나무 dead_tree_a 2048: 0.18 로 3번 → 0.9%·0.4%·0.3%, 골 바닥 포화 점이 거의 다 사라지고 골 벽·모서리는 그대로).
    돌려주는 값: 바꾼 비율 (모든 번 합)"""
    import numpy as np
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    n = a[..., :3]
    cnt = 0
    for _ in range(passes):
        P = np.pad(n, ((1, 1), (1, 1), (0, 0)), mode='edge')
        mean = sum(P[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3)) / 9.0
        bad = np.abs(n - mean).max(axis=2) > thr
        c = int(bad.sum())
        if not c:
            break
        cnt += c
        r = k // 2
        Q = np.pad(n, ((r, r), (r, r), (0, 0)), mode='edge')
        ys, xs = np.nonzero(bad)
        st = np.stack([Q[ys + dy, xs + dx] for dy in range(k) for dx in range(k)])     # (k*k, N, 3)
        med = np.median(st, axis=0) * 2.0 - 1.0
        med /= np.maximum(np.linalg.norm(med, axis=1, keepdims=True), 1e-6)
        n[ys, xs] = med * 0.5 + 0.5
    if cnt:
        a[..., :3] = n
        img.pixels.foreach_set(a.ravel())
    return cnt / float(w * h)

def make_cage(low, highs, push=0.006, reach=0.2):
    """굽기 우리(cage): 저폴리 사본을 정점 법선(평균) 방향으로 '그 자리 원본 표면 바로 바깥'까지 부풀린 것.
    정점과 둘레 면 가운데에서 법선 방향으로 광선을 쏴, 원본이 저폴리보다 바깥으로 나와 있으면 그 거리 + push, 아니면 push.
    → 광선이 늘 원본 바깥에서 출발해 맞는 면에 닿는다 (extr 하나로 정할 때 생기던 검은 얼룩·줄 방지).
    push: 남는 여유 (작은 소품 0.004~0.006, 바위·큰 것 0.01~0.02), reach: 원본이 저폴리보다 튀어나올 수 있는 최대 거리"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for h in highs:
        mw = h.matrix_world
        trees.append((BVHTree.FromObject(h, dg), mw.inverted(), mw.to_3x3().inverted()))
    cage = copy(low)
    cage.name = low.name + "_cage"
    me = cage.data
    lmw = low.matrix_world
    l3 = lmw.to_3x3()

    def out_dist(p, n):
        best = 0.0
        for t, inv, inv3 in trees:
            lp = inv @ p
            ln = (inv3 @ n).normalized()
            hit, hn, idx, d = t.ray_cast(lp, ln, reach)
            if hit is not None and hn.dot(ln) > 0.0:       # 원본 안에서 바깥으로 나가는 면 = 원본이 바깥에 있다
                best = max(best, d)
        return best
    dv = [out_dist(lmw @ v.co, (l3 @ v.normal).normalized()) for v in me.vertices]
    for p in me.polygons:                                 # 면 가운데가 더 튀어나온 곳 (정점 사이 잔 조각)
        d = out_dist(lmw @ p.center, (l3 @ p.normal).normalized())
        for vi in p.vertices:
            if d > dv[vi]:
                dv[vi] = d
    for v, d in zip(me.vertices, dv):
        v.co = v.co + v.normal * (d + push)
    me.update()
    _ray_off(cage)
    cage.hide_render = False
    print("CAGE", low.name, "push", push, "max", round(max(dv) + push, 4) if dv else 0)
    return cage

def _ray_off(o, off=True):
    """광선에 안 보이게 (굽기 중 AO 가 저폴리·우리에 가려 검게 되는 것 방지)"""
    for a in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'):
        setattr(o, a, not off)

def uv_stats(o, size, zmax=None):
    """(텍셀 밀도 px/m, UV 채운 비율) — 표면 1m 가 텍스처 몇 화소인지. zmax: 그 높이 아래 면만 (밑동·땅 가까운 부분)"""
    me = o.data
    if not me.uv_layers:
        return 0.0, 0.0
    uv = me.uv_layers.active.data
    mw = o.matrix_world
    a3, a2 = 0.0, 0.0
    for p in me.polygons:
        if zmax is not None and (mw @ p.center).z > zmax:
            continue
        pts = [uv[i].uv for i in p.loop_indices]
        s = 0.0
        for i in range(len(pts)):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % len(pts)]
            s += x0 * y1 - x1 * y0
        a2 += abs(s) * 0.5
        a3 += p.area
    return size * math.sqrt(a2 / max(a3, 1e-9)), a2

def uv_islands(o):
    """UV 섬: 면 번호 목록들 (모서리 양쪽 UV 가 같으면 같은 섬)"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    uvl = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()
    par = list(range(len(bm.faces)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for e in bm.edges:
        if len(e.link_loops) != 2:
            continue
        l0, l1 = e.link_loops
        # 같은 모서리를 두 면이 반대 방향으로 돈다: l0.vert == l1.next.vert
        a0, b0 = l0[uvl].uv, l0.link_loop_next[uvl].uv
        if l1.vert == l0.vert:          # 면 방향이 뒤집힌 이웃
            a1, b1 = l1[uvl].uv, l1.link_loop_next[uvl].uv
        else:
            a1, b1 = l1.link_loop_next[uvl].uv, l1[uvl].uv
        if (a0 - a1).length < 1e-5 and (b0 - b1).length < 1e-5:
            ra, rb = find(l0.face.index), find(l1.face.index)
            if ra != rb:
                par[ra] = rb
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(f.index), []).append(f.index)
    bm.free()
    return list(groups.values())

def scale_islands(o, weight):
    """섬마다 텍셀 배율을 준다 (pack_islands 는 모든 섬을 같은 배율로 키우므로 상대 크기가 남는다).
    weight(면 가운데 월드 좌표, 면 법선) → 배율 (1 = 기본, 0.6 = 덜 중요한 뒷면 …). 섬의 겉넓이 가중 평균을 쓴다"""
    me = o.data
    uv = me.uv_layers.active.data
    mw = o.matrix_world
    n3 = mw.to_3x3()
    for isl in uv_islands(o):
        ws, wa = 0.0, 0.0
        for fi in isl:
            p = me.polygons[fi]
            w = weight(mw @ p.center, (n3 @ p.normal).normalized())
            ws += w * p.area; wa += p.area
        k = ws / wa if wa > 0 else 1.0
        if abs(k - 1.0) < 1e-4:
            continue
        loops = [li for fi in isl for li in me.polygons[fi].loop_indices]
        c = sum((uv[li].uv for li in loops), Vector((0, 0))) / len(loops)
        for li in loops:
            uv[li].uv = c + (uv[li].uv - c) * k
    return o

def _hard_edges(o, angle):
    """UV 섬 경계이면서 angle 도보다 꺾인 모서리를 단단하게(sharp) — 굽은 노멀맵이 모서리에서 급하게 휘지 않아 또렷하다.
    단단한 모서리는 반드시 UV 이음매여야 한다 (아니면 그 줄에 이음매 자국)"""
    act(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bm = bmesh.new(); bm.from_mesh(o.data)
    n = 0
    for e in bm.edges:
        if e.seam and len(e.link_faces) == 2 and e.calc_face_angle(0.0) > R(angle):
            e.smooth = False
            n += 1
    bm.to_mesh(o.data); bm.free()
    o.data.use_auto_smooth = True
    o.data.auto_smooth_angle = math.pi
    return n

def finish(name, highs, low_parts, extras=(), size=1024, extr=0.03, lod1=0.35, lod2=None, uv_angle=66,
           cage=None, cage_reach=0.2, hard=None, pack=False, samples=None, margin=16, margin_type='EXTEND', uv_margin=0.003,
           uv='smart', uv_weight=None, lod_rule=False, bake_groups=None, probe=None, split_cage=False, despeck=False,
           flat_hard=None, despeck_n=None, flat_smooth=0, blob_fix=None, far_extras=None,
           backface_fix=None, save_view=None):
    """highs: 굽기 원본 / low_parts: 저폴리 조각 (하나로 합쳐 UV를 펴고 Main 재질)
    extras: 굽지 않고 그대로 붙이는 부품 (Glow_* 재질, Foliage 재질을 미리 입힌 것)
    lod1, lod2: LOD 비율 (Main 부분만 줄인다). None 이면 만들지 않는다.
    (v3 선택 인자, 기본값이면 예전과 같다 — finish3 가 v3 기본값으로 부른다)
      cage: 숫자면 make_cage(push=cage) 로 우리를 만들어 굽는다 (extr 무시). cage_reach: 우리 최대 거리
      hard: 각도(도). UV 섬 경계이면서 그보다 꺾인 모서리를 단단하게 / pack: UV 섬을 다시 빽빽하게 배치
      samples: 굽기 표본 수 / margin, margin_type: 굽기 여백 (0 이면 자홍으로 채워 굽고 빈 곳을 직접 메운다)
      uv_margin: (pack 일 때) UV 섬 사이 여백. 섬이 수백 개인 벽·돌무더기는 0.001 (여백이 텍스처를 절반 넘게 먹는다)
    (v3b 선택 인자)
      size: 'auto' 면 tex_size 규칙 (가장 긴 변 1.5 m 미만 1024, 그 밖 2048). 2048 보다 크면 2048 로 낮춘다 (4096 금지)
      uv: 'smart' = smart_project 로 편다 / 'keep' = 저폴리 조각에 이미 있는 UV 를 쓴다 (나무 원통 전개 등). pack 이면 다시 배치
      uv_weight: f(면 가운데, 법선) → 텍셀 배율. 섬마다 크기를 바꾼 뒤 배치 (앞면 1.0, 뒷면·바닥 0.6 처럼 중요한 면에 텍셀을 몰아 준다)
      lod_rule: 깨끗한 저폴리 규칙 (finish3 기본). Main 1,000 삼각형 미만이면 LOD1 은 줄이지 않고 잎·덩굴만 뺀다
        (잎이 없으면 LOD1 없음), 1,000~3,000 이면 LOD1 비율을 0.6 이상으로
      bake_groups: [[원본, ...], ...] — 저폴리 면 속성 'bgrp' 가 g 인 면은 bake_groups[g] 의 원본에만 굽는다 (나무 가지별 굽기)
      probe: f(low, size) — TEXEL 줄 뒤에 더 찍을 것 (나무 줄기 밑동 텍셀 등)
      split_cage: (hard 와 함께) 단단한 모서리에서 저폴리 사본을 쪼갠 뒤 우리를 만들어 굽는다. 쪼개지 않으면 모서리 정점의 우리가
        양쪽 면 법선의 평균으로 부풀어, 좁은 면(모따기·떨어진 자국 벽)에서 광선이 옆 면으로 비껴 맞아 빗살 무늬(흰 점선 + 검은 점)가 된다.
        단단한 모서리 = UV 이음매라 쪼개도 이음매가 늘지 않는다 (내보내는 저폴리는 그대로)
      despeck: albedo 의 외딴 점(AO 표본 잡음)을 지운다 (despeckle, 로그 BAKE 의 despeck %)
    (v3c 선택 인자)
      flat_hard: 화소 수. hard 와 margin=0 일 때, 단단한 모서리 둘레 그 폭의 띠를 두 그림 모두 섬 안쪽 값으로 다시 메운다
        (regrow_hard_band, 로그 FLATHARD). 원본 모서리가 둥근 각진 바위에서 모서리를 따라 생기는 얇은 밝은 보풀 줄을 없앤다.
        모서리를 밝게 칠한 띠(paint3 edge)도 함께 지워지므로 모서리 빛이 필요한 석물(묘비 등)에는 쓰지 않는다
      despeck_n: 문턱값(0.18 안팎). margin=0 일 때 노멀맵의 외딴 점·가는 포화 줄을 중앙값으로 (despeckle_normal, 로그 DESPECKN).
        깊고 좁은 골(나무껍질)의 바닥에서 생기는 흰 보풀 줄·검은 점
    (k6) flat_smooth: flat_hard 로 다시 메운 띠를 3x3 평균으로 그만큼 고른다 (비스듬한 섬 경계의 계단 빗살 방지, 바위 2)
    (k6) blob_fix: 비율(0.45 안팎). margin=0 일 때 albedo 가 둘레(15x15 중앙값)의 그 비율보다 어두운 작은 덩어리(400 화소 이하)를
      두 그림 모두 둘레 값으로 메운다 (repair_blobs, 로그 BLOBFIX). 깊은 껍질 골 안에서 광선이 골 벽을 뚫고 반대쪽을 맞아
      생긴 경계 또렷한 검은 렌즈·구멍 점 (k1r: 고목 뿌리의 검은 구멍 점)
    (k7b) far_extras: 주면 마지막 LOD(LOD1 이상)에는 extras 대신 이것만 붙인다 (랜드마크: 덩굴 잎은 빼고 발광 부품만 남긴다,
      assets_landmarks.finish_lm 과 같은 규칙). 이 목록의 부품은 extras 에도 들어 있어야 한다
    (k8) backface_fix: True 또는 repair_backfaces 인자 dict. margin=0 일 때 굽은 노멀 z < 0 (광선이 원본 속에서 출발해 뒷면을 맞음)
      덩어리와 그 둘레 누운 법선을 두 그림 모두 둘레 값으로 메운다 (로그 BACKFIX). k6r: 고목 뿌리 '얼굴'(검은 점 + 뒤집힌 노멀)"""
    t0 = __import__('time').time()
    low = join(low_parts)
    origin0(low)
    low.name = name + "_LOD0"
    low.data.name = name + "_LOD0"
    low.data.materials.clear()
    if size == 'auto' or (isinstance(size, int) and size > 2048):
        size = tex_size(low.dimensions, size)
    if os.environ.get("KIT_FAST"):
        # 빠른 반복용 (밝기·칠·형태만 볼 때): 텍스처 512, 굽기 표본 4. 결과물로 쓰지 않는다
        size = min(size, 512); samples = 4
        print("KIT_FAST", name, "tex", size)
    if uv == 'keep' and low.data.uv_layers:
        # 조각마다 이름이 다른 UV 층이면 join 이 층을 여러 개 만든다 → 첫 층만 남긴다
        while len(low.data.uv_layers) > 1:
            low.data.uv_layers.remove(low.data.uv_layers[-1])
        low.data.uv_layers.active = low.data.uv_layers[0]
    else:
        act(low)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        # v3(pack): 빈 곳을 둘레 색으로 메우므로(fill_holes) 섬 사이 여백은 작아도 된다 → 섬이 수백 개인 벽에서 텍셀이 크게 는다
        bpy.ops.uv.smart_project(angle_limit=R(uv_angle), island_margin=uv_margin if pack else 0.008)
        bpy.ops.object.mode_set(mode='OBJECT')
    if pack:
        # 다시 빽빽하게 배치 — 섬이 수백 개면 Blender 배치기가 오히려 성기게 놓을 때가 있어, 채운 비율이 줄면 되돌린다
        uvd = low.data.uv_layers.active.data
        keep = [0.0] * (len(uvd) * 2)
        uvd.foreach_get('uv', keep)
        f0 = uv_stats(low, size)[1]
        if uv_weight is not None:
            scale_islands(low, uv_weight)
        act(low)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, margin=uv_margin, shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
        f1 = uv_stats(low, size)[1]
        if f1 < f0 and uv_weight is None and uv != 'keep':
            low.data.uv_layers.active.data.foreach_set('uv', keep)
            f1 = -f1
        print("UVPACK", name, "first", round(f0, 3), "pack", round(abs(f1), 3), "keep" if f1 >= 0 else "revert",
              "islands", len(uv_islands(low)))
    if low.data.uv_layers:
        low.data.uv_layers[0].name = "UVMap"
    hard_segs = None
    if hard:
        print("HARD", name, _hard_edges(low, hard))
        hard_segs = _sharp_uv_segments(low)
    td, fillr = uv_stats(low, size)
    td_low = uv_stats(low, size, zmax=1.5)[0]
    print("TEXEL", name, "px/m", round(td), "uv_fill", round(fillr, 3), "tex", size, "low1.5m", round(td_low))
    if probe is not None:
        probe(low, size)

    # v3(margin=0): 두 그림을 자홍으로 채워 두고 여백 없이 굽은 뒤 빈 곳을 직접 메운다 (Blender 여백은 둘레의 빈 화소와 섞여
    # 섬 가장자리에 자홍·검정 테두리를 남긴다). 예전 방식(margin>0)은 검게 지우고 굽은 뒤 검게 남은 곳만 메운다.
    sentinel = (margin == 0)
    img_a = bpy.data.images.new(name + "_albedo", size, size, alpha=False)
    img_n = bpy.data.images.new(name + "_normal", size, size, alpha=False)
    img_n.colorspace_settings.name = 'Non-Color'
    if sentinel:
        img_a.generated_color = (SENTINEL[0], SENTINEL[1], SENTINEL[2], 1.0)
        img_n.generated_color = (SENTINEL[0], SENTINEL[1], SENTINEL[2], 1.0)
    mat = bpy.data.materials.new("Main")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = img_a
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img_n
    low.data.materials.append(mat)
    _ray_off(low)
    old_samples = sc.cycles.samples
    if samples:
        sc.cycles.samples = samples
    if bake_groups:
        # (v3b) 무리마다 따로 굽기: 저폴리 면의 'bgrp'(면 속성) = 무리 번호, 그 면은 그 무리의 원본에만 광선을 쏜다.
        # 나무: 가지마다 따로 깎은 원본에 그 가지 관만 구워 가지 이음매(원본이 합쳐진 곳)의 극단 법선·검은 점이 생기지 않는다
        tb = __import__('time').time()
        jobs = []
        for g, hs in enumerate(bake_groups):
            hs = [h for h in hs if h is not None]
            if not hs:
                continue
            tmp = copy(low)
            bm = bmesh.new(); bm.from_mesh(tmp.data)
            lay = bm.faces.layers.int.get('bgrp')
            kill = [f for f in bm.faces if lay is None or f[lay] != g]
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.to_mesh(tmp.data); bm.free()
            if not tmp.data.polygons:
                delete(tmp)
                continue
            _ray_off(tmp)
            jobs.append((tmp, hs, make_cage(tmp, hs, cage, cage_reach) if cage else None))
        nt.nodes.active = ta
        for tmp, hs, cg in jobs:
            _bake(tmp, hs, img_a, 'DIFFUSE', extr, cg, margin, margin_type, use_clear=False if sentinel else (tmp is jobs[0][0]))
        tb2 = __import__('time').time()
        nt.nodes.active = tn
        for tmp, hs, cg in jobs:
            _bake(tmp, hs, img_n, 'NORMAL', extr, cg, margin, margin_type, use_clear=False if sentinel else (tmp is jobs[0][0]))
        tb3 = __import__('time').time()
        for tmp, hs, cg in jobs:
            delete(cg); delete(tmp)
        print("BAKEGROUPS", name, len(jobs))
    else:
        bl = low
        if split_cage and hard:
            bl = copy(low)
            bm = bmesh.new(); bm.from_mesh(bl.data)
            sharp = [e for e in bm.edges if not e.smooth]
            if sharp:
                bmesh.ops.split_edges(bm, edges=sharp)
            bm.to_mesh(bl.data); bm.free()
            _ray_off(bl)
            print("SPLITCAGE", name, "sharp", len(sharp))
        cg = make_cage(bl, highs, cage, cage_reach) if cage else None
        tb = __import__('time').time()
        nt.nodes.active = ta
        _bake(bl, highs, img_a, 'DIFFUSE', extr, cg, margin, margin_type, use_clear=not sentinel)
        tb2 = __import__('time').time()
        nt.nodes.active = tn
        _bake(bl, highs, img_n, 'NORMAL', extr, cg, margin, margin_type, use_clear=not sentinel)
        tb3 = __import__('time').time()
        delete(cg)
        if bl is not low:
            delete(bl)
    sc.cycles.samples = old_samples
    _ray_off(low, False)
    miss = fill_holes(img_a)
    dsp = despeckle(img_a) if despeck else None
    steep = 0.0
    rim = rim_s = None
    inner = 0.0
    if sentinel:
        # v3b: 메우기 전에 법선 통계 — rim(섬 경계 띠의 누운 법선) 은 비스듬히 스친 광선의 흰·검은 테두리를 잡는다
        rim, rim_s, steep, _cov, inner = normal_stats(img_n, hard_segs)
        if backface_fix:
            # (k8) 뒷면을 맞은 덩어리(노멀 z < 0)를 clamp_normals 전에 찾아 메운다 (repair_backfaces)
            nbf, pbf = repair_backfaces(img_a, img_n, **(backface_fix if isinstance(backface_fix, dict) else {}))
            print("BACKFIX", name, "blobs", nbf, "px", pbf, "(%.3f%%)" % (pbf * 100.0 / (size * size)))
        sent_mask = None
        if blob_fix:
            import numpy as np
            _b = np.empty(size * size * 4, np.float32); img_n.pixels.foreach_get(_b)
            _b = _b.reshape(size, size, 4)
            blob_sent = (_b[..., 0] > 0.995) & (_b[..., 1] < 0.005) & (_b[..., 2] > 0.995)
            del _b
        if flat_hard and hard_segs:
            import numpy as np
            _a = np.empty(size * size * 4, np.float32); img_n.pixels.foreach_get(_a)
            _a = _a.reshape(size, size, 4)
            sent_mask = (_a[..., 0] > 0.995) & (_a[..., 1] < 0.005) & (_a[..., 2] > 0.995)
            del _a
        fill_holes(img_n, misses=False)
        clamp_normals(img_n)
        if despeck_n:
            print("DESPECKN", name, "%.3f%%" % (despeckle_normal(img_n, despeck_n) * 100))
        if sent_mask is not None:
            fa = regrow_hard_band(img_a, hard_segs, flat_hard, sent_mask, smooth=flat_smooth)
            fn = regrow_hard_band(img_n, hard_segs, flat_hard, sent_mask, normal=True, smooth=flat_smooth)
            print("FLATHARD", name, "px", flat_hard, "albedo %.2f%% normal %.2f%%" % (fa * 100, fn * 100))
        if blob_fix:
            nb, npx = repair_blobs(img_a, img_n, blob_sent, blob_fix)
            print("BLOBFIX", name, "blobs", nb, "px", npx)
    print("BAKE", name, "miss %.3f%%" % (miss * 100), "steep %.2f%%" % (steep * 100),
          ("rim %.2f%% rim_soft %.2f%% inner %.2f%%" % (rim * 100, rim_s * 100, inner * 100)) if rim is not None else "rim -",
          ("despeck %.3f%%" % (dsp * 100)) if dsp is not None else "",
          "albedo_s", round(tb2 - tb, 1), "normal_s", round(tb3 - tb2, 1), "total_s", round(__import__('time').time() - t0, 1))
    if sentinel and (steep * 100 > WARN_STEEP or (rim_s * 100 > WARN_RIM and rim_s > 1.5 * inner)):
        print("WARN BAKE", name, "steep %.2f%% (기준 %.0f%%)" % (steep * 100, WARN_STEEP),
              "rim_soft %.2f%% (기준 %.0f%% 이면서 섬 안쪽 %.2f%% 의 1.5 배)" % (rim_s * 100, WARN_RIM, inner * 100),
              "— 섬 경계·깊은 홈을 광선이 비스듬히 스친다: 저폴리가 큰 면(slice·spall)을 따라가게, 홈 벽을 45도 안팎으로, 단단한 모서리+이음매로")
    _save_jpg(img_a, os.path.join(OUT, name + "_albedo.jpg"), keep_view=(save_view == 'agx'))   # (k10a) save_view='agx' = 옛 판 저장
    nbytes = save_png(img_n, os.path.join(OUT, name + "_normal.png"))
    print("FILES", name, "albedo_kb", os.path.getsize(os.path.join(OUT, name + "_albedo.jpg")) // 1024, "normal_kb", nbytes // 1024)
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(ta.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    for h in highs:
        delete(h)

    extra_list = [e for e in extras if e is not None]
    is_fol = lambda e: bool(e.data.materials) and all(m_ is not None and m_.name.startswith("Foliage") for m_ in e.data.materials)
    specs = [(r, True) for r in (lod1, lod2) if r]          # (줄임 비율, 잎·덩굴을 남기나)
    if lod_rule and specs:
        n0 = tri_count(low)
        if n0 < 1000:
            # 깨끗한 저폴리는 줄이면 실루엣·단단한 모서리·UV 이음매가 무너진다 → 본체는 그대로, 잎·덩굴만 뺀다 (없으면 LOD1 없음)
            specs = [(1.0, False)] if any(is_fol(e) for e in extra_list) else []
        elif n0 < 3000:
            specs = [(max(specs[0][0], 0.6), True)] + specs[1:]
        print("LODRULE", name, "main", n0, "->", specs)
    lods = [low]
    keep_fol = [True]
    for i, (ratio, kf) in enumerate(specs):
        c = copy(low)
        c.name = name + "_LOD%d" % (i + 1)
        c.data.name = c.name
        if ratio < 0.999:
            m = c.modifiers.new('dec', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True
            apply_all(c)
        lods.append(c)
        keep_fol.append(kf)
    far_list = None if far_extras is None else [e for e in far_extras if e is not None]
    for i, L in enumerate(lods):
        ex_i = [e for e in extra_list if keep_fol[i] or not is_fol(e)]
        if far_list is not None and i > 0 and i == len(lods) - 1:
            ex_i = [e for e in far_list if e in extra_list]
        if ex_i:
            ex = [copy(e) for e in ex_i]
            joined = join([L] + ex)
            joined.name = name + "_LOD%d" % i
            lods[i] = joined
    for e in extra_list:
        delete(e)
    for L in lods:
        for p in L.data.polygons:
            p.use_smooth = True
    info = {'name': name, 'tris': [tri_count(L) for L in lods], 'size': [round(v, 2) for v in lods[0].dimensions], 'tex': size}
    bpy.ops.object.select_all(action='DESELECT')
    for L in lods:
        L.select_set(True)
    bpy.context.view_layer.objects.active = lods[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={'MESH'},
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, axis_forward='-Z', axis_up='Y',
                             use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False,
                             colors_type='SRGB')
    print("ASSET", info)
    for i, L in enumerate(lods):
        L.location = (1000 + len(LOWS) * 40, 1000 + i * 40, 0)   # 미리보기 장면에서 복제해 쓸 원본은 멀리 치워 둔다
        L.hide_render = True
    LOWS[name] = lods[0]
    return lods[0]

def finish_foliage(name, parts, lod1=None):
    """굽지 않는 식물 (풀·꽃·버섯 등): 재질이 이미 붙은 부품을 합쳐 바로 내보낸다"""
    o = join(parts)
    origin0(o)
    o.name = name + "_LOD0"
    o.data.name = o.name
    lods = [o]
    if lod1:
        c = copy(o); c.name = name + "_LOD1"; c.data.name = c.name
        m = c.modifiers.new('dec', 'DECIMATE'); m.ratio = lod1
        apply_all(c)
        lods.append(c)
    bpy.ops.object.select_all(action='DESELECT')
    for L in lods:
        L.select_set(True)
    bpy.context.view_layer.objects.active = lods[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={'MESH'},
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, axis_forward='-Z', axis_up='Y',
                             use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False,
                             colors_type='SRGB')
    info = {'name': name, 'tris': [tri_count(L) for L in lods], 'size': [round(v, 2) for v in o.dimensions], 'tex': 0}
    print("ASSET", info)
    for i, L in enumerate(lods):
        L.location = (1000 + len(LOWS) * 40, 1000 + i * 40, 0)
        L.hide_render = True
    LOWS[name] = o
    return o

# ───────────────────────── 다시 읽기 (검증·미리보기) ─────────────────────────
def _base_name(n):
    """Blender 가 이름이 겹칠 때 붙이는 '.001' 꼬리를 뗀다"""
    import re
    return re.sub(r"\.\d{3,}$", "", n)

def load_fbx(name):
    """내보낸 FBX와 텍스처를 디스크에서 다시 읽는다. LOD0만 남긴다.
    같은 이름을 두 번 읽으면(비교 렌더 등) 두 번째는 '이름_LOD0.001' 이 되므로 꼬리를 떼고 LOD0 을 찾는다
    (v3b 에서 고침: 예전에는 endswith('_LOD0') 이 실패해 아무 LOD 나 골랐다)"""
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"))
    new = [bpy.data.objects[k] for k in set(bpy.data.objects.keys()) - before]
    meshes = [x for x in new if x.type == 'MESH']
    o = (next((x for x in meshes if _base_name(x.name) == name + "_LOD0"), None)
         or next((x for x in meshes if _base_name(x.name).endswith("_LOD0")), None)
         or (meshes or new)[0])
    for x in new:
        if x is not o:
            delete(x)
    o.parent = None
    xf_all(o)
    main = None
    alb = os.path.join(OUT, name + "_albedo.jpg")
    if os.path.exists(alb):
        main = bpy.data.materials.new(name + "_Main")
        main.use_nodes = True
        nt = main.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.85
        ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = bpy.data.images.load(alb)
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.join(OUT, name + "_normal.png"))
        tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(ta.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    for slot in o.material_slots:
        n = slot.material.name if slot.material else ""
        base = n.split(".")[0]
        if base in GLOW:
            slot.material = glow_mat(base)
        elif base.startswith("Foliage"):
            slot.material = foliage_mat()
        elif main is not None:
            slot.material = main
    o.location = (1000 + len(LOWS) * 40, 1000, 0)
    o.hide_render = True
    LOWS[name] = o
    return o

def place(name, loc, rz=0.0, s=1.0, tilt=(0, 0)):
    src = LOWS[name]
    o = bpy.data.objects.new(name + "_i", src.data)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (tilt[0], tilt[1], rz)
    o.scale = (s, s, s) if not isinstance(s, (tuple, list)) else s
    return o

# ═════════════════════════ v3: 정으로 깎은 고급 스타일라이즈드 ═════════════════════════
# 기존 함수(sculpt, paint, STONE_LAYERS, finish 의 기본 인자)는 그대로 두고, 새 함수로만 쓴다 (기존 묶음은 그대로 빌드된다).
#   carve()        리메시 + 리메시 전 표면에 되붙이기(평평한 면·날카로운 모서리) + 조각(블록) 번호 + 조각 층
#   lowpoly()      조립한 깨끗한 형태(리메시 전)에서 저폴리 — 면이 평평하고 모서리가 곧다 (석물·벽돌)
#   STONE3/ROCK3/BARK3   (큰 형태 층, 잔 조각 층). lumps 는 아주 약하게, chisel(평면 끌 자국)·또렷한 terrace 위주
#   paint3()       손칠 재질: 위는 밝고 아래·틈은 보라, 베벨로 찾은 닳은 모서리, 블록마다 색조, 위·틈 이끼, 끌 자국 결
#   finish3()      finish + 굽기 우리(cage) + UV 다시 배치 + 빈 곳 메우기, 텍스처 기본 2048

def remesh_sharp(o, voxel, relax=0):
    """복셀 리메시는 모서리를 voxel 만큼 둥글리고 비스듬한 모서리를 계단처럼 만든다.
    리메시 전 표면의 가장 가까운 점으로 되붙여(Shrinkwrap) 평평한 면과 곧은 모서리를 되살린다.
    되붙이면 오목한 꺾임에 voxel 보다 작은 톱니(접힌 삼각형)가 남는다 → relax(1~2)번 고르게 펴면 없어진다 (모서리가 voxel 만큼 무뎌짐).
    톱니는 깊은 벽(바위의 떨어진 자국 등)이 있을 때 굽힌 테두리에 검은 톱니로 보인다"""
    src = copy(o)
    remesh(o, voxel)
    m = o.modifiers.new('snap', 'SHRINKWRAP')
    m.target = src
    m.wrap_method = 'NEAREST_SURFACEPOINT'
    if relax:
        r = o.modifiers.new('relax', 'SMOOTH')
        r.factor = 0.5
        r.iterations = relax
    apply_all(o)
    delete(src)
    return o

def _piece_src(o, seed=0):
    """떨어진 조각(블록·덩어리)마다 0~1 무작위 값. (원래 면 BVH, 면별 값, 조각 수) — 리메시 전에 부른다"""
    from mathutils.bvhtree import BVHTree
    rng = random.Random(seed * 7 + 3)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bm.verts.ensure_lookup_table()
    comp = [-1] * len(bm.verts)
    vals = []
    for v in bm.verts:
        if comp[v.index] >= 0:
            continue
        cid = len(vals); vals.append(rng.random())
        comp[v.index] = cid
        stack = [v]
        while stack:
            x = stack.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if comp[y.index] < 0:
                    comp[y.index] = cid
                    stack.append(y)
    verts = [v.co.copy() for v in bm.verts]
    polys = [[v.index for v in f.verts] for f in bm.faces]
    fcomp = [comp[f.verts[0].index] for f in bm.faces]
    fval = [vals[c] for c in fcomp]
    # 조각마다 위·아래 높이 (paint3 grime: 줄눈 바로 아래 흙물·그을음, 블록 아래쪽 그늘)
    zr = [[1e9, -1e9] for _ in vals]
    for v in bm.verts:
        c = comp[v.index]
        zr[c][0] = min(zr[c][0], v.co.z); zr[c][1] = max(zr[c][1], v.co.z)
    bm.free()
    return BVHTree.FromPolygons(verts, polys), fval, len(vals), fcomp, zr

def _piece_put(o, src):
    """리메시한 객체의 각 정점에 가장 가까운 원래 조각의 값을 'piece' 속성으로 (paint3 가 블록마다 색조를 바꾼다).
    v3b: 'ptop' = 그 조각 꼭대기까지 내려온 거리(m), 'pbot' = 조각 바닥에서 올라간 거리(m) — 줄눈 아래 흙물·그을음에 쓴다"""
    tree, fval, n = src[:3]
    fcomp, zr = (src[3], src[4]) if len(src) > 4 else (None, None)
    me = o.data
    for nm in ('piece', 'ptop', 'pbot'):
        if nm in me.attributes:
            me.attributes.remove(me.attributes[nm])
    at = me.attributes.new('piece', 'FLOAT', 'POINT')
    mw = o.matrix_world
    out, tops, bots = [], [], []
    for v in me.vertices:
        p = mw @ v.co
        hit = tree.find_nearest(p)
        fi = hit[2]
        out.append(fval[fi] if fi is not None else 0.5)
        if zr is not None:
            if fi is not None:
                z0, z1 = zr[fcomp[fi]]
                tops.append(max(0.0, z1 - p.z)); bots.append(max(0.0, p.z - z0))
            else:
                tops.append(1.0); bots.append(1.0)
    at.data.foreach_set('value', out)
    if zr is not None:
        me.attributes.new('ptop', 'FLOAT', 'POINT').data.foreach_set('value', tops)
        me.attributes.new('pbot', 'FLOAT', 'POINT').data.foreach_set('value', bots)
    return n

def remesh_octree(o, voxel):
    """(v3b) 날카로운 모서리를 살리는 옥트리 리메시 (Blender Remesh 'SHARP' = 듀얼 컨투어링). 칸 크기 ≈ voxel.
    복셀 리메시 + 되붙이기는 비스듬한 모서리를 따라 정점이 계단(지그재그)으로 놓여, 닳은 모서리 빛이 찢어진 종이 테두리처럼 보인다.
    옥트리는 정점이 모서리 선 위에 놓여 모서리가 곧다. 얇은 판·좁은 틈(칸 2개 미만)은 뭉개질 수 있으니 깨끗한 덩어리(바위)에 쓴다"""
    dim = max(o.dimensions) / 0.99
    depth = max(6, min(10, int(math.ceil(math.log2(max(dim / max(voxel, 1e-4), 2.0))))))
    m = o.modifiers.new('remesh', 'REMESH')
    m.mode = 'SHARP'; m.octree_depth = depth; m.scale = 0.99; m.sharpness = 1.0
    m.use_remove_disconnected = False
    apply_all(o)
    print("OCTREE", o.name, "depth", depth, "cell", round(dim / 2 ** depth, 4), "faces", len(o.data.polygons))
    return o

def _edge_src(o, angle=35.0, step=0.004):
    """(v3b) 깨끗한 형태의 볼록한 날카로운 모서리 위 점들 (KD 나무). 리메시 뒤 정점마다 '모서리까지 거리'를 재는 데 쓴다"""
    from mathutils.kdtree import KDTree
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bm.normal_update()
    pts = []
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0.0) < R(angle):
            continue
        if not e.is_convex:
            continue
        a, b = e.verts[0].co, e.verts[1].co
        n = max(1, int((b - a).length / step))
        for i in range(n + 1):
            pts.append(a.lerp(b, i / n))
    bm.free()
    if not pts:
        return None
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()
    return kd

def _edge_put(o, kd, cap=0.2):
    """정점마다 볼록 모서리까지 거리(m) → 'edist' 속성 (paint3(edge_mode='attr') 가 닳은 모서리를 곧고 고르게 칠한다)"""
    me = o.data
    if 'edist' in me.attributes:
        me.attributes.remove(me.attributes['edist'])
    mw = o.matrix_world
    out = []
    for v in me.vertices:
        r = kd.find(mw @ v.co)
        out.append(min(cap, r[2]) if r[0] is not None else cap)
    me.attributes.new('edist', 'FLOAT', 'POINT').data.foreach_set('value', out)

def carve(o, voxel, coarse=(), fine=(), seed=0, snap=True, pieces=True, base=False, relax=0, mode='voxel', edges=True,
          edge_from=None, store=None):
    """v3 조각: [조각 번호] → 리메시(+snap: 원래 표면에 되붙임, relax: 되붙인 톱니 펴기) → 큰 형태 층(coarse) → 잔 조각 층(fine).
    voxel: 작은 소품 0.0025~0.0035, 중간 0.005~0.009, 큰 것 0.01~0.02 (snap 덕에 예전보다 조금 커도 모서리가 산다)
    mode='octree' (v3b): 복셀 + 되붙이기 대신 옥트리(SHARP) 리메시 — 모서리가 곧다 (바위처럼 깨끗한 덩어리)
    edges (v3b): 깨끗한 형태의 볼록 모서리까지 거리를 'edist' 속성으로 → paint3(edge_mode='attr') 의 닳은 모서리가 곧고 고르다
    edge_from (v3b): 닳은 모서리를 찾을 형태 (기본 o). 글자·금을 새기기 전 사본을 주면 글자·금 입술이 밝게 빛나지 않는다
      (금 둘레에 흰 외곽선이 생기면 장난감 같다). 쓰고 나면 지운다
    base=True 면 저폴리 바탕(되붙이지 않은 리메시 + coarse)을 돌려준다 (리메시 형태에서 저폴리를 줄일 때.
    다 새긴 것·되붙인 것에서 줄이면 면이 구겨지거나 접힌 잔 삼각형 때문에 UV 섬이 수천 개로 쪼개진다)
    store (k6): 잔 조각 층(fine)의 밀고 당긴 양을 이 이름의 정점 속성으로 (surface 참고, paint3(hcav=...) 로 금을 어둡게)"""
    origin0(o)
    src = _piece_src(o, seed) if pieces else None
    ekd = _edge_src(edge_from or o, step=max(0.002, voxel * 0.5)) if edges else None
    if edge_from is not None:
        delete(edge_from)
    b = None
    if base:
        # 저폴리 바탕은 되붙이지 않은 리메시에서 (되붙인 면은 모서리에 접힌 잔 삼각형이 있어, 줄이면 UV 섬이 수천 개로 쪼개진다)
        b = copy(o)
        remesh(b, voxel)
        if coarse:
            surface(b, list(coarse), seed)
    if mode == 'octree':
        remesh_octree(o, voxel)
    elif snap:
        remesh_sharp(o, voxel, relax)
    else:
        remesh(o, voxel)
    if src is not None:
        print("PIECES", o.name, _piece_put(o, src))
    if ekd is not None:
        _edge_put(o, ekd)
    if coarse:
        surface(o, list(coarse), seed)
    if fine:
        surface(o, list(fine), seed + 1, store=store)
    return b

def lowpoly(o, tris=None, z=None):
    """조립한 깨끗한 형태(리메시 전)를 저폴리로: 사본 → 삼각형 → (tris 보다 많으면) 줄이기 → [z 아래 면 지우기].
    면이 평평하고 모서리가 곧아서 finish3(hard=...) 의 단단한 모서리와 잘 맞는다"""
    c = copy(o)
    c.modifiers.clear()
    if c.matrix_world != Matrix.Identity(4):
        xf_all(c)
    bm = bmesh.new(); bm.from_mesh(c.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0004)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    if z is not None:
        kill = [f for f in bm.faces if all(v.co.z < z for v in f.verts)]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(c.data); bm.free()
    if tris and tri_count(c) > tris:
        m = c.modifiers.new('dec', 'DECIMATE'); m.ratio = tris / tri_count(c); m.use_collapse_triangulate = True
        apply_all(c)
    for p in c.data.polygons:
        p.use_smooth = True
    return c

def vgroove(pa, pb, nrm, width, depth, floor=0.3):
    """V 자(사다리꼴) 홈 커터 — 끌로 판 글자·선. 겉면 폭 width, 바닥 폭 width*floor, 깊이 depth, 끝도 비스듬하다.
    벽이 수직인 상자 커터는 굽힌 노멀맵에서 글자 테두리가 1화소 폭 검은 점선이 된다 (v3 에서 바꾼 까닭)"""
    pa, pb = Vector(pa), Vector(pb)
    z = Vector(nrm).normalized()
    d = pb - pa
    d = d - z * d.dot(z)
    L = d.length
    x = d.normalized() if L > 1e-6 else z.orthogonal().normalized()
    y = z.cross(x).normalized()
    c = (pa + pb) / 2
    top = depth * 0.8                                    # 겉면 위로 조금 더 (불리언이 겉면과 겹치지 않게)
    wb, lb = width * floor * 0.5, L * 0.5 + width * floor * 0.4
    k = (width * 0.5 - wb) / depth                       # 깊이 1 당 넓어지는 폭
    wt, lt = wb + k * (depth + top), lb + k * (depth + top) * 0.9
    vs = []
    for hz, hw, hl in ((-depth, wb, lb), (top, wt, lt)):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(c + x * (sx * hl) + y * (sy * hw) + z * hz)
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_from("vgroove", vs, faces)

def engrave_v(o, strokes, nrm, width, depth, floor=0.3):
    """획 목록 [(시작, 끝), ...] 을 V 자 홈으로 판다"""
    cs = [vgroove(a, b, nrm, width, depth, floor) for a, b in strokes]
    if cs:
        cut(o, cs)
    return o

def STONE3(k=1.0, wear=1.0, cracks=0.5):
    """v3 다듬은 돌 (묘비·벽돌·기둥): (coarse, fine). 넓은 면은 평평하게 두고 얕은 평면 끌 자국(chisel), 곧게 꺾인 가는 금(cracks),
    드문 잔 구멍. 값이 뚝 끊기는 층(plates, soft 작은 terrace)은 쓰지 않는다 (복셀 격자에 톱니). 구불구불한 fissure 는 고리 모양이 생겨 뺐다.
    k: 물체 크기 배율 (1 = 사람 키 정도), wear: 풍화, cracks: 금이 덮는 비율"""
    coarse = [{'t': 'lumps', 'scale': 0.7 / k, 'amp': 0.0008 * k * wear}]
    fine = [
        {'t': 'chisel', 'scale': 5.5 / k, 'amp': 0.003 * k * wear, 'tilt': 0.8, 'jitter': 0.6, 'wall': 0.14},
        {'t': 'chisel', 'scale': 16.0 / k, 'amp': 0.0012 * k * wear, 'tilt': 0.8, 'jitter': 0.6, 'wall': 0.18, 'cover': 0.6},
        {'t': 'cracks', 'scale': 2.2 / k, 'width': 0.02, 'depth': 0.005 * k, 'warp': 0.08, 'cover': 0.16 * cracks / 0.5, 'cover_scale': 0.8 / k},
        {'t': 'cracks', 'scale': 6.0 / k, 'width': 0.025, 'depth': 0.002 * k, 'warp': 0.08, 'cover': 0.14 * cracks / 0.5, 'cover_scale': 1.6 / k},
        {'t': 'pits', 'scale': 34.0 / k, 'depth': 0.001 * k * wear, 'cover': 0.35},
    ]
    return coarse, fine

def ROCK3(k=1.0, cracks=0.6, chisel=0.0):
    """v3b 자연석 (바위·절벽): (coarse, fine). 형태는 깨끗한 덩어리의 큰 평면(slice·chip_convex·평면 spall, 저폴리에도 들어간다)이
    만들고, 조각 층은 굵은 금 몇 줄 + 아주 얕은 큰 굴곡뿐이다. 끌 자국(chisel) 층은 바위 넓은 면에서 칸 경계마다 접힌 능선이 생겨
    구겨진 종이·은박지처럼 읽혀 기본으로 뺐다 (chisel=0.3 정도로만 되살린다). 잔 구멍(pits)·terrace 도 뺐다.
    k: 크기 배율 (바위 크기/2), cracks: 금이 덮는 비율. carve(mode='octree') 와 함께 쓴다"""
    coarse = []
    fine = [
        {'t': 'lumps', 'scale': 0.9 / k, 'amp': 0.009 * k},
        {'t': 'cracks', 'scale': 1.5 / k, 'width': 0.022, 'depth': 0.018 * k, 'warp': 0.08, 'cover': cracks * 0.6, 'cover_scale': 0.6 / k},
        {'t': 'cracks', 'scale': 3.6 / k, 'width': 0.03, 'depth': 0.006 * k, 'warp': 0.08, 'cover': cracks * 0.3, 'cover_scale': 1.3 / k},
    ]
    if chisel > 0:
        fine.insert(1, {'t': 'chisel', 'scale': 2.4 / k, 'amp': 0.02 * k * chisel, 'tilt': 1.0, 'jitter': 0.5, 'wall': 0.25, 'warp': 0.1})
    return coarse, fine

def BARK3(k=1.0, depth=1.0):
    """v3b 나무껍질 (guide 필요): (coarse, fine). 가지 방향으로 긴 껍질판(폭 15 cm 안팎, 길이 그 5~6배)과 깊은 골(폭 6~7 cm, 깊이 4.5 cm, 벽 55도 안팎 — 더 가파르면 steep 이 2% 를 넘는다)
    — 2~5 m 에서 골이 읽히는 굵기. 판 위는 거의 평평하고(ridge 작게) 판마다 높이가 조금 다르다(plate).
    v3 의 잔 골(scale 8)·끌 자국(chisel)·물결(ridge 0.25)은 판을 그물·핏줄·구겨진 천처럼 보이게 해서 뺐다. 잔결은 Unity 디테일 맵(wood)이 맡는다"""
    coarse = [{'t': 'lumps', 'scale': 1.0 / k, 'amp': 0.006 * k}]
    fine = [
        {'t': 'bark', 'scale': 6.0 / k, 'width': 0.2, 'depth': 0.045 * k * depth, 'stretch': 0.17, 'ridge': 0.05, 'plate': 0.12, 'warp': 0.1},
        {'t': 'bark', 'scale': 15.0 / k, 'width': 0.07, 'depth': 0.006 * k * depth, 'stretch': 0.12, 'ridge': 0.0, 'warp': 0.1},
    ]
    return coarse, fine

def _ramp_n(nt, src, stops, interp='LINEAR'):
    """여러 단계 색 띠: stops = [(위치, (r,g,b)), ...]"""
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.interpolation = interp
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(0.5)
    for el, (p, c) in zip(e, stops):
        el.position = p
        el.color = W(c)
    nt.links.new(src, r.inputs['Fac'])
    return r.outputs['Color']

def _vmath(nt, op, a, b=None):
    m = nt.nodes.new('ShaderNodeVectorMath'); m.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if hasattr(v, 'links'):
            nt.links.new(v, m.inputs[i])
        else:
            m.inputs[i].default_value = v
    return m.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else m.outputs['Vector']

def _vscale(nt, col, k):
    """색 × 수 (1 보다 큰 배율도 된다)"""
    m = nt.nodes.new('ShaderNodeVectorMath'); m.operation = 'SCALE'
    nt.links.new(col, m.inputs[0])
    if hasattr(k, 'links'):
        nt.links.new(k, m.inputs['Scale'])
    else:
        m.inputs['Scale'].default_value = k
    return m.outputs['Vector']

def _maprange(nt, v, a, b, c=0.0, d=1.0):
    m = nt.nodes.new('ShaderNodeMapRange'); m.clamp = True
    nt.links.new(v, m.inputs['Value'])
    m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b
    m.inputs['To Min'].default_value = c; m.inputs['To Max'].default_value = d
    return m.outputs['Result']

def _ao(nt, dist, samples=12):
    a = nt.nodes.new('ShaderNodeAmbientOcclusion')
    a.inputs['Distance'].default_value = dist
    a.samples = samples
    a.only_local = True          # 자기 자신만 (굽기 중 저폴리·다른 객체에 가려 검게 되지 않게)
    return a.outputs['AO']

def paint3(name, pal='stone', h=1.0, k=1.0, moss=0.5, moss_color=MOSS, dirt=0.6, dirt_h=None, edge=0.9, edge_w=None,
           cavity=0.9, ao=None, light=1.0, piece_var=0.6, cells=None, hue_var=0.5, strokes=0.35, tooling=0.25, streaks=0.3,
           grain=0.5, speckle=0.45, stains=0.35, moss_low=0.0, moss_low_h=None, shadow=(0.16, 0.1, 0.3), bump=0.35,
           piece_val=0.0, grime=0.0, grime_h=None, edge_gain=1.0, contrast=0.15, gain=1.1, pivot=0.1, moss_patch=2.4,
           facet_var=0.0, facet_scale=2.5, edge_mode='bevel', lichen=0.0, lichen_color=(0.42, 0.45, 0.36), lichen_scale=11.0,
           strata=0.0, strata_scale=2.2, strata_tilt=(0.35, 0.15), rain=0.0, rain_h=None, rain_color=(0.3, 0.34, 0.3),
           splash=0.0, splash_z=0.0, splash_h=0.12, cavity_s=None, edge_break=0.0, edge_break_scale=2.5, hcav=0.0,
           hcav_attr='hgt', hcav_d=0.01, hcav_color=None, grit=0.0, grit_scale=240.0, veins=0.0, vein_scale=2.5,
           vein_tilt=(0.35, 0.15), vein_cover=0.5, pocks=0.0, pock_scale=9.0, pock_depth=0.004, facet_hue=None,
           grime_color=None, streaks_cover=None, streaks_cover_scale=1.1):
    """v3 손칠 재질 (굽기 원본용). 색 → Base Color(DIFFUSE 굽기), 잔 결 → Normal(NORMAL 굽기).
    pal: PAL 이름 또는 (어두운, 밝은, 모서리) / h: 물체 높이(m) — 위→아래 밝기 / k: 무늬 크기 배율 (1 = 사람 키)
    light: 위에서 비친 듯한 밝기 차이 / hue_var: 큰 얼룩으로 차가운 청색 ↔ 보랏빛 / piece_var: 블록(carve 의 'piece')마다 색조·밝기 차이 / cells: 블록 번호가 없을 때
    대신 쓸 큰 칸 크기(m, 바위) / edge: 닳은 모서리 밝게 (edge_w: 폭 m) / cavity: 틈·구석 보라 그늘 / moss: 위쪽·틈 이끼
    moss_low: 땅에서 기어오르는 이끼 (moss_low_h 높이까지) / dirt: 흙물 (dirt_h 높이까지)
    strokes: 붓 자국 / speckle: 잔 점 / stains: 검게 삭은 얼룩 / tooling: 끌 자국 결(노멀) / streaks: 빗물 자국 / grain: 잔 결(노멀)
    (v3b) piece_val: 블록(또는 칸)마다 밝기 ±비율 (0.15 = ±15%) / grime: 줄눈 바로 아래 흙물·그을음 (carve 의 'ptop', grime_h 높이까지 흘러내림)
    edge_gain: 닳은 모서리 색 배율 / contrast: 명암 대비(pivot 밝기를 기준으로 거듭제곱, 0.2 = 밝은 곳 더 밝고 어두운 곳 더 어둡게)
    gain: 전체 밝기 배율 / contrast·gain 기본 0.15·1.1 은 v3b 에서 맞춘 값: v3 칠은 이전 판(v2, AgX 로 저장된 albedo)보다
      물체 평균 밝기가 8~17% 어둡고 대비가 작았다 (albmeasure: 겉넓이 가중 sRGB 휘도). 이전 소품들 사이에서 붕 뜨지 않게
      평균은 이전 ±10%, 대비는 더 크게 / moss_patch: 이끼 덩어리 무늬 크기(작을수록 큰 덩어리)
    facet_var: 면 방향마다 밝기·색조 ±비율 (법선의 잡음 → 평평한 깨진 면 하나는 한 톤, 이웃 면과는 다른 톤: 손칠 바위의 면 나눔)
    edge_mode: 'bevel' = 베벨 노드로 모서리 찾기 (표본 잡음 때문에 점선처럼 보일 수 있다) / 'attr' = carve 가 넣은 'edist'
      (깨끗한 형태의 볼록 모서리까지 거리) — 곧고 고른 닳은 모서리. carve(edges=True) 로 만든 원본에서만
    lichen: 지의류 반점 (작고 가장자리가 또렷한 옅은 점, 위·옆면) — 넓은 평면이 비닐처럼 비어 보이지 않게 3~6 m 에서 읽히는 잔무늬
      lichen_scale: 반점 무늬 주파수 (k 로 나눈 좌표 기준, 클수록 잘다. 바위 k=1.8 에서 11 이면 10~20 cm 흰 물감 자국처럼 커서 20 안팎)
      주의 (v3c): lichen 은 넓은 면에 고르게 찍혀 위장무늬처럼 읽힌다 → 바위·나무는 0. 바위의 넓은 면은 strata·stains 로 돌색을 바꾼다
    (v3c) strata: 돌 결 줄무늬 (기울어진 층을 따라 밝고 어두운 띠가 굽이치며, 큰 잡음으로 짙어졌다 옅어졌다 한다) — 자연석의 넓은 면
      strata_scale: 띠 간격 주파수 (k 로 나눈 좌표, 2.2 = 띠 하나 0.45k m 안팎) / strata_tilt: 층의 기울기 (x, y 성분, 라디안 근사)
    rain: 위에서 흘러내린 빗물 때 (물체 꼭대기 h 에서 rain_h 아래까지, 줄마다 길이가 다른 세로 줄, 옆면만, 곱하기)
    splash: 받침·땅과 만나는 곳 위로 튄 흙물 띠 (z = splash_z 에서 splash_h 위까지, 그 아래는 건드리지 않는다)
    cavity_s: 좁은 AO(틈·골) 그늘 세기 (기본 = cavity). 깊은 골 입술의 AO 표본 잡음이 검은 점이 되면 낮춘다 (나무 껍질)
    (k6 선택 인자, 기본값이면 예전과 같다)
    edge_break: 닳은 모서리 빛을 통째로 끊는 비율 (0.4 = 모서리 길이의 40% 는 빛이 없다, edge_break_scale 무늬 크기) — 끊김 없는 흰 외곽선 방지
    hcav: carve/surface(store=hcav_attr) 가 남긴 '밀고 당긴 양'이 hcav_d(m) 만큼 파인 곳을 hcav_color 로 (금·껍질 골을 AO 잡음 없이 어둡게)
    grit: 아주 잔 광물 알갱이 점 (grit_scale, 3~6 m 에서 면이 비닐처럼 비지 않게. 구름 잡음과 달리 고르게 잘다)
    veins: 결(vein_tilt 로 기운 층) 따라 가늘고 어두운 금 (vein_scale 간격 주파수, vein_cover 보이는 비율)
    pocks: 정 자국 — 칸(보로노이)마다 얕은 오목 면을 노멀에 (pock_scale 칸 주파수(k 로 나눈 좌표), pock_depth 깊이 m)
    facet_hue: 면 방향마다 색조를 바꾸는 세기 (기본 = facet_var × 1.6). 0 이면 밝기만 바꾼다 (채도·파랑 치우침을 늘리지 않게)
    (k7b 선택 인자, 기본값이면 예전과 같다)
    grime_color: 줄눈 아래 때의 곱하기 색 (기본 = shadow 를 어둡게 한 짙은 파랑 보라 → 블록 석조는 회갈색 (0.17, 0.135, 0.105))
    streaks_cover: 빗물 자국(streaks)이 보이는 비율 0~1 (None = 모든 옆면). 블록마다 고른 난수 + 큰 잡음으로 가려
      같은 세로 빗금이 모든 블록에 깔리지 않게 한다 (streaks_cover_scale: 가림 잡음 크기)"""
    dark, lightc, edgec = PAL[pal] if isinstance(pal, str) else pal
    edge_w = edge_w if edge_w is not None else 0.006 * k
    ao = ao if ao is not None else 0.3 * k
    dirt_h = dirt_h if dirt_h is not None else min(0.35, 0.3 * h)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    P = tc.outputs['Object']
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / k, 1 / k, 1 / k)
    nt.links.new(P, mp.inputs['Vector'])
    Pk = mp.outputs['Vector']
    sN = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sN.inputs[0])
    sP = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sP.inputs[0])
    lerp = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))

    # 1. 위에서 비친 밝기: 높이 + 위를 향한 면 + 큰 얼룩 (손칠 그림의 명암을 색에 그려 넣는다)
    zf = _maprange(nt, sP.outputs['Z'], 0.0, max(h, 0.05))
    nzf = _maprange(nt, sN.outputs['Z'], -0.9, 0.9)
    big = _noise(nt, Pk, 0.9, 3, 0.5)
    midn = _noise(nt, Pk, 3.2, 4, 0.55)
    Lv = _mul(nt, _mul(nt, zf, 0.42 * light), _mul(nt, nzf, 0.32 * light), 'ADD')
    Lv = _mul(nt, Lv, _mul(nt, _mul(nt, big, 0.5, 'SUBTRACT'), 0.6), 'ADD')
    Lv = _mul(nt, Lv, _mul(nt, _mul(nt, midn, 0.5, 'SUBTRACT'), 0.36), 'ADD')
    Lv = _mul(nt, Lv, 0.5 - 0.45 * light, 'ADD')
    col = _ramp_n(nt, Lv, [(0.0, lerp(dark, shadow, 0.5)), (0.26, dark), (0.6, lerp(dark, lightc, 0.62)), (0.94, lightc)])
    if hue_var > 0:   # 큰 얼룩: 차가운 청색 ↔ 보랏빛 (손칠 그림의 색 온도 차이)
        hv = _ramp_n(nt, _noise(nt, Pk, 0.55, 2, 0.5), [(0.3, (0.4, 0.45, 0.62)), (0.5, (0.5, 0.5, 0.5)), (0.7, (0.55, 0.47, 0.56))])
        col = _mix(nt, 'OVERLAY', hue_var, col, hv)

    # 2. 블록마다 색조·밝기 (carve 의 'piece', 없으면 큰 칸)
    if piece_var > 0:
        if cells:
            vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.0 / cells
            nt.links.new(P, vo.inputs['Vector'])
            pv = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(vo.outputs['Color'], pv.inputs[0])
            pf = pv.outputs['X']
        else:
            at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'piece'
            pf = at.outputs['Fac']
        tint = _ramp_n(nt, pf, [(0.0, (0.36, 0.4, 0.56)), (0.3, (0.5, 0.5, 0.53)), (0.55, (0.44, 0.44, 0.48)),
                                (0.8, (0.62, 0.56, 0.52)), (1.0, (0.58, 0.56, 0.68))])
        col = _mix(nt, 'OVERLAY', piece_var, col, tint)
        if piece_val > 0:   # (v3b) 블록마다 밝기 ±piece_val (색조와 엇갈리게 다른 난수)
            pf2 = _mul(nt, _mul(nt, _mul(nt, pf, 7.31), 0.17, 'ADD'), 0.0, 'FRACT')
            col = _vscale(nt, col, _maprange(nt, pf2, 0.0, 1.0, 1.0 - piece_val, 1.0 + piece_val))

    # 2b. (v3b) 깨진 면마다 다른 톤: 법선의 함수라 평평한 면 하나는 한 톤 (손칠 바위처럼 면이 나뉘어 읽힌다)
    if facet_var > 0:
        fN = _vscale(nt, geo.outputs['Normal'], 1.0)
        f1 = _noise(nt, fN, facet_scale, 0.0, 0.5)
        col = _vscale(nt, col, _maprange(nt, f1, 0.3, 0.7, 1.0 - facet_var, 1.0 + facet_var))
        f2 = _noise(nt, _vmath(nt, 'ADD', fN, (3.7, 1.3, 5.1)), facet_scale * 0.8, 0.0, 0.5)
        fh = facet_var * 1.6 if facet_hue is None else facet_hue
        if fh > 0:
            col = _mix(nt, 'OVERLAY', fh, col, _ramp_n(nt, f2, [(0.3, (0.42, 0.46, 0.6)), (0.5, (0.5, 0.5, 0.5)), (0.7, (0.58, 0.5, 0.47))]))

    # 2c. (v3c) 돌 결 줄무늬: 기운 층을 따라 굽이치는 밝고 어두운 띠 (큰 잡음으로 짙어졌다 옅어졌다 — 온 면에 같은 띠가 깔리지 않게)
    if strata > 0:
        mps = nt.nodes.new('ShaderNodeMapping'); mps.inputs['Rotation'].default_value = (strata_tilt[0], strata_tilt[1], 0.0)
        nt.links.new(Pk, mps.inputs['Vector'])
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.wave_profile = 'SIN'
        wv.inputs['Scale'].default_value = strata_scale; wv.inputs['Distortion'].default_value = 3.0
        wv.inputs['Detail'].default_value = 2.0; wv.inputs['Detail Scale'].default_value = 1.2
        nt.links.new(mps.outputs['Vector'], wv.inputs['Vector'])
        sb = _ramp_n(nt, wv.outputs['Fac'], [(0.15, (0.36, 0.38, 0.5)), (0.5, (0.5, 0.5, 0.5)), (0.85, (0.62, 0.58, 0.56))])
        sfade = _maprange(nt, _noise(nt, Pk, 0.8, 2, 0.5), 0.35, 0.65, 0.25, 1.0)
        col = _mix(nt, 'OVERLAY', _mul(nt, sfade, strata), col, sb)

    # 2d. (k6) 결 따라 가늘고 어두운 금: 기운 층을 따라 굽이치는 가는 선, 보이는 곳만 (구름 잡음이 아닌 방향 있는 무늬)
    if veins > 0:
        mpv = nt.nodes.new('ShaderNodeMapping'); mpv.inputs['Rotation'].default_value = (vein_tilt[0], vein_tilt[1], 0.0)
        nt.links.new(Pk, mpv.inputs['Vector'])
        wvv = nt.nodes.new('ShaderNodeTexWave'); wvv.wave_type = 'BANDS'; wvv.bands_direction = 'Z'; wvv.wave_profile = 'SIN'
        wvv.inputs['Scale'].default_value = vein_scale; wvv.inputs['Distortion'].default_value = 5.0
        wvv.inputs['Detail'].default_value = 3.0; wvv.inputs['Detail Scale'].default_value = 1.5
        nt.links.new(mpv.outputs['Vector'], wvv.inputs['Vector'])
        vl = _maprange(nt, wvv.outputs['Fac'], 0.958, 0.992)
        vth = 0.5 - (vein_cover - 0.5) * 0.3
        vcov = _maprange(nt, _noise(nt, Pk, 1.4, 2, 0.5), vth - 0.03, vth + 0.03)
        vbrk = _maprange(nt, _noise(nt, Pk, 9.0, 2, 0.5), 0.38, 0.48)          # 선이 군데군데 끊긴다
        col = _mix(nt, 'MULTIPLY', _mul(nt, _mul(nt, _mul(nt, vl, vcov), vbrk), veins), col, W(lerp(dark, (0.0, 0.0, 0.0), 0.2)))

    # 3. 붓 자국: 방향이 다른 두 갈래로 늘인 잡음 (낮은 대비)
    if strokes > 0:
        for sc_, sca in (((1.0, 1.0, 7.0), 3.0), ((6.0, 1.0, 1.0), 5.0)):
            mp2 = nt.nodes.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = tuple(s / k for s in sc_)
            mp2.inputs['Rotation'].default_value = (0.3, 0.2, 0.5)
            nt.links.new(P, mp2.inputs['Vector'])
            st = _ramp_n(nt, _noise(nt, mp2.outputs['Vector'], sca, 3, 0.45), [(0.3, (0.4, 0.4, 0.42)), (0.7, (0.6, 0.6, 0.6))])
            col = _mix(nt, 'OVERLAY', strokes * 0.7, col, st)
    if speckle > 0:   # 잔 점 (붓끝으로 찍은 듯)
        spk = _ramp_n(nt, _noise(nt, Pk, 38.0, 2, 0.5), [(0.36, (0.4, 0.4, 0.43)), (0.64, (0.6, 0.6, 0.6))])
        col = _mix(nt, 'OVERLAY', speckle, col, spk)
    if grit > 0:      # (k6) 아주 잔 광물 알갱이 (고르게 잘아 구름처럼 뭉치지 않는다)
        gspk = _ramp_n(nt, _noise(nt, Pk, grit_scale, 1, 0.5), [(0.38, (0.36, 0.36, 0.37)), (0.62, (0.64, 0.64, 0.63))])
        col = _mix(nt, 'OVERLAY', grit, col, gspk)
    if stains > 0:    # 삭아서 어두워진 얼룩 (드문드문, 가장자리 또렷). 바탕색에 곱한다 (어두운 색 묶음에서 새까만 점이 되지 않게)
        stm = _maprange(nt, _noise(nt, Pk, 4.5, 5, 0.65), 0.6, 0.67)
        col = _mix(nt, 'MULTIPLY', _mul(nt, stm, stains), col, W((0.55, 0.5, 0.62)))

    # 4. 빗물 자국 (옆면만, 위에서 아래로)
    if streaks > 0:
        mp3 = nt.nodes.new('ShaderNodeMapping'); mp3.inputs['Scale'].default_value = (16 / k, 16 / k, 0.7 / k)
        nt.links.new(P, mp3.inputs['Vector'])
        sm = _mul(nt, _ramp_n(nt, _noise(nt, mp3.outputs['Vector'], 3.0, 3), [(0.5, (0, 0, 0)), (0.68, (1, 1, 1))]),
                  _maprange(nt, sN.outputs['Z'], 0.6, 0.2))
        if streaks_cover is not None:   # (k7b) 블록 일부·군데군데에만 (블록 번호 난수 × 큰 잡음)
            atS = nt.nodes.new('ShaderNodeAttribute'); atS.attribute_type = 'GEOMETRY'; atS.attribute_name = 'piece'
            psel = _mul(nt, _mul(nt, _mul(nt, atS.outputs['Fac'], 5.17), 0.29, 'ADD'), 0.0, 'FRACT')
            psel = _maprange(nt, psel, 1.0 - streaks_cover - 0.04, 1.0 - streaks_cover + 0.04)
            sth = 0.5 - (streaks_cover - 0.5) * 0.3
            nsel = _maprange(nt, _noise(nt, Pk, streaks_cover_scale, 2, 0.5), sth - 0.05, sth + 0.05, 0.25, 1.0)
            sm = _mul(nt, sm, _mul(nt, psel, nsel))
        col = _mix(nt, 'MIX', _mul(nt, sm, streaks * 0.55), col, W(lerp(dark, shadow, 0.3)))

    # 4b. (v3b) 줄눈 바로 아래 흙물·그을음: 블록 꼭대기(ptop=0)에서 grime_h 만큼 세로 줄무늬로 흘러내린 어두운 띠 (옆면만)
    if grime > 0 and not cells:
        gh = grime_h if grime_h is not None else 0.12 * k
        atT = nt.nodes.new('ShaderNodeAttribute'); atT.attribute_type = 'GEOMETRY'; atT.attribute_name = 'ptop'
        mp4 = nt.nodes.new('ShaderNodeMapping'); mp4.inputs['Scale'].default_value = (22 / k, 22 / k, 1.5 / k)
        nt.links.new(P, mp4.inputs['Vector'])
        drip = _maprange(nt, _noise(nt, mp4.outputs['Vector'], 2.5, 3, 0.5), 0.3, 0.7, 0.35, 1.6)    # 줄마다 흘러내린 길이가 다르다
        band = _maprange(nt, _mul(nt, atT.outputs['Fac'], drip, 'DIVIDE'), gh, 0.0)
        side = _maprange(nt, sN.outputs['Z'], 0.75, 0.35)
        gm = _mul(nt, _mul(nt, band, side), grime)
        col = _mix(nt, 'MULTIPLY', gm, col, W(grime_color if grime_color is not None else lerp(shadow, (0.0, 0.0, 0.0), 0.35)))

    # 4c. (v3c) 빗물 때: 꼭대기에서 흘러내린 세로 줄 (줄마다 길이가 다르고 아래로 갈수록 옅다), 옆면만
    if rain > 0:
        rh = rain_h if rain_h is not None else 0.5 * h
        mpr = nt.nodes.new('ShaderNodeMapping'); mpr.inputs['Scale'].default_value = (26 / k, 26 / k, 0.9 / k)
        nt.links.new(P, mpr.inputs['Vector'])
        rlen = _maprange(nt, _noise(nt, mpr.outputs['Vector'], 1.6, 2, 0.5), 0.3, 0.7, 0.25, 1.15)    # 줄마다 흘러내린 길이
        below = _mul(nt, _mul(nt, h, sP.outputs['Z'], 'SUBTRACT'), rlen, 'DIVIDE')                # 꼭대기에서 아래로 (m / 길이)
        rband = _maprange(nt, below, rh, rh * 0.25)          # 꼭대기 아래 1/4 은 고르게 진하고 그 아래로 옅어진다
        mpr2 = nt.nodes.new('ShaderNodeMapping'); mpr2.inputs['Scale'].default_value = (14 / k, 14 / k, 0.8 / k)
        nt.links.new(P, mpr2.inputs['Vector'])
        rstr = _maprange(nt, _noise(nt, mpr2.outputs['Vector'], 2.0, 3, 0.5), 0.47, 0.56, 0.12, 1.0)  # 3~5 cm 진한 줄 + 옅은 바탕
        # (줄이 1 cm 로 잘면 가까이서 나뭇결처럼 읽혔다)
        rside = _maprange(nt, sN.outputs['Z'], 0.75, 0.35)
        rm = _mul(nt, _mul(nt, _mul(nt, rband, rstr), rside), rain)
        col = _mix(nt, 'MULTIPLY', rm, col, W(rain_color))
    if splash > 0:   # (v3c) 받침·땅과 만나는 곳 위로 튄 흙물 (그 아래는 그대로)
        swob = _mul(nt, _mul(nt, _noise(nt, Pk, 7.0, 3), 0.5, 'SUBTRACT'), splash_h * 0.8)
        sz = _mul(nt, _mul(nt, sP.outputs['Z'], splash_z, 'SUBTRACT'), swob, 'ADD')
        sm = _mul(nt, _maprange(nt, sz, splash_h, 0.0), _maprange(nt, sP.outputs['Z'], splash_z - 0.012, splash_z + 0.004))
        sm = _mul(nt, sm, _ramp_n(nt, _noise(nt, Pk, 16, 3), [(0.35, (0.5, 0.5, 0.5)), (0.65, (1, 1, 1))]))
        col = _mix(nt, 'MIX', _mul(nt, sm, splash), col, W((0.05, 0.043, 0.05)))

    # 5. 그늘: 넓은 AO(보라) + 좁은 AO(틈·금은 또렷하게 깊은 보라)
    aoB = _ao(nt, ao, 16)
    col = _mix(nt, 'MULTIPLY', cavity * 0.85, col, _ramp_n(nt, aoB, [(0.2, lerp(shadow, (1, 1, 1), 0.25)), (0.95, (1, 1, 1))]))
    aoS = _ao(nt, ao * 0.1, 16)          # v3b: 10 → 16 (틈 입술의 소금·후추 점)
    cs_ = cavity if cavity_s is None else cavity_s
    col = _mix(nt, 'MULTIPLY', cs_ * 0.85, col, _ramp_n(nt, aoS, [(0.35, lerp(shadow, (0, 0, 0), 0.15)), (0.9, (1, 1, 1))]))
    if hcav > 0:     # (k6) 조각 층이 판 깊이로 금·골을 어둡게 (표본 잡음 없음)
        atH = nt.nodes.new('ShaderNodeAttribute'); atH.attribute_type = 'GEOMETRY'; atH.attribute_name = hcav_attr
        hm = _maprange(nt, atH.outputs['Fac'], -0.15 * hcav_d, -hcav_d)
        hc = hcav_color if hcav_color is not None else lerp(dark, (0.0, 0.0, 0.0), 0.35)
        col = _mix(nt, 'MIX', _mul(nt, hm, hcav), col, W(hc))

    # 6. 닳은 모서리: 베벨 법선과 실제 법선의 차이(모서리) × 좁은 AO 가 밝은 곳(볼록) — 폭이 고르고 또렷한 선
    if edge > 0 and edge_mode == 'attr':
        atE = nt.nodes.new('ShaderNodeAttribute'); atE.attribute_type = 'GEOMETRY'; atE.attribute_name = 'edist'
        wob = _maprange(nt, _noise(nt, Pk, 2.2, 2, 0.5), 0.3, 0.7, 0.4, 1.3)      # 닳은 폭이 길게 변한다
        e1 = _maprange(nt, _mul(nt, atE.outputs['Fac'], wob, 'DIVIDE'), edge_w, edge_w * 0.2)
        # 군데군데 끊긴다 (온 모서리가 같은 굵기로 빛나면 외곽선을 그린 장난감 같다)
        conv = _maprange(nt, _noise(nt, Pk, 1.6, 2, 0.5), 0.38, 0.52)
    elif edge > 0:
        bv = nt.nodes.new('ShaderNodeBevel'); bv.samples = 8; bv.inputs['Radius'].default_value = edge_w
        dv = _vmath(nt, 'DOT_PRODUCT', bv.outputs['Normal'], geo.outputs['Normal'])
        e1 = _maprange(nt, dv, 0.975, 0.9)          # 또렷한 모서리만 (끌 자국 능선·잔 굴곡에는 반응하지 않게)
        aoE = _ao(nt, edge_w * 3.0, 6)
        conv = _maprange(nt, aoE, 0.72, 0.92)
    if edge > 0:
        # 닳은 정도가 길게 이어지며 변한다 (v3: 잡음 9 → 점선·바느질 자국처럼 끊겨 보였다)
        brk = _ramp_n(nt, _noise(nt, Pk, 3.5, 2, 0.5), [(0.3, (0.45, 0.45, 0.45)), (0.6, (1, 1, 1))])
        em = _mul(nt, _mul(nt, _mul(nt, e1, conv), brk), edge)
        if edge_break > 0:   # (k6) 통째로 끊긴 구간 (끊김 없는 흰 외곽선 = 선 그은 스티커)
            eth = 0.5 + (edge_break - 0.5) * 0.3
            em = _mul(nt, em, _maprange(nt, _noise(nt, Pk, edge_break_scale, 2, 0.5), eth - 0.025, eth + 0.025))
        col = _mix(nt, 'MIX', em, col, W(tuple(min(1.0, c * edge_gain) for c in edgec)))

    # 7. 이끼: 위를 향한 면에 가장자리가 또렷한 덩어리 + 위쪽 틈에 고인 것
    if moss > 0:
        up = _maprange(nt, sN.outputs['Z'], 0.42, 0.82)
        patch = _ramp_n(nt, _noise(nt, Pk, moss_patch, 6, 0.6), [(0.47, (0, 0, 0)), (0.53, (1, 1, 1))])
        crev = _maprange(nt, aoS, 0.7, 0.4)
        upsoft = _maprange(nt, sN.outputs['Z'], -0.1, 0.5)
        where = _mul(nt, _mul(nt, up, patch), _mul(nt, _mul(nt, crev, upsoft), 0.7), 'MAXIMUM')
        mc = _ramp_n(nt, _noise(nt, Pk, 16, 4), [(0.3, tuple(c * 0.45 for c in moss_color)), (0.72, tuple(min(1, c * 1.3) for c in moss_color))])
        mc = _mix(nt, 'MIX', _mul(nt, nzf, 0.3), mc, W(tuple(min(1, c * 1.6) for c in moss_color)))
        col = _mix(nt, 'MIX', _mul(nt, where, moss), col, mc)
    if moss_low > 0:
        mh = moss_low_h if moss_low_h is not None else 0.3 * h
        wob = _mul(nt, _mul(nt, _noise(nt, Pk, 3.5, 4), 0.5, 'SUBTRACT'), mh * 0.9)
        zz = _mul(nt, sP.outputs['Z'], wob, 'ADD')
        lowm = _maprange(nt, zz, mh, mh * 0.4)
        patch2 = _ramp_n(nt, _noise(nt, Pk, 5.0, 6, 0.6), [(0.46, (0, 0, 0)), (0.53, (1, 1, 1))])
        mc2 = _ramp_n(nt, _noise(nt, Pk, 24, 5), [(0.3, tuple(c * 0.4 for c in moss_color)), (0.72, tuple(min(1, c * 1.2) for c in moss_color))])
        col = _mix(nt, 'MIX', _mul(nt, _mul(nt, lowm, patch2), moss_low), col, mc2)
    if lichen > 0:   # (v3b) 지의류: 작은 덩어리 무늬 × 또렷한 문턱 (솜뭉치처럼 번지지 않게)
        lz = _maprange(nt, sN.outputs['Z'], -0.2, 0.4)
        lsp = _maprange(nt, _noise(nt, Pk, lichen_scale, 3, 0.6), 0.6, 0.63)
        lcl = _maprange(nt, _noise(nt, Pk, 1.3, 2, 0.5), 0.4, 0.6)        # 몰려 있는 곳과 빈 곳
        col = _mix(nt, 'MIX', _mul(nt, _mul(nt, _mul(nt, lsp, lcl), lz), lichen), col, W(lichen_color))
    # 8. 땅에 닿는 아래쪽 흙물
    if dirt > 0:
        dm = _mul(nt, _maprange(nt, sP.outputs['Z'], dirt_h, 0.0),
                  _ramp_n(nt, _noise(nt, Pk, 5, 3), [(0.3, (0.55, 0.55, 0.55)), (0.7, (1, 1, 1))]))
        col = _mix(nt, 'MIX', _mul(nt, dm, dirt), col, W((0.035, 0.03, 0.045)))
    # 10. (v3b) 대비·밝기: pivot 밝기는 그대로 두고 밝은 곳은 더 밝게, 어두운 곳은 더 어둡게 (col^(1+c) × pivot^-c) → × gain
    if contrast or gain != 1.0:
        if contrast:
            gm_ = nt.nodes.new('ShaderNodeGamma'); gm_.inputs['Gamma'].default_value = 1.0 + contrast
            nt.links.new(col, gm_.inputs['Color'])
            col = gm_.outputs['Color']
        col = _vscale(nt, col, gain * pivot ** (-contrast))
    nt.links.new(col, bsdf.inputs['Base Color'])

    # 9. 노멀: 끌 자국 결(칸마다 방향이 다른 가는 평행 줄) + 잔 결
    hgt = None
    if tooling > 0:
        vt = nt.nodes.new('ShaderNodeTexVoronoi'); vt.inputs['Scale'].default_value = 7.0 / k
        nt.links.new(P, vt.inputs['Vector'])
        dirv = _vmath(nt, 'NORMALIZE', _vmath(nt, 'SUBTRACT', vt.outputs['Color'], (0.5, 0.5, 0.5)))
        wn = nt.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 60.0 / k
        nt.links.new(P, wn.inputs['Vector'])
        ph = _mul(nt, _vmath(nt, 'DOT_PRODUCT', P, dirv), 2 * math.pi / (0.008 * k))
        ph = _mul(nt, ph, _mul(nt, _mul(nt, wn.outputs['Fac'], 0.5, 'SUBTRACT'), 6.0), 'ADD')     # 줄이 곧지 않게 흔든다
        stripe = _mul(nt, ph, 0.0, 'SINE')
        cm = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(vt.outputs['Color'], cm.inputs[0])
        on = _maprange(nt, cm.outputs['Z'], 0.55, 0.62)
        hgt = _mul(nt, _mul(nt, stripe, on), tooling * 0.35)
    if grain > 0:
        gr = _mul(nt, _mul(nt, _noise(nt, Pk, 140, 3), 0.5, 'SUBTRACT'), grain)
        hgt = gr if hgt is None else _mul(nt, hgt, gr, 'ADD')
    nrm_out = None
    if hgt is not None and bump > 0:
        b = nt.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = bump
        b.inputs['Distance'].default_value = 0.0015 * k
        nt.links.new(hgt, b.inputs['Height'])
        nrm_out = b.outputs['Normal']
    if pocks > 0:
        # (k6) 정 자국: 칸마다 얕은 오목 면 (가운데가 깊고 칸 경계가 능선) — 넓은 평면의 노멀에 잔 결
        vp = nt.nodes.new('ShaderNodeTexVoronoi'); vp.feature = 'F1'; vp.inputs['Scale'].default_value = pock_scale
        vp.inputs['Randomness'].default_value = 0.9
        nt.links.new(Pk, vp.inputs['Vector'])
        cup = _mul(nt, _mul(nt, vp.outputs['Distance'], vp.outputs['Distance']), 2.2)         # 0(가운데) → 1(경계 근처)
        pk_cov = _maprange(nt, _noise(nt, Pk, 2.0, 2, 0.5), 0.36, 0.5, 0.35, 1.0)            # 덜 친 곳·많이 친 곳
        b2 = nt.nodes.new('ShaderNodeBump')
        b2.inputs['Strength'].default_value = min(1.0, pocks)
        b2.inputs['Distance'].default_value = pock_depth
        nt.links.new(_mul(nt, cup, pk_cov), b2.inputs['Height'])
        if nrm_out is not None:
            nt.links.new(nrm_out, b2.inputs['Normal'])
        nrm_out = b2.outputs['Normal']
    if nrm_out is not None:
        nt.links.new(nrm_out, bsdf.inputs['Normal'])
    return m

def finish3(name, highs, low_parts, extras=(), size='auto', cage=0.006, cage_reach=0.2, hard=None, lod1=0.35, lod2=None,
            uv_angle=66, samples=8, uv_margin=0.003, uv='smart', uv_weight=None, lod_rule=True, bake_groups=None, probe=None,
            split_cage=True, despeck=True, flat_hard=None, despeck_n=None, flat_smooth=0, blob_fix=None, far_extras=None,
            backface_fix=None, save_view=None):
    """v3 마무리: 굽기 우리(cage) + UV 다시 배치(pack) + 여백 없이 굽고 빈 곳을 둘레 색으로 메우기(자홍·검정 테두리 없음).
    size: 'auto' = 가장 긴 변 1.5 m 미만 1024, 그 밖 2048 (저장소 용량 규칙, 4096 금지)
    cage: 우리 여유(m), hard: 단단한 모서리 각도(도, 석물 55 안팎·각진 바위 35~40 / 나무 None)
    samples: 굽기 표본 (색은 AO·베벨 광선이 따로 있어 8 이면 충분) / uv_margin: 섬 사이 여백 (섬이 수백 개면 0.001)
    uv / uv_weight / lod_rule / split_cage: finish 설명 참고 (lod_rule 기본 켬: Main 1,000 삼각형 미만은 LOD1 에서 잎만 뺀다,
    split_cage 기본 켬: hard 가 있으면 단단한 모서리에서 쪼갠 우리로 굽는다) / flat_hard, despeck_n: (v3c) finish 설명 참고 (각진 바위 flat_hard 6, 나무 despeck_n 0.18)"""
    return finish(name, highs, low_parts, extras=extras, size=size, lod1=lod1, lod2=lod2, uv_angle=uv_angle,
                  cage=cage, cage_reach=cage_reach, hard=hard, pack=True, samples=samples, margin=0, uv_margin=uv_margin,
                  uv=uv, uv_weight=uv_weight, lod_rule=lod_rule, bake_groups=bake_groups, probe=probe, split_cage=split_cage,
                  despeck=despeck, flat_hard=flat_hard, despeck_n=despeck_n, flat_smooth=flat_smooth, blob_fix=blob_fix,
                  far_extras=far_extras, backface_fix=backface_fix, save_view=save_view)

# ═════════════════════════ k7b: 블록 석조 칠 (wall_ruin_a v3 레시피를 묶음 전체에) ═════════════════════════
# wall_ruin_a (v3b, 검토 두 번 통과) 의 paint3 값 그대로 + 검토의 남은 손질 둘:
#   줄눈 아래 때 파랑 보라 → 회갈색 (grime_color), 같은 세로 빗금이 모든 블록에 → 블록 일부·군데군데만 (streaks_cover).
#   이끼는 최종 알베도(대비·gain 뒤) 명도 0.2 이하·hue 90~115° (k6r 기준 13) 가 되게 짙은 올리브 색을 쓴다 (gain 을 곱해도 밝아지지 않게
#   처음부터 어둡게 — MOSS_OLIVE × gain 처럼 라임으로 뜨지 않는다).
BLOCK3_MOSS = (0.0113, 0.0246, 0.0065)
BLOCK3_GRIME = (0.17, 0.135, 0.105)
BLOCK3_MOSS_LATE = (0.018, 0.028, 0.0125)     # paint3 뒤에 얹는 덧칠(gain 을 받지 않음)용 이끼 색 — 최종 명도 0.2 안팎
BLOCK3_PAINT = dict(moss=0.95, moss_patch=2.6, moss_low=0.55, moss_low_h=0.7, dirt=0.55, dirt_h=0.4, streaks=0.7, edge=1.0,
                    edge_w=0.022, edge_gain=0.8, light=0.6, piece_var=0.55, piece_val=0.15, grime=0.85, grime_h=0.16, cavity=0.85, ao=0.45,
                    stains=0.5, lichen=0.3, lichen_color=(0.22, 0.225, 0.2), contrast=0.2, gain=1.6, hue_var=0.3, shadow=(0.15, 0.11, 0.25),
                    moss_color=BLOCK3_MOSS, grime_color=BLOCK3_GRIME, streaks_cover=0.35)
# wall_ruin_a 와 다른 값과 까닭 (k7b, wall_ruin_b KIT_FAST 시험 2번 + 정식 1회차 검토 렌더로 맞춤):
#   이끼가 짙어져(최종 명도 0.2) 게임 시점 밝기가 이전보다 11~14% 어두워져 gain 1.2 → 1.6, 흙물 dirt 0.75 → 0.55, 틈 그늘 cavity 1.0 → 0.85
#   (어두운 쪽만 올리고 p90 은 이전 +10% 안: 닳은 모서리 edge_gain 1.35 → 0.9 — gain 을 곱하면 흰 선이 되어 역광에서 뜬다)
#   이끼는 짙지만 초록으로 읽히게 (최종 sRGB 약 (0.11, 0.19, 0.07), hue 100° 안팎) 덩어리 크게(moss 0.85, moss_patch 2.6), moss_low 0.55
#   채도 이전 +10% 안이 되게 piece_var 1.0 → 0.55·hue_var 0.5 → 0.3·틈 그늘 덜 파랗게
#   지의류는 gain 을 곱하면 노란 흰 점(위장무늬)이 되어 0.4 → 0.3·색 (0.42, 0.45, 0.36) → (0.22, 0.225, 0.2)
#   (메인 세션, 2회차 검토 뒤) 위를 보는 면·윗단이 흰 서리처럼 떴다 (다리 윗돌·납골당 지붕·우물 테두리, 아치 p90 +16%):
#   paint3 의 light(위에서 비친 듯한 밝기, 기본 1.0)가 gain 1.6 과 겹친 탓 — 게임의 달빛이 윗면을 또 밝힌다.
#   light 1.0 → 0.6 (가운데 밝기는 그대로, 윗면은 어둡게·아랫단은 밝게), edge_gain 0.9 → 0.8, 이끼 0.85 → 0.95

def paint_block3(name, h, k=1.25, pal='stone', **kw):
    """(k7b) 블록 석조 칠: BLOCK3_PAINT 를 바탕으로 kw 만 바꿔 paint3 를 부른다. h: 물체 높이(m), k: 무늬 크기 배율.
    큰 건물은 moss_low_h·dirt_h·grime_h 를 키워 준다 (높이 수 m 짜리 벽에서 0.4 m 흙물은 띠 하나로 보인다)"""
    a = dict(BLOCK3_PAINT)
    a.update(kw)
    return paint3(name, pal, h=h, k=k, **a)

# ═════════════════════════ k6: 세월 덧칠·형태 검사 (62종 공통) ═════════════════════════
#   drip_attr()    정점마다 '위로 물체가 끝나는 곳까지 거리' → 'dtop' (빗물 때가 윗변·깨짐 바로 아래에서 시작하게)
#   weather3()     paint3 위에 얹는 세월: 위→아래 빗물 때, 아래→위 흙물·이끼(회갈색·올리브), 홈에 고인 때, 넓은 물때 얼룩
#   clean_solid()  굽기 전 형태 검사: 떨어진 조각, 두께 min_thick 미만 판·날·가시를 찾아 지운다
#   grain_steps()  결(서로 거의 직각인 균열 방향 셋) 에 맞춘 계단 깨짐 — 큰 평면 + 잔 계단의 2단 결

def drip_attr(o, name='dtop', cap=1.5):
    """(k6) 정점마다 바로 위(+Z)로 물체 표면이 끝나는 곳까지의 거리(m, cap 까지) → 정점 속성 name.
    weather3(rain) 가 빗물 때를 '그 자리 윗변·깨진 턱 바로 아래'에서 시작하게 쓴다 (둥근 윗변·깨진 어깨에서도 맞다).
    원본(carve 뒤)에서 부른다. 돌려주는 값: 정점 수"""
    from mathutils.bvhtree import BVHTree
    me = o.data
    mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    nm3 = mw.to_3x3().inverted().transposed()
    up = Vector((0, 0, 1))
    out = []
    for v in me.vertices:
        p = mw @ v.co
        n = (nm3 @ v.normal).normalized()
        hit = tree.ray_cast(p - n * 0.002, up, cap)
        out.append(min(cap, hit[3]) if hit[0] is not None else cap)
    if name in me.attributes:
        me.attributes.remove(me.attributes[name])
    me.attributes.new(name, 'FLOAT', 'POINT').data.foreach_set('value', out)
    return len(out)

def weather3(mat, h, k=1.0, z0=0.0, rain=0.0, rain_h=None, rain_color=(0.5, 0.47, 0.42), rain_cover=0.55, rain_attr='dtop',
             rain_w=11.0, mud=0.0, mud_h=0.25, mud_color=(0.15, 0.13, 0.1), moss=0.0, moss_h=None, moss_top=0.0,
             moss_color=(0.075, 0.085, 0.032), groove=0.0, groove_d=0.02, groove_color=(0.42, 0.37, 0.31),
             mottle=0.0, mottle_color=(0.2, 0.19, 0.16), mottle_scale=1.2):
    """(k6) 세월 덧칠 — paint3(…) 로 만든 재질의 마지막 색 위에 얹는다 (색은 최종 albedo 값, 선형).
    오래 버려진 것은 '원인과 방향이 있는' 무늬로 낡게 한다 (고르게 찍힌 반점은 위장무늬가 된다):
    rain: 위에서 아래로 흘러내린 빗물 때 (곱하기, 회갈색). drip_attr 의 'dtop' 이 있으면 그 자리 윗변·깨짐 바로 아래에서 시작하고
      없으면 높이 h 에서. 줄 폭·간격·길이가 들쭉날쭉하고 rain_cover 비율의 윗변에서만 흐른다 (모든 면에 같은 간격 = 커튼·나뭇결).
      rain_h: 흘러내린 길이(m, 기본 h/2), rain_w: 줄 무늬 주파수(클수록 가는 줄)
    mud: 땅(z0)에서 위로 튄 흙물 (mud_h 까지, 위 경계가 잡음으로 흔들림, MIX 회갈색)
    moss: 땅에서 기어오른 이끼 덩어리 (moss_h 까지, 기본 mud_h) / moss_top: 위를 향한 면의 이끼 덩어리 (올리브)
    groove: 홈(글자·금·줄눈)에 고인 때 (좁은 AO groove_d m, 곱하기) / mottle: 넓고 부드러운 회갈색 물때 얼룩 (고른 단색 판을 깬다)"""
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = bsdf.inputs['Base Color'].links[0].from_socket
    tc = nt.nodes.new('ShaderNodeTexCoord'); P = tc.outputs['Object']
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / k, 1 / k, 1 / k)
    nt.links.new(P, mp.inputs['Vector']); Pk = mp.outputs['Vector']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sN = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sN.inputs[0])
    sP = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sP.inputs[0])

    def colmap(sxy, sz):
        m_ = nt.nodes.new('ShaderNodeMapping'); m_.inputs['Scale'].default_value = (sxy / k, sxy / k, sz / k)
        nt.links.new(P, m_.inputs['Vector'])
        return m_.outputs['Vector']

    if mottle > 0:
        nm_ = _maprange(nt, _noise(nt, Pk, mottle_scale, 4, 0.6), 0.44, 0.62)
        col = _mix(nt, 'MIX', _mul(nt, nm_, mottle), col, W(mottle_color))
    if rain > 0:
        rh = rain_h if rain_h is not None else 0.5 * h
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = rain_attr
        # 속성이 없으면 Fac = 0 → 꼭대기 h 에서 내려온 거리로 (속성 값 + (h - z) × [속성이 없을 때])
        dt = at.outputs['Fac']
        if rain_attr is None:
            dt = _mul(nt, h, sP.outputs['Z'], 'SUBTRACT')
        rlen = _maprange(nt, _noise(nt, colmap(18.0, 0.5), 1.3, 2, 0.5), 0.3, 0.7, 0.3, 1.25)       # 줄마다 흘러내린 길이
        band = _maprange(nt, _mul(nt, dt, rlen, 'DIVIDE'), rh, rh * 0.1)
        cn = _noise(nt, colmap(rain_w, 0.35), 1.0, 3, 0.55)                                       # 세로 줄
        wthr = _maprange(nt, _noise(nt, colmap(2.6, 0.15), 1.0, 2, 0.5), 0.35, 0.65, 0.47, 0.63)   # 줄 폭이 들쭉날쭉 (넓은 곳·없는 곳)
        streak = _maprange(nt, _mul(nt, cn, wthr, 'SUBTRACT'), 0.0, 0.045)
        rth = 0.5 - (rain_cover - 0.5) * 0.3
        src = _maprange(nt, _noise(nt, colmap(2.2, 0.0), 1.0, 2, 0.5), rth - 0.04, rth + 0.04)    # 줄이 흐르는 윗변 구간
        rside = _maprange(nt, sN.outputs['Z'], 0.8, 0.4)
        rm = _mul(nt, _mul(nt, _mul(nt, band, _mul(nt, _mul(nt, streak, 0.8), 0.2, 'ADD')), src), rside)
        col = _mix(nt, 'MULTIPLY', _mul(nt, rm, rain), col, W(rain_color))
    if groove > 0:
        ga = _ao(nt, groove_d, 16)
        gm = _maprange(nt, ga, 0.9, 0.5)
        col = _mix(nt, 'MULTIPLY', _mul(nt, gm, groove), col, W(groove_color))
    zz = _mul(nt, sP.outputs['Z'], z0, 'SUBTRACT')
    if mud > 0:
        wob = _mul(nt, _mul(nt, _noise(nt, Pk, 4.0, 3), 0.5, 'SUBTRACT'), mud_h * 1.1)
        mm = _maprange(nt, _mul(nt, zz, wob, 'ADD'), mud_h, mud_h * 0.15)
        spl = _ramp_n(nt, _noise(nt, Pk, 18.0, 3), [(0.35, (0.45, 0.45, 0.45)), (0.62, (1, 1, 1))])
        col = _mix(nt, 'MIX', _mul(nt, _mul(nt, mm, spl), mud), col, W(mud_color))
    mc = _ramp_n(nt, _noise(nt, Pk, 30.0, 4), [(0.3, tuple(c * 0.55 for c in moss_color)), (0.75, tuple(min(1, c * 1.35) for c in moss_color))])
    if moss > 0:
        mh = moss_h if moss_h is not None else mud_h
        wob2 = _mul(nt, _mul(nt, _noise(nt, Pk, 3.0, 4), 0.5, 'SUBTRACT'), mh)
        lowm = _maprange(nt, _mul(nt, zz, wob2, 'ADD'), mh, mh * 0.3)
        patch = _maprange(nt, _noise(nt, Pk, 6.0, 6, 0.6), 0.49, 0.56)
        col = _mix(nt, 'MIX', _mul(nt, _mul(nt, lowm, patch), moss), col, mc)
    if moss_top > 0:
        upm = _maprange(nt, sN.outputs['Z'], 0.55, 0.85)
        patch2 = _maprange(nt, _noise(nt, Pk, 2.4, 6, 0.6), 0.47, 0.55)
        col = _mix(nt, 'MIX', _mul(nt, _mul(nt, upm, patch2), moss_top), col, mc)
    nt.links.new(col, bsdf.inputs['Base Color'])
    return mat

def _mesh_parts(bm):
    """bmesh 의 연결 성분: [(면 목록, 부피 m³), ...]"""
    seen = set()
    parts = []
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack = [f0]; seen.add(f0.index); fs = []
        while stack:
            f = stack.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index); stack.append(g)
        vol = 0.0
        for f in fs:
            vs = [v.co for v in f.verts]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
        parts.append((fs, abs(vol)))
    return parts

def _thin_samples(o, min_thick, step, plate_dot, rng):
    """표면 점마다 안쪽 두께와 반대쪽 면 법선 → 얇은 판·날 점 [(p, q)] , 얇은 넓이, 전체 넓이"""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    thin, a_thin, a_all = [], 0.0, 0.0
    for f in bm.faces:
        A = f.calc_area()
        if A <= 0:
            continue
        a_all += A
        ns = max(1, min(400, int(round(A / (step * step)))))
        a, b, c = [v.co for v in f.verts]
        n = f.normal
        for _ in range(ns):
            r1, r2 = rng.random(), rng.random()
            if r1 + r2 > 1:
                r1, r2 = 1 - r1, 1 - r2
            p = a + (b - a) * r1 + (c - a) * r2
            hit = tree.ray_cast(p - n * 1e-4, -n, min_thick)
            if hit[0] is not None and hit[3] < min_thick and n.dot(hit[1]) < plate_dot:
                thin.append((p.copy(), hit[0].copy()))
                a_thin += A / ns
    bm.free()
    return thin, a_thin, a_all

def clean_solid(o, min_thick=0.03, min_vol=0.002, rel_vol=0.01, step=0.02, plate_dot=-0.55, min_cluster=5, grow=0.02,
                passes=2, seed=0, label=None, max_span=0.7):
    """(k6) 굽기 전 형태 검사·정리 (바위·절벽·석물 공통, 불리언으로 깎은 깨끗한 형태에 — 저폴리 사본을 뜨기 전에 부른다).
    1) 떨어진 조각: 연결 성분마다 부피를 재어 min_vol(m³) 미만이거나 가장 큰 것의 rel_vol 비율 미만이면 지운다
       (불리언으로 깎다 몸통에서 떨어진 얇은 판·부스러기 — 실루엣에서 떠 보인다)
    2) 얇은 판·날·가시: 표면 점(step 간격)마다 안쪽으로 광선을 쏴 두께 t 와 반대쪽 면 법선을 잰다.
       t < min_thick 이고 두 면이 마주보면(법선 내적 < plate_dot = 사이각 57도 미만의 날) 얇은 곳. 보통 모서리(90도)는 걸리지 않는다.
       가까운 점끼리(step×2.5) 무리 짓고, min_cluster 점 이상인 무리마다 양쪽 면 점을 감싼 볼록 껍질을 grow 만큼 키워 잘라낸다
    3) 1) 을 다시 (잘라서 떨어진 것). passes 번 되풀이.
    max_span: 무리 점이 이보다 넓게 퍼져 있으면(가운데에서 max_span/2 넘게) 자르지 않는다 — 두 덩어리가 맞닿은 목처럼 넓은 곳을
      볼록 껍질로 자르면 덩어리 하나가 통째로 사라진다 (로그 skipped). 로그 vol: 정리 전·후 부피(m³)
    로그: CLEAN 이름 parts_removed n plates_cut n thin_before % thin_after % (얇은 넓이 / 겉넓이)
    돌려주는 값: dict"""
    from mathutils.kdtree import KDTree
    rng = random.Random(seed + 917)
    name = label or o.name
    info = {'parts_removed': 0, 'plates_cut': 0}

    def volume():
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        v = sum(x for _, x in _mesh_parts(bm)); bm.free()
        return v
    v0 = volume()

    def drop_parts():
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        bm.faces.ensure_lookup_table()
        parts = _mesh_parts(bm)
        vmax = max((v for _, v in parts), default=0.0)
        kill = []
        for fs, v in parts:
            if v < min_vol or v < rel_vol * vmax:
                kill += fs
        n = sum(1 for fs, v in parts if v < min_vol or v < rel_vol * vmax)
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.transform(o.matrix_world.inverted())
            bm.to_mesh(o.data); o.data.update()
        bm.free()
        return n

    info['parts_removed'] += drop_parts()
    first = None
    for it in range(passes):
        thin, at, aa = _thin_samples(o, min_thick, step, plate_dot, rng)
        if first is None:
            first = at / max(aa, 1e-9)
        if not thin:
            break
        kd = KDTree(len(thin))
        for i, (p, q) in enumerate(thin):
            kd.insert(p, i)
        kd.balance()
        lab = [-1] * len(thin)
        groups = []
        for i in range(len(thin)):
            if lab[i] >= 0:
                continue
            g = [i]; lab[i] = len(groups); st = [i]
            while st:
                j = st.pop()
                for (_, jj, _) in kd.find_range(thin[j][0], step * 2.5):
                    if lab[jj] < 0:
                        lab[jj] = lab[i]; g.append(jj); st.append(jj)
            groups.append(g)
        cutters = []
        for g in groups:
            if len(g) < min_cluster:
                continue
            pts = []
            for j in g:
                pts += [thin[j][0], thin[j][1]]
            c = sum(pts, Vector()) / len(pts)
            if max((p - c).length for p in pts) > max_span * 0.5:
                # 넓게 퍼진 무리: 얇은 한 장(날·판)이면 1.6 m 까지 자르고, 두툼하게 퍼진 것(맞닿은 두 덩어리의 목 등)은 건너뛴다
                import numpy as np
                A_ = np.array([tuple(p - c) for p in pts])
                w_, v_ = np.linalg.eigh(A_.T @ A_)
                th_ = float(np.ptp(A_ @ v_[:, 0]))
                if th_ > 2.5 * min_thick or max((p - c).length for p in pts) > 0.8:
                    info['skipped'] = info.get('skipped', 0) + 1
                    print("CLEANSKIP", name, "pts", len(g), "span %.2f" % (2 * max((p - c).length for p in pts)), "thick %.3f" % th_,
                          "at", tuple(round(x, 2) for x in c))
                    continue
            pts = [c + (p - c) * (1.0 + grow / max((p - c).length, 1e-4)) for p in pts]
            bm = bmesh.new()
            for p in pts:
                bm.verts.new(p)
            try:
                bmesh.ops.convex_hull(bm, input=bm.verts[:])
            except Exception:
                bm.free(); continue
            loose = [v for v in bm.verts if not v.link_faces]
            if loose:
                bmesh.ops.delete(bm, geom=loose, context='VERTS')
            if len(bm.faces) < 4:
                bm.free(); continue
            me = bpy.data.meshes.new("thincut"); bm.to_mesh(me); bm.free()
            co = bpy.data.objects.new("thincut", me); link(co)
            cutters.append(co)
        if not cutters:
            break
        cut(o, cutters)
        info['plates_cut'] += len(cutters)
        info['parts_removed'] += drop_parts()
    thin, at, aa = _thin_samples(o, min_thick, step, plate_dot, rng)
    info['thin_before'] = round((first or 0.0) * 100, 3)
    info['thin_after'] = round(at / max(aa, 1e-9) * 100, 3)
    info['thin_left_pts'] = len(thin)
    info['vol'] = (round(v0, 4), round(volume(), 4))
    print("CLEAN", name, "parts_removed", info['parts_removed'], "plates_cut", info['plates_cut'], "skipped", info.get('skipped', 0),
          "thin_before %.3f%%" % info['thin_before'], "thin_after %.3f%%" % info['thin_after'], "pts", len(thin),
          "vol %.3f -> %.3f m3" % info['vol'])
    return info

def grain_steps(o, rng, n, joints, size=(0.15, 0.35), depth=(0.03, 0.06), wall=60.0, zmin=-1e9, sharp_deg=28.0,
                min_dot=0.45, margin=None, tilt=4.0, spacing=None, where=None):
    """(k6) 결에 맞춘 계단 깨짐: 날카로운 모서리 위 점마다, 균열 방향 joints(서로 거의 직각인 방향 2~3 개, ± 둘 다 본다) 가운데
    그 자리 바깥 방향과 가장 가까운 것을 골라, 바닥이 그 결에 평행한 평면 턱(kit 의 spall 과 같은 각뿔대, 벽 wall 도)을 깎는다.
    모든 턱이 같은 몇 방향으로 나란해 '정으로 깬 돌의 결'로 읽힌다 (방향이 제각각인 chip 은 부스러기처럼 보인다).
    2단 결: 큰 계단(size 0.4~0.8 m, depth 0.06~0.12)은 저폴리를 뜨기 전에, 잔 계단(0.1~0.25 m, 0.02~0.045)은 뒤에 (노멀맵으로).
    min_dot: 바깥 방향과 결 방향의 내적이 이보다 작으면 건너뛴다 (옆으로 파고든 처마·굴이 생기지 않게)
    spacing: 턱 가운데끼리 최소 거리 (기본 size 최대값). 커터가 겹치면 사이에 얇은 판·부스러기가 남는다
    where: f(점, 바깥 방향) → 참이면 깎는다 (깊은 틈 안쪽처럼 잘게 깨면 유리 조각처럼 보이는 곳을 뺀다)"""
    spacing = spacing if spacing is not None else size[1]
    js = []
    for j in joints:
        j = Vector(j).normalized()
        js += [j, -j]
    cs = []
    used = []
    for p, out in edge_points(o, n * 6, rng, sharp_deg, zmin):
        if len(cs) >= n:
            break
        gg = max(js, key=lambda j: j.dot(out))
        if gg.dot(out) < min_dot or any((p - u).length < spacing for u in used):
            continue
        if where is not None and not where(p, out):
            continue
        used.append(p.copy())
        sz = rng.uniform(*size)
        d = rng.uniform(*depth)
        lat = out - gg * out.dot(gg)
        c = p - (lat.normalized() * sz * 0.2 if lat.length > 1e-4 else Vector())
        mg = margin if margin is not None else sz * 1.2
        cs.append(_grain_cutter(c, gg, (sz, sz * rng.uniform(0.55, 0.9)), d, rng, wall, tilt, mg))
    if cs:
        cut(o, cs)
    return len(cs)

def _grain_cutter(p, n, size, depth, rng, wall, tilt, margin, sides=7):
    """평평한 바닥(n 에 수직, p 아래 depth) + wall 도 벽의 각뿔대 커터 (위로 margin)"""
    n = Vector(n).normalized()
    q = n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z')
    angs = sorted(rng.uniform(0, 6.283) for _ in range(sides))
    top = [Vector((math.cos(a) * size[0] * rng.uniform(0.7, 1.0), math.sin(a) * size[1] * rng.uniform(0.7, 1.0), 0.0)) for a in angs]
    cen = sum(top, Vector()) / len(top)
    rmin = max(min((v - cen).length for v in top), 1e-4)
    t = 1.0 / math.tan(math.radians(wall))
    s_top = 1.0 + (depth + margin) * t / rmin
    ta, tb = math.radians(rng.uniform(-tilt, tilt)), math.radians(rng.uniform(-tilt, tilt))
    vs = []
    for v in top:
        vs.append(Vector((v.x, v.y, -depth + math.tan(ta) * v.x + math.tan(tb) * v.y)))
    for v in top:
        u = cen + (v - cen) * s_top
        vs.append(Vector((u.x, u.y, margin)))
    m = len(top)
    faces = [tuple(range(m - 1, -1, -1)), tuple(range(m, 2 * m))]
    for i in range(m):
        j = (i + 1) % m
        faces.append((i, j, m + j, m + i))
    M = Matrix.Translation(Vector(p)) @ q
    return mesh_from("gstep", [M @ v for v in vs], faces)

# ═════════════════════════ k7a: 묘비·석물 칠 (grave_slab_a k7a 레시피를 B 묶음 전체에) ═════════════════════════
# k6 묘비의 남은 결함 (k6r): 채도 0.12 로 회색이라 보라 월드 조명 아래 이웃 이전 묘비보다 희고 깨끗해 보였다, 이끼가 라임(명도 0.4),
#   뒷면 노멀의 점 구멍 격자·거북등 판 선(carve 의 pits·chisel 층), 뒷면에 빗물 때 없음.
# 고친 것: 색조 얼룩(hue_var)·그늘색을 paint3 기본(청색 ↔ 보랏빛)으로 되돌려 채도 0.17~0.21·파랑 치우침 0.04~0.07,
#   금·홈은 조각 깊이(hcav)로 짙게, 이끼는 최종 알베도(대비·gain 뒤)가 GRAVE3_MOSS 가 되게 paint3 이끼 색을 거꾸로 셈한다
#   (sRGB 명도 0.17, hue 95~105°), 물때 얼룩은 회갈색 MIX 대신 덜 탁한 회청색으로 (채도를 깎지 않게).
# 주의: weather3 의 얼룩·흙물·이끼는 MIX (고정 색)라 gain 을 올려도 거의 밝아지지 않는다 (k7a A1: gain +19% → 평균 +4%).
#   밝기는 덧칠의 넓이·세기로 맞춘다.
GRAVE3_MOSS = (0.015, 0.028, 0.009)      # 최종 albedo(선형) 이끼 색: sRGB ≈ (0.13, 0.18, 0.09) — 명도 0.17, hue 95° (돌색과 섞인 가장자리가 0.2·110° 안)
GRAVE3_PAL = PAL['stone']
# k7a A2 (2026-11-29, 미리보기 25회로 맞춤): A1 은 얼룩·물때가 모두 청색 (0.085,0.085,0.13)·(0.3,0.3,0.42) 이라 파랑 치우침 0.078,
#   넓은 면이 한 톤의 옅은 라벤더라 '새로 다듬은 판', 받침이 짙은 이끼로 덮여 뒤 그늘 p90 −20%, gain 2.8 로 밝은 화소 0.31%.
#   → 얼룩은 연보라·회갈 (채도는 지키고 파랑만 덜기), 짙은 얼룩을 넓게 (무늬 4.5 + 2.2 두 겹), 빗물 때 회갈 0.45,
#   대비 0.05 (어두운 곳을 들어 평균을 맞추고 밝은 쪽은 덜 올린다), 아래 어둡게(light)·흙물(dirt) 덜, 위·틈 이끼 1.0,
#   글자 없는 뒷면은 GRAVE3_BACK 얼룩으로 따로 낡게 (앞면 밝기는 그대로)
GRAVE3_PAINT = dict(moss=1.0, moss_patch=1.3, moss_low=0.0, dirt=0.3, dirt_h=0.15, tooling=0.4, streaks=0.0, stains=0.9,
                    lichen=0.0, edge=0.5, edge_w=0.008, edge_gain=0.42, edge_mode='attr', edge_break=0.45, edge_break_scale=3.0,
                    piece_val=0.06, cavity=0.9, contrast=0.05, pivot=0.2, gain=2.5, light=0.55, hue_var=0.5,
                    hcav=0.85, hcav_d=0.003)
GRAVE3_WEATHER = dict(rain=1.0, rain_h=0.65, rain_color=(0.45, 0.4, 0.37), rain_cover=0.8, rain_w=6.0,
                      mud=0.55, mud_h=0.4, mud_color=(0.14, 0.115, 0.09), moss=1.0, moss_h=0.45, moss_top=0.5, moss_color=GRAVE3_MOSS,
                      groove=1.0, groove_d=0.03, groove_color=(0.22, 0.2, 0.2),
                      mottle=0.5, mottle_color=(0.08, 0.07, 0.085), mottle_scale=2.2)
# 덧칠 얼룩 (paint_grave3 가 weather3 앞에 얹는다): 짙은 얼룩 / 밝은 물때 얼룩, 무늬 크기, 무늬를 옮긴 둘째 빗물 세기
GRAVE3_MOTTLE = dict(dark=0.4, dark_color=(0.065, 0.058, 0.07), dark_scale=4.5, light=0.1, light_color=(0.28, 0.24, 0.3),
                     light_scale=2.6, back_rain=0.8)

# (k7a A2) 뒷면만 더 낡게 (face_mottle): 0 이면 끔
#   (판 묘비는 앞면이 -Y, 뒷면이 +Y. 사방이 보이는 오벨리스크·석관·제단은 back=dict(amount=0) 으로 끈다)
GRAVE3_BACK = dict(amount=0.9, face=(0, 1, 0), color=(0.045, 0.04, 0.05), scale=3.0, band=(0.4, 0.62))

def moss_inverse(final, contrast, gain, pivot):
    """(k7a) paint3 의 대비·gain 을 거친 뒤 final(선형)이 되는 paint3 이끼 색 (final = c^(1+contrast) × gain × pivot^-contrast)"""
    f = gain * pivot ** (-contrast)
    return tuple((max(c, 1e-5) / f) ** (1.0 / (1.0 + contrast)) for c in final)

def face_mottle(mat, face=(0, 1, 0), amount=0.5, color=(0.05, 0.045, 0.055), scale=3.0, k=1.0, lo=0.3, hi=0.7, band=(0.44, 0.62)):
    """(k7a A2) 한 방향 면(법선·face 가 lo→hi)에만 얹는 짙은 얼룩 (MIX, 최종 albedo 선형 색). 뒷면처럼 글자·빗물이 적어
    새로 다듬은 판처럼 깨끗하게 남는 면을 낡게 한다 (앞면 밝기는 그대로). band: 잡음 → 덮임 범위 (넓을수록 흐린 경계)"""
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = bsdf.inputs['Base Color'].links[0].from_socket
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / k, 1 / k, 1 / k)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    dt = nt.nodes.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'
    nt.links.new(geo.outputs['Normal'], dt.inputs[0]); dt.inputs[1].default_value = Vector(face).normalized()
    fm = _maprange(nt, dt.outputs['Value'], lo, hi)
    nm_ = _maprange(nt, _noise(nt, mp.outputs['Vector'], scale, 4, 0.6), band[0], band[1])
    col = _mix(nt, 'MIX', _mul(nt, _mul(nt, fm, nm_), amount), col, W(color))
    nt.links.new(col, bsdf.inputs['Base Color'])
    return mat

def paint_grave3(name, h, k=1.0, pal=None, weather=None, mottle=None, moss_final=None, gain_k=1.0, back=None, top=None, **kw):
    """(k7a) 묘비·석물 칠: GRAVE3_PAINT 로 paint3 → GRAVE3_MOTTLE 얼룩 둘 → GRAVE3_WEATHER 로 weather3 → 무늬를 옮긴 빗물 한 번 더.
    h: 물체 높이(m), k: 무늬 크기 배율, pal: 색 묶음 (기본 GRAVE3_PAL), weather: weather3 값 바꾸기 (rain_h 는 h 에 곱하는 비율),
    mottle: GRAVE3_MOTTLE 값 바꾸기 (넓은 면이 고른 한 톤이면 새로 다듬은 돌로 읽힌다. back_rain: 첫 빗물의 '흐르는 윗변' 잡음이
    판 앞뒤에서 거의 같아 한쪽 면이 비는 것을 막는다), moss_final: paint3 이끼의 최종 색 (선형, 기본 GRAVE3_MOSS),
    gain_k: GRAVE3_PAINT gain 배율 (이전 판이 옅은 돌·어두운 돌이던 소품을 이전 밝기에 맞춘다)
    back: (k7a A2) face_mottle 값 (dict, GRAVE3_BACK 에 덮어씀) — 뒷면 같은 한 방향 면만 더 낡게. amount 0 이면 끔
    top: (kfix, 선택) 둘째 face_mottle 값 (dict, 기본 face=(0,0,1)) — 위를 보는 면(둥근 윗변·어깨·받침 윗면)을 짙은 얼룩으로 눌러
      달빛 아래 흰 서리·흰 윗변(lum>0.7, H9·Q5·B3 p90)을 막는다. 이끼·흙물 앞에 얹는다. None 이면 예전과 같다
    원본은 carve(…, store='hgt') + drip_attr 를 거친 것이어야 한다 (hcav·dtop)"""
    a = dict(GRAVE3_PAINT)
    a['gain'] = a['gain'] * gain_k
    a.update(kw)
    if 'moss_color' not in kw:
        a['moss_color'] = moss_inverse(moss_final or GRAVE3_MOSS, a['contrast'], a['gain'], a['pivot'])
    m = paint3(name, pal or GRAVE3_PAL, h=h, k=k, **a)
    mt = dict(GRAVE3_MOTTLE)
    if mottle:
        mt.update(mottle)
    # 얼룩을 먼저 (뒤에 얹으면 이끼·흙물을 덮어 이끼가 회청색으로 섞인다)
    if mt['dark'] > 0:
        weather3(m, h, k=k, mottle=mt['dark'], mottle_color=mt['dark_color'], mottle_scale=mt['dark_scale'])
    if mt['light'] > 0:
        weather3(m, h, k=k, mottle=mt['light'], mottle_color=mt['light_color'], mottle_scale=mt['light_scale'])
    w = dict(GRAVE3_WEATHER)
    if weather:
        w.update(weather)
    w['rain_h'] = w.get('rain_h', 0.65) * h
    bk = dict(GRAVE3_BACK)
    if back:
        bk.update(back)
    if bk.get('amount', 0) > 0:          # 뒷면 얼룩은 이끼·흙물 앞에 (이끼를 덮지 않게)
        face_mottle(m, k=k, **bk)
    if top:                              # (kfix) 위를 보는 면 얼룩도 이끼·흙물 앞에
        tp = dict(face=(0, 0, 1))
        tp.update(top)
        face_mottle(m, k=k, **tp)
    weather3(m, h, k=k, **w)
    if mt['back_rain'] > 0:
        weather3(m, h, k=k * 0.77, rain=mt['back_rain'], rain_h=w['rain_h'] * 0.8, rain_color=w['rain_color'], rain_cover=0.55,
                 rain_w=w.get('rain_w', 8.0) * 1.2)
    return m

def GRAVE3(k=1.0, face=(0, 1, 0), cracks=0.12, back=1.0):
    """(k7a) 묘비·석물 조각 층 (coarse, fine) — grave_slab_a k7a 와 같은 층. 새긴 앞면은 다듬어 매끈하게 두고(결은 칠의 tooling),
    face 쪽(뒷면)에만 칸 없는 잡음 굴곡(쪼아 다듬은 면)·잔 알갱이·드문 긴 금. 모든 면에 드문 금(cracks 비율, 조각 깊이 → hcav 로 짙게).
    chisel·pits(보로노이 칸) 층은 쓰지 않는다 — 뒷면 달빛에서 거북등 판·리벳 박은 철판으로 읽혔다 (k6r).
    face=None: 사방이 다 보이는 것(오벨리스크·석관)은 모든 면에 반 세기로. k: 크기 배율, back: 뒷면 굴곡 세기"""
    coarse = [{'t': 'lumps', 'scale': 0.7 / k, 'amp': 0.0009 * k}]
    bk = {'face': tuple(face), 'face_lo': 0.3, 'face_hi': 0.7} if face else {}
    s = back if face else 0.5 * back
    fine = [dict(bk, t='lumps', scale=9.0 / k, amp=0.0022 * k * s, detail=2.0),
            dict(bk, t='lumps', scale=24.0 / k, amp=0.0009 * k * s, detail=2.0),
            dict(bk, t='grain', scale=70.0 / k, amp=0.0005 * k * s),
            dict(bk, t='cracks', scale=2.4 / k, width=0.02, depth=0.004 * k, warp=0.08, cover=0.22 if face else 0.1, cover_scale=0.9 / k),
            {'t': 'cracks', 'scale': 2.2 / k, 'width': 0.02, 'depth': 0.004 * k, 'warp': 0.08, 'cover': cracks, 'cover_scale': 0.8 / k}]
    return coarse, fine

def grave_uv_weight(z_plinth=0.15, front=(0, -1, 0)):
    """(k7a) 묘비 UV 섬 크기 가중: 새긴 앞면 1.0, 받침(z_plinth 아래) 0.7, 뒷면 0.65, 옆·윗면 0.8"""
    fv = Vector(front).normalized()

    def weight(c, n):
        d = n.dot(fv)
        if d > 0.7 and c.z > z_plinth:
            return 1.0
        if c.z < z_plinth:
            return 0.7
        return 0.65 if d < -0.7 else 0.8
    return weight

# ═════════════════════════ k8: 바위·고목 3회차 (새 함수만, 기존 함수의 기본 동작은 그대로) ═════════════════════════
# k6r 지적: 바위 노멀의 보로노이 정 자국(pocks) 벌집 칸, 고정 방향 veins 줄무늬(칠만 된 금), 고목 껍질이 3 m 에서 이전보다 흐림,
#   고목 뿌리 '얼굴'(뒤집힌 노멀 덩어리 = 굽기 광선이 원본 속에서 출발해 뒷면을 맞음).
# 고친 방법: 면(법선)마다 방향이 다른 결 잔 깨짐·드문 금(rock_fine), 가지 방향에 맞춘 껍질 둘째 옥타브(bark_fine + store_guide_dir),
#   굽기 직후 뒷면 맞은 덩어리를 찾아 메움(repair_backfaces, finish(backface_fix=)).

def store_guide_dir(o, guide, name='gdir'):
    """(k8) 원본 정점마다 뼈대(guide 의 'dir' 속성)에서 가장 가까운 점의 가지 방향을 정점 벡터 속성 name 으로 남긴다.
    칠(bark_fine)이 껍질 잔결(가로 잔금·작은 판)을 가지 방향에 맞춰 그리는 데 쓴다 (surface(guide=) 와 같은 SampleNearest)"""
    ng = bpy.data.node_groups.new("gdir", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes
    gin = N.new('NodeGroupInput'); gout = N.new('NodeGroupOutput')
    pos = N.new('GeometryNodeInputPosition')
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = guide; oi.transform_space = 'RELATIVE'
    near = N.new('GeometryNodeSampleNearest'); near.domain = 'POINT'
    _ng_link(ng, oi.outputs['Geometry'], near.inputs['Geometry'])
    _ng_link(ng, pos.outputs[0], near.inputs['Sample Position'])
    na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT_VECTOR'; na.inputs['Name'].default_value = 'dir'
    si = N.new('GeometryNodeSampleIndex'); si.data_type = 'FLOAT_VECTOR'; si.domain = 'POINT'
    _ng_link(ng, oi.outputs['Geometry'], si.inputs['Geometry'])
    _ng_link(ng, na.outputs['Attribute'], si.inputs['Value'])
    _ng_link(ng, near.outputs['Index'], si.inputs['Index'])
    sna = N.new('GeometryNodeStoreNamedAttribute'); sna.data_type = 'FLOAT_VECTOR'; sna.domain = 'POINT'
    sna.inputs['Name'].default_value = name
    _ng_link(ng, gin.outputs[0], sna.inputs['Geometry'])
    vin = [i for i in sna.inputs if i.name == 'Value' and i.enabled]
    _ng_link(ng, si.outputs['Value'], vin[0] if vin else sna.inputs['Value'])
    _ng_link(ng, sna.outputs['Geometry'], gout.inputs[0])
    mod = o.modifiers.new('gdir', 'NODES'); mod.node_group = ng
    apply_all(o)
    bpy.data.node_groups.remove(ng)
    return o

def _chain_bump(nt, height, dist=1.0, strength=1.0):
    """재질의 Principled Normal 입력에 Bump 하나를 더 잇는다 (앞선 노멀이 있으면 그 위에)"""
    bsdf = nt.nodes["Principled BSDF"]
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    nt.links.new(height, b.inputs['Height'])
    if bsdf.inputs['Normal'].links:
        nt.links.new(bsdf.inputs['Normal'].links[0].from_socket, b.inputs['Normal'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return b

def _stretch_along(nt, P, D, e):
    """P 를 방향 D 성분만 1/e 배로 줄인 좌표 (e > 1: 무늬가 D 방향으로 e 배 길쭉해진다, e < 1: D 방향으로 촘촘해진다)"""
    along = _vmath(nt, 'DOT_PRODUCT', P, D)
    sc_ = nt.nodes.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'
    nt.links.new(D, sc_.inputs[0]); nt.links.new(_mul(nt, along, 1.0 - 1.0 / e), sc_.inputs['Scale'])
    return _vmath(nt, 'SUBTRACT', P, sc_.outputs[0])

def _vout(sock):
    return sock.outputs[0] if hasattr(sock, 'outputs') else sock

def bark_fine(mat, k=1.0, attr='gdir', plates=1.0, plate_scale=26.0, plate_e=2.4, plate_w=0.1, plate_d=0.004,
              cross=1.0, cross_scale=9.0, cross_e=0.3, cross_w=0.035, cross_d=0.005, cross_cover=0.55,
              dark=0.6, dark_color=(0.42, 0.4, 0.45), cover_scale=1.6, bright=0.0, bright_color=(1.25, 1.22, 1.28),
              plate_break=0.4, plate_floor=0.0, streak=0.0, streak_scale=22.0, streak_e=8.0, ridge=0.0, ridge_attr='hgt',
              ridge_lo=-0.012, ridge_hi=0.002, on_ridge=0.0, on_lo=-0.010, on_hi=-0.002, lip=0.0, lip_w=1.0,
              lip_color=(1.5, 1.47, 1.52)):
    """(k8) 껍질 둘째 옥타브: paint3 로 만든 나무 재질에 2~5 cm 작은 판(가지 방향으로 조금 긴 칸의 가는 골)과
    가로 잔금(가지에 거의 수직으로 굽이치는 짧은 금, cross_cover 비율만)을 노멀(Bump)과 색(골을 곱하기로 어둡게)에 더한다.
    가지 방향은 원본 정점 속성 attr (store_guide_dir). k6r: 'k6 는 굵은 세로 띠만 있고 부드럽다 — 3 m 에서 이전 판이 더 또렷'.
    plate_scale: 작은 판 칸 주파수(1/m, 26 = 폭 4 cm 안팎), plate_e: 가지 방향으로 길쭉한 비율, plate_w: 골 폭(칸 크기 비율), plate_d: 골 깊이(m)
    cross_scale·cross_e: 가로 잔금 잡음 주파수와 가지 방향 비율 (e < 1 → 가지 방향으로 촘촘 = 금이 가지에 수직),
    cross_w: 금 폭(잡음 단위), cross_d: 깊이(m) / dark: 골·금을 어둡게 하는 세기 (dark_color 를 곱함)
    bright: 작은 판 가운데(골에서 먼 곳)를 조금 밝게 (판 윗면이 빛을 받는 손칠 느낌, 0 이면 끔)
    plate_break: 작은 판 골을 통째로 끊는 비율 (닫힌 칸 그물 = 벌집이 되지 않게, 금이 갈라지다 만 것처럼),
    plate_floor: 작은 판이 가장 흐린 곳의 세기 (0 = 판 없는 곳이 생긴다)
    streak: 가지 방향으로 streak_e 배 길쭉한 밝고 어두운 붓결 (색만, OVERLAY) — 이전 판 껍질 알베도의 결 따라 긴 밝은·어두운 줄
    ridge: 조각 층 깊이 속성 ridge_attr 가 높은 곳(껍질판 위)을 밝게, 낮은 곳(골)을 어둡게 (ridge_lo~ridge_hi m) — 판 구조가 색에도 읽히게
    on_ridge (k8 3회차): 잔결 범프(노멀)를 큰 껍질 골 속(ridge_attr 가 on_lo m 아래)에서 1 - on_ridge 배로 줄인다 (on_lo~on_hi 사이는 이어서).
      큰 골 벽(55도 안팎)에 잔결 범프가 겹치면 굽은 법선이 70도를 넘어 steep·뒷면 덩어리가 된다 (b1 고목 steep 3.74%, BACKFIX 3%).
      색(골 어둡게)은 그대로 둔다. 0 이면 끔
    lip (k8 3회차): 작은 판 골 바로 바깥 띠(판 테두리 입술)를 lip_color 를 곱해 밝게 — 이전 판(kit_out) 껍질 알베도의 '밝은 능선 선 그물'.
      범프 없이 색만이라 steep 에 들지 않고, 그늘·먼 거리에서도 판 구조가 읽힌다. lip_w: 띠 폭(plate_w 배율). 0 이면 끔"""
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = bsdf.inputs['Base Color'].links[0].from_socket
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / k, 1 / k, 1 / k)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); Pk = mp.outputs['Vector']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = attr
    D = _vout(_vmath(nt, 'NORMALIZE', at.outputs['Vector']))
    hgt = None
    dm = None
    if plates > 0:
        Q = _vout(_stretch_along(nt, Pk, D, plate_e))
        wn = nt.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = plate_scale * 0.5; wn.inputs['Detail'].default_value = 2.0
        nt.links.new(Q, wn.inputs['Vector'])
        Qw = _vmath(nt, 'ADD', Q, _vscale(nt, _vmath(nt, 'SUBTRACT', wn.outputs['Color'], (0.5, 0.5, 0.5)), 0.35 / plate_scale))
        ve = nt.nodes.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = plate_scale
        ve.inputs['Randomness'].default_value = 1.0
        nt.links.new(Qw, ve.inputs['Vector'])
        g = _maprange(nt, ve.outputs['Distance'], plate_w, 0.0)                 # 1 = 골 가운데
        pc = _maprange(nt, _noise(nt, Pk, cover_scale, 2, 0.5), 0.38, 0.52, plate_floor, 1.0)   # 판이 또렷한 곳·흐린 곳
        pb = None
        if plate_break > 0:
            bth = 0.5 - (0.5 - plate_break) * 0.3
            pb = _maprange(nt, _noise(nt, Qw, plate_scale * 0.8, 2, 0.5), bth - 0.04, bth + 0.04)
            g = _mul(nt, g, pb)
        if lip > 0:
            dd = ve.outputs['Distance']
            band = _mul(nt, _maprange(nt, dd, plate_w * 0.9, plate_w * (1.0 + 0.4 * lip_w)),
                        _maprange(nt, dd, plate_w * (1.0 + 0.6 * lip_w), plate_w * (1.0 + 1.6 * lip_w), 1.0, 0.0))
            lm = _mul(nt, _mul(nt, band, pc), lip)
            if pb is not None:
                lm = _mul(nt, lm, pb)
            col = _mix(nt, 'MULTIPLY', lm, col, W(lip_color))
        g = _mul(nt, _mul(nt, g, pc), plates)
        hgt = _mul(nt, g, -plate_d)
        dm = g
        if bright > 0:
            ctr = _maprange(nt, ve.outputs['Distance'], plate_w * 1.5, 0.35)
            col = _mix(nt, 'MULTIPLY', _mul(nt, _mul(nt, ctr, pc), bright * 0.25), col, W(bright_color))
    if cross > 0:
        Qc = _vout(_stretch_along(nt, Pk, D, cross_e))
        n2 = _noise(nt, Qc, cross_scale, 3, 0.55)
        line = _maprange(nt, _vout(_mul(nt, _mul(nt, n2, 0.5, 'SUBTRACT'), 0.0, 'ABSOLUTE')), cross_w, 0.0)
        wv = _maprange(nt, _noise(nt, Pk, cross_scale * 1.7, 2, 0.5), 0.35, 0.65, 0.5, 1.2)    # 굵기가 변한다
        line = _mul(nt, line, wv)
        cth = 0.5 - (cross_cover - 0.5) * 0.3
        cc = _maprange(nt, _noise(nt, Pk, cover_scale * 2.2, 2, 0.5), cth - 0.03, cth + 0.03)
        ln = _mul(nt, _mul(nt, line, cc), cross)
        h2 = _mul(nt, ln, -cross_d)
        hgt = h2 if hgt is None else _mul(nt, hgt, h2, 'ADD')
        dm = ln if dm is None else _mul(nt, dm, ln, 'MAXIMUM')
    if dm is not None and dark > 0:
        col = _mix(nt, 'MULTIPLY', _mul(nt, dm, dark), col, W(dark_color))
    if streak > 0:
        Qs = _vout(_stretch_along(nt, Pk, D, streak_e))
        sn = _noise(nt, Qs, streak_scale, 4, 0.6)
        # 가는 줄만 밝고·어둡게 (가운데 넓은 곳은 그대로): 이전 판의 결 따라 긴 밝은 줄
        col = _mix(nt, 'OVERLAY', min(1.0, streak), col, _ramp_n(nt, sn, [(0.38, (0.22, 0.22, 0.22)), (0.46, (0.5, 0.5, 0.5)),
                                                                          (0.54, (0.5, 0.5, 0.5)), (0.62, (0.82, 0.82, 0.8))]))
    if ridge > 0:
        atR = nt.nodes.new('ShaderNodeAttribute'); atR.attribute_type = 'GEOMETRY'; atR.attribute_name = ridge_attr
        rt = _maprange(nt, atR.outputs['Fac'], ridge_lo, ridge_hi, 1.0 - 0.35 * ridge, 1.0 + 0.3 * ridge)
        col = _vscale(nt, col, rt)
    nt.links.new(col, bsdf.inputs['Base Color'])
    if hgt is not None and on_ridge > 0:
        atO = nt.nodes.new('ShaderNodeAttribute'); atO.attribute_type = 'GEOMETRY'; atO.attribute_name = ridge_attr
        hgt = _mul(nt, hgt, _maprange(nt, atO.outputs['Fac'], on_lo, on_hi, 1.0 - on_ridge, 1.0))
    if hgt is not None:
        _chain_bump(nt, hgt, 1.0, 1.0)
    return mat

def rock_fine(mat, k=1.0, relief=1.0, rel_scale=7.0, rel_e=3.5, rel_steps=4, rel_d=0.004, rel_cover=0.7,
              grain2=0.5, grain2_scale=60.0, grain2_d=0.0012,
              cracks=1.0, crack_scale=1.1, crack_e=5.0, crack_w=0.012, crack_d=0.007, crack_cover=0.35,
              crack_color=(0.3, 0.29, 0.33), crack_dark=0.85, facet_scale=2.5, tone=0.12, rel_dark=0.0,
              rel_dark_color=(0.55, 0.53, 0.58)):
    """(k8) 자연 깨진 바위 면의 잔 형태 — 정 자국(pocks, 보로노이 칸 = 벌집) 대신 쓴다. paint3 재질 위에 더한다.
    면(법선)마다 방향 t 가 다르다 (법선의 잡음 → 평평한 깨진 면 하나는 한 방향, 이웃 면은 다른 방향):
    relief: t 방향으로 rel_e 배 길쭉한 잡음의 등고선을 rel_steps 단 계단으로 → 결 따라 길게 떨어져 나간 얕은 턱·층 결 (칸 무늬가 없다)
      rel_scale: 잡음 주파수(k 로 나눈 좌표), rel_d: 턱 깊이(m), rel_cover: 결이 또렷한 비율
    grain2: 아주 잔 알갱이 (노멀만)
    cracks: 면마다 또 다른 방향 t2 로 crack_e 배 길쭉한 잡음의 등고선 한 줄 → 드문 금 (crack_cover 비율만, 굵기가 변함).
      노멀에 홈(crack_d)을 파고 색도 같은 자리를 crack_color 로 곱해 어둡게 (칠만 된 줄무늬가 아님)
    tone: 턱 위·아래 색을 조금 다르게 (0 이면 끔)
    rel_dark (k8 3회차): 턱의 낮은 쪽 끝(계단 벽)을 rel_dark_color 를 곱해 어둡게 — 결 턱이 노멀만이 아니라 그늘면·먼 거리에서도
      색으로 읽히게 하고, 알베도 평균을 gain 이 아니라 때 자리로 낮춘다 (0 이면 끔)"""
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = bsdf.inputs['Base Color'].links[0].from_socket
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / k, 1 / k, 1 / k)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); Pk = mp.outputs['Vector']
    Nn = geo.outputs['Normal']

    def facet_dir(off):
        nn = nt.nodes.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value = facet_scale; nn.inputs['Detail'].default_value = 0.0
        nt.links.new(_vout(_vmath(nt, 'ADD', Nn, off)), nn.inputs['Vector'])
        c = _vout(_vmath(nt, 'SUBTRACT', nn.outputs['Color'], (0.5, 0.5, 0.5)))
        d = _vmath(nt, 'DOT_PRODUCT', c, Nn)
        sc_ = nt.nodes.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'
        nt.links.new(Nn, sc_.inputs[0]); nt.links.new(d, sc_.inputs['Scale'])
        return _vout(_vmath(nt, 'NORMALIZE', _vout(_vmath(nt, 'SUBTRACT', c, sc_.outputs[0]))))

    hgt = None
    if relief > 0:
        t1 = facet_dir((1.7, 4.1, 2.3))
        Q = _vout(_stretch_along(nt, Pk, t1, rel_e))
        n1 = _maprange(nt, _noise(nt, Q, rel_scale, 3, 0.55), 0.3, 0.7)     # 잡음 값이 몰린 0.3~0.7 을 0~1 로 (계단이 고르게 생기게)
        st = float(rel_steps)
        q = _mul(nt, _mul(nt, _mul(nt, n1, st), 0.0, 'FLOOR'), st, 'DIVIDE')
        fr = _mul(nt, _mul(nt, n1, st), 0.0, 'FRACT')
        soft = _maprange(nt, fr, 0.0, 0.3, -0.3 / st, 0.0)
        shp = _mul(nt, q, soft, 'ADD')
        rth = 0.5 - (rel_cover - 0.5) * 0.3
        rc = _maprange(nt, _noise(nt, Pk, 1.1, 2, 0.5), rth - 0.05, rth + 0.05, 0.25, 1.0)
        hgt = _mul(nt, _mul(nt, _mul(nt, shp, rc), relief), rel_d)
        if tone > 0:
            col = _mix(nt, 'OVERLAY', _mul(nt, rc, tone), col,
                       _ramp_n(nt, shp, [(0.0, (0.42, 0.42, 0.44)), (1.0, (0.58, 0.58, 0.57))]))
        if rel_dark > 0:
            riser = _maprange(nt, fr, 0.0, 0.3, 1.0, 0.0)
            col = _mix(nt, 'MULTIPLY', _mul(nt, _mul(nt, riser, rc), min(1.0, rel_dark) * relief), col, W(rel_dark_color))
    if grain2 > 0:
        g2 = _mul(nt, _mul(nt, _noise(nt, Pk, grain2_scale, 3, 0.6), 0.5, 'SUBTRACT'), grain2 * grain2_d * 2.0)
        hgt = g2 if hgt is None else _mul(nt, hgt, g2, 'ADD')
    if cracks > 0:
        t2 = facet_dir((-3.3, 0.7, 5.9))
        Q2 = _vout(_stretch_along(nt, Pk, t2, crack_e))
        n2 = _noise(nt, Q2, crack_scale, 3, 0.5)
        dist = _mul(nt, _mul(nt, n2, 0.5, 'SUBTRACT'), 0.0, 'ABSOLUTE')
        wv = _maprange(nt, _noise(nt, Pk, 2.3, 2, 0.5), 0.3, 0.7, 0.3, 1.4)            # 굵기가 길게 변한다
        wl = _mul(nt, wv, crack_w)
        line = _maprange(nt, _mul(nt, dist, wl, 'DIVIDE'), 1.0, 0.0)
        cth = 0.5 - (crack_cover - 0.5) * 0.3
        cc = _maprange(nt, _noise(nt, Pk, 0.9, 2, 0.5), cth - 0.03, cth + 0.03)
        ln = _mul(nt, _mul(nt, line, cc), cracks)
        hgt = _mul(nt, ln, -crack_d) if hgt is None else _mul(nt, hgt, _mul(nt, ln, crack_d), 'SUBTRACT')
        halo = _maprange(nt, _mul(nt, dist, _mul(nt, wl, 2.2), 'DIVIDE'), 1.0, 0.0)
        cm = _mul(nt, _mul(nt, _mul(nt, halo, cc), cracks), crack_dark)
        col = _mix(nt, 'MULTIPLY', cm, col, W(crack_color))
    nt.links.new(col, bsdf.inputs['Base Color'])
    if hgt is not None:
        _chain_bump(nt, hgt, 1.0, 1.0)
    return mat

def repair_backfaces(img_a, img_n, z_seed=0.0, z_grow=0.4, grow=8, max_px=4000):
    """(k8) 굽기 직후(clamp_normals 전, 자홍 빈 곳이 남은 상태) 노멀 z 가 z_seed 아래인 화소 = 광선이 원본 속에서 출발해
    뒷면을 맞은 곳(우리가 원본 안쪽에 있던 곳). 그 둘레 z < z_grow 인 이어진 화소까지 grow 화소 넓혀 albedo·노멀 두 그림 모두
    둘레 값으로 메운다 (뒷면은 칠의 AO 가 완전히 가려 검은 단색 + 뒤집힌 법선 = 렌더에서 검은 점, k6r 고목 뿌리 '얼굴').
    max_px 보다 큰 덩어리는 건드리지 않는다 (넓은 실패는 우리·형태를 고쳐야 한다). 돌려주는 값: (덩어리 수, 화소 수)"""
    import numpy as np
    w, h = img_n.size
    b = np.empty(w * h * 4, np.float32); img_n.pixels.foreach_get(b); b = b.reshape(h, w, 4)
    sent = (b[..., 0] > 0.995) & (b[..., 1] < 0.005) & (b[..., 2] > 0.995)
    z = b[..., 2] * 2.0 - 1.0
    seed = (z < z_seed) & ~sent
    if not seed.any():
        return 0, 0
    cand = (z < z_grow) & ~sent
    reg = seed.copy()

    def dil(m):
        o = m.copy()
        o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
        return o
    for _ in range(grow):
        nr = dil(reg) & cand
        if (nr == reg).all():
            break
        reg = nr
    reg = dil(reg) & ~sent
    # 연결 성분 크기로 거른다
    lab = np.zeros(reg.shape, np.int32)
    keep = np.zeros(reg.shape, bool)
    ys, xs = np.nonzero(reg)
    cur = nb = 0
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        cur += 1
        st = [(y0, x0)]; lab[y0, x0] = cur; comp = []
        while st:
            y, x = st.pop(); comp.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and reg[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur; st.append((yy, xx))
        if len(comp) <= max_px:
            nb += 1
            cy, cx = zip(*comp)
            keep[list(cy), list(cx)] = True
    if not keep.any():
        return 0, 0
    for img, is_n in ((img_a, False), (img_n, True)):
        a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(h, w, 4)
        rgb = a[..., :3]
        valid = ~(keep | sent)
        grown, gv = _grow_fill(rgb, valid, 32)
        sel = keep & gv
        if is_n:
            n = grown[sel] * 2.0 - 1.0
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
            grown[sel] = n * 0.5 + 0.5
        rgb[sel] = grown[sel]
        a[..., :3] = rgb
        img.pixels.foreach_set(a.ravel())
    return nb, int(keep.sum())

def side_tint(mat, axis=(0.0, 1.0, 0.0), amount=0.04):
    """(k8 3회차) 물체 공간 법선이 axis 쪽인 면은 (1 + amount) 배, 반대쪽 면은 (1 - amount) 배로 밝기를 아주 조금 기울인다
    (넓은 기울기라 무늬가 생기지 않는다. 한쪽은 볕에 바래고 반대쪽은 젖어 어두운 바위). 형태 탓에 한쪽 면이 앞빛·역광에서
    이전 판보다 밝게 뜨고 반대쪽 그늘면은 어두울 때 (b1 바위: 앞면 F3 +12% B3 +15%, 뒷면 그늘 R3 −12%) 둘을 맞추는 데 쓴다"""
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = bsdf.inputs['Base Color'].links[0].from_socket
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ax = Vector(axis).normalized()
    d = _vmath(nt, 'DOT_PRODUCT', tc.outputs['Normal'], tuple(ax))
    col = _vscale(nt, col, _maprange(nt, d, -1.0, 1.0, 1.0 - amount, 1.0 + amount))
    nt.links.new(col, bsdf.inputs['Base Color'])
    return mat

def tone_final(mat, sat=1.0, gain=1.0):
    """(k8) 재질 마지막 색에 채도 배율(sat < 1 = 회색 쪽으로, 명도는 그대로)과 밝기 배율(gain)을 건다.
    덧칠(weather3·bark_fine·rock_fine) 뒤의 최종 알베도를 이전 판 채도 +10% 안으로 맞추는 마지막 손잡이 (paint3 의 contrast·gain 을
    다시 걸면 이끼·때 명도가 같이 움직인다)"""
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = bsdf.inputs['Base Color'].links[0].from_socket
    if sat != 1.0:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(col, bw.inputs['Color'])
        g3 = nt.nodes.new('ShaderNodeCombineXYZ')
        for i in range(3):
            nt.links.new(bw.outputs['Val'], g3.inputs[i])
        col = _mix(nt, 'MIX', min(1.0, max(0.0, 1.0 - sat)), col, g3.outputs['Vector'])
    if gain != 1.0:
        col = _vscale(nt, col, gain)
    nt.links.new(col, bsdf.inputs['Base Color'])
    return mat


# ═════════════════════════ k10a: 옛 판(v2) 다듬기 — 방식 A ═════════════════════════
# 이전 판(kit_out)은 v2 sculpt(리메시 + STONE_LAYERS/ROCK_LAYERS) 로 만든 '삭은 잔 형태'(겹겹이 떨어진 턱·금·잔 구멍) 덕에 낡은 돌로 읽힌다.
# 다만 2~8 m 에서 점토·밀랍처럼 흐물흐물하다. 까닭: (1) 큰 굴곡 lumps 가 넓은 면을 울렁이게 한다, (2) 리메시가 모서리를 복셀만큼 둥글리고
# (벽 11 mm·바위 14~20 mm), (3) terrace 턱 위를 굴린다(soft 0.35), (4) 저폴리를 조각한 원본에서 줄이고(바위는 soften 으로 다시 굴림)
# 텍셀이 낮다 (벽 fill 0.13, 바위 1024). 방식 A 는 무늬 자리(같은 씨앗·같은 층)는 그대로 두고 이 넷만 고친다.

def STONE_LAYERS_A(k=1.0, wear=1.0, cracks=0.5, lumps=0.2, soft=0.12, fis_w=0.6, fis_d=1.2, pits=0.7, grain=1.0):
    """(k10a) STONE_LAYERS 와 같은 층·같은 무늬 자리(씨앗이 같으면 턱·금이 같은 곳에 난다)에 또렷하게 하는 손잡이를 단 것.
    lumps: 큰 굴곡 배율 (넓은 면 평면), soft: terrace 턱 위 굴림 (0.35 → 0.12 = 깎아 낸 턱),
    fis_w / fis_d: 금 폭·깊이 배율 (좁고 조금 깊게 = 가장자리 또렷), pits: 잔 구멍 깊이 배율"""
    return [
        {'t': 'lumps', 'scale': 1.4 / k, 'amp': 0.005 * k * wear * lumps},
        {'t': 'terrace', 'scale': 2.2 / k, 'steps': 4, 'amp': 0.006 * k * wear, 'cover': 0.55 * wear, 'cover_scale': 1.6 / k, 'soft': soft},
        {'t': 'terrace', 'scale': 6.0 / k, 'steps': 3, 'amp': 0.0025 * k * wear, 'soft': soft},
        {'t': 'fissure', 'scale': 1.6 / k, 'width': 0.012 * fis_w, 'depth': 0.01 * k * fis_d, 'cover': cracks, 'cover_scale': 1.2 / k},
        {'t': 'fissure', 'scale': 4.5 / k, 'width': 0.01 * fis_w, 'depth': 0.004 * k * fis_d, 'cover': cracks * 0.9},
        {'t': 'pits', 'scale': 26.0 / k, 'depth': 0.0025 * k * wear * pits, 'cover': 0.6},
        {'t': 'grain', 'scale': 80.0 / k, 'amp': 0.0006 * k * grain},
    ]

def _edge_src_all(o, angle=35.0, step=0.004):
    """(k10a) _edge_src 와 같지만 오목한 꺾임도 넣는다 (떨어진 자국·쐐기 틈의 바닥·벽 테두리)"""
    from mathutils.kdtree import KDTree
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bm.normal_update()
    pts = []
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0.0) < R(angle):
            continue
        a, b = e.verts[0].co, e.verts[1].co
        n = max(1, int((b - a).length / step))
        for i in range(n + 1):
            pts.append(a.lerp(b, i / n))
    bm.free()
    if not pts:
        return None
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()
    print("EDGESRC", o.name, len(pts))
    return kd

def edge_fade_put(o, kd, cap=0.2, name='edist2'):
    """(k10a) 정점마다 (볼록·오목) 꺾인 모서리까지 거리 → name 속성"""
    me = o.data
    if name in me.attributes:
        me.attributes.remove(me.attributes[name])
    mw = o.matrix_world
    out = []
    for v in me.vertices:
        r = kd.find(mw @ v.co)
        out.append(min(cap, r[2]) if r[0] is not None else cap)
    me.attributes.new(name, 'FLOAT', 'POINT').data.foreach_set('value', out)

def sculpt_a(o, voxel, layers, seed=0, snap=True, relax=0, base=None, mode='voxel', edge_fade=None, fade_angle=35.0):
    """(k10a) v2 sculpt 의 또렷한 판: 리메시 → (snap) 리메시 전 표면에 되붙임(넓은 면 평면·모서리 곧게) → 같은 씨앗의 조각 층.
    v2 sculpt(o, voxel, layers, seed) 와 무늬 자리가 같다 (씨앗·층 순서가 같으면 surface 의 잡음 좌표가 같다).
    base: None 이면 저폴리 바탕을 만들지 않는다. 층 목록(빈 목록 가능)이면 되붙이지 않은 리메시 사본에 그 층을 얹어 돌려준다
      (저폴리를 줄일 바탕 — 되붙인 면은 접힌 잔 삼각형이 있어 줄이면 UV 섬이 쪼개진다, carve(base=True) 와 같은 까닭)
    mode='octree': 옥트리(SHARP) 리메시 (깨끗한 덩어리), 그 밖은 복셀 + snap
    edge_fade: (폭 m, lo) — 리메시 전 형태의 꺾인 모서리(fade_angle 도 이상, 볼록·오목) 에서 폭 안쪽은 조각 층을 lo 배로 덜어
      모서리를 깎은 그대로 둔다 (조각 층의 턱·금이 모서리 위에서 법선 방향으로 밀리면 톱니·밧줄·찢김이 된다)"""
    origin0(o)
    kd = _edge_src_all(o, fade_angle, step=max(0.002, voxel * 0.5)) if edge_fade else None
    b = None
    if base is not None:
        b = copy(o)
        remesh(b, voxel)
        if base:
            surface(b, list(base), seed)
    if mode == 'octree':
        remesh_octree(o, voxel)
    elif snap:
        remesh_sharp(o, voxel, relax)
    else:
        remesh(o, voxel)
    mask = None
    if kd is not None:
        edge_fade_put(o, kd, cap=edge_fade[0] * 2)
        mask = ('edist2', 0.0, edge_fade[0], edge_fade[1])
    surface(o, list(layers), seed, mask=mask)
    return b

MOSS_B = (0.026, 0.036, 0.011)    # (k10a) 조금 더 누런 올리브: 돌(파랑 보라)과 섞인 가장자리 화소의 hue 가 청록(140°)으로 가지 않게. AgX 뒤 명도 약 0.16

def stain(mat, color=(0.04, 0.035, 0.05), amount=0.5, scale=3.0, lo=0.5, hi=0.62, detail=6.0, zmax=None):
    """(k10a) 짙은 물때 얼룩 (MIX, 고정 색). v2 판에서 울렁이는 면의 AO 가 만들던 짙은 얼룩을 평면으로 쳐낸 면에도 남긴다.
    zmax: 주면 그 높이(m) 아래로 갈수록 짙게 (위는 0)"""
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    col = b.inputs['Base Color'].links[0].from_socket
    tc = nt.nodes.new('ShaderNodeTexCoord'); P = tc.outputs['Object']
    m = _ramp(nt, _noise(nt, P, scale, detail, 0.6), lo, W((0, 0, 0)), hi, W((1, 1, 1)))
    if zmax is not None:
        sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sp.inputs[0])
        zm = nt.nodes.new('ShaderNodeMapRange'); zm.clamp = True
        nt.links.new(sp.outputs['Z'], zm.inputs['Value'])
        zm.inputs['From Min'].default_value = 0.0; zm.inputs['From Max'].default_value = zmax
        zm.inputs['To Min'].default_value = 1.0; zm.inputs['To Max'].default_value = 0.0
        m = _mul(nt, m, zm.outputs['Result'])
    out = _mix(nt, 'MIX', _mul(nt, m, amount), col, W(color))
    nt.links.new(out, b.inputs['Base Color'])
    return mat


def moss_band(mat, z0=0.0, z1=0.6, amount=0.8, color=MOSS_B, scale=2.5, patch=(0.4, 0.54)):
    """(k10a) 아래쪽에서 기어오르는 이끼 띠 (assets_graves.moss_low 와 같은 식, 덩이 문턱 patch 를 받는다).
    평면으로 쳐낸 벽은 AO 로 붙던 이끼가 줄어드니 아랫단·줄눈 쪽 이끼를 이것으로 되살린다"""
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    col = b.inputs['Base Color'].links[0].from_socket
    tc = nt.nodes.new('ShaderNodeTexCoord'); P = tc.outputs['Object']
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sep.inputs[0])
    wob = _mul(nt, _noise(nt, P, scale, 4), (z1 - z0) * 0.9)
    zz = _mul(nt, sep.outputs['Z'], wob, 'SUBTRACT')
    zl = nt.nodes.new('ShaderNodeMapRange'); zl.clamp = True
    nt.links.new(zz, zl.inputs['Value'])
    zl.inputs['From Min'].default_value = z0 - (z1 - z0) * 0.45; zl.inputs['From Max'].default_value = z1 - (z1 - z0) * 0.45
    zl.inputs['To Min'].default_value = 1.0; zl.inputs['To Max'].default_value = 0.0
    pm = _ramp(nt, _noise(nt, P, scale * 2.2, 6), patch[0], W((0, 0, 0)), patch[1], W((1, 1, 1)))
    mask = _mul(nt, _mul(nt, zl.outputs['Result'], pm), amount)
    mc = _ramp(nt, _noise(nt, P, 26, 5), 0.3, W(tuple(c * 0.6 for c in color)), 0.72, W(tuple(c * 1.35 for c in color)))
    out = _mix(nt, 'MIX', mask, col, mc)
    nt.links.new(out, b.inputs['Base Color'])
    return mat


# ═════════════════════════ k11: 방식 A 를 블록 석조 묶음 전체에 (옛 함수를 그대로 다시 돌리기) ═════════════════════════
# wall_ruin_a_k10a 는 옛 함수를 손으로 고쳐 쓴 것이다. 같은 고침을 11종에 손으로 옮기면 틀리기 쉬워서, 옛 함수(<이름>_v2, 저장소 이력 그대로)를
# 한 줄도 바꾸지 않고 돌리되 그 묶음 모듈의 전역 이름 몇 개만 잠시 방식 A 판으로 바꿔 끼운다 (refine_v2). 같은 난수 순서·같은 조각 씨앗이라
# 블록 배치·깨짐·무너진 윤곽·겹겹이 떨어진 턱·금이 옛 판 자리에 그대로 난다 (방식 A 가 이긴 핵심).

class _LayersA(list):
    """(k11) refine_v2 가 STONE_LAYERS 대신 돌려주는 층 목록. sculpt 바꿔치기가 이것만 방식 A 로 조각한다 (쇠·밧줄 등 다른 층은 옛 그대로)"""
    pass

RA = dict(vf=0.6, edge_fade=(0.008, 0.6), lumps=0.2, soft=0.12, fis_w=0.9, fis_d=0.6, pits=0.7, cut_voxel=0.004,
          pal_k=1.11, pals=('stone',), moss_color=MOSS_B, moss_mul=0.85, streaks_mul=0.6, edge_max=0.75,
          grit=0.45, grit_scale=150.0, grit_detail=2.0, grit_c=0.1, moss_ao=(0.5, 0.88), streak_xy=6.0,
          stain=0.3, stain_scale=2.2, stain_zmax=2.4, band=0.6, band_z=(0.0, 0.9), band_scale=2.0,
          slope=0.0, slope_k=None,
          finish=dict(cage=0.01, cage_reach=0.1, uv_margin=0.001), smooth_uv=False)
# RA (k11 기본, wall_ruin_a_k10a 의 WA 에서): vf = 옛 리메시 복셀 배율 (0.011 → 0.0066), edge_fade·lumps·soft·fis_*·pits = STONE_LAYERS_A 손잡이.
#   칠은 옛 paint 인자에 곱한다: 이끼 × moss_mul (k10a 0.8 → 0.6 = 0.75 배, 검토 kr5s·kr5c '줄눈 이끼가 4.5% → 2.8% 로 줄어 조금 마르고 깨끗' →
#   0.85 배·moss_ao (0.5, 0.88)), 빗물 × streaks_mul, 모서리 빛 ≤ edge_max. 짙어진 만큼 바탕색 pal_k 1.09 → 1.11 (gain 아님).
#   stain·band = k10a 의 짙은 물때(아래로 갈수록)·아랫단 이끼 띠 (band_z: 띠 높이 m, 다리처럼 땅이 z=0 이 아닌 소품은 바꾼다).
#   slope: (검토 '무너진 비탈 면이 넓은 매끈한 평면') 위를 보는 면에만 중간 크기(턱 높이 slope × k m) 깨짐 층 하나를 맨 뒤에 더한다
#     (맨 뒤라 앞 층의 잡음 자리는 그대로). 0 = 없음 (wall_ruin_a_k10a 와 같음).
#   finish: finish3 인자 (save_view='agx' 는 늘 넣는다). smooth_uv: 큰 랜드마크처럼 smooth_uv_parts + uv='keep' 로 펼 때 그 함수.

def _cut_parts_multi(a, cutters, cut_one, voxel=0.004):
    """(k11) k10a cut_parts 를 커터 여럿으로: a 를 떨어진 조각(블록)으로 나누고, 조각마다 상자가 겹치는 커터로만 판다 (cut_one = 그 묶음의 cut_safe).
    한꺼번에 파다 열린 모서리가 생기면 cut_safe 가 블록 전체를 리메시해 모든 블록 모서리가 둥글어지던 것을 막는다.
    결과는 a 자체 (옛 함수가 cut(...) 의 반환값을 쓰지 않고 a 를 계속 쓰므로 a 가 남게 합친다)"""
    def bb(o):
        ps = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])
    act(a)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
    parts = [a] + [o for o in bpy.context.selected_objects if o != a]
    boxes = [bb(c) for c in cutters]
    n = 0
    for p in parts:
        pmin, pmax = bb(p)
        hits = [c for c, (cmin, cmax) in zip(cutters, boxes) if all(pmin[i] <= cmax[i] and pmax[i] >= cmin[i] for i in range(3))]
        if hits:
            cut_one(p, [copy(c) for c in hits], voxel=voxel)
            n += 1
    for c in cutters:
        delete(c)
    print("CUTPARTS", a.name, len(parts), "parts", n, "cut", len(cutters), "cutters")
    return join(parts)

def refine_v2(g, fn, R):
    """(k11) 옛 판(v2) 함수 fn 을 그대로 돌리되 묶음 모듈의 전역(g = 그 모듈 globals()) 몇 개를 잠시 방식 A 판으로 바꾼다. R: RA 를 덮어쓴 dict.
      STONE_LAYERS(k, wear, cracks) → STONE_LAYERS_A(같은 k·wear·cracks, 손잡이 R) (+ slope 층)
      sculpt(o, voxel, 위 층, seed) → sculpt_a(o, voxel × vf, …, seed, base=[], edge_fade) = 되붙인 리메시(블록 면 평면·모서리 곧게) + 저폴리 바탕
      low_of(조각한 몸, n) → 되붙이지 않은 바탕에서 같은 n 으로 (되붙인 면의 접힌 잔 삼각형이 UV 섬을 쪼개지 않게)
      cut → _cut_parts_multi (블록마다 파기)
      paint(pal 'stone' …) → 바탕색 × pal_k, 이끼 색 MOSS_B·× moss_mul, grit, moss_ao, streak_xy, 빗물 × streaks_mul + stain + moss_band
      moss_low(색 MOSS) → MOSS_B (큰 석조물 big_stone_mat 의 아래 이끼 띠도 올리브로)
      finish / finish_lm → finish3(**R['finish'], save_view='agx') — 굽기 우리·빽빽한 UV(텍셀↑)·AgX 저장(옛 칠 밝기 그대로)"""
    keys = ('STONE_LAYERS', 'sculpt', 'low_of', 'cut', 'paint', 'moss_low', 'finish', 'finish_lm')
    saved = {k: g[k] for k in keys if k in g}
    bases = {}

    def L_(k=1.0, wear=1.0, cracks=0.5):
        ls = _LayersA(STONE_LAYERS_A(k, wear, cracks, lumps=R['lumps'], soft=R['soft'], fis_w=R['fis_w'], fis_d=R['fis_d'], pits=R['pits']))
        if R.get('slope', 0) > 0:
            kk = R['slope_k'] or k
            ls.append({'t': 'terrace', 'scale': 1.7 / kk, 'steps': 3, 'amp': R['slope'] * kk, 'cover': 0.6, 'cover_scale': 1.1 / kk,
                       'soft': R['soft'], 'face': (0, 0, 1), 'face_lo': 0.35, 'face_hi': 0.75})
        return ls

    def S_(o, voxel, layers, seed=0):
        if not isinstance(layers, _LayersA):
            return saved['sculpt'](o, voxel, layers, seed)
        b = sculpt_a(o, voxel * R['vf'], list(layers), seed=seed, base=[], edge_fade=R['edge_fade'])
        bases[o.name] = b
        print("REFINE sculpt", o.name, "voxel", round(voxel, 4), "→", round(voxel * R['vf'], 4), "tris", tri_count(o))
        return o

    def LO_(high, tris, *a, **kw):
        b = bases.pop(high.name, None)
        if b is None:
            return saved['low_of'](high, tris, *a, **kw)
        r = saved['low_of'](b, tris, *a, **kw)
        delete(b)
        return r

    def C_(a, *cutters, voxel=0.008):
        flat = []
        for c in cutters:
            flat += list(c) if isinstance(c, (list, tuple)) else [c]
        if not flat:
            return a
        return _cut_parts_multi(a, flat, saved['cut'], R['cut_voxel'])

    def P_(name, pal='stone', moss=0.6, moss_color=MOSS, **kw):
        if not (isinstance(pal, str) and pal in R['pals']):
            return saved['paint'](name, pal, moss=moss, moss_color=moss_color, **kw)
        dark, light, edgec = PAL[pal]
        p2 = (tuple(c * R['pal_k'] for c in dark), tuple(c * R['pal_k'] for c in light), edgec)
        kw['edge'] = min(kw.get('edge', 0.85), R['edge_max'])
        kw['streaks'] = kw.get('streaks', 0.5) * R['streaks_mul']
        m = saved['paint'](name, p2, moss=moss * R['moss_mul'], moss_color=R['moss_color'] if moss_color is MOSS else moss_color,
                           grit=R['grit'], grit_scale=R['grit_scale'], grit_detail=R['grit_detail'], grit_c=R['grit_c'],
                           moss_ao=R['moss_ao'], streak_xy=R['streak_xy'], **kw)
        if R['stain'] > 0:
            stain(m, amount=R['stain'], scale=R['stain_scale'], lo=0.48, hi=0.6, zmax=R['stain_zmax'])
        if R['band'] > 0:
            moss_band(m, R['band_z'][0], R['band_z'][1], R['band'], R['moss_color'], scale=R['band_scale'], patch=(0.42, 0.56))
        return m

    def ML_(mat, z0=0.0, z1=0.3, amount=0.8, color=MOSS, **kw):
        return saved['moss_low'](mat, z0, z1, amount, R['moss_color'] if color is MOSS else color, **kw)

    def _clean():
        for b in list(bases.values()):
            delete(b)
        bases.clear()

    def F_(name, highs, low_parts, extras=(), size=1024, extr=0.03, lod1=0.35, lod2=None, far_extras=None, **kw):
        _clean()
        if R.get('smooth_uv'):
            low_parts = R['smooth_uv'](low_parts)
        fk = dict(R['finish'])
        if R.get('smooth_uv'):
            fk['uv'] = 'keep'
        sz = fk.pop('size', size)
        return finish3(name, highs, low_parts, extras=extras, size=sz, lod1=lod1, lod2=lod2, far_extras=far_extras, save_view='agx', **fk)

    rep = {'STONE_LAYERS': L_, 'sculpt': S_, 'low_of': LO_, 'cut': C_, 'paint': P_, 'moss_low': ML_, 'finish': F_, 'finish_lm': F_}
    try:
        for k in saved:
            g[k] = rep[k]
        return fn()
    finally:
        for k, v in saved.items():
            g[k] = v
        _clean()
