# Rearcar Forever

리어카팩 3.0을 **NVForever 0.10.0**에서 실행하는 도구와 시험 기록입니다. Windows · TTW 3.4 · 한국어 환경에서 확인했습니다. 개발 중인 구성으로 새 게임에서 시험한 구간만 기록합니다.

**[전용 실행 폴더 만들기](docs/instance.md)** · [12월 21일 검증 결과](docs/qa-20261221.md) · [측정 CSV](docs/runs-20261221.csv)

원본 팩과 게임을 설치한 PC에서 `tools/prepare_instance.py`를 사용합니다. 원본 MO2의 `mods`와 `overwrite`를 참조하고 프로필, 설정, 저장 폴더는 분리합니다. 실제 모드 파일은 각자 설치한 사본에서 생성합니다.

## 12월 21일 변경 사항

- **모하비 새 게임**에서 대화 이벤트 등록을 목록 하나로 바꾸자 진입 시간 중앙값이 **83.9초에서 30.5초**로 줄었습니다. Compat로 3쌍을 번갈아 비교했습니다. 미첼 박사의 한국어 자막도 확인했습니다.
- **HUD**의 닫는 태그 세 곳과 잘못된 include를 수정했습니다. 나침반 눈금이 오른쪽으로 넘치는 증상도 별도로 고쳤습니다.
- 인물 위와 하단에 자막이 겹칠 때 `Start-RearCar-DAD.cmd`로 NVForever 일반 자막을 끌 수 있습니다. 강제 표시 대사에서는 두 자막이 모두 남습니다.
- **IRNPC와 RAD**를 유지한 Compat에서 설정 무시 경고 두 건을 해소했습니다. 초기 설정과 저장을 복원한 뒤 전역값 여섯 개를 대조했습니다. Lite도 시험 세이브를 불러와 미첼 박사 집에 돌아왔습니다.
- **TTW 시작창**은 이 팩의 Quick Start 한글 패치가 켜졌을 때 나타나지 않았습니다. 영문 본체만 켰을 때와 둘 다 껐을 때는 한글 선택창이 떴습니다. TTW QA는 두 항목을 끈 구성을 유지합니다.
- **NVForever 0.10.1**은 별도 폴더에서 모하비 새 게임의 대화 등록과 UI 경고만 비교했습니다.

| 나침반 수정 전 | 수정 후 |
| --- | --- |
| ![나침반 눈금이 오른쪽 끝까지 이어짐](docs/images/compass-before.png) | ![나침반 눈금이 중앙 표시 영역에 들어옴](docs/images/compass-after.png) |

## 12월 19일 최초 시험

| 시험 프로필 | 플러그인 | 2026-12-19에 확인한 구간 | 당시 남은 과제 |
| --- | ---: | --- | --- |
| Compat | 171 | 모하비 새 게임 → 미첼 박사 집 → 수동 저장 → 재로드, 실내 조명과 한글 HUD | 로딩 정지 시간과 IRNPC·RAD 경고 |
| Lite | 168 | 모하비 새 게임, IRNPC·RAD 제외 후 해당 설정 경고 미관찰 | 수동 저장과 재로드 |
| TTW QA | 167 | 시작 지역 선택 → 수도 황무지 → 오프닝 시작 → 볼트 101 출생 장면과 성별 선택창 | 성별 선택 이후 진행과 볼트 탈출 |

기존 세이브 이전, 두 황무지 간 이동, 트럭 기지 작동, MCM 설정 유지, 장기 플레이는 미검증입니다. 리어카팩 3.02에 대한 호환 판정도 보류합니다.

### 처음 발견한 두 가지 문제

**로딩 중 프레임 정지** · Compat 새 게임과 재로드에서 각각 22.5초와 23.5초 후에 프레임이 다시 갱신됐습니다. 같은 프레임에서 `gr_dynamicambientdialogue.txt`의 처리 시간이 각각 20.460초와 18.479초로 기록됐습니다. [최초 측정표와 비교 절차](docs/hitches.md) · [17개 실행의 시간 기록](docs/timings.csv)

**실내 조명과 TTW 시작** · 미첼 박사 집에서는 SILE 조명 배율을 바꾼 뒤 복도가 보였습니다. TTW에서는 Quick Start 두 항목을 끈 뒤 시작 지역 선택창이 나타났습니다. [화면 비교와 UI 경고](docs/qa.md)

| 미첼 박사 집 · 팩 기본 배율 | 같은 복도 · 두 배율을 1.0으로 조정 |
| --- | --- |
| ![HUD와 희미한 윤곽만 보이는 복도](docs/images/pack-interior.png) | ![조명 수정 후 벽과 바닥이 보이는 복도](docs/images/pack-interior-lightfix.png) |

## 개발에 참여하기

- **모드팩이 없어도** [Compat 목록](profiles/Compat), [Lite와 TTW QA의 차이](profiles/variants.json), [화면 및 경고](docs/qa.md)를 검토할 수 있습니다. Python 3.10 이상에서 `python tools/build_overlay.py --check`로 목록을 검사합니다.
- **원본 팩이 있는 경우** [전용 실행 폴더](docs/instance.md)를 만드세요. [기존 오버레이 ZIP 방식](docs/reproduce.md)은 최초 시험 재현용입니다. 저장소 ZIP을 MO2에 직접 설치하지 마세요. 게임·모드·NVForever 실행 파일·세이브를 제공하지 않습니다.
- **한 번에 한 증상씩** [이슈](https://github.com/munument1/Rearcar-Forever/issues/new/choose)에 빌드, 프로필, 재현 순서와 결과를 남겨 주세요. 수정은 별도 브랜치에서 진행하고 비교 결과를 PR에 붙입니다. 경로가 포함된 전체 로그나 원본 모드 파일은 공개하지 마세요.

회귀 검사는 `python -B -m unittest discover -s tools -v`로 실행합니다. 게임을 실행하지 않으므로 실제 플레이 기록과 구분하세요.

[대상 NVForever 릴리스](https://github.com/LootJunkieAzza/NVForever/releases/tag/v0.10.0) · [MO2 연동 문서](https://github.com/LootJunkieAzza/NVForever/blob/v0.10.0/docs/mod-organizer-2.md)
