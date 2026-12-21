# 12월 19일 MO2 프로필 재현 가이드

원본을 유지하면서 12월 21일의 DAD·UI·설정 변경까지 적용하려면 [별도 실행 폴더 만들기](instance.md)를 사용하세요. 아래 ZIP은 초기 비교용입니다.

기준은 2026-12-19에 사용한 리어카팩 3.0, TTW 3.4, Windows, MO2, [NVForever 0.10.0](https://github.com/LootJunkieAzza/NVForever/releases/tag/v0.10.0)입니다. 저장소에 게임 데이터나 원본 모드는 없습니다. 새 게임으로만 시험하고 일반 플레이용 프로필과 세이브는 그대로 둡니다.

## 팩 없이 검토하기

저장소 루트에서 Python 3.10 이상으로 실행합니다. 외부 패키지는 필요 없습니다. 환경에 따라 `python` 대신 `py -3`을 사용할 수 있습니다.

```powershell
python tools/build_overlay.py --check
python tools/test_snapshot.py -v
```

첫 명령은 파일을 쓰지 않고 목록만 검사합니다. 두 번째 명령은 임시 폴더에서 프로필과 ZIP, 로그 추출, Windows 런처를 검사합니다. Windows 이외 환경이거나 MO2 또는 NVForever가 실행 중이면 런처 시험을 건너뜁니다. 설치 여부와 플러그인 내부 마스터, 실제 화면은 이 검사로 확인할 수 없습니다.

| 이름 | `modlist.txt`의 `+` 행 | 플러그인 | 직전 프로필에서 바뀌는 항목 |
| --- | ---: | ---: | --- |
| Compat | 885 | 171 | [기준 목록](../profiles/Compat) |
| Lite | 881 | 168 | IRNPC와 RAD 계열 4개 모드 해제, ESP 3개 제외 |
| TTW QA | 879 | 167 | NewVegasQuickStart와 한글 패치 해제, ESP 1개 제외 |

모든 프로필 이름은 `The RearCar Pack - NVForever `로 시작합니다. [프로필별 변경 목록](../profiles/variants.json)을 순서대로 적용합니다. `+` 행 수는 MO2 목록에서 센 값입니다. 실제 엔진이 읽은 폴더 수와 다를 수 있습니다. 당시 세 프로필에서 `plugins.txt`와 `loadorder.txt`는 각각 동일했고 `archives.txt`도 공통이었습니다.

Compat는 Shader Loader·Vanilla Plus 일부 효과·Smooth Terrain·DXVK, B42 Inertia Script Runner 두 항목, Better Transitions - NVSE, M.U.X. 추가 수정, Crosshair Aligned With Gun 보정 스크립트를 끈 상태입니다. 원본 Mojave 전체와의 차이는 여기서 다시 계산할 수 없습니다. [Compat 전체 목록](../profiles/Compat/modlist.txt)을 기준으로 비교하세요.

## 원본 팩이 있는 PC에서 로컬 ZIP 만들기

1. 게임과 MO2를 닫고, 리어카팩의 별도 시험용 사본을 마련합니다. 이름이 같은 기존 시험 프로필, `NVForever-Local`, `RearCar NVForever Fixes` 또는 `RearCar NVForever Lighting Fix`가 있다면 먼저 별도 보관합니다. 가능하면 새 사본을 사용합니다.
2. 아래 두 경로를 자신의 환경에 맞게 바꿉니다. `--mojave`는 원본 MO2의 Mojave 프로필 폴더입니다. `--output`은 저장소 밖에 만들 새 ZIP 경로입니다.

```powershell
python tools/build_overlay.py --mojave "D:\RearCar-Test\profiles\The RearCar Pack - Mojave" --output "D:\RearCar-local.zip"
```

3. 생성기는 지정한 폴더에서 `fallout.ini`, `falloutprefs.ini`, `falloutcustom.ini`를 그대로 읽어 세 프로필에 복사합니다. 개인 INI가 들어가므로 생성된 ZIP은 로컬에서만 사용합니다. 원본 MO2 폴더는 수정하지 않으며 출력 ZIP이 이미 있으면 중단합니다.
4. ZIP 내용을 시험용 `ModOrganizer.exe`, `mods`, `profiles`가 있는 폴더에 풉니다. 설치된 모드 버전과 경로가 다르면 중단하고 원본을 대조합니다. 다음 단계에서 SILE 원본 두 파일을 사용합니다.

```text
mods/Simple Interior Lighting Enhancement/nvse/plugins/scripts/gr_SILE.txt
mods/Simple Interior Lighting Enhancement INI/config/SILE.ini
```

5. `Start-RearCar-NVForever.cmd`를 실행합니다. `1`은 Compat, `2`는 Lite, `3`은 TTW QA입니다. 처음에 `nvforever.exe`와 게임 폴더 또는 `Data`의 경로를 지정합니다. MO2를 직접 띄우지 않고 NVForever에 `--mo2`, `--profile`, `--data`, `--play`, `--menu`를 전달합니다. 프로필별로 `NVFOREVER_HOME`을 분리합니다.
6. 모하비 시험은 `1` 또는 `2` → 새 게임으로 시작합니다. TTW는 `3` → 새 게임 → 수도 황무지에서 시작을 선택합니다. `NVForever.ini`는 최초에만 만듭니다. 이미 사용한 설정이라면 `[General]`의 시작 퀘스트와 오프닝 설정을 확인합니다.

**두 가지 검사 명령의 차이** · 앞의 Python `--check`는 목록만 읽습니다. 아래 명령은 게임을 실행하지 않지만 별도 모드에 SILE 수정본을 만들고 `NVForever-Local`에 경로와 최초 설정을 저장합니다. 시험용 사본에서만 실행하세요.

```powershell
.\Start-RearCar-NVForever.cmd 1 --check
```

런처가 원본에서 만드는 파일은 `RearCar NVForever Fixes`의 `gr_SILE.txt`와 `RearCar NVForever Lighting Fix`의 `SILE.ini`입니다. [수정 내용](qa.md)을 참조하세요. 원본의 예상 문자열과 값이 다르거나 기존 수정본이 다르면 덮어쓰지 않습니다. 전체 팩의 설치 상태를 확인하는 검사는 아닙니다.

## 12월 20일에 확인한 범위

- 이전 오버레이는 파일 34개, SHA-256 `e7705ca102d8d545b763050e2ebec24f7e9102117e2386400c6a080dd415e44f`였습니다. 당시 INI 사본을 넣었을 때 런처 변경 전 생성물의 파일명과 파일 내용 34개가 모두 일치했습니다. ZIP 자체의 압축 바이트는 비교 대상에서 제외했습니다.
- 기존 런처가 한글 경로를 UTF-8로 기록하고 Windows PowerShell에서 기본 인코딩으로 읽어 두 번째 실행에서 JSON 해석에 실패하는 현상을 재현했습니다. [런처](../overlay/Start-RearCar-NVForever.cmd)의 `Get-Content`에 `-Encoding UTF8`을 추가했습니다. 같은 INI를 사용하면 이전 ZIP과 달라지는 파일은 이 CMD 하나입니다.
- 임시 폴더와 실행할 수 없는 파일 대역으로 세 프로필의 `--check`, 한글 경로 재사용, TTW 설정 분리와 기존 수정본 보호를 확인했습니다. 변경 후 원본 팩에서 새로 게임을 실행하지 않았습니다. 실제 설치자의 INI가 다르면 생성 결과도 달라집니다.

## 되돌리기

원래 MO2 프로필과 기존 실행 항목을 선택합니다. 이 도구는 `ModOrganizer.ini`나 기존 게임 실행 항목을 수정하지 않습니다. `NVForever-Local`에는 시험 세이브도 남습니다. 경로만 초기화하려면 게임을 닫고 `paths.json`만 따로 옮깁니다.

[MO2 기본 동작과 지원 범위](https://github.com/LootJunkieAzza/NVForever/blob/v0.10.0/docs/mod-organizer-2.md) · [처음으로](../README.md)
