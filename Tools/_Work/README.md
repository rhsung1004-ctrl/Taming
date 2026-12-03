# 작업 보관 (2단계)

Unity·게임에는 쓰이지 않는 작업용 보관 폴더입니다. Claude 작업 세션의 임시 폴더가 지워져도 다음 작업을 이어 갈 수 있게 둡니다.

- `stage2_tools.tar.gz`: 2단계(소품 품질·월드 채움) 작업 기록과 검사 도구 사본
  - `stage2/` 방향 메모(direction.md)·작업자 보고·검토 보고
  - `qa_checks/`, `wf_world/`, `world_v3_qa/`, `w4s2/`, `w5/`, `w6a/`, `s2c/`: 월드 검사(탈출·도달·길·다리·성능·배치·묻힘)와 생성·렌더 스크립트
  - `review_*`: 소품·월드 검토용 렌더 스크립트
  - `s2c/`: 2단계 C 통합 스크립트 (`mk_kit_final.sh` 소품 합치기, `final_gen.sh` 월드 생성+검사, `render.sh` 눈높이 렌더). `stage2/s2c_main.md` 가 지금 상태 요약
  - `workflows_copy/`: 여러 작업자를 돌리는 작업 흐름 스크립트 사본
  - 2단계 D: `k10a/`·`k10b/`(소품 시범 방식 A·B), `k11/`(블록 석조 넓히기: 빌드 실행기 build_d.py, 확인 rv.sh, 걷는 면 probe.py), `w8/`·`w9/`(들판 덮개·배치 고정 작업),
    `review_w8/`·`review_w9/`(들판 검토 wr4·wr5: 비교 그림 mk_cmp.py, 잃은 것 lost.py, 섞임 시험 persist.py), `review_k10_kr5s/`·`review_k10_kr5c/`·`review_k11/`(소품 검토),
    `s2d/`(2단계 D 통합 스크립트), `review_final_d/`·`i4/`(최종 검토·문서 그림). 보고는 `stage2/` 의 w8·wr4·w9·wr5·k10a·k10b·kr5s·kr5c·k11·kr6·i3·i4·fr3·fr4·ffix2 .md
  - 렌더 그림·모델·큰 렌더 로그(100 KB 넘는 log*)·저장소 코드 사본은 넣지 않았다
  - `realstub/`: Unity API 흉내 컴파일 검사 (`check.sh`). 참조 어셈블리는 NuGet 의 `UnityEngine.Modules` 2021.3.33 과 `Unity3D.SDK` 2021.1.14.1 을 받아 `nuget/mods`, `nuget/sdk` 에 풀어 쓴다
- 스크립트 안의 경로는 그때의 임시 폴더(`/tmp/claude-0/…/scratchpad`) 기준입니다. 풀어서 쓸 때 경로를 바꿉니다.
