# 리어카팩 3.0 → NVForever 0.10.0 오버레이

1. 원본 리어카팩을 먼저 전부 풀고 MO2와 NVForever 게임 창을 닫아.
2. ZIP **내용물**을 `ModOrganizer.exe`, `mods`, `profiles`가 바로 보이는 리어카팩 폴더에 풀어. 원본 Mojave/Capital 프로필은 포함되지 않아. 이미 같은 이름의 NVForever 프로필을 수정해 쓰고 있다면 덮어쓰기 전에 그 프로필을 따로 백업해.
3. `Start-RearCar-NVForever.cmd`를 실행하고 원하는 프로필 번호를 고르면 돼. 처음 한 번은 설치한 **nvforever.exe**와 **Fallout New Vegas 게임 폴더**를 입력해. 게임 폴더 대신 `Data`도 가능해. 경로는 이 팩의 `NVForever-Local/paths.json`에만 기록돼.
4. 게임 메인 메뉴에서 **새 게임**을 골라. 기존 세이브를 가져오지 마. 세 설정과 세이브는 `NVForever-Local` 아래 프로필별로 분리돼.

| 번호 | 프로필 | 확인 범위 |
| --- | --- | --- |
| 1 | `The RearCar Pack - NVForever Compat` | 모하비 시작, 새 게임·수동 저장·재로드와 실내 조명 확인 |
| 2 | `The RearCar Pack - NVForever Lite` | IRNPC/RAD를 뺀 모하비 새 게임 확인 |
| 3 | `The RearCar Pack - NVForever TTW QA` | Quick Start와 그 한글 패치를 뺀 구성. TTW 시작 지역 선택창에서 수도 황무지를 골라 볼트 101 성별 선택까지 확인 |

3번은 이 런처가 처음 만드는 **별도 설정에만** TTW 시작 옵션을 넣어. 1·2번은 모하비 시작이 기본이야. 기존 NVForever 런처의 설정은 수정하지 않아. 한글 글꼴이 필요하면 이 실행에서 NVForever의 언어와 Sharp 글꼴 설정을 확인해. 기존에 설치된 지정 경로의 한국어 폰트는 있으면 재사용하지만 폰트 파일을 ZIP에 넣지 않았어.

## 이 ZIP이 하는 일 / 안 하는 일
- 테스트 프로필 3개의 로드 순서와 MO2 설정 파일을 추가해. 압축에는 모드팩 본체·NVForever 실행 파일·기존 세이브·내 PC의 `ModOrganizer.ini`가 없어.
- 실행 때 이미 설치된 SILE 원본에서 스크립트 한 줄과 조명 설정 두 값을 읽어 **별도 모드 폴더**에 수정본을 만들어. 원본과 예상 위치·값이 다르거나 기존 수정본 내용이 다르면 중단하고 덮어쓰지 않아.
- 이 실행 스크립트가 NVForever의 `--mo2`로 복제 프로필을 직접 읽어. 원본 MO2 실행 항목은 손대지 않아. 예전 B: 경로가 있는 원본 MO2는 기존 게임을 MO2로 실행할 때 직접 경로 정리가 필요할 수 있어.
- 볼트 탈출, 두 황무지 간 이동, 트럭 기지 기능, 장기 플레이는 아직 미검증이야. Titans 경고는 남아 있고 트럭 기지 플러그인은 공용 길찾기 패치의 의존성 때문에 유지했어.

원복하려면 기존 MO2 실행 항목과 원래 프로필을 쓰면 돼. 이 ZIP용 경로를 다시 선택하려면 `NVForever-Local/paths.json`만 따로 보관한 뒤 치워. `NVForever-Local` 폴더 전체에는 테스트 세이브도 들어가므로 통째로 지우지 마.
