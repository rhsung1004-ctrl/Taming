# BlenderKit — 배경 소품 제작 도구

`Assets/_Necro/Art/Environment/Graveyard` 의 모델(.fbx)과 텍스처를 만드는 Blender 스크립트. Unity는 이 폴더를 읽지 않는다.
Blender 4.0 배경 실행으로 돌린다 (Claude가 실행).

```
python3 atlas.py <출력>                     잎 아틀라스 foliage_atlas.png (한 번)
blender -b --python-exit-code 1 -P build.py -- <출력> <묶음> [이름,이름|all] [preview|nopreview]
```

- `kit.py` 공통 도구 · `preview.py` 확인 렌더 · `compare.py` 전후 비교 렌더 · `build.py` 실행기 · `atlas.py` 잎 아틀라스
- `assets_<묶음>.py` 묶음별 소품 정의: `BUILDERS`, `META`, `PREVIEWS`
- 결과: `<이름>.fbx` (LOD0, LOD1[, LOD2]), `<이름>_albedo.jpg`, `<이름>_normal.png`, `manifest_<묶음>.json`, 미리보기 `_pv_<묶음>_*.png`
- 저장소에 넣기: `python3 publish.py <빌드 출력 폴더>` → `manifest_<묶음>.json` 을 합친 `manifest.json` 과 모델·텍스처를 `Graveyard` 로 복사

## 묶음과 소품 (지금 manifest.json, 87종)

| 묶음 (`assets_<묶음>.py`) | 수 | 소품 | 지금 저장소 판 |
| --- | --- | --- | --- |
| ruins | 11 | altar, arch_ruin, fence, fence_gate, lantern, pillar_a, pillar_b, rubble, stair_ruin, wall_ruin_a, wall_ruin_b | **pillar_a·pillar_b·wall_ruin_a 는 2단계 D 방식 A 새 판** (아래 '2단계 D 형태 재설계'). 나머지는 예전 방식 (v2) |
| graves | 11 | bone_pile, candles, coffin, grave_cross, grave_obelisk, grave_slab_a, grave_slab_b, grave_slab_c, grave_sunken, grave_tomb, skull | 예전 방식 (v2). grave_slab_a 2단계 D 시범은 검토가 갈려 old |
| landmarks | 8 | bridge_ruin, cathedral_ruin, crypt, gate_great, statue_angel, statue_reaper, watchtower_ruin, well | 예전 방식 (v2). 블록 석조 6종은 2단계 D 방식 A 로 다시 만들어 봤지만 모두 old |
| nature | 14 | cliff_a, cliff_b, cliff_c, dead_tree_a, dead_tree_b, dead_tree_c, log_fallen, rock_a, rock_b, rock_c, rock_flat, roots, stump, tree_giant | 예전 방식 (v2). rock_b 2단계 D 시범은 old |
| bones | 6 | bone_spike, bones_scatter, dragon_claw, dragon_ribs, dragon_skull, dragon_spine | 예전 방식 (v2) |
| foliage | 12 | bramble, bush_dead, fern_a, flower_lily, grass_a, grass_b, grass_dead, lotus_glow, mushroom_glow, mushroom_toxic, reed, weeds | 굽지 않는 식물 (잎 아틀라스) |
| scenes | 16 | banner_torn, brazier, campfire, cart_broken, gallows, hanging_cage, iron_fence, mausoleum_small, obelisk_chained, sarcophagus, shrine_roadside, skeleton_remains, soul_crystal, standing_stone, stone_wall_low, tent_torn | v3 (아래 'scenes 묶음') |
| clutter | 6 + 3 | bones_bits, leaf_litter, mushrooms_glow, pebbles_a, shrub_dry, twigs_a + 땅 덮개 heath_mound, thistle, tussock_tall | 잡동사니 6: v3, 지형 detail (pebbles_a 는 kfix 판). 덮개 3: 굽지 않는 Foliage (2단계 D). 덮개 `bracken` 은 빌드되지만 publish.py 가 옮기지 않는다 (`OFF` 목록, 월드에서도 끔, 아래 '중간 키 땅 덮개') |

- kind: prop 46 · landmark 10 · scatter 8 (= 일반 64) · tree 8 · detail 15 (풀 6 + 땅 잡동사니 6 + 땅 덮개 3). 광원(META light) 19, 그중 `far` 140 인 등대 빛 5 (brazier, campfire, mausoleum_small, shrine_roadside, soul_crystal).
- META `detail` 을 적은 것은 scenes 16종뿐이다. 나머지는 이름·tags 로 정한다 (아래 META).
- `assets_test.py` 는 시험용 묶음이라 manifest 에 없다.
- 2단계 C v3 시범(묘비·바위·고목·블록 석조)의 결정은 15개 모두 "old" (이전 판). 2단계 D 형태 재설계의 결정(작업 보관 `kit_v3d/_decision.json`)은 블록 석조 12종 중 **pillar_a·pillar_b·wall_ruin_a 만 "new"**, 묘비·바위 시범은 old. 이유는 아래 각 절.

## 미술 기준 (가장 중요)

애니풍 **다크 판타지**. "정으로 깎은 고급 스타일라이즈드" — 손칠 판타지 게임의 돌처럼 **큰 면은 평평하게, 모서리는 또렷하게**.
녹은 밀랍·점토처럼 울퉁불퉁하고 흐린 표면은 실패다. 가까이(1~2m)에서 봐도 아래 네 가지가 지켜져야 한다.

1. **형태**: 넓은 면은 평평하고 얕은 평면 끌 자국(chisel)으로 작은 평면들이 보인다. 모서리는 곧고 날카롭다. 깨진 곳은 평면으로 쳐낸
   각진 자국(chip, slice_rock, chunk). 큰 진폭의 둥근 굴곡(lumps)·고리 모양 금(fissure)·물결치는 턱은 쓰지 않는다.
2. **선명함**: 텍스처 크기와 텍셀 밀도는 아래 '예산' 표를 따른다 (작은 소품 1024 로 **550 px/m 이상**, 중간 350 px/m 이상,
   큰 구조물 200 px/m 이상) — 중간·큰 것의 1~2m 근접은 Unity 디테일 맵(`detailtex.py`, URP Lit Detail)이 맡는다. 빌드 로그 `TEXEL` 줄로 확인한다.
3. **색 (손칠)**: 위는 밝고 아래·틈은 깊은 보라, 닳은 모서리는 밝은 선, 블록마다 색조가 다르다(차가운 청색 ↔ 보랏빛·따뜻한 회색).
   이끼는 위를 향한 면과 위쪽 틈에 가장자리가 또렷한 덩어리로, 땅 쪽은 흙물과 기어오르는 이끼. 붓 자국·잔 점은 낮은 대비로.
4. **굽기 흠 없음**: 검은 얼룩·검은 줄·이음매·자홍 테두리·흰 보풀 테두리가 없어야 한다 (로그 `BAKE ... miss 0.000% steep 2% 미만`, `WARN BAKE` 없음).

- **실루엣**: 완벽한 직선·대칭 금지. 기울고, 깨지고, 빠지고, 무너진 곳이 있어야 한다. 단, 형태가 무엇인지는 한눈에 읽혀야 한다.
- **음산함 + 화려함**: 전체는 어둡고 낡았지만, 영혼 발광(보라 `Glow_Soul`, 창백한 청록 `Glow_Spirit`)이 군데군데 강하게 빛난다. 덩굴·이끼·거미줄로 버려진 세월을 보여 준다.
- 매 소품마다 **이전 판과 나란히 가까이·중간 거리로 렌더해서 직접 보고** 판단한다 (`compare.py`).
  "녹은 밀랍 같다", "흐리다", "검은 얼룩", "모서리가 뭉개졌다", "장난감 같다" 중 하나라도 보이면 고친다.

## 좌표·크기 규칙

- 단위 m, Z 위, **앞면은 -Y** (묘비 글자, 문, 석상 얼굴이 -Y를 향한다)
- 원점 = 바닥 중심 (z=0 이 땅). 땅에 묻히는 부분은 z<0 으로 조금 내려도 된다 (META.sink 로도 조절)
- Unity로 가면 앞면(-Y)이 Unity의 +Z를 향한다. 배치 회전은 월드 생성기와 Unity 도구가 처리한다

## 예산

| 크기 | 예 | LOD0 삼각형 | 텍스처 | 텍셀 목표 |
| --- | --- | --- | --- | --- |
| 작은 소품 (가장 긴 변 1.5 m 미만) | 묘비, 해골, 양초 | 600~4,000 | **1024** | 550~650 px/m (`uv_weight` 로 앞면에 더) |
| 중간 (1.5~5 m) | 기둥, 석상, 바위, 죽은 나무 | 750~9,000 | 2048 | 350~450 px/m, 나무 줄기 밑동 500 이상 + 디테일 맵 |
| 큰 구조물 (5 m~) | 벽, 납골당, 성당 폐허, 절벽 | 10,000~30,000 | 2048 | 200 px/m 이상 + 디테일 맵 |
| 식물 (굽지 않음) | 풀 덤불, 꽃, 버섯 | 100~1,500 | 아틀라스 공유 | — |

- **텍스처 크기 규칙** (저장소 Git LFS 1 GB, Graveyard 폴더 합계 300 MB 안): 가장 긴 변 1.5 m 미만 1024, 그 밖 2048, **4096 금지**.
  `finish3(size='auto')`(기본)가 규칙대로 고르고, 2048 보다 큰 값을 주면 2048 로 낮추고 `WARN tex` 를 찍는다.
- 노멀 PNG 는 저장할 때 최대 압축한다 (`save_png` → `png_max`: PIL optimize + compress_level 9, Blender 기본보다 15~20% 작다). 로그 `FILES` 줄에 kB.
  v3b 시범 파일 크기(albedo / normal): 묘비 1024 136 kB / 1.1 MB, 바위 2048 0.5 / 2.7 MB, 벽 2048 0.9 / 4.6 MB, 나무 2048 0.7 / 5.2 MB.
  잔결이 많은 노멀맵(껍질·벽)이 크다 — 소품 하나 평균 4 MB 로 잡으면 62종 ≈ 250 MB.
- **LOD 규칙** (`finish3` 의 `lod_rule`, 기본 켬. 로그 `LODRULE`): 본체(Main) 삼각형이
  - 1,000 미만(깨끗한 저폴리 석물·바위): LOD1 은 본체를 줄이지 않고 잎·덩굴·풀 카드만 뺀다. 잎이 없으면 LOD1 을 만들지 않는다
    (깨끗한 저폴리를 35% 로 줄이면 실루엣·단단한 모서리·UV 이음매가 무너진다).
  - 1,000~3,000: LOD1 비율을 0.6 이상으로.
  - 그 밖: LOD1 0.35, 큰 것은 LOD2 0.12 (`finish3(..., lod1=0.35, lod2=0.12)`).

## 만드는 과정 (kit.py, v3b · v3c)

v3 함수는 새 이름으로만 들어 있다. 예전 함수(`sculpt`, `paint`, `STONE_LAYERS`, `finish` 기본 인자)는 그대로라 v3 로 바꾸지 않은 묶음도 그대로 빌드된다.
v3b 는 시범 4종(grave_slab_a, rock_b, wall_ruin_a, dead_tree_a)을 검토 지적에 맞춰 다시 만들며 고친 판이다. 새 기능은 모두 선택 인자·새 함수다.
v3c 는 그 마무리다: 묘비에 세월(큰 깨짐·빗물 때·이끼·흙물), 바위의 위장무늬·모서리 보풀 제거, 나무 골의 흰 보풀·검은 점 제거.

```python
from kit import *        # 주의: sc 는 init 뒤에 생기므로 kit.sc 또는 link(o) 를 쓴다
rng = random.Random(7)
# 1. 조립: 깨끗한 형태 (bmesh 상자·윤곽 기둥, 바위는 facet_mass). 모서리를 평면으로 쳐낸다
body = join([box(...), ...])
chip(body, rng, 14, (0.03, 0.08), bite=0.38)
low_src = copy(body)                          # (석물) 저폴리 바탕 = 큰 깨짐까지만, 새김·얇은 떨어짐은 노멀맵으로
cut(body, [...])                              # 판 면·십자가 (boolean)
esrc = copy(body)                             # 닳은 모서리를 찾을 형태 (글자·금 새기기 전)
engrave_v(body, strokes, (0, -1, 0), 0.011, 0.007)   # 글자·선·긴 금은 V 자 홈 (vgroove)
# 2. 조각: 블록 번호 → 리메시 + 원래 표면에 되붙임(평평한 면·날카로운 모서리) → 조각 층
carve(body, 0.0025, *STONE3(1.0), seed=11, edge_from=esrc)
# 3. 칠: 손칠 재질 (위 밝고 아래·틈 보라, 닳은 모서리, 블록마다 색조·밝기, 이끼, 흙물, 지의류)
set_mat(body, paint3("이름", 'stone', h=1.1, k=1.0, edge_mode='attr', moss=0.45, moss_low=0.7, moss_low_h=0.4))
# 4. 저폴리 (석물: 깨끗한 형태에서. 붙은 조각은 union 으로 합쳐 속에 묻힌 면을 없앤다)
low = lowpoly(low_src, z=-0.015)
# 5. 굽기 우리(cage, 단단한 모서리에서 쪼갬) + UV 다시 배치 + 빈 곳 메우기 + LOD 규칙 + FBX
finish3("이름", [body], [low], extras=[...], cage=0.006, hard=55)     # size='auto' → 1024/2048
```

### 종류별 권장값 (v3b·v3c 시범, 묘비·바위·나무는 k6 시범 2회차 값)

| 종류 | 형태·저폴리 | carve | 칠 (paint3) | finish3 |
| --- | --- | --- | --- | --- |
| 작은 석물 ~1m (묘비·십자가) | `lowpoly(새김 전 형태)`, **큰 깨짐 한 군데 + 옆선 깨짐 하나**(저폴리 전에), 금 4~5줄 | 0.0025, **`edge_from=판·홈을 파기 전 사본`**, 그 뒤 `drip_attr` | `edge_mode='attr'`, **edge 0.5 / edge_gain 0.42 / edge_break 0.45**, cavity 0.9, stains 0.6, moss 0.7(올리브), contrast 0.22, gain 1.55, shadow (0.13,0.115,0.17) + `blotch` 1.0 + **`weather3`(rain 1.0·mud 1.0·moss 1.0·moss_top 1.0·groove 1.0·mottle 0.6) + 밝은 mottle 한 번 더** (k6) | cage 0.006, hard 55, `uv_weight`(앞면 1.0, 뒷면 0.65, 받침 0.7) |
| 블록 많은 석조 (벽·아치·계단) | `ashlar(..., damage=(0.14, rng))` → `carve(base=True)` → `low_of` | 0.009, `STONE3(1.25, 1.2, 0.6)` | piece_var 1.0, **piece_val 0.15**, **grime 0.85** (grime_h 0.16), edge_w 0.022 / edge_gain 1.35, ao 0.45, lichen 0.4 (wall_ruin_a). 묶음 전체는 **`paint_block3`** (아래 k7b) | cage 0.01 / reach 0.1, **uv_margin 0.001**, lod2 0.12 |
| 바위 2~4m | `facet_mass` + (쐐기 틈) + `chip_convex` + **`grain_steps`(결 셋, 큰 5) → `clean_solid(0.05)` → `lowpoly` → 잔 `grain_steps`(18, 틈 안 제외) → `clean_solid(0.02)`** (k6) | 0.005, `mode='octree'`, 얕은 lumps + 굵은 금 2층, **`store='hgt'`**, 그 뒤 `drip_attr` | **ROCK_GREY(회청), facet_var 0.42 / facet_hue 0.1, light 0.5, grain 1.0, grit 0.6, veins 1.0, hcav 0.9, pocks 1.0 (scale 12, 0.009 m)**, edge 0, lichen 0, moss 1.0 올리브 + `weather3`(rain·mud·moss·groove·mottle) (k6) | cage 0.012 / reach 0.1, hard 38, flat_hard 6, **flat_smooth 2, despeck_n 0.3**, uv_angle 40, uv_margin 0.002 |
| 죽은 나무 | `tree_build(..., low_mode='tube', rho=tree_rho, **hstore='hgt', low_bury=True**)` (k6) | 0.006, `BARK3(1.0, depth=0.66)` | BARK_GREY, edge 0, lichen 0, cavity 0.55 / cavity_s 0.2, **hcav 0.7 (0.028 m), contrast 0.32, gain 0.83, hue_var 0.08, shadow·grad_dark 회갈** (맨나무 blotch 없음) | `fin=dict(cage=0.006, cage_reach=0.06, samples=8, margin=0, uv_margin=0.002, despeck_n=0.26, **blob_fix=0.5**)` |

- **석물 (묘비)**: 다듬은 앞면에는 칸 무늬 층(plates, chisel 칸)을 쓰지 않는다 — 거북등·유약 금처럼 읽힌다. 앞면은 긴 금 2~3줄(`crack_strokes` →
  `engrave_v` 0.0075/0.005) + 칠의 `tooling`(끌 자국 결). 뒷면은 조각 층에 `'face': (0, 1, 0)`(그 방향 면에만, `face_lo`/`face_hi` 로 경계)을 붙여
  거친 다듬 자국(chisel 5.5·16) + 잔 구멍. 글자·금 입술이 밝게 빛나면 흰 외곽선 장난감이 되므로 `carve(edge_from=새기기 전 사본)`.
- **블록 석조 (벽)**: 형태는 그대로 두고 칠로 세월을 넣는다. `piece_val` 블록마다 밝기 ±15%, 색조 띠(차가운 청색 ↔ 따뜻한 회색), `grime` 줄눈 바로 아래
  흙물·그을음(블록 꼭대기에서 흘러내린 세로 줄), 넓게 밝은 닳은 모서리, 오목한 곳 AO, 이끼·지의류 포인트. `ashlar(damage=(비율, rng))` 로 깨지고 이 빠진 블록.
- **바위**: 구(타원체)에서 출발하지 않는다 — `facet_mass`(20면체를 늘여 깊은 평면 16개로 깎고 모서리 모따기). 떨어진 자국은 **평면 바닥 + 40~45° 벽**
  (`spall_flat`, `step_spalls`)으로 파고 **저폴리에도 넣는다** (큰 면을 저폴리가 그대로 따라가 굽기 광선이 스치지 않는다). 조각은
  `carve(mode='octree')`(옥트리 리메시 = 모서리 위에 정점, 곧은 모서리) + `ROCK3`(아주 얕은 큰 굴곡 + 굵은 금 몇 줄 + 큰 평면 끌 면 `chisel=0.25`).
  칠은 `facet_var`(깨진 면마다 다른 톤)와 `edge_mode='attr'`(깨끗한 형태의 볼록 모서리까지 거리 = 곧고 고른 닳은 모서리).
- **나무**: `low_mode='tube'` — 저폴리를 가지마다 관 하나로 다시 찍고 원통으로 편다(이음매 하나, 섬 = 가지 하나, 이음매는 줄기 뒤·뿌리 아래·가지 위).
  `tree_rho` 로 텍셀 배율(줄기 밑동 1.0 → 위·뿌리 끝·가지·잔가지 0.22), 원본은 가지마다 따로 깎고 서로 닿지 않는 가지끼리 무리를 지어 따로 굽는다
  (`bake_groups`: 가지 이음매의 극단 법선·검은 점 방지). `BARK3` = 세로로 긴 껍질판(폭 15 cm, 길이 그 5~6배) + 깊은 골(2~5 m 에서 읽히는 굵기).
  잔결은 Unity 디테일 맵(wood). 회색 큰 얼룩(blotch 0.9) 은 솜뭉치처럼 보여 쓰지 않는다.
- `paint3` 의 v3b 인자: `piece_val`(블록 밝기 ±), `grime`/`grime_h`(줄눈 아래 그을음), `edge_gain`, `contrast`/`gain`/`pivot`(명암 대비·전체 밝기),
  `facet_var`/`facet_scale`(면마다 톤), `edge_mode`('bevel' | 'attr'), `lichen`/`lichen_color`/`lichen_scale`(지의류: 작고 가장자리가 또렷한 반점),
  `moss_patch`(이끼 덩어리 크기). 기본 `contrast=0.15, gain=1.1` 은 albedo 를 sRGB(Standard)로 저장하게 된 뒤 이전 판 밝기에 맞춘 값이다.
- `paint3` 의 v3c 인자: `strata`/`strata_scale`/`strata_tilt`(자연석 돌 결 줄무늬, 큰 잡음으로 짙어졌다 옅어졌다), `rain`/`rain_h`/`rain_color`
  (꼭대기에서 흘러내린 빗물 때: 줄마다 길이가 다른 3~5 cm 세로 줄, 옆면만, 곱하기), `splash`/`splash_z`/`splash_h`(받침·땅과 만나는 곳 위로 튄 흙물 띠),
  `cavity_s`(좁은 AO 그늘 세기 — 깊은 골 입술의 AO 표본 잡음이 검은 점이 되면 낮춘다).
- `finish3(..., flat_hard=화소)` (v3c): 단단한 모서리(= UV 이음매) 둘레 그 폭의 띠를 두 그림 모두 그 섬 안쪽 값으로 다시 메운다(`regrow_hard_band`,
  로그 `FLATHARD`). 옥트리 리메시 원본의 모서리는 복셀 톱니라 광선이 스치며 띠 안에 빗살이 생긴다 — 저폴리 모서리가 단단하니 띠를 지워도 모서리는
  또렷하다. 칠한 모서리 빛(edge)도 함께 지워지므로 모서리 빛이 필요한 석물(묘비)에는 쓰지 않는다. 각진 바위·절벽 6 (2048 기준).
- **k6 (시범 2회차) 새 도구** — 62종에 넓히려고 만든 것 (시범이 끝내 통과하지 못해 넓히지 않았다. 새 소품·다음 시도에 쓴다):
  - `clean_solid(o, min_thick, …)`: 저폴리 사본을 뜨기 **전에** 형태 검사. 떨어진 조각(연결 성분 부피 `min_vol`·가장 큰 것의 `rel_vol` 미만)을 지우고,
    표면 점마다 안쪽 두께 < `min_thick` 이고 두 면이 마주보는(날 사이각 57° 미만) 얇은 판·날·가시를 무리 지어 볼록 껍질로 잘라낸다.
    두툼하게 넓은 무리(맞닿은 두 덩어리의 목)는 건너뛴다(`max_span`, 로그 `CLEANSKIP`). 로그 `CLEAN … thin_before/after % … vol`.
  - `grain_steps(o, rng, n, joints, size, depth, wall, …, spacing, where)`: 결(서로 거의 직각인 균열 방향 2~3개)에 맞춘 평면 바닥 계단 턱.
    큰 계단(0.35~0.6 m, 5~9 cm)은 저폴리 전에, 잔 계단(0.12~0.24 m, 2~3.5 cm)은 뒤에(노멀맵). 깊은 틈 안쪽은 `where` 로 뺀다.
  - `weather3(mat, h, …)`: paint3 위에 얹는 세월 — 위→아래 빗물 때(`drip_attr` 의 'dtop' 으로 그 자리 윗변·깨짐 아래에서 시작, 줄 폭·간격 들쭉날쭉,
    `rain_cover` 비율의 윗변에서만), 아래→위 흙물(`mud`, 회갈색)·이끼(`moss`, 올리브)·윗면 이끼(`moss_top`), 홈에 고인 때(`groove`, 좁은 AO),
    넓은 물때 얼룩(`mottle`, 두 번 부르면 어두운·밝은 얼룩 둘). 색은 최종 albedo 값(선형).
  - `paint3` 의 k6 인자: `edge_break`(모서리 빛 통째로 끊는 비율), `hcav`/`hcav_attr`/`hcav_d`/`hcav_color`(carve·surface 의 `store='hgt'` 깊이로 금·골을
    표본 잡음 없이 어둡게), `grit`(아주 잔 알갱이), `veins`/`vein_scale`/`vein_tilt`/`vein_cover`(결 따라 가늘고 어두운 금), `pocks`/`pock_scale`/`pock_depth`
    (정 자국 — 칸마다 얕은 오목 면을 노멀에), `facet_hue`(면 방향 색조 세기, 0 이면 밝기만).
  - `finish`/`finish3` 의 k6 인자: `flat_smooth`(flat_hard 띠를 3x3 평균으로 고름), `blob_fix`(albedo 가 둘레 중앙값의 그 비율보다 어두운 400 화소 이하
    덩어리를 두 그림 모두 둘레 값으로 메움 — 깊은 껍질 골의 검은 렌즈·구멍 점, 로그 `BLOBFIX`).
  - `tree_build(..., hstore='hgt', low_bury=True)`: 껍질 골 깊이를 속성으로(칠에서 hcav), 가지·뿌리 시작 고리를 부모 속에 완전히 묻고 막는다
    (역광에서 가지 이음매의 검은 쐐기 틈).
- **밝기 맞추기**: 소품마다 `compare.py` 게임 시점 로그 `LUM` 의 평균을 이전 판 ±10% 안으로 (`gain` 으로). 대비(p90)는 이전보다 크게.
  k6 부터는 검토자 도구(`review.py` F3·F6·B3·R3)로 앞빛·뒤 그늘 둘 다 맞춘다. 칠 색은 UV 섬 안쪽 채도 이전 +10% 이내·파랑 치우침 +0.02 이내(`uvstats.py`).
- `finish3(..., size='auto', cage=push, cage_reach=…, hard=각도, uv_margin=…, uv_weight=…, samples=8, split_cage=True)`:
  - 굽기 우리: 저폴리 정점·면 가운데에서 법선으로 광선을 쏴 원본이 바깥에 있으면 그만큼 + push 부풀린 사본.
  - **split_cage** (기본 켬, hard 가 있을 때): 단단한 모서리에서 저폴리 사본을 쪼갠 뒤 우리를 만들어 굽는다. 쪼개지 않으면 모서리 정점의 우리가 양쪽 면 법선의
    평균으로 부풀어, 좁은 면(모따기·떨어진 자국 벽)에서 광선이 옆 면으로 비껴 맞아 빗살 무늬(흰 점선 + 검은 점)가 생긴다.
  - 저폴리·우리는 광선에 안 보이게 하고, `paint3` 의 AO 는 자기 객체만 본다. 여백 없이 굽고(자홍으로 채워 둔 그림) 빈 곳은 섬마다 자기 가장자리 색으로 넓힌 뒤 메운다.
  - 노멀맵에서 70도 넘게 누운 법선은 세운다 (`clamp_normals`, 로그 `steep %`).
  - `uv='keep'`(저폴리에 이미 있는 UV, 나무 원통 전개), `uv_weight`(섬마다 텍셀 배율), `bake_groups`(무리별 굽기), `probe`(로그 줄 더).
  - albedo 는 sRGB 그대로 저장한다 (예전 `_save_jpg` 는 AgX 보기 변환이 입혀져 밝은 색이 바래 있었다).
- **로그 읽기** (빌드 로그에서 확인할 것):
  - `TEXEL 이름 px/m … uv_fill … tex … low1.5m …` — uv_fill 0.45 이상. 나무는 `TEXEL_TRUNK … base px/m` 500 이상.
  - `BAKE … miss % steep % rim % rim_soft % inner %` — miss 는 0, **steep 2% 미만**. rim = UV 섬 경계 4 화소 띠 안에서 노멀 z<0.6 인 비율
    ('miss 0%' 가 못 잡는, 비스듬히 스친 광선의 흰·검은 테두리), rim_soft = 그 가운데 단단한 모서리 둘레를 뺀 것, inner = 섬 안쪽의 같은 비율.
  - `WARN BAKE …` — steep 2% 초과, 또는 rim_soft 5% 초과이면서 inner 의 1.5배 초과(테두리가 안쪽보다 나쁘다). 고칠 때까지 결과물로 쓰지 않는다.
  - `UVPACK`, `CAGE … max`, `SPLITCAGE … sharp`, `LODRULE`, `FILES … albedo_kb … normal_kb`, `PIECES`.
- **비교 렌더** (`compare.py`): `blender -b -P compare.py -- <이전 폴더> <새 폴더> <이름> <출력 접두사> [near=x,y,z,거리,방위,앙각] [views=near,mid,game,back] [ref=이름]`
  → `_near.png`(1~2 m), `_mid.png`(전체), `_back.png`(뒤), `_game.png`(**게임 시점**: 눈높이 1.7 m 카메라, 3 m·6 m, 월드 룩 도구의 달빛·주변광·노출,
  `ref=` 로 이전 폴더의 다른 소품을 옆에 세워 붕 뜨는지 본다). 여러 장 모으기: `compare.py -- --sheet <출력> <그림…>`.
- 빠른 반복: 환경 변수 `KIT_FAST=1` 이면 텍스처 512·표본 4로 굽는다 (칠·밝기만 볼 때, 결과물로 쓰지 않는다).

### 피할 것 (v3·v3b 를 만들며 겪은 것)

- **값이 뚝 끊기는 조각 층**(plates, soft 를 줄인 terrace): 복셀 격자에 톱니. 다듬은 면의 plates 는 거북등처럼 읽힌다 → 이어지는 층(chisel, cracks)이나 V 홈 금.
- **fissure**: 잡음 등고선이라 작은 고리(녹은 밀랍 무늬) → cracks.
- **벽이 수직인 새김 상자**(stroke_box): 글자 테두리가 1화소 검은 점선 → `vgroove` / `engrave_v`.
- **바위에 잔 주파수 chisel**(scale 7 이상)·pits: 칸 경계마다 접힌 능선 → 구겨진 종이·은박지, 물집 같은 고리. 바위는 `ROCK3`(chisel 은 큰 칸만).
- **구(타원체) 바탕 바위**: 깎아도 둥근 덩어리에 판을 붙인 모양 → `facet_mass`.
- **구 커터 spall + 저폴리는 spall 전 형태**: 벽이 수직인 깊은 자국을 광선이 비스듬히 스쳐 흰 보풀·검은 톱니 → 평면 spall(벽 40~45°)을 저폴리에도 넣는다.
- **바위에 복셀 리메시 + 되붙이기**: 비스듬한 모서리가 계단처럼 놓여 닳은 모서리 빛이 찢어진 종이 테두리 → `carve(mode='octree')`.
- **모든 모서리를 같은 굵기로 밝게**: 외곽선을 그린 장난감 → edge 0.45~0.8, edge_w 1 cm 안팎, 글자·금은 `edge_from` 으로 뺀다.
- **큰 지의류·회색 큰 얼룩**: 흰 물감 자국·솜뭉치 → lichen_scale 20 안팎, 어두운 색.
- **넓은 면에 고르게 찍힌 지의류 반점**(바위 lichen 0.55): 위장무늬 → 바위·나무는 lichen 0. 이끼는 윗면·틈에 큰 덩어리(moss_patch 1.5),
  넓은 옆면은 `strata`(줄무늬)·stains(얼룩)로 돌색만 바꾼다.
- **각진 바위 모서리 빛 + 옥트리 원본 모서리**: 모서리마다 얇은 밝은 보풀 줄 → edge 0 + `flat_hard`.
- **나무껍질에 베벨 모서리 빛**(edge_mode 'bevel', 표본 8): 골을 따라 들쭉날쭉한 흰 보풀 줄. 좁은 AO 를 세게 쓰면 골 입술에 검은 점 → edge 0, cavity_s 0.2.
- **깨끗하게 다듬기만 한 묘비**: 버려진 묘지에서 새것처럼 보인다 → 큰 깨짐 한 군데(실루엣, 저폴리에도) + 깨짐에서 뻗은 가는 금 + 윗변·받침 이끼 +
  빗물 때(rain) + 받침과 만나는 곳 흙물(splash) + 물때 blotch. 빗물 줄이 1 cm 로 잘면 가까이서 나뭇결처럼 읽힌다 (3~5 cm).
- **둥근 윗변의 어깨를 커터 하나로 깨기**: 어깨가 이미 낮아 거의 물지 못한다 → 윗변에서 10~15 cm 안쪽까지 들어가는 윤곽으로.
- **나무 저폴리를 리메시 + smart_project**: 섬이 수천 개, 텍셀 반토막, 껍질 결이 섬마다 끊긴다 → `low_mode='tube'`.
- **나무 원본을 하나로 합쳐 한 번에 굽기**: 가지 이음매에 극단 법선 → 검은 점 → `bake_groups`.
- **큰 조각(수 cm)까지 들어간 리메시에서 저폴리 줄이기**: 면이 구겨져 UV 섬이 수천 개 → 조각 전 바탕(`carve(base=True)`)에서.
- **섬이 수백 개인데 uv_margin 0.003 이상**: 여백이 텍스처를 절반 넘게 먹는다 (벽 0.27 → 0.001 로 0.47~0.52).
- **우리를 쪼개지 않고 단단한 모서리 굽기**: 좁은 면에 빗살 → `split_cage`(finish3 기본).
- **(k6) 칠한 모서리 빛을 판 테두리·십자가 입술까지**: 끊김 없는 흰 선 = 선 그은 스티커 → `edge_from` 은 판·홈을 파기 **전** 사본, edge 0.5 / edge_gain 0.42 /
  edge_break 0.45 (albedo lum>0.7 0%).
- **(k6) 불리언으로 깎은 바위를 검사 없이 굽기**: 떠 있는 얇은 판·가시 → `clean_solid`. 무리 넓이 제한이 없으면 두 덩어리가 맞닿은 목을 볼록 껍질로 잘라
  옆 바위 하나가 통째로 사라진다 (`max_span`).
- **(k6) 잔 계단을 깊은 틈 안에까지**: 유리 조각처럼 깨진 틈 → `grain_steps(where=…)`.
- **(k6) 채도만 낮춘 회색 돌**: 밝기 평균이 같아도 보라 월드 조명 아래 이웃 이전 소품(파랑 보라)보다 희게 떠 '깨끗해' 보인다 → 회청색(파랑 치우침 0.05~0.08).
- **(k6) 깊은 골만 아주 검게(hcav 0.85, 거의 검정)**: 짧은 가로 골이 구멍 점(얼굴 무늬)으로 읽힌다 → 0.7, 덜 검게.

### 블록 석조 묶음 v3 (k7b): wall_ruin_a 레시피를 넓힌 것 — 통과 못 함, 11종 모두 이전 판

> 2단계 D 에서 이 묶음은 다른 방식('옛 판 다듬기')으로 다시 넓혀 pillar_a·pillar_b·wall_ruin_a 가 새 판이 됐다 (아래 '2단계 D 형태 재설계'). 이 절은 v3 (k7b) 기록이다.

- 상태 (2026-11-29, 3회차까지): ruins 5종·landmarks 6종 모두 '이전 판보다 확실히 낫다'가 아니어서 "old". 레시피를 낸 wall_ruin_a 도 kfix·kr4 뒤 "old" (아래 kfix 절).
  원인: (1) paint3 마지막 배율 gain × pivot^−contrast (contrast 0.2·gain 1.6 → 2.54 배) 때문에 이끼 없는 맨 돌·윗면이 흰 서리·라벤더 막처럼 떴다.
  (2) 이전 판이 나아 보이는 큰 까닭은 색이 아니라 블록 면의 깎은 금·깨짐·홈이다 (알베도 hf 이전 0.07~0.085, 새 판 0.01~0.03). 칠로는 메우지 못한다.
  다시 한다면 형태(STONE3 carve 에 블록 면 금·모서리 깨짐)부터. 아래는 그때 쓴 레시피 기록이다.

- 대상: ruins 의 wall_ruin_b·arch_ruin·stair_ruin·pillar_a·pillar_b, landmarks 의 crypt·cathedral_ruin·bridge_ruin·watchtower_ruin·gate_great·well
  (돌 부분만. 쇠문·쇠창살·나무 들보·밧줄·두레박은 이전 칠 그대로 같은 텍스처에 굽는다).
- 형태는 이전 판 그대로 (크기 ±5%, 걷는 면 높이 같음). `sculpt` → `carve(voxel, *STONE3(k, wear=1.2, cracks=0.6), base=True)`,
  저폴리는 되붙이지 않은 바탕에서 `low_of(base, …)` (큰 랜드마크 중 이전에 `low_coarse(조각 전 사본)` 을 쓰던 것은 그대로).
  ruins 의 `ashlar` 벽에는 `damage=(0.14 안팎, 따로 받은 rng)` (블록 배치는 같다).
- 칠: `paint_block3(name, h=높이, k=무늬 배율, …)` = `kit.BLOCK3_PAINT` (wall_ruin_a 값 + 남은 손질). 큰 건물은 `dirt_h`·`moss_low_h`·`grime_h`·`edge_w` 를 키운다.
  - 줄눈 아래 때: 파랑 보라 → 회갈색 `grime_color=BLOCK3_GRIME`. 빗물 자국은 `streaks_cover=0.35` (블록 일부·군데군데만 — 같은 세로 빗금이 모든 블록에 깔리지 않게).
  - 이끼: 짙은 올리브 `BLOCK3_MOSS` (gain·대비를 곱한 최종 알베도 명도 0.2 안팎, hue 90~115°). paint3 뒤에 얹는 덧칠(`moss_low` 도우미)은 `BLOCK3_MOSS_LATE`.
  - wall_ruin_a 와 다른 값: gain 1.5 (이끼가 짙어져 어두워진 만큼), piece_var 0.65·hue_var 0.3·틈 그늘 (0.15, 0.11, 0.25) (채도 이전 +10% 안),
    edge_gain 1.05 (lum>0.7 흰 화소 0.2% 안), moss_low 0.55.
- 굽기: `finish3(…, cage=0.01~0.02, cage_reach=이전 extr × 1.5, uv_margin=0.001, far_extras=…)`. `far_extras` (k7b 선택 인자): 마지막 LOD 에는
  발광 부품만 남기고 덩굴은 뺀다 (예전 `finish_lm` 과 같은 규칙). 텍스처는 `size='auto'` 규칙 (가장 긴 변 1.5 m 이상 2048).
- 큰 랜드마크는 2048 한 장이라 텍셀이 낮다 (수십 px/m). 근접은 Unity 디테일 재질 stone 이 받친다 (META 에 detail 이 없어도 이름·tags → stone).

### 묘비·석물 묶음 v3 (k7a): grave_slab_a 칠 3회차 — 통과 못 함 (kfix 4회차도), B 묶음은 코드만

- 상태 (2026-11-29): grave_slab_a 를 두 번 빌드했지만 (A1·A2) 기준을 다 넘지 못해 B 묶음(grave_slab_b·c, grave_cross, grave_obelisk,
  grave_tomb, grave_sunken, altar)은 **빌드하지 않았다**. 코드(GRAVE3 조각 층 + `paint_grave3` + 뒷면 금)는 들어 있고 미리보기로 돌아가는 것만 확인했다.
  월드에는 이전 판(kit_out)을 쓴다 (`_decision.json` 은 "fix" 였다가 kfix 4회차·독립 검토 kr4 뒤 "old" 로 확정).
- 형태: 앞면은 다듬어 매끈하게(결은 칠의 tooling), 뒷면은 칸 없는 잡음 굴곡 + 잔 알갱이 + **실제 V 홈 금** (`face_cracks()` / grave_slab_a 는
  금 6줄 + 얇은 떨어짐 3). chisel·pits 층(보로노이 칸)은 쓰지 않는다 — 뒷면 달빛에서 거북등 판·리벳 박은 철판이 됐다 (k6r).
  사방이 보이는 것(오벨리스크·석관·제단)은 `GRAVE3(k, face=None)`.
- 칠 `paint_grave3(name, h, k, gain_k=…, weather=…, back=…)` = paint3(`GRAVE3_PAINT`) → 짙은 얼룩 둘(`GRAVE3_MOTTLE`) →
  뒷면만 짙은 얼룩(`face_mottle`, `GRAVE3_BACK`) → weather3(`GRAVE3_WEATHER`) → 무늬를 옮긴 빗물 한 번 더.
  - 이끼: `GRAVE3_MOSS` 는 **최종 알베도(선형)** 색이다. paint3 이끼는 `moss_inverse()` 로 대비·gain 을 거꾸로 셈한다 (명도 0.17, hue 99° 로 나옴).
  - 얼룩 색: 청색 얼룩 (A1) 은 파랑 치우침 0.078, 회색 얼룩은 채도 0.10 으로 무너졌다. 연보라·회갈 얼룩이 채도 0.17·파랑 0.057 을 함께 맞춘다.
  - weather3 의 얼룩·흙물·이끼는 MIX (고정 색)라 gain 을 올려도 평균이 거의 오르지 않는다 (gain +12% → 평균 +4%). 평균은 덧칠 넓이로 맞춘다.
- A2 결과 (이전 kit_out 대비): 게임 시점 평균 ±3% 안 (G8 −0.4%, F3 −0.1%, K3 −2.9%, R3 −5.2%), 채도 0.171, 파랑 0.057, 이끼 0.173/99°,
  BAKE miss 0·steep 0.50%. **못 넘은 것**: 알베도 lum>0.7 0.30% (둥근 윗면 — paint3 `light` 위 밝기 × gain 2.5), p90 H9 +12%·B3 +11%·R3 −10.5%,
  장면 game 컷·S3 스치는 빛에서 이웃 이전 묘비보다 옅고 매끈해 보인다 (알베도 hf 0.015, 이전 0.032 — 이전 판은 앞면 전체에 풍화 금 그물).
- 다음에 할 것: (1) 앞면 형태 — 칸 없는 풍화(긴 금 그물 더, 판 테두리 따라 닳아 떨어진 자리, 얕은 떨어짐 여러 개). 칠로는 매끈함을 못 메운다
  (블록 석조 k7b 와 같은 결론). (2) 위를 보는 면의 밝기를 따로 누른다 (`face_mottle(face=(0,0,1))` 또는 `light` 낮추고 gain 은 덧칠 넓이로).
  (3) 빌드 전에 굽지 않은 원본 미리보기(작업 보관의 k7awork/pv.py, `patch=` 로 GRAVE3_* 값만 바꿔 봄)로 F3·K3·R3·ALBF·ALBK 를 맞춘다
      (미리보기 1분. 굽은 결과는 미리보기와 평균 0~4% 차이 — 앞빛은 같고 뒷면·그늘이 조금 어둡다).

### 바위·고목 시범 3회차 (k8): rock_b · dead_tree_a — 통과 못 함, C·D 묶음은 이전 판

- 상태 (2026-11-30): 3회차(마지막)도 '이전 판(kit_out)보다 확실히 낫다'가 아니어서 `_decision.json` 에 둘 다 **"old"**.
  C 바위·절벽(rock_a·rock_c·rock_flat·cliff_a·b·c·rubble)과 D 나무(dead_tree_b·c·tree_giant·stump·log_fallen·roots)는 넓히지 않는다.
  코드(아래 도구와 `ROCK8*`·`BARK8*` 값)는 저장소에 있고, 마지막 빌드는 작업 보관 kit_v3c 에 있다.
- 고친 것 (2회차 k6r 지적):
  - 바위: 정 자국 벌집(pocks)·고정 방향 veins 호랑이 줄 → `rock_fine` (칸 없는 결 턱 + 면마다 방향이 다른 드문 금, 노멀 홈과 같은 자리 어둡게).
    땅 가시 조각은 `_fill_neck`, 상자 홈은 `grain_steps(wall=42·40, tilt=10)`. 이끼는 최종 색 `ROCK8_MOSS` (명도 0.18, hue 100°).
  - 고목: 뿌리 '얼굴' = 줄기 무리의 굽기 우리가 reach 0.06 에 막혀 원본 속에서 광선이 출발 → `cage_reach=0.14` + `finish(backface_fix=True)`.
    껍질 둘째 옥타브 `bark_fine` (가지 방향 작은 판·가로 잔금·잔 붓결·판 테두리 입술), 채도 `tone_final(sat=0.75)` → 0.108.
- 못 넘은 것:
  - 바위: 큰 평면이라 빛·그늘 차이가 이전 판(둥근 덩어리 + 강한 노멀)보다 크다. 앞빛·역광을 +10% 안에 넣으면 뒤 그늘 R3 가 −12~−18%.
    장면(game·main 컷)에서 이웃 이전 소품보다 창백하고 매끈하다 (알베도 hf 0.028, 이전 0.058).
  - 고목: 8~10 m 에서는 이전과 거의 같고, 3 m 에서는 이전 판의 밝은 능선 그물이 더 또렷하다. 역광 B3 p90 +16%, 알베도 lum>0.7 0.32%.
- 새 도구 (kit.py — 모두 새 함수·선택 인자, 기본값이면 예전과 같다):
  - `rock_fine(mat, k, relief, rel_scale, rel_e, rel_steps, rel_d, grain2, cracks, crack_*, facet_scale, tone, rel_dark)`: 자연 깨진 면의 잔 형태.
  - `bark_fine(mat, k, attr='gdir', plates, plate_*, cross, cross_*, dark, bright, streak, streak_*, ridge, on_ridge, lip, lip_w, lip_color)`:
    껍질 둘째 옥타브. `on_ridge` = 큰 골 속 범프 줄임 (잔결 범프가 골 벽에 겹치면 steep 3.74% 였다 → 1.99%). `lip`·`streak` 은 색만.
  - `store_guide_dir(o, guide, name)` (tree_build(dstore='gdir')), `repair_backfaces` (finish(backface_fix=)), `side_tint(mat, axis, amount)`,
    `tone_final(mat, sat, gain)`. assets_nature: `_plane_cut`, `_fill_neck`, `tree_build(..., dstore=, bury_k=)`, `tree_low_uv(bury_k=)`.
- 배운 것:
  - weather3 의 `mottle_color` 는 최종 선형 색이다. 바위 알베도(선형 0.09)보다 밝은 (0.15, 0.148, 0.135) 를 올리면 얼룩이 오히려 바래게 한다.
  - weather3 덧칠(MIX)은 gain 을 받지 않는다 — gain 을 4% 올려도 평균은 1~2% 오른다.
  - `_plane_cut` 방향을 조금 바꾸면 뒤따르는 grain_steps 자리가 달라져 형태·밝기가 크게 흔들린다 (F3 −11~+15%). 형태를 정한 뒤에는 칠만 바꾼다.
  - 굽지 않은 원본 미리보기(작업 보관 k8work/pv.py, `patch=`)는 굽은 결과보다 앞빛 +2%, 뒤 그늘 R3 −4~5% 쪽으로 나온다.

### 검토 반영 (kfix, 2026-11-30): wall_ruin_a 채도 · grave_slab_a 4회차 · pebbles_a 다시

독립 검토 kr3 이 "fix"·needs_work 로 돌린 셋을 고쳤다. 모든 판단은 Blender Cycles 로 월드 룩을 흉내 낸 렌더로 했다 (Unity 미실행).

- **wall_ruin_a → 후처리 뒤 "v3" 로 했다가, 독립 검토 kr4 에서 "old" 로 되돌렸다 (2단계 C 최종: 이전 판. 2단계 D 에서 방식 A `wall_ruin_a_k10a` 새 판으로 바뀌었다 — 아래 절).** 처음 문제: 채도 0.278·파랑 치우침 0.103 이 이전 판(0.212·0.077) +10%·+0.02 를 넘어 예배당 장면에서 파란 새 벽돌로 떴다.
  굽은 알베도에 후처리만 걸었다 (선형 공간): 채도 25% 덜기(휘도 쪽으로 섞기, `tone_final(sat=0.75)` 과 같은 식) → 감마 0.97 (어두운 쪽만 살짝 올림)
  → sRGB 휘도 0.62 위를 부드럽게 누름 (`l' = 0.62 + (l−0.62) / (1 + (l−0.62)/0.06)`, 색 비율 유지).
  결과: UV 채도 0.220, 파랑 0.080, 명도 0.350 (이전 0.372), lum>0.7 0%. 장면 벽 영역 채도·파랑이 이전 판과 같다 (0.324/0.144 ↔ 0.321/0.140).
  **주의:** 코드(assets_ruins.py)는 그대로라 wall_ruin_a 를 다시 빌드하면 파란 판이 나온다. 다시 빌드하면 위 후처리를 다시 걸거나,
  칠 끝에 `tone_final(m, sat=0.75)` 을 넣고 확인한다.
  kr4 가 되돌린 까닭: 블록 윤곽은 또렷해졌지만 무너진 윗부분이 반듯한 덮개돌 줄이 됐고, 2~3 m 면이 구름 얼룩·파랑 보라 얼룩으로 흐리다 (알베도 hf 0.029, 이전 0.085).
  뒤 그늘 R3 평균 −12.7% 로 ±10% 를 넘고, 이웃 블록 석조 11종(모두 이전 판)과 결이 어긋난다.
- **grave_slab_a 4회차 → 여전히 "old".** `assets_graves.py` 의 `GRAVE_A_KFIX = True` 분기 (False 면 k7a A2 그대로):
  - 형태: 폭·깊이가 줄어드는 금 + 갈라진 가는 금 (`crack_tree` → `engrave_tree`, 굵은 금 둘 + 가는 금 셋), 가장자리가 불규칙한 얕은 떨어짐 여섯
    (`spall_soft` — 윤곽 22점 반지름을 잡음으로 흔든 커터, `spall` 의 곧은 변 다각형 대신), 앞면 칸 없는 잡음 굴곡·잔 알갱이 (coarse 층이라 'hgt' 칠에 안 들어감).
  - 칠: `GRAVE_A_KFIX_PAINT` (light 0.55 → 0.3, gain 2.3, contrast 0), 위를 보는 면 짙은 얼룩 `paint_grave3(top=…)` (kit.py 새 선택 인자),
    받침 옆면은 이끼 대신 회갈 올리브 흙물 (mud_h 0.38), 앞면 구름 얼룩을 줄이고 빗물 줄을 짙고 덜 고르게.
  - 고친 것: 알베도 lum>0.7 0.30% → 0%, p90 H9 +12% → +4%, B3 +11% → +5% (모든 뷰 +5% 안), 장면 game 컷의 흰 윗변이 없어졌다. BAKE miss 0·steep 0.59%.
  - 못 넘은 것: 장면 game 컷·S3 에서 이전 판(앞면 전체의 침식 골 그물 + 청록 이끼 받침)보다 여전히 옅은 연보라의 매끈한 판으로 읽힌다.
    알베도 hf 0.013 (이전 0.032, 목표 0.025), 채도 0.154 (k6r 권장 0.17~0.21 아래), p90 R3 −11%·Q5 −14%. 가는 금·얕은 떨어짐은 3 m 안에서만 보인다.
  - 다음에 한다면: 칠·작은 금으로는 이전 판의 '삭은 돌' 인상을 못 넘는다 (블록 석조 k7b·바위 k8 과 같은 결론). 이전 판처럼 앞면 넓이의 30% 이상을 덮는
    침식 골(폭 1~3 cm, 고리 없게 끊어진 잡음 등고선)과 그 골에 고인 이끼·때를 형태부터 넣어야 한다.
- **pebbles_a 다시 (kit_clutter 교체).** `assets_clutter.py` 의 `PEBBLE_KFIX = True` → `pebbles_a_kfix()` (False 면 k9 판):
  - 형태: `pebble_round_bm` — 납작한 타원체 위 층마다 흔든 고리 점(큰 돌 24점, 작은 돌 19점)의 볼록 껍질. 4~6면 각뿔 대신 깎은 듯한 둥근 덩어리,
    높이/폭 0.35~0.5, 35% 안팎 묻힘. 원본 잔 결은 칸 없는 잡음 굴곡·잔 알갱이·드문 얕은 패임 (chisel 빼고 금은 얕게).
  - 칠: gain 0.6 (`PEBBLE_KFIX_GAIN`), light 0.3, 모서리 빛 0.1, 지의류 0.12, 아래 1/3 흙물 (`weather3(mud=0.9, mud_h=0.022)`).
  - 결과: 알베도 명도 0.291 → 0.224, p95 0.401 → 0.328, 채도 0.084, 파랑 −0.012. 삼각형 168 → 266. BAKE miss 0·steep 0%.
    들판 렌더 (review_k7/field2.py 와 같은 판) 잡동사니 화소 p90 / 땅 p90: eye +19% → +8.5%, game +12% → +3%, far −2% → −6%.
    낮은 옆 달빛의 밝은 '종이 피라미드'는 없어졌다. game 시점에서는 땅보다 조금 어두운 젖은 돌로 읽힌다 (평균 −16%).

### 2단계 D 형태 재설계 — 방식 A '옛 판 다듬기' (k10a 시범 → k11 블록 석조 넓히기)

**무엇이 왜 이겼나.** 2단계 C 까지 v3(평평한 큰 면·곧은 모서리 + paint3 칠)는 또렷하지만 면의 잔 형태가 없어(알베도 hf 0.01~0.03)
'새 돌·플라스틱'으로 읽혀 블록 석조 11종·묘비·바위가 모두 이전 판(kit_out, v2)에 졌다. 2단계 D 는 칠이 아니라 형태로 두 방식을 나란히 시범했다.
- 방식 A (k10a): 이전 판을 만든 옛 함수(저장소 이력 그대로)에서 출발해, 같은 난수·같은 조각 씨앗(→ 블록 배치·무너진 윤곽·겹겹이 떨어진 턱·금이 옛 자리)은
  두고 흐물흐물한 까닭만 고친다: 고운 리메시를 원래 면에 되붙임(블록 면 평면·모서리 곧게), 조각 층을 또렷하게(`STONE_LAYERS_A`: 큰 굴곡 0.2 배,
  턱 굴림 0.35 → 0.12, 금 좁게), 꺾인 모서리 둘레는 조각을 덜기(`edge_fade`), 저폴리는 되붙이지 않은 바탕에서, 굽기는 우리(cage)·빽빽한 UV(텍셀 약 3.6 배)·AgX 저장.
- 방식 B (k10b): v3 에 형태 풍화(침식 골 그물·금·떨어짐)를 더한 것.
- 독립 검토 둘 (kr5s 게임 시점·장면, kr5c 2~3 m 깎인 품질): **wall_ruin_a 는 둘 다 A 를 골랐고 둘 다 '확실히 낫다'** (블라인드 game2 두 자름 모두 A).
  grave_slab_a 는 kr5s old / kr5c A 로 갈렸고 (이끼 23% → 5% 로 몸돌이 고른 연보라), rock_b 는 둘 다 '확실히 낫지 않음' (정면 겹 사각 턱, steep 3.45%).
  → 블록 석조 묶음만 넓혔다. 묘비·바위·고목은 이전 판 그대로.

**코드** (모두 새 함수·선택 인자라 기본값이면 예전과 같다. BUILDERS 는 2단계 D 통합(i3)에서 결정이 new 인 셋만 바꿨다 — 아래 '통합')
- kit.py k10a 절: `STONE_LAYERS_A`, `sculpt_a(…, base=[], edge_fade=(폭, lo))`, `_edge_src_all`·`edge_fade_put`, `surface(mask=)`·terrace `rise`,
  `paint(grit, grit_scale, grit_detail, grit_c, moss_ao, streak_xy)`, `stain`, `moss_band`, `MOSS_B`, `_save_jpg(keep_view)`, `finish/finish3(save_view='agx')`.
- kit.py k11 절: `refine_v2(globals(), 옛 함수, R)` — 옛 함수를 한 줄도 바꾸지 않고 돌리되 그 묶음 모듈의 전역 `STONE_LAYERS`·`sculpt`·`low_of`·`cut`·
  `paint`·`moss_low`·`finish`·`finish_lm` 을 잠시 방식 A 판으로 바꿔 낀다 (wall_ruin_a_k10a 를 손으로 고친 것과 같은 일을 11종에 틀림없이).
  레시피 기본값 `RA`, 소품별 덮어쓰기는 각 모듈의 `RD`. `_cut_parts_multi`: 떨어진 블록마다 겹치는 커터로만 판다
  (한꺼번에 파다 열린 모서리가 생기면 블록 전체가 8~11 mm 로 다시 리메시돼 모든 모서리가 둥글어지던 것).
- assets_ruins.py: `wall_ruin_a_k10a` (시범 승자, `WA`), `wall_ruin_a_v2`·`cut_parts` (k10a), `pillar_a/pillar_b/wall_ruin_b/arch_ruin/stair_ruin_v2`
  (옛 함수, 저장소 18da915 그대로), `<이름>_d` (= `refine_v2`). assets_landmarks.py: `well/bridge_ruin/crypt/watchtower_ruin/cathedral_ruin/gate_great_v2` + `<이름>_d`.
- v3 함수(`wall_ruin_a`, `wall_ruin_b` …, k7b)는 이름 그대로 남는다.
- 빌드: 저장소 build.py 는 그대로이고, 넓힌 판은 BUILDERS 를 `<이름>_d` 로 바꿔 낀 실행기로 만들었다
  (`flock … blender -b --python-exit-code 1 -P build_d.py -- <출력> ruins|landmarks 이름,이름 nopreview`, 작업 폴더 k11). 통합 때는 BUILDERS 의 함수만 바꾸면 된다.

**레시피 (`RA`, wall_ruin_a_k10a 의 `WA` 에서)**
| 단계 | 값 |
| --- | --- |
| 조각 | `sculpt_a(o, 옛 복셀 × 0.6, STONE_LAYERS_A(옛 k·wear·cracks, lumps 0.2, soft 0.12, fis_w 0.9, fis_d 0.6, pits 0.7), 같은 씨앗, edge_fade (0.008, 0.6))` |
| 파기 | `_cut_parts_multi` (블록마다, 다시 팔 때 4 mm) |
| 저폴리 | 되붙이지 않은 리메시 바탕에서 옛 삼각형 수 그대로 |
| 칠 | 옛 `paint` 인자 그대로 + 바탕색 × 1.11, 이끼 `MOSS_B` × 0.85, `moss_ao (0.5, 0.88)`, 빗물 × 0.6·`streak_xy` 6, 모서리 빛 ≤ 0.75, `grit` (150/m, 0.45, c 0.1), `stain` (0.3, 아래로 짙게 zmax 2.4 m), `moss_band` (0~0.9 m, 0.6) |
| 굽기 | `finish3(cage 0.01, cage_reach 0.1, uv_margin 0.001, save_view='agx')`, 크기 'auto' (1.5 m 규칙) |
| 소품별 (`RD`) | 기둥: cage 0.008, 이끼 띠 0~0.6 m / 벽 모서리·아치: 위를 보는 비탈 면 중간 깨짐 층 `slope` 0.012 / 큰 랜드마크: 우리·reach 를 옛 extr 에 맞춤, `smooth_uv_parts` + uv 'keep', 이끼 띠 없음, stain 높이 = 건물 높이 |

**결과 (k11, 2026-12-03)** — 월드(world_final)에 많이 놓인 순서, 소품마다 빌드 2회 상한. 판정은 작업자 자기 확인(review 4뷰 G8·M2·R3·Q5 old | 시범 승자 | 새, 예배당 장면 game2)이고
최종은 독립 검토(kr6). 넓힌 판·결정은 작업 폴더 `kit_v3d` (`_decision.json`), 빌드 실행기·확인 도구는 `k11`.

| 소품 (월드 개수) | 결정 | 빌드 | 근거 (렌더 평균 = 옛 판 대비, hf = UV 섬 알베도 고주파) |
| --- | --- | --- | --- |
| pillar_a (241) | **new** | 1 | 2 m 에서 플루트가 곧고 면이 평평, 옛 판의 녹은 점토 북(drum)이 사라짐. 8 m 에서도 플루트가 또렷. 평균 −2~−9%, hf 0.076 ≥ 0.073, 크기 −1.6%, steep 2.51% (줄무늬 안 보임) |
| wall_ruin_a (40) | **new** | 0 (시범 승자 그대로) | kr5s·kr5c 둘 다 '확실히 낫다' |
| wall_ruin_b (29) | old | 1 | 옛 함수가 kit_out 과 다른 돌무더기를 만든다 (아래 '배운 것' 1). 높이 −8%, 떨어진 조각 13/16 자리 다름, 위가 매끈한 비탈 |
| pillar_b (15) | **new** | 2 | 1회차(2048)는 hf 0.056 < 0.070 → 2회차 1024·바탕색 1.16·이끼 1.0: hf 0.099, 평균 −6~−8%, 플루트·부러진 단면 또렷, 누운 토막에 올리브 이끼 |
| arch_ruin (14) | old | 1 | 블록은 또렷하지만 깊이 +7.5% (떨어진 홍예석 자리, '배운 것' 1), 덩굴이 크게 줄고 오른쪽 기둥 깨짐이 없어 더 멀쩡해 보임 |
| well (4) | old | 1 | 8 m 에서 거의 같음, hf 0.057 < 0.084, 이끼 hue 80° (기준 90~115) |
| stair_ruin (1) | old | 2 | 두 번 다 어두움 (M2 −10.8 / −11.4%), 디딤판 청록 이끼가 빠져 옛 판보다 덜 버려진 느낌. 걷는 면 평균 +1 cm·p95 1.4 cm |
| bridge_ruin (1) | old | 1 | 블록마다 밝고 짙은 얼룩이 커져 대리석처럼 보임, 알베도 명도 −35%, 걷는 면 4.3% 가 5 cm 넘게 다름 |
| crypt (1) | old | 1 | 평균 −14~−18%, 아래쪽 올리브 얼룩이 늘어짐 (큰 UV 섬 늘어남) |
| watchtower_ruin (1) | old | 1 | 저폴리가 조각 전 형태라 메쉬가 같고 텍스처만 다시 구움 → 거의 같음, 조금 어두움 |
| cathedral_ruin (1) | old | 2 | 8 m 에서 블록 줄눈은 옛 판보다 또렷하지만 블록 안이 가로로 늘어진 털 같은 붓질, 2 m 에서는 짙은 얼룩 띠 (텍셀 22 px/m). 1회차 평균 −10~−15% → 2회차 바탕색 1.24 로 −5~−12% (M2 −11.6%), 알베도 hf 0.214 → 0.136, steep 7.8% |
| gate_great (1) | old | 1 | 깊이 +9.5%, Q5 −12.8% |

**배운 것**
1. kit_out 의 ruins(11-23 07:20~07:41)·landmarks(12:23~14:06)는 커밋(1d079b1 09:34, 18da915 15:22)보다 먼저, 커밋되지 않은 코드로 빌드됐다.
   pillar_a·pillar_b·wall_ruin_a·well·watchtower·cathedral 은 커밋된 옛 함수가 같은 형태를 내지만, wall_ruin_b·arch_ruin·gate_great 는 돌무더기·떨어진 돌 자리가 다르다
   (wall_ruin_b 는 조각 전 몸의 꼭대기부터 2.02 m vs kit_out 2.14 m). 이런 소품은 '옛 판 다듬기'의 핵심(같은 실루엣)이 성립하지 않는다 — 넓히기 전에 `pre_sculpt` 크기·섬 비교부터.
2. 짙은 올리브 이끼(명도 ≤ 0.2)는 옛 판의 청록 이끼(명도 0.3~0.35)보다 어두워서 이끼 넓이를 지키면 평균이 떨어지고(계단·지하 묘소 −10% 넘음), 줄이면 고른 연보라가 된다.
   바탕색 배율(pal_k)을 올려도 이끼를 같이 늘리면 평균이 그대로다 (pillar_b·stair 2회차). 기둥처럼 형태 이득이 큰 소품만 이 손해를 넘었다.
3. 1.5 m 규칙대로 2048 로 올리면 텍셀이 옛 판의 2~4 배라 같은 칠의 화소 hf 가 떨어진다. 옛 판이 1024 였던 중간 크기 소품은 1024 가 hf·용량 모두 낫다 (pillar_b).
4. 큰 랜드마크(smooth_uv_parts, 수십 px/m)는 복셀을 고와지게 해도 텍셀이 모자라 2 m 에서 이득이 없고, 칠만 어두워진다. 랜드마크는 이 방식으로 넓히지 않는다.

**통합 (2단계 D, i3 에서 함)**: `assets_ruins.py` BUILDERS 의 함수만 바꿨다 — `("pillar_a", pillar_a_d)`, `("pillar_b", pillar_b_d)`, `("wall_ruin_a", wall_ruin_a_k10a)` (결정이 new 인 것만).
저장소 Graveyard 의 세 소품 파일은 독립 검토(kr6)를 통과한 빌드(작업 보관 kit_v3d)와 바이트까지 같다. 통합 때 다시 빌드하지 않았다 (pillar_b 2회차 값 `RD['pillar_b']` 도 코드에 있다).
나머지 9종(ruins 의 wall_ruin_b·arch_ruin·stair_ruin, landmarks 6종)은 옛 판 파일(kit_out)을 그대로 둔다 — BUILDERS 의 그 함수(v3, k7b)로 다시 빌드해 덮어쓰지 말 것 (2단계 C 에서 모두 old 판정).
`build.py -- <출력> ruins all` 로 묶음 전체를 다시 빌드하면 셋은 새 판, 나머지는 v3 판이 나오므로 publish 전에 그 9종을 빼야 한다.

| 넓힌 판 (저장소) | 이전 판 | 새 판 | 텍스처 | albedo / normal / fbx | 월드 개수 |
| --- | --- | --- | --- | --- | --- |
| pillar_a | 높이 3.965 m, 삼각형 7,592 | 3.902 m, 7,999 | 1024 → 2048 (가장 긴 변 3.9 m) | 1.14 / 6.07 / 0.60 MB | 241 |
| pillar_b | 1.903 m, 8,151 | 1.849 m, 8,869 | 1024 (옛 판과 같게, 텍셀은 2 배) | 0.36 / 1.91 / 0.62 MB | 15 |
| wall_ruin_a | 3.424 m, 14,949 | 3.380 m, 16,249 | 2048 | 1.30 / 6.41 / 1.49 MB | 42 |

독립 검토(kr6) 렌더 평균 (옛 판 대비, G8 게임 8 m / M2 2 m / R3 뒤 그늘 3 m / Q5 높은 뒤 5 m): pillar_a −5.8 / −9.3 / −2.0 / −4.2%, wall_ruin_a −3.9 / −3.4 / −5.2 / −7.5%,
pillar_b −7.0 / −5.6 / −8.1 / −7.0%. p90 은 모두 옛 판 +1.7% 이하. 이끼가 청록(명도 0.30~0.33)에서 짙은 올리브(0.17~0.18)로 바뀌어 채도가 조금 줄었다. 떠 있는 조각 0, 크기 ±3% 안, 걷는 면 p95 2 cm 안.

### 예전 방식 (v2, 아직 v3 로 바꾸지 않은 묶음)

- `sculpt(body, voxel, STONE_LAYERS(...))` + `paint(...)` + `finish(..., size=1024, extr=0.03)`. `finish` 의 기본 동작은 그대로이고,
  광선이 빗나가 검게 남은 화소는 이제 둘레 색으로 메운다 (`fill_holes`), albedo 는 sRGB 로 저장한다.
- 바위·절벽: `slice_rock(o, rng, planes, depth)` 로 평면으로 깎은 각진 덩어리를 먼저 만든다 (구를 그대로 쓰면 달걀이 된다)
- 나무: 뼈대 메쉬(각 점에 'dir' 속성) + Skin 수정자 → `surface(..., [{'t':'bark',...}], guide=뼈대)` 로 가지 방향을 따라 껍질 균열
- 발광 부품: `glow(o, 'Glow_Soul')` 후 `extras` 로 넘긴다. 잎·덩굴: `ivy(...)` 결과나 Foliage 재질 부품을 `extras` 로
- 식물(풀·꽃·버섯): 굽지 않는다. `mesh_from` + `vcolor`(정점 색, 알파 = 흔들림 0 뿌리~1 끝) + `set_uv(..., atlas_uv('칸',u,v))` + `set_mat(o, foliage_mat())` → `finish_foliage(name, parts)`
- 아틀라스 칸: solid, ivy_a, ivy_b, leaf_dead, fern, grass_card, moss_hang, petal, web, cloth, thorn_leaf, stem, lily, mushroom_gill, reed, web_corner

## scenes 묶음 — 장면용 새 소품 (1차 9종 + 2차 7종, `assets_scenes.py`)

1차 검토(k4r)에서 needs_work 였던 5종(선돌·영혼 수정·화로·석관·해골 유해)은 k4fix 에서 고쳐 다시 빌드했다 (아래 표와 '지킬 것').

월드 생성기(`Tools/WorldGen/worldgen.py` 의 `NEW_PROPS`)가 이름·크기·META 로 기다리는 소품. 이 묶음이 빌드되면 다음 월드 생성부터 대체 소품
(선돌 → cliff_b, 깃발 → bone_spike 등) 대신 진짜 소품이 쓰인다. 크기는 그 표 ±15% 안이어야 한다 (생성기가 footprint·크기로 간격을 정한다).

```
blender -b --python-exit-code 1 -P build.py -- <출력> scenes [이름,이름|all] [preview|nopreview]
```

| 이름 | 무엇 | 크기 규격 (x·y·z m) | 만드는 법 (요점) |
| --- | --- | --- | --- |
| stone_wall_low | 밭 경계 마른 돌쌓기 돌담 한 칸 (긴 축 X) | 4.0 · 0.8 · 1.2 | `rough_box`(꼭짓점을 흔든 비뚤한 돌) 를 앞뒤 두 겹 켜로 + 모로 세운 갓돌 + 심, 가운데 오른쪽 무너짐. `carve(0.008, STONE3, base=True)` → 바탕을 줄여 저폴리 |
| standing_stone | 선돌 (희미한 새김) | 1.2 · 0.9 · 3.2 | 고리 단면을 쌓은 `_loft` → `N.facet`(옆면 위주 평면) → 비스듬히 깨진 윗면 → `chip_convex_away`(앞면은 깨지 않음). 새김은 비스듬히 마주 감은 이중 나선 + 잔구멍 셋(`spiral_strokes`·`bezier_strokes`) 을 `engrave_surface`(넓고 얕은 V 홈)로 → `carve(octree, ROCK3 + 큰 chisel + grain)` → `smooth_near_strokes`(홈 둘레만 문질러 폄) |
| iron_fence | 묘지 쇠 울타리 한 칸 (긴 축 X) | 3.0 · 0.2 · 1.7 | `RU.bar_path`·`spear`·`torus_raw` 저폴리. 원본 = 저폴리 그대로 (잔 결은 칠 bump) |
| banner_torn | 찢긴 깃발 (장대 + 가로대 + 천) | 1.4 · 0.5 · 4.2 | 천 = 격자 판(`_sheet`, 두께 1.2 cm) → 프리즘 불리언으로 띠·구멍·뜯김 → 바람 변형(`wind`). 문장은 칠(`sigil_paint`) |
| soul_crystal | 바위에서 솟은 영혼 수정 무리 | 1.4 · 1.3 · 2.4 | `facet_mass` 바위(폭 1.36·높이 0.75 m) 를 비스듬한 V 틈(cleft)으로 가르고 그 틈에서 `hex_crystal` 겉(Main) + 안쪽 심(Glow_Spirit). 모서리를 따라 갈래진 `slit_cutter` 틈으로 심이 보이고, 칠은 밑동·틈 둘레가 밝은 청록(`G.dirt_low`·`G.tint_near`). 바위 겉에 광선으로 박은 뾰족 발광 조각 무리 셋 |
| brazier | 쇠 화로 + 청록 영혼불 | 1.0 · 1.0 · 1.3 | `G.lathe` 그릇 + S 자 다리 셋 + 묶는 고리, 숯(`chunk`)·뼛조각, 불 혀 `flame_lick`(납작한 타원 단면을 휜 길로 쓸어 꼬고 끝을 모음, Glow_Spirit) 6 + 갈라진 곁혀 2 + 낮은 불 바탕 3 |
| campfire | 꺼져 가는 모닥불 | 1.4 · 1.4 · 0.5 | 돌 고리 11 + 재 둔덕 + 숯 장작(`N.tube` 3골) + 잉걸(Glow_Ember) |
| sarcophagus | 뚜껑이 밀린 석관 (긴 축 X) | 2.4 · 1.1 · 1.1 | 묘비 방식: 상자 합치기 → 판면·속 파기 → 큰 깨짐 → 저폴리 사본 → 비문(지어낸 글꼴 `RUNES`·`rune_strokes`, 한쪽이 닳아 지워짐)·날개 해골 문양(`winged_skull_strokes`) `engrave_v`, 금은 `engrave_surface`. 뚜껑 5도 돌려 밀림. 몸통·뚜껑 재질 슬롯을 나눠 몸통만 빗물 때를 진하게 |
| skeleton_remains | 누운 해골 유해 (갑옷 조각·녹슨 칼·화살) | 1.8 · 0.8 · 0.4 | 뼈는 `G.blobs` 구슬 → 리메시 → 줄인 저폴리. 척추 `spine_items`(목·등·허리 24 마디, 돌기), 사지 `limb_items`(뼈마다 끝 모양, 아래팔·아랫다리 두 뼈를 뗌), 해골 `G.skull_high` 얼굴이 위·앞을 봄, 가슴판 `cuirass`(능선·목둘레·팔 구멍·말린 테두리), 어깨받이 `_curved_plate`, 칼은 따로 쇳빛 재질 |

빌드 결과 (manifest 크기 = LOD0 + 잎 카드 전체, 모두 규격 ±15% 안, k4fix 표시는 고친 뒤 다시 빌드한 값):

| 이름 | 크기 m | 삼각형 LOD0 / LOD1 (/ LOD2) | 텍스처 | 텍셀 px/m | albedo / normal / fbx |
| --- | --- | --- | --- | --- | --- |
| stone_wall_low (k9 칠) | 4.14 × 0.89 × 1.29 | 7,379 / 2,613 / 927 | 2048 | 270 | 0.7 / 4.5 / 0.6 MB |
| standing_stone (k4fix) | 1.28 × 0.93 × 3.17 | 368 (LOD1 없음, 본체 224) | 2048 | 604 | 0.4 / 3.4 / 0.05 MB |
| iron_fence | 3.03 × 0.17 × 1.88 | 2,378 / 1,426 | 2048 | 632 | 0.6 / 3.9 / 0.2 MB |
| banner_torn | 1.36 × 0.54 × 4.24 | 5,382 / 2,708 | 2048 | 512 | 0.3 / 2.8 / 0.3 MB |
| soul_crystal (k4fix) | 1.43 × 1.23 × 2.40 | 1,566 / 1,018 | 2048 | 550 | 0.6 / 2.4 / 0.2 MB |
| brazier (k4fix) | 1.00 × 1.00 × 1.43 | 5,312 / 4,310 (불 혀 늘어남) | 1024 | 469 | 0.2 / 1.4 / 0.3 MB |
| campfire | 1.35 × 1.28 × 0.47 | 2,021 / 1,520 | 1024 | 570 | 0.2 / 1.2 / 0.1 MB |
| sarcophagus (k4fix) | 2.70 × 1.24 × 1.08 | 2,245 (LOD1 없음, 본체 975) | 2048 | 411 | 0.6 / 3.8 / 0.2 MB |
| skeleton_remains (k4fix) | 2.02 × 0.88 × 0.44 | 7,099 / 2,539 | 1024 (가장 긴 변 2 m 지만 뼈 겉넓이가 작아 1024) | 482 | 0.3 / 1.4 / 0.5 MB |

합계 약 32.6 MB (k4fix 뒤). 돌담 텍셀 271 은 중간 목표(350)보다 낮다 — 돌 수백 개의 틈이 섬을 잘게 나눠 uv_fill 0.44. 1~2 m 근접은 디테일 맵(stone)이 맡는다.

**(k9) 낮은 돌담 칠 고침** — 월드 검토(wr2 7번): 밤 조명에서 윗면이 흰 지그재그·'흰 판돌 더미'로 떴다 (뜨지는 않음). 형태·저폴리·UV·크기는 그대로
(같은 씨앗으로 다시 빌드, manifest size 같음, LOD0 7,384 → 7,379), `paint3` 인자만 바꿨다:
돌 색 `FIELD_STONE` → `FIELD_STONE_K9` (밝은 색 sRGB 0.69 → 0.58), 위 밝기 light 0.9 → 0.62, contrast 0.22 → 0, 닳은 모서리 0.5 → 0.3 + `edge_break` 0.45,
흰 지의류 0.3 → 0.1 (색도 어둡게), 이끼 0.6 → 0.85 (`MOSS_WALL_K9` 짙은 올리브 — gain 1.45 를 곱해 최종 sRGB 명도 0.2 이하), 밑동 이끼 0.7 → 0.9 (높이 0.3 → 0.42 m),
흙물 높이 0.22 → 0.3 m, 튄 흙 0.7 → 0.85, 줄눈 때 0.55 → 0.6, 삭은 얼룩 0.55 → 0.6, 물때 얼룩 0.45 → 0.5, 틈 그늘 1.0 → 0.8. gain 1.12 → 1.45 는 대비를 없앤 만큼 어두운 쪽을 되살린 것.
UV 섬 안쪽 알베도 (sRGB): 평균 명도 0.357 → 0.317, p90 0.560 → 0.465 (이웃 wall_ruin_a 이전 판 0.491·grave_slab_a 0.464 수준), lum>0.7 1.63% → 0%,
채도 0.080 → 0.058, 파랑 치우침 0.004 → 0.006, 이끼 명도 0.294 → 0.195·hue 88° → 104°. 굽기 BAKE miss 0, steep 1.05% (이전 1.05%).
눈높이 장면(이웃 wall_ruin_a v3b·grave_slab_a·rock_a 와 같이, 앞빛)에서 돌담 영역 밝기 평균 −10%, p90 −14%.

지킬 것 (이 묶음을 만들며 겪은 것):
- **크기 규격에는 잎·풀 카드도 들어간다** (manifest `size` = LOD0 전체). 발치 풀을 두르면 깊이가 금방 넘는다 (돌담 0.8 → 1.36 m).
  풀은 소품 윤곽 안쪽(무너진 윗면, 장대 바로 옆)에만 두고, 바깥 풀은 월드가 덮는다.
- **이어 놓는 것(돌담·울타리)**: 비탈에서도 세운 채 놓이므로 밑동을 z −0.25 m 까지 내린다 (그 부분 `uv_weight` 0.15~0.3, 땅속 바닥면은 지운다).
  양 끝을 서로 다르게 (돌담: 왼쪽 끝은 낮게 허물어져 갓돌 없음, 오른쪽 끝은 갓돌까지 / 울타리: 왼쪽 기둥은 갓·창촉, 오른쪽은 녹슬어 부러짐),
  켜마다 끝 돌 길이를 엇갈리게 해 이웃 칸과 이가 맞물려 보이게. 무너진 곳·휜 창살은 가운데가 아니라 한쪽으로 비켜 둔다.
- **선돌이 벽돌 굴뚝처럼 보이지 않게**: 가로로 도는 금(ROCK3 cracks 기본값)·가로 줄무늬(strata)·네모 단면을 쓰지 않는다. 아래가 넓고 위가 좁은 비뚤한 단면,
  한쪽으로 기울기, 비스듬히 깨진 윗면, 세로 빗물 때(rain)로 '한 덩이 돌'이 읽힌다. 계단 떨어짐(step_spalls)은 이 크기에서 창문처럼 보여 뺐다.
- **깎은 면끼리 얕게 만나는 돌(선돌·수정 바위)**: `hard 38`·`22` 모두 rim_soft 가 그대로였다 (7~13%). 원인은 이음매가 아니라 여백(아래 항목).
  최종: `hard 5, uv_angle 30, flat_hard 6` + `repad_textures`, 바닥면은 지우지 않는다 (지우면 열린 테두리를 따라 빗살, 텍셀 0.1 배만 준다).
- **회전 배치된 섬의 여백 빗살** (`repad_textures`, assets_scenes): finish 는 여백을 굽은 직후의 섬 가장자리 값으로 메운 뒤 flat_hard 로
  섬 안쪽 띠만 고친다. 비스듬히 놓인 섬의 계단 가장자리 바깥 여백에 누운 노멀이 남아 필터링·밉맵에서 테두리를 따라 반짝인다 (로그 rim_soft 13~29%,
  WARN 은 고치기 전 값으로 찍힌다). finish3 뒤에 `repad_textures(이름, lod0)` 로 섬 안쪽(1 화소 깎은 것)에서 여백을 다시 넓힌다 (선돌 누운 노멀 화소 13.1% → 7.3%).
- **2 cm 쇠살을 리메시하지 않는다**: 복셀 3 mm 로도 모서리가 둥글어져 굽은 노멀이 70도 넘게 눕는다 (steep 5.5%). 원본 = 저폴리 사본 + 칠 bump.
- **다듬은 석물(석관) 면에 끌 자국 칸(chisel)을 쓰지 않는다**: 넓은 뚜껑이 구겨진 밀랍처럼 보인다. 금·잔 구멍만, 뒷면만 'face' 로 거칠게.
- **지어낸 문장이 실제 기호를 닮지 않게**: 고리 + 아래 십자 = ♀, 고리 + 바큇살 넷 = 구명환·조타륜으로 읽혀 렌더를 보고 바꿨다.
  (k4fix) 고리 + 아래로 갈라진 줄기 = 막대 사람·♀, 고리 + 짧은 빛살 + ▽ = 밝기·재생 아이콘, 큰 나선 + 아래 작은 고리 = '?' 로 읽혔다.
  서는 축(머리·몸통·다리)이나 방사형 빛살·동심 호(와이파이) 를 만들지 않는다. 선돌은 비스듬히 마주 감은 이중 나선, 석관은 날개 해골(옛 묘비 장례 문양).
- **(k4fix) 가짜 라틴 글자를 쓰지 않는다**: `G.text_strokes` 의 GLYPHS 는 1 m 에서 'XANLZ AAAUR' 처럼 읽힌다. 비문은 `rune_strokes`
  (곧은 줄기 + 갈고리·활·물결·잔가지, 글자마다 기울기·흔들림, 닳아 지워진 자리 blots). 'E'·'F' 처럼 읽히는 글꼴은 2D 로 그려 보고 뺐다.
- **(k4fix) octree carve 뒤 얕은 V 홈 입술이 3 mm 칸 계단이 된다**: 굽은 노멀에서 홈 둘레가 끊긴 검은 점선. cavity_s 를 낮춰도 그대로였다.
  `smooth_near_strokes(o, 획, 0.03, 8)` 로 획 3 cm 안 앞쪽 정점만 문질러 편다 (법선으로 고르면 입술에 접힌 잔 조각이 빠져 찢긴 종이 테두리로 남는다).
- **(k4fix) 새김 면에는 깨짐을 두지 않는다**: chip_convex 둘이 겹치거나 새김 옆에 오면 얇은 조각 판 + 어두운 삼각 구멍 + 밝은 면이 모델 오류처럼 읽힌다.
  `chip_convex_away(avoid=앞면, gap)` 로 앞면을 피하고 서로 떨어뜨린다. facet_var 는 0.15 안 (0.3 이면 깨진 면 하나가 흰 스티커처럼 밝다).
- **(k4fix) 겹친 두 덩어리를 합친 물체를 EXACT 불리언으로 자르지 않는다**: 가슴판 + 테두리 관을 join 한 뒤 자르니 판 면이 통째로 지워졌다. 따로 자르고 합친다.
- **(k4fix) 한 물체 안에서 칠을 나눌 때**: 재질 슬롯을 하나 더 붙이고 `material_index` 를 면마다 준다 (석관 뚜껑: 빗물 때가 꼭대기에서 가장 진해
  높이 7~19 cm 옆띠에 짧은 세로 줄이 바코드처럼 찍혔다). 굽기는 면마다 그 재질로 된다.
- **(k4fix) 흙 위에 눕는 쇠는 흙보다 밝은 쇳빛 + 밝게 닳은 날로 칠하고 META.sink 위로 올린다**: 검은 쇠 칼은 흙과 같은 톤이라 사라졌다.
  해골 유해는 sink 0.03 이라 z 0.03 아래는 묻힌다 (지금 칼날 끝 쪽 절반이 묻혀 손잡이·날밑만 또렷하다).
- **(k4fix) 불·수정 발광 부품 모양**: 둥근 원뿔 묶음 불은 테두리 이빨과 합쳐 흰 왕관으로, 가는 흰 막대 틈·알약 수정은 형광등·LED 로 읽혔다.
  불은 `flame_lick`(납작·휨·꼬임·끝 모임, 높이 차 크게), 수정 틈은 모서리를 따라 갈래지게, 작은 발광 수정은 뾰족한 조각 무리로.
- 발광: 영혼불·수정 심·잉걸은 Glow_* 재질 슬롯 (굽지 않음). 점광원은 META.light (`far` 140 = LightCuller 가 끄는 거리, 멀리서 보이는 등대 빛).
- 확인 렌더: 게임 시점(눈높이 1.7 m, 3·8·40 m, 8 m 역광) `_game_<이름>.png`, 9종 한 줄 `_sheet.png`, 기존 소품과 크기 비교 `_scale.png`,
  돌담·울타리 4칸 이어 놓기 `_chain.png` (작업 스크립트는 저장소 밖, 보고서에 경로).

### 2차 7종 (k5) — 키 큰 실루엣·작은 랜드마크·야영지

월드가 기다리던 나머지 7종. 이 묶음이 빌드되면 `NEW_PROPS` 의 대체 소품(교수대·새장 → 교수 고목, 오벨리스크·사당 → grave_obelisk,
납골당 → grave_tomb, 수레 → log_fallen) 대신 진짜 소품이 쓰인다. 같은 `assets_scenes.py` 에 이어서 있고(`SCENES2`), 빌드는 이름을 지정해 그 소품만
(`build.py -- <출력> scenes gallows,tent_torn nopreview`). 미리보기 묶음은 `_pv_scenes_all2.png`.

| 이름 | 무엇 | 크기 규격 (x·y·z m) | 만드는 법 (요점) |
| --- | --- | --- | --- |
| gallows | 교수대 (기둥 둘 + 가로대 + 올가미) | 3.6 · 1.8 · 4.8 | `timber`(썩은 끝·이 빠진 각재) 30여 개를 `union` 한 깨끗한 저폴리 → `wood_carve`(되붙이는 리메시 + 결 방향 갈라짐 `WOOD_BEAM`, 결 안내 = 각재 축마다 `grain_guide_segs`). 왼쪽 기둥 머리가 가로대 위로 솟고(비대칭), 뒤 버팀목 하나 부러짐, 사다리(가로장 빠짐)·쓰러진 의자. 밧줄은 `rope_pair`(저폴리 8각 관 + 꼬인 가닥 원본), 이음 꺾쇠는 쇠 |
| hanging_cage | 매달린 새장 (기둥·팔·새장 한 덩어리) | 2.0 · 1.0 · 3.6 | 네모 쇠기둥(공 머리·창촉) + 끝이 말린 팔 + 소용돌이 받침쇠, `chain_links` 사슬, 술통꼴 새장(창살 10, 문은 바깥으로 젖혀짐, 창살 하나 휨), 바닥 해골·뼈, 갇힌 혼 = 한 밑동에서 오르는 `flame_lick(Glow_Soul)` 넷 + 불씨 + 빛알. 발치 돌무더기는 돌마다 `carve(octree)`, 저폴리는 사본 union − 기둥 자리 |
| cart_broken | 부서진 짐수레 | 3.4 · 1.8 · 1.5 | 짐칸·판자·말뚝·끌채 `timber` + 바퀴 `wheel`(남은 테 조각을 이어진 구간마다 고리 하나 `annulus_y` + 살 + 바퀴통 + 쇠테), 굴대 축으로 18도 고꾸라지고 −Y 로 4도 기울었다. 앞 바퀴는 테 둘·살 셋 빠져 주저앉음, 뒷판은 경첩 하나에 늘어짐, 끌채 하나 부러져 땅에, 짐칸에 쇠테 술통. `WOOD_PLANK` 결 |
| mausoleum_small | 작은 영묘 (랜드마크, 문 안 빛) | 4.4 · 5.2 · 4.8 | 석관과 같은 석물 방식(2~4 cm 씩 겹친 상자 `union` → 현관 아치·안쪽 방·박공 우묵면 `cut` → 큰 깨짐 → 저폴리 사본 → 줄눈·지붕 돌판 이음·비문·박공 날개 해골·금 V 홈 → `carve(0.012, 금·잔 구멍만)`). 깊은 아치 현관 안에 쇠창살 문 두 짝(하나 열림, 하나 처짐), 안쪽 제단 단지에 영혼불. 광원 (0, −2.4, 1.6) 은 아치 안 |
| shrine_roadside | 길가 사당 (감실에 작은 빛) | 1.3 · 1.0 · 2.2 | 받침돌 + 위로 좁아지는 돌기둥 + 앞을 향한 박공 돌지붕(꼭지돌), 둥근 감실(돌 그릇 + `Glow_Soul`), 감실 테두리 홈, 아래 닳은 비문 두 줄(`rune_strokes`), 받침 위 해골·조약돌·초 |
| obelisk_chained | 사슬 오벨리스크 | 1.5 · 1.5 · 4.6 | 두 단 받침 + 위로 좁아지는 기둥 + 끝이 깨진 피라미드 머리(1.5도 기울기). 2.9 m 쇠 목테에서 사슬 셋이 받침 모서리 쇠고리로 내려가고 하나는 끊겨 늘어졌다, 1.75 m 에 느슨히 감은 사슬 + 자물쇠. 앞면 닳은 글자 줄(`rune_strokes`)·금, 목테 아래 녹물 |
| tent_torn | 찢긴 천막 | 3.6 · 3.0 · 2.4 | 장대 둘 + 마룻대(뒤 장대가 기울어 처짐), 천 = `_sheet` 를 펼친 좌표(마룻대 방향 × 경사)에서 찢고 → 천막 모양으로 굽힘(처짐·세로 주름·찢긴 자락이 들림). 앞 경사면은 아랫단에서 마룻대 가까이까지 V 자로 찢김, 뒤는 구멍 하나 + 갈라진 틈, 박공 천, 밧줄·말뚝, 안에 깔개·나무 상자 |

새 도우미 (assets_scenes): `timber`, `grain_guide_segs`, `wood_carve`, `wood_paint`, `WOOD_BEAM`·`WOOD_PLANK`, `iron_src`·`iron_paint`, `resample_path`,
`rope_tube`·`rope_pair`·`rope_paint`, `chain_links`·`sag_path`, `stone_paint`·`stone_fine`, `bones_obj`·`xf_bone_items`, `wheel`, `bm_to_raw`. kit.py 는 고치지 않았다.

빌드 결과 (manifest 크기 = LOD0 + 풀·덩굴 카드 전체, 모두 규격 ±15% 안. steep 는 빌드 로그 값 — 기준 2% 를 넘는 넷은 아래 '지킬 것' 마지막 항목처럼 어느 면인지 확인했다. 괄호 안 '저장' = repad 뒤 저장된 노멀에서 잰 값)

| 이름 | 크기 m | 삼각형 LOD0 / LOD1 | 텍스처 | 텍셀 px/m | 굽기 steep | albedo / normal / fbx |
| --- | --- | --- | --- | --- | --- | --- |
| gallows | 3.56 × 1.83 × 4.72 | 4,942 / 2,519 | 2048 | 272 | 3.74% (저장 2.42%, 가로대에 감긴 밧줄 밑·꺾쇠 밑) | 0.5 / 3.5 / 0.3 MB |
| hanging_cage (k5fix, 다시 설계) | 1.88 × 0.97 × 3.89 | 8,596 / 4,973 | 2048 | 427 | 1.32% | 0.7 / 3.9 / 0.6 MB |
| cart_broken | 3.33 × 1.92 × 1.61 | 4,419 / 2,256 | 2048 | 330 | 2.90% (저장 1.38%) | 0.8 / 4.6 / 0.4 MB |
| mausoleum_small (k5fix) | 4.82 × 5.57 × 4.96 | 6,604 / 5,465 | 2048 | 144 | 0.75% | 0.6 / 4.1 / 0.5 MB |
| shrine_roadside | 1.28 × 1.00 × 2.29 | 2,218 / 1,645 | 2048 | 528 | 0.35% | 0.5 / 3.5 / 0.2 MB |
| obelisk_chained (k5fix) | 1.50 × 1.50 × 4.69 | 7,416 / 3,744 | 2048 | 385 | 3.70% (저장 3.26%, 쇠 목테 밑·사슬 고리) | 0.6 / 4.5 / 0.6 MB |
| tent_torn (k5fix) | 3.87 × 3.06 × 2.42 | 8,820 / 4,452 | 2048 | 259 | 3.43% (저장 3.51%, 천막 안 나무 상자 판자끼리 맞닿은 곳·박공 천 겹침) | 0.5 / 3.9 / 0.6 MB |

합계 약 34.6 MB (k5fix 표시는 독립 검토 k5r 뒤 고쳐 다시 빌드한 값 = 지금 manifest). 텍셀이 목표보다 낮은 것: 납골당 144 (큰 구조물 200 — 겉넓이 128 m² 라 2048 에 다 들어가지 않는다), 교수대 272·천막 259·수레 330 (중간 350 —
가는 각재·천 섬이 많아 uv_fill 0.38~0.69). 1~2 m 근접은 디테일 맵(stone·wood)이 맡는다. 천막 LOD0 은 k5 의 10,224 (중간 예산 9,000 의 +14%) 에서 k5fix 에 8,820 으로 줄였다.

지킬 것 (2차에서 겪은 것):
- **상자 부품을 면이 딱 맞닿게 놓고 `union` 하지 않는다**: 받침 윗면 = 몸 밑면(z 0.24), 몸 윗면 = 처마 띠 밑면처럼 맞닿은 면을 EXACT union 이 지우지 못해
  저폴리 속에 큰 면이 남았다 (납골당 저폴리 넓이의 25%). 원본은 리메시라 그 면이 없어 광선이 멀리 날아가 큰 섬이 통째로 누운 노멀·번진 칠 (steep 22.8%).
  부품마다 2~4 cm 씩 겹치고 같은 평면에 놓인 면이 없게 한다 (문 앞 계단·문턱·방 바닥도 높이를 몇 cm 씩 다르게).
- **같은 평면끼리 겹치는 조각을 union 하지 않는다**: 바퀴테 조각을 겹쳐 union 하니 불리언이 깨져 원본 여러 곳이 비었다 (수레 2회차 steep 12.9%, 저장된 노멀 45%).
  남은 테 조각은 이어진 구간마다 고리 하나로, 판자 사이는 3 cm 띄운다 (1.5 cm 틈은 리메시 4.5 mm 가 반쯤 메워 틈 벽이 비스듬히 구워졌다).
- **join 만 한 돌무더기는 저폴리에 묻힌 면이 남는다**: 저폴리는 사본을 union 하고 기둥 자리를 파낸 것, 원본은 돌마다 따로 (돌마다 색조).
- **밧줄 저폴리는 8각 관**: 6각은 모서리가 60도라 finish3(hard=55) 에서 면마다 단단한 모서리로 쪼개져 둥근 원본을 비스듬히 구웠다.
- **얇은 천(9 mm)의 저폴리를 줄이지 않는다**: 줄이면 앞뒷면이 어긋나 광선이 반대쪽 면을 맞힌다 (천막 steep 14.5%). 11 cm 격자 그대로 + 원본은 그 사본의 SIMPLE 나눔.
- **`box()` 는 위치를 객체에 남긴다**: `engrave_surface` 의 ray_cast 는 객체 좌표라 먼저 `xf_all` 한다 (안 하면 홈이 엉뚱한 높이에 파인다).
- **발광 혀를 서로 반대로 기울여 두지 않는다**: 새장 혼불(혀 둘)이 흰 실루엣으로 총·막대기처럼 읽혔다 → 한 밑동에서 같은 쪽으로 모여 오르는 높이가 다른 혀 넷 + 둥근 불씨.
- **로그 steep 이 2% 를 조금 넘을 때는 어느 면인지 먼저 본다** (`diag_faces`: 구운 노멀의 누운 화소를 저폴리 면마다 모음). 쇠 목테·감은 밧줄 밑처럼 다른 부품에
  가려진 면이면 보이지 않는다. 굽기 전에는 `diag_internal`(저폴리 속 면·원본까지 먼 면 넓이)로 불리언 실패를 잡는다. 두 스크립트는 작업 폴더에 있다 (보고서 경로).
- 확인 렌더: `_game_<이름>.png`(3·8·40 m, 8 m 역광, 소품 광원 그림자 끔 = Unity 와 같게), 7종 한 줄 `_sheet2.png`, 1차·기존 소품·사람 막대와 크기 비교 `_scale2.png`.

## clutter 묶음 — 땅 잡동사니 (지형 detail 메쉬 6종, k9) + 중간 키 땅 덮개 4종 (w8, 월드에는 3종), `assets_clutter.py`

눈높이(1.7 m)에서 앞 0~30 m 가 '풀만 깔린 둔덕'으로 보이는 것을 푼다. 큰 소품을 더 뿌리지 않고, 풀처럼 **지형이 인스턴싱으로 그리는 작은 메쉬**로
풀 사이 땅을 깬다 (그리는 물체 예산을 쓰지 않는다). 모두 META `kind: "detail"` → Unity `NecroProps.BuildDetailRoot` 가 프리팹 뿌리에 LOD0 메쉬 하나만 두고
`NecroWorldBuilder` 가 `DetailPrototype(usePrototypeMesh, useInstancing)` 으로 깐다.

```
blender -b --python-exit-code 1 -P build.py -- <출력> clutter [이름,이름|all] [preview|nopreview]
```

풀(foliage 묶음의 detail)과 다른 점: 재질이 Foliage(아틀라스·정점 색) 가 아니라 **Main(굽기 텍스처, URP Lit, 인스턴싱 켬)** 이다
(`mushrooms_glow` 만 Main + Glow_Spirit). 그래서 Foliage_Detail 의 거리 축소(70 m 앞에서 포기가 오그라듦)가 없고 바람에 흔들리지 않는다.

규칙 (6종 모두): 프리팹 뿌리에 메쉬 하나 = **LOD 없음**(`finish3(lod1=None)`), collider none, shadows false, **삼각형 400 이하**(넘으면 빌드가 멈춘다),
텍스처 1024 이하(버섯 512). 지형 detail 은 META.sink 를 쓰지 않는다(인스턴스가 땅 높이에 바로 놓인다) → 묻힌 모양을 메쉬에 넣고,
저폴리는 땅속(z −0.035 아래, 누운 가지의 아래를 보는 면)을 잘라 삼각형을 쓰지 않는다.

| 이름 | 무엇 | 만드는 법 (요점) |
| --- | --- | --- |
| pebbles_a | 반쯤 묻힌 둥근 덩어리 회갈색 돌 7 (큰 것 둘) — kfix: `pebble_round_bm`·`pebbles_a_kfix` (위 '검토 반영 (kfix)' 절). 아래는 k9 판 | 돌마다 둘레 고리 점 + 윗면 점 + 밑 점의 볼록 껍질(`pebble_bm`, 법선은 가운데→바깥으로 직접 맞춤) → 저폴리 = 그대로(땅속 잘라냄), 원본 = `carve(0.0022, ROCK3(0.12, cracks 0.22))`. 돌마다 굽기 무리(`bake_groups`, 원본은 `group_by_nearest`→`split_by`), `finish3(hard=38, flat_hard=3)` + `repad` |
| twigs_a | 마른 잔가지 5 (갈래 2) + 떨어진 껍질 조각 3, 땅에 붙어 누움 | 저폴리 = 4각 관(한 면이 늘 아래 → 지움, 반쯤 묻힘, 굵기 1~2.4 cm), 껍질 = 위로 볼록한 두꺼운 판(밑면 없음). 원본 = **같은 꺾인 길**의 14각 관 + `BARK3(0.045)` 결. 조각마다 굽기 무리 |
| bones_bits | 부러진 갈비뼈 토막 3, 손가락뼈 4, 부러진 긴 뼈 끝 1, 부스러기 2 (오래되어 흙빛) | `B.bone_tube` 구슬 → `B.bone_high`(부러진 단면 `break_cutters`) → `B.low_of(330)` + `unwrap_smoothed` → `finish3(uv='keep')`. 색 `OLDBONE`(상아색 아님) + 흙물 얼룩 |
| leaf_litter | 마른 잎·이끼 낀 흙덩이가 땅을 덮은 납작한 얼룩 (지름 0.85 m) | 저폴리 = 둘레가 들쭉날쭉한 원판(가장자리 고리는 z −0.022 로 땅속), 원본 = 흙 바탕(정점 색: 가운데 갈색 흙 → 가장자리 땅 쪽 짙은 회녹색) + 마른 잎 131 장(정점 색, 바랜 갈색·황토·짙은 회갈, 가장자리 잎은 어둡게) + 짙은 올리브 이끼 덩이 + 잔가지 → 원판 하나에 굽는다 (우리 여유 1.3 cm) |
| shrub_dry | 마른 가시덤불 (잎 없음, 키 0.85 m) | 뿌리 둘레에서 바깥·위로 지그재그로 꺾인 굵은 줄기 7 (3 마디 + 끝) + 줄기·큰 잔가지에서 30~70° 로 돋은 가는 잔가지 ~90 (끝이 한 점인 원뿔 하나 = 삼각형 3, 400 안에서 채운다). 원본 = 저폴리 사본 (잔 결은 칠 bump) |
| mushrooms_glow | 작은 버섯 5 + 갓만 솟은 어린 것 1 | 대 = 5각 관 두 마디, 갓 = 7각 회전체(윗면 + 둥근 테). **갓 밑 주름면만 Glow_Spirit** (굽지 않는 extras, 70 삼각형). 둘은 테가 위로 젖혀져 옆에서 빛이 조금 보인다. 칠: 갓 짙은 갈색, 대 바랜 회백, 아래를 보는 면은 옅은 청록 |

색: 지형 텍스처(ground_dirt sRGB 평균 0.31·0.28·0.29, ground_leaves 0.29·0.23·0.21)와 섞이는 회갈·올리브, 파랑을 섞지 않는다 (밤 보라 조명이 이미 더한다).
이끼는 `MOSS_DARK` (최종 sRGB 명도 0.2 이하, hue 95~110°). paint3 틈 그늘은 보라 대신 흙빛(`SHADOW_EARTH`).

빌드 결과 (manifest 크기 = LOD0. 알베도 명도 = UV 섬 안쪽 화소의 sRGB 휘도. 모두 흰 화소 lum>0.7 0%, 파랑 치우침 0 이하, 채도 0.06~0.19):

| 이름 | 크기 m | 삼각형 | 텍스처 | 텍셀 px/m | 굽기 steep | 알베도 명도 평균 / p90 | albedo / normal / fbx |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pebbles_a (kfix) | 0.61 × 0.48 × 0.10 (땅 위 7 cm) | 266 | 1024 | 1,967 | 0% | 0.224 / 0.312 | 0.14 / 0.99 / 0.03 MB |
| twigs_a | 0.71 × 0.53 × 0.03 | 286 | 1024 | 1,712 | 0.57% | 0.297 / 0.372 | 0.09 / 0.66 / 0.03 MB |
| bones_bits | 0.44 × 0.45 × 0.04 | 360 | 1024 | 2,753 | 1.02% | 0.339 / 0.425 | 0.07 / 0.55 / 0.03 MB |
| leaf_litter | 0.85 × 0.83 × 0.03 | 198 | 1024 | 1,174 | 0.58% | 0.265 / 0.341 (이끼 0.184, hue 99°) | 0.09 / 0.69 / 0.03 MB |
| shrub_dry | 0.74 × 0.95 × 0.85 | 394 | 1024 | 841 | 0.65% | 0.239 / 0.289 | 0.10 / 0.87 / 0.04 MB |
| mushrooms_glow | 0.25 × 0.19 × 0.19 | 363 (Glow 70) | 512 | 1,910 | 0% | 0.376 / 0.451 | 0.04 / 0.18 / 0.03 MB |

합계 약 4.5 MB. 굽기는 모두 BAKE miss 0. twigs_a 는 `WARN rim_soft` (가는 관의 좁은 섬이라 섬 경계 띠가 대부분 — 섬 안쪽 steep 은 2% 아래).
(*) (k9 판, kfix 전 — 명도 0.291 / p90 0.381, 삼각형 168) pebbles_a 알베도는 빌드 2 (gain 1.45, 명도 0.333 / p90 0.436) 를 선형 1.1/1.45 배로 고쳐 저장했다 — 코드는 gain 1.1 (gain 은 칠의 마지막 곱이라 같다).
앞빛 2 m 에서 돌이 땅(p90 0.30)보다 훨씬 밝은 조각(p90 0.44)으로 떴기 때문. 다시 빌드하면 코드 값으로 같은 결과가 나온다.

확인 렌더 (`_field_cmp.png`, 52 × 74 m 둔덕 + 굽은 길 + 고목·바위·묘비, 잡동사니 1,000 여 개 — 덤불 106, 얼룩 454, 잔가지 220, 자갈 131, 버섯 48, 뼈 15):
잡동사니 화소의 밝기는 앞빛 8·20 m 평균 0.28 (땅 0.28~0.30), p90 0.38 (땅 0.33~0.44), 역광 0.24~0.26 — 혼자 뜨지 않는다. 앞빛 2 m 에서 자갈이 땅보다 조금 밝다 (0.29 / 땅 0.26).
칸 격자처럼 보이지 않는다 (고른 난수 자리 + 큰 잡음으로 몰림). 효과는 2~8 m 에서 분명하고(길가 자갈, 나무 밑 잔가지·얼룩, 덤불 실루엣) 20 m 에서는 작다 — 풀이 화면을 채운다.

META 에 월드 생성기용 권장값을 더 적는다 (Unity 도구는 모르는 키를 무시한다):

| 키 | 뜻 |
| --- | --- |
| `place` | 놓을 곳 열쇠말: slope 비탈, rock_ring 바위 둘레, path_edge 길가, ruin 폐허 발치, tree_base 나무 밑, forest_edge 숲 가장자리, forest 숲, grave 무덤 둘레, battlefield 전장, execution 처형장, field_low 들판 낮은 곳, field 들판, ridge 언덕 마루, damp 축축한 곳 |
| `density` | 0~1 상대값 (1 = 그 자리에서 가장 많이). 확인 렌더에서 1 ≈ 0.5 개/m² — 월드 detail 칸이 1 m² 라 `maxPerCell` ≈ 0.5 × density |
| `max_slope` | 권장 최대 경사(도). 지형 detail 은 경사의 절반만 기울어(align true → alignToGround 0.5) 넓고 납작한 것은 비탈에서 한쪽이 뜬다 |
| `ground_align` | 권장 alignToGround (납작한 것 1.0, 덤불 0). 지금 월드 빌더는 align true 면 0.5 로 고정 |

지킬 것 (이 묶음을 만들며 겪은 것):
- **볼록 껍질 돌의 법선은 recalc 하지 말고 가운데→바깥으로 직접 맞춘다**: 납작한 껍질 하나를 recalc 가 통째로 뒤집어 그 돌의 섬 전체가 누운 노멀이 됐다 (steep 6% → 0.05%).
  관·원판·잎도 감는 방향을 만들 때 맞추고 recalc 하지 않는다 (열린 껍질인 버섯 갓·원판은 recalc 가 아래로 뒤집을 수 있다). `rmf` 틀은 오른손(b × u = t).
- **가는 관의 원본 길을 다듬지 않는다**: 체이킨으로 다듬은 원본은 꺾인 곳에서 저폴리와 몇 cm 어긋나 비스듬히 구워졌다. 같은 꺾인 길을 촘촘히 나누기만 한다.
- **가지가 만나는 곳은 `bake_groups`**: 조각마다 저폴리 면 속성 `bgrp`(set_group) 와 원본 정점 속성 `hg`(tag_verts, carve 뒤에는 group_by_nearest) → `split_by`.
- **끝이 한 점인 3각 관을 둥근 원본에 굽지 않는다**: 끝 정점 법선이 축 방향이라 긴 끝 삼각형 전체에서 노멀이 눕는다 (덤불 steep 4.8%). hard 56 도 그대로였다.
  가는 가지는 원본 = 저폴리 사본 + 칠 bump (쇠 울타리와 같은 방식).
- **눈높이에서 보이는 크기**: 첫 빌드(두께비 0.36~0.5 로 깊이 묻힌 돌, 굵기 0.7~1.6 cm 잔가지, 가지 23 개 덤불)는 2~8 m 에서 땅 무늬에 묻혀 거의 안 보였다.
  돌은 두께비 0.48~0.6·묻힘 0.28~0.36, 잔가지 1~2.4 cm, 덤불은 잔가지 원뿔 ~90 으로 덩어리 실루엣.
- **발광은 아래를 보는 면만**: 버섯 대 윗마디까지 Glow 면 사방에서 보이는 빛나는 막대가 됐다. 갓 밑 주름면만 (위에서는 안 보이고 옆·낮은 데서 희미하게).
- **얼룩 원판 둘레는 땅 색으로**: 가운데 갈색 흙을 둘레까지 칠하면 붙인 원판처럼 경계가 보였다 → 둘레는 짙은 회녹색, 둘레 잎은 어둡고 성기게.
- 확인 렌더: `_field_cmp.png` (지형 텍스처 땅 + kit_out 풀 grass_a·grass_b·fern_a + 계획한 밀도의 잡동사니, 눈높이 1.7 m 에서 2·8·20 m, 앞빛·역광,
  왼쪽 풀만 / 오른쪽 잡동사니 있음), `_field_<보기>_with|without.png`. 스크립트는 작업 폴더 (보고서 경로).

### 중간 키 땅 덮개 4종 (w8, 2단계 D) — 풀처럼 굽지 않는 Foliage 방식

> **저장소에는 3종(tussock_tall·thistle·heath_mound)만 있다.** `bracken`(녹슨 고사리)은 검토 wr5 에서 2~8 m 연어빛 큰 깃잎(옻나무 가지처럼), 0~3 m 평평한 잎 카드로 읽히고
> 게임 카메라 화면의 60% 를 가려(R3 (635.9, 1437.7) 211°) 2단계 D 통합(i3)에서 껐다. 빌드는 그대로 되지만 publish.py 가 옮기지 않고 (`OFF` 목록),
> 월드 생성기도 `worldgen.COVER_KINDS_OFF = ("bracken",)` 로 manifest 에 있어도 건너뛴다 (Tools/WorldGen/README.md '덮개 군락').
> 다시 켜려면 깃을 2~3 배 잘게·올리브 쪽 색으로 다시 만든 뒤 `COVER_KINDS_OFF` 와 publish.py 의 `OFF` 를 `()` 로 하고 월드를 다시 생성해 넣는다.
> 엉겅퀴(thistle)는 게임 카메라 1~2 m 에서 꽃 머리가 각진 회녹색 컵(접힌 카드)처럼 보인다는 확인 렌더 기록이 있다 (플레이 테스트 G27). 거슬리면 같은 방법으로 끈다.

왜: 20~60 m 들판이 눈높이 렌더에서 '풀·고사리가 고르게 깔린 매끈한 둔덕'이었다 (검토 wr3·fr2). 작은 잡동사니(키 0.1 m)는 풀에 묻힌다.
키 0.5~1.3 m 의 덮개 식물을 월드 생성기가 10~40 m 덩이로 뚜렷하게 나눠 깔아(`worldgen.cover_plan`) 땅이 조각보로 읽히게 한다.
같은 clutter 묶음이지만 **굽지 않는다** (foliage 묶음의 풀과 같은 방식): 정점을 직접 만들고 색 = 정점 색(선형) × 잎 아틀라스 칸, 정점 알파 = 바람 흔들림.
재질 슬롯이 `Foliage` 라 Unity 는 지형 풀 전용 재질(`Foliage_Detail`: 바람, 지형 풀 거리 끝 58.8~67.2 m 에서 오그라듦)로 그린다.
잎 아틀라스는 이미 있는 칸만 쓴다 (`grass_card`·`fern`·`thorn_leaf`·`stem`·`reed`·`solid`). 텍스처 파일이 없다 (fbx 하나씩, 각 약 0.03~0.05 MB).
도우미(`_FGeo`·`_fcurve`·`_fstrip`·`_ftube`)는 assets_foliage 의 같은 함수를 줄여 assets_clutter.py 안에 옮겼다 (묶음끼리 서로 부르지 않게).

```
blender -b --python-exit-code 1 -P build.py -- <출력> clutter tussock_tall,bracken,thistle,heath_mound preview
```
(출력 폴더에 `foliage_atlas.png` 가 있어야 미리보기 재질이 아틀라스를 읽는다 — kit_out 의 것을 복사)

> **publish 는 bracken 을 저절로 뺀다.** publish.py 의 `OFF = ("bracken",)` 목록에 있는 소품은 manifest·파일을 옮기지 않고 "끈 소품이라 옮기지 않음" 을 찍는다.
> 그래서 위 명령처럼 bracken 을 함께 빌드해 publish 해도 '소품 프리팹' 요약은 87개 그대로다 (TESTING G1). 월드 생성기도 `COVER_KINDS_OFF` 로 건너뛴다.
> 고사리를 다시 켜려면 publish.py 의 `OFF` 와 worldgen.py 의 `COVER_KINDS_OFF` 를 함께 `()` 로 바꾼다.
> (2단계 D 통합(i3) 때는 이 장치가 없어서 작업 폴더 스크립트 `COVER_OFF=bracken` 가 이 일을 했다.)

| 이름 | 무엇 | 크기 (키) | 삼각형 | 색 (선형 정점 색) |
| --- | --- | --- | --- | --- |
| tussock_tall | 키 큰 마른 풀 포기: 풀잎 묶음 카드 10 장이 분수처럼 휘고 낱잎 12 장, 이삭 줄기 4 | 약 1.1 m | 360 | 짚 금빛 (0.44·0.34·0.14), 뿌리 짙은 흙빛 |
| bracken | 녹슨 고사리 덤불 (w9): 고르지 않은 방위(40~110° 간격)·길이(0.55~1.3 m)로 휜 잎 5 장, 잎마다 깃 = 작은 가시 잎 카드(`thorn_leaf` 칸, 톱니 가장자리)를 간격·길이를 흔들어 엇갈려 붙이고 14% 는 뺀다. 둘은 짙은 올리브 + 꺾인 마른 줄기 3 | 약 0.95 m | 294 | 녹슨 갈색 (예전 구리빛에서 채도 −35%·명도 −15%) |
| thistle | 엉겅퀴: 땅에 붙은 가시 잎 방석 6 + 곧은 줄기 5 (줄기 잎 셋씩) 끝에 꽃 머리 (둘은 마른 갈색 씨 머리) | 약 1.2 m | 298 | 회녹 잎, 회분홍 꽃 (w9: 0.25·0.12·0.19, 마른 머리 0.15·0.105·0.07) |
| heath_mound | 히스 둔덕 (w9): 반구 덩이를 없애고 잔가지 카드 44 쌍을 땅에서 바로 (가운데는 짧고 곧게, 바깥은 길고 비스듬히 → 둥근 윤곽은 잔가지 끝이 만든다). 밑동 아주 짙은 흙빛, 끝은 채도를 덜어 낸 연보라, 몇은 녹슨 갈색 | 폭 1.5 m, 키 약 0.6 m | 352 | 짙은 흙빛 → 회보라 끝 (채도 −40%) |

META: `kind detail`, collider none, shadows false, align true (엉겅퀴만 false: 곧게 선다). `place`·`density` 는 생성기 참고값 (실제 밀도는 worldgen `COVER`).
빌드 2회 (1회차: 고사리가 부채처럼 서 있고, 엉겅퀴가 가늘어 20 m 밖에서 안 읽히고, 히스 덩이가 밝은 분홍 덩어리였다 → 고사리 잎을 우산처럼 눕히고,
엉겅퀴 줄기·잎·꽃 머리를 키우고, 히스 덩이를 아주 어둡게·잔가지를 많게). 미리보기 `_pv_clutter_cover.png`.
w9 (검토 wr4 3번: 2~8 m 에서 히스가 '갈색 빵·조개 위 보라 털', 고사리가 같은 간격 줄무늬 판(블라인드·빗)·모든 포기가 같은 두 날개 V 자,
엉겅퀴 머리가 흰 솜뭉치, 고사리 주황·히스 라벤더가 달빛 장면에서 혼자 뜸) → 고사리·히스 모양을 다시 만들고 색을 덜었다 (위 표). 빌드 2회
(1회차: 고사리 깃 카드를 접힌 두 장으로 만들어 648 삼각형 → 한 장 카드로 270) + 고사리만 3회차 (깃을 가늘게, 294 삼각형). 짚 포기(tussock_tall)는 검토에서 통과라 그대로.

## META (manifest 에 들어가 월드 생성기와 Unity 도구가 쓴다)

```python
META = {
  "grave_slab_a": {
    "kind": "prop",          # prop: 게임 오브젝트로 배치 / scatter: 작은 흩뿌림(해골·초·꽃, prop 과 같은 프리팹, 둘레 풀을 조금 넓게 걷음)
                             # / tree: 지형 나무 인스턴스(Y축 회전만, 대량) / detail: 지형 풀·땅 잡동사니(대량, 콜라이더 없음) / landmark: 큰 구조물
    "tags": ["grave"],       # 배치 규칙용: nature, grave, ruin, light, landmark, foliage, bone, path, rock, clutter, swamp, camp, cliff, forest,
                             #   execution, ritual, field, battle, crystal, stone, wall (지금 manifest 에 쓰인 것)
    "collider": "box",       # mesh / box / capsule / none
    "footprint": 0.6,        # 배치 간격 반지름 (m)
    "sink": 0.04,            # 땅에 묻는 깊이 (m)
    "tilt": 8,               # 무작위 기울기 최대 (도)
    "align": false,          # 지형 경사에 맞춰 눕힐지 (바위 true, 건물 false)
    "scale": [0.9, 1.2],     # 무작위 크기 범위
    "cull": 0.012,           # LOD 컬링 화면 높이 비율 (작은 것 0.02, 큰 것 0.003)
    "shadows": true,
    "light": {"offset": [0.5, 0, 2.28], "color": [0.62, 0.35, 1.0], "intensity": 9, "range": 9},  # 선택: 발광 부품 자리에 점광원.
                             #   선택 키 "far": 140 = 등대 빛 (Unity 가 LightCullDistance 를 붙여 그 거리에서 끈다. 화로·모닥불·영혼 수정·길가 사당·작은 영묘)
    "detail": "stone",       # 선택: Unity Main 재질의 근접 디테일 — stone / wood / bone / metal / none
  },
}
```

`detail` 을 빼면 Unity 도구가 이름 → tags 순으로 정한다 (`NecroProps.DetailKindFor`, `Assets/_Necro/Scripts/Editor/NecroWorldImport.cs`):
META `detail` 이 stone·wood·bone·metal·none 이면 그것 (모르는 값이면 경고 후 아래 규칙). `kind: detail`(지형 풀·땅 잡동사니) → none.
이름에 mushroom·lotus·candle → none, lantern·iron·cage·chain·anvil·sword·bell → metal, bone·skull·dragon·rib·spine·claw·skeleton → bone,
tree·stump·log·root·coffin·cart·plank·wood·branch·barrel·crate → wood, grave·ruin·rock·cliff·statue·pillar·wall·stair·altar·crypt·tomb·obelisk·rubble → stone.
이름으로 못 정하면 tags: bone → bone, rock·cliff·grave·ruin·landmark → stone, nature → wood, 그 밖에는 stone.
(지금 scenes 16종만 META 에 detail 이 있다: 쇠 = brazier·hanging_cage·iron_fence, 나무 = banner_torn·cart_broken·gallows·tent_torn, 뼈 = skeleton_remains, 나머지 돌.)
재료가 섞인 소품은 겉넓이가 큰 쪽으로 적는다 (돌 기둥 + 쇠창살인 fence 는 stone). 잔무늬 텍스처는 `python3 Tools/BlenderKit/detailtex.py` 로 만든다
(`Assets/_Necro/Art/Materials/Detail/detail_<종류>_albedo.png`·`_normal.png`, 이어 붙는 1024, 한 장 = 실제 0.6~0.9 m).
