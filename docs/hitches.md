# 로딩 중 프레임 정지와 Dynamic Ambient Dialogue

**12월 21일 후속 시험**에서 시작 스크립트 제외, 등록 한 줄 제외, 목록 등록 방식 변경을 비교했습니다. [새 게임 3쌍과 저장 복원 결과](qa-20261221.md)

이 문서는 12월 19일에 처음 발견한 `gr_dynamicambientdialogue.txt`의 실행 시간과 당시 조사 계획을 정리합니다. Compat의 새 게임과 재로드에서 프레임 갱신이 멈췄고, 이후 플레이 상태로 돌아왔습니다.

## 같은 수동 저장으로 이어지는 두 실행

2026-12-19 KST · Windows 11 · Ryzen 7 5800X · RTX 5070 Ti · NVIDIA 621.35 · Vulkan · 1280×720 · NVForever [v0.10.0](https://github.com/LootJunkieAzza/NVForever/releases/tag/v0.10.0) · [빌드 82a3a3b](https://github.com/LootJunkieAzza/NVForever/commit/82a3a3b395feba196d5ec2c01e74b7004be578a4) · Compat

| 실행 | 정지 경고 프레임 | 스크립트 시간 | 그중 읽기·컴파일 | 프레임 재개까지 | 이후 관찰 |
| --- | ---: | ---: | ---: | ---: | --- |
| 10 · 새 게임 | 2 | 20,460 ms | 1 ms | 22.5초 | 미첼 박사 집 진입, 수동 저장 성공 |
| 11 · 위 저장 재로드 | 118 | 18,479 ms | 1 ms | 23.5초 | 세이브·엔진 상태 복원, 같은 실내에서 플레이 재개 |

10의 수동 저장 쓰기는 157 ms였습니다. 11은 불러오기를 위해 새로 시작한 프로세스입니다. 두 측정 구간을 더하거나 프레임 정지 시간을 저장 쓰기 시간으로 해석하지 않습니다.

[시간 이벤트 CSV](timings.csv)에서 10의 387·389·1119행과 11의 593·595·1501행을 대조할 수 있습니다. `line`은 각 원본 JSONL의 행 번호입니다. 두 실행 모두 `warning`과 `DAD`가 같은 프레임에 있고 뒤에 `resumed`가 있습니다.

## 17개 실행에서 관찰한 패턴

- 팩을 사용한 16개 기록에서 이 스크립트의 시간은 **17.741~25.203초**, 중앙값 **18.575초**였습니다. 읽기·컴파일은 16개 모두 1 ms로 표시됐습니다. 여러 프로필과 직접 진입 시험이 섞여 있어 통제된 벤치마크로 볼 수 없습니다.
- 14개 기록에 정지 경고와 복구가 함께 있습니다. 모두 `loading` 상태였고 경고 프레임에 스크립트 시간도 기록됐습니다. 정지 시간은 19.5~27.1초였습니다.
- 01과 07에서는 프레임 0에 긴 스크립트 처리 시간이 기록됐습니다. 05는 팩 없이 직접 진입한 한 사례이며 세 이벤트가 모두 없었습니다.
- UI 경고나 SILE 변경으로 이 시간이 줄었다는 근거는 없습니다. 08의 SILE 제외 시험에서도 해당 스크립트 시간이 17.822초였습니다.

| CSV 실행 번호 | 조건 |
| --- | --- |
| 01–02 | 초기 NVForever 프로필, 새 게임·재로드 |
| 03–04 | Compat 조정 중의 서로 다른 구성 |
| 05–09 | 팩 없는 실내, 팩 적용 실내, 야외, SILE 제외, 조명 배율 수정 순 |
| 10–11 | 조명 수정 후 Compat 새 게임과 수동 저장 재로드 |
| 12 | Lite 모하비 새 게임 |
| 13–14 | Lite에 TTW 시작 설정을 적용한 두 시험 |
| 15–16 | TTW QA 시작 지역 선택창, 이어서 별도 실행으로 수도 황무지 선택 |
| 17 | 오버레이 Compat의 짧은 구동 확인 |

## 개발자가 먼저 비교할 것

1. [재현 절차](reproduce.md)로 Compat 복제본 A를 준비합니다. 모하비 새 게임을 열고 `GSDocMitchellHouse` 진입과 수동 저장·재로드를 각각 기록합니다.
2. MO2에서 `Dynamic Ambient Dialogue`와 `Dynamic Ambient Dialogue 1.01` 중 어느 쪽의 `nvse/plugins/scripts/gr_dynamicambientdialogue.txt`가 실제로 적용되는지 확인합니다. 두 항목 모두 목록에 있습니다.
3. 별도 시험 복제본 B에서 해당 스크립트만 제외합니다. 아래 우선순위의 동명 파일이 대신 적용되지 않는지 확인합니다. 플러그인, SILE, UI와 그래픽 설정은 고정합니다. 기존 세이브를 가져오지 말고 각 조건에서 새로 저장합니다.
4. 동일한 캐시 조건에서 A와 B를 번갈아 각 3회 이상 실행합니다. 새 게임·재로드를 구분해 프레임 정지 시간, 플레이 진입 시간, 대화 기능 변화도 기록합니다. A로 되돌려 재현되는지 확인합니다.
5. 차이가 재현되면 개발자와 스크립트 실행 구간을 더 좁힙니다. 스크립트 제외는 원인 분리용 실험입니다. 이 저장소의 기본 목록은 두 모드를 유지합니다.

## 로그를 읽는 법

[0.10.0의 Script Runner](https://github.com/LootJunkieAzza/NVForever/blob/v0.10.0/crates/fnv-game/src/script_runner.rs#L222-L247)는 파일을 준비한 직후와 실행을 마친 뒤의 시간을 각각 기록합니다. 총 시간에 읽기·컴파일 시간이 포함됩니다. [250 ms 기록 기준](https://github.com/LootJunkieAzza/NVForever/blob/v0.10.0/crates/fnv-game/src/script_runner.rs#L41) 때문에 시간 행이 없다는 사실만으로 실행 여부를 판정할 수 없습니다.

[정지 감시 코드](https://github.com/LootJunkieAzza/NVForever/blob/v0.10.0/engine/nvforever/src/stall_watch.rs#L82-L123)는 첫 프레임 전 대기를 정지로 세지 않습니다. [경고 기준](https://github.com/LootJunkieAzza/NVForever/blob/v0.10.0/engine/nvforever/src/stall_watch.rs#L43)은 10초이고 검사 간격은 0.5초입니다. `resumed`는 정지 구간 전체의 관측값입니다. 덤프 요청만으로 프로세스가 종료됐다고 판단하지 않습니다.

```powershell
python tools/hitch_report.py "D:\QA\A\logs" "D:\QA\B\logs" -o "D:\QA\comparison.csv"
```

도구는 지정한 순서대로 각 폴더의 `events-*.jsonl`을 파일명순으로 읽습니다. 개별 JSONL을 지정해도 됩니다. 새 CSV에 실행 번호, 원본 행, 경과 시간, 프레임, 상태, 이벤트 종류와 시간만 씁니다. `warning`은 경고 시점, `DAD`는 대상 스크립트, `resumed`는 복구, `no_match`는 일치하는 이벤트가 없음을 뜻합니다. 빈칸은 미측정입니다. 원본 경로·캐릭터명·자유 텍스트는 내보내지 않습니다.

[처음으로](../README.md) · [조명과 UI](qa.md)
