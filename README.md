# Rearcar Forever

리어카팩 3.0을 **NVForever 0.10.0**에서 시험한 기록과 MO2 프로필 변경을 공유합니다. Windows · TTW 3.4 · 한국어 환경을 기준으로 합니다. **개발·검증 단계**이며, 새 게임으로 확인한 구간만 아래에 표시했습니다.

| 시험 프로필 | 플러그인 | 2026-12-19에 확인한 구간 | 다음 확인 |
| --- | ---: | --- | --- |
| Compat | 171 | 모하비 새 게임 → 미첼 박사 집 → 수동 저장 → 재로드, 실내 조명과 한글 HUD | 로딩 정지 시간과 IRNPC·RAD 경고 |
| Lite | 168 | 모하비 새 게임, IRNPC·RAD 제외 후 해당 설정 경고 미관찰 | 수동 저장과 재로드 |
| TTW QA | 167 | 시작 지역 선택 → 수도 황무지 → 오프닝 시작 → 볼트 101 출생 장면과 성별 선택창 | 성별 선택 이후 진행과 볼트 탈출 |

기존 세이브 이전, 두 황무지 간 이동, 트럭 기지 작동, MCM 설정 유지, 장기 플레이는 미검증입니다. 리어카팩 3.02에 대한 호환 판정도 보류합니다.

## 먼저 살펴볼 두 가지

**로딩 중 프레임 정지** · Compat 새 게임과 재로드에서 각각 22.5초와 23.5초 후에 프레임이 다시 갱신됐습니다. 같은 프레임에서 `gr_dynamicambientdialogue.txt`의 처리 시간이 각각 20.460초와 18.479초로 기록됐습니다. 스크립트 실행을 분리해서 비교할 필요가 있습니다. [측정표와 비교 절차](docs/hitches.md) · [17개 실행의 시간 기록](docs/timings.csv)

**실내 조명과 TTW 시작** · 미첼 박사 집에서는 SILE 조명 배율을 바꾼 뒤 복도가 보였습니다. TTW에서는 Quick Start 두 항목을 끈 뒤 시작 지역 선택창이 나타났습니다. [화면 비교와 UI 경고](docs/qa.md)

| 미첼 박사 집 · 팩 기본 배율 | 같은 복도 · 두 배율을 1.0으로 조정 |
| --- | --- |
| ![HUD와 희미한 윤곽만 보이는 복도](docs/images/pack-interior.png) | ![조명 수정 후 벽과 바닥이 보이는 복도](docs/images/pack-interior-lightfix.png) |

## 개발에 참여하기

- **모드팩이 없어도** [Compat 목록](profiles/Compat), [Lite와 TTW QA의 차이](profiles/variants.json), [화면 및 경고](docs/qa.md)를 검토할 수 있습니다. Python 3.10 이상에서 `python tools/build_overlay.py --check`로 목록을 검사합니다.
- **원본 팩이 있는 경우** [로컬 오버레이 만들기](docs/reproduce.md)를 따라 복제본에서 재현합니다. 소스 ZIP을 MO2에 직접 설치하지 마세요. 게임·모드·NVForever 실행 파일·세이브를 제공하지 않습니다.
- **한 번에 한 증상씩** [이슈](https://github.com/munument1/Rearcar-Forever/issues/new/choose)에 빌드, 프로필, 재현 순서와 결과를 남겨 주세요. 수정은 별도 브랜치에서 진행하고 비교 결과를 PR에 붙입니다. 경로가 포함된 전체 로그나 원본 모드 파일은 공개하지 마세요.

2026-12-20에 기존 기록을 대조하고 한글 경로 재사용 문제를 수정했습니다. 이 변경은 임시 폴더에서 런처의 `--check`까지 확인했습니다. 수정 후 게임을 다시 실행한 결과는 아직 없습니다.

[대상 NVForever 릴리스](https://github.com/LootJunkieAzza/NVForever/releases/tag/v0.10.0) · [MO2 연동 문서](https://github.com/LootJunkieAzza/NVForever/blob/v0.10.0/docs/mod-organizer-2.md)
