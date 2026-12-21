# 리어카팩 원본을 유지하는 실행 방법

Windows에서 리어카팩 3.0, TTW 3.4, NVForever 0.10.0과 Python 3.10 이상을 사용합니다. `python --version`으로 설치를 확인하세요. 표준 라이브러리만 사용합니다. [측정 결과와 확인 범위](qa-20261221.md)

## 새 폴더에 준비하기

리어카팩 MO2와 NVForever를 종료하고 저장소 루트에서 PowerShell을 엽니다. 아래 네 경로를 설치 위치에 맞춥니다. `--output`의 상위 폴더는 미리 준비하고, 마지막 폴더 이름은 아직 없는 것으로 고릅니다.

```powershell
$paths = @(
  '--pack', 'D:\Modpacks\The RearCar Pack',
  '--exe', 'D:\Engines\NVForever-0.10.0\nvforever.exe',
  '--data', 'C:\Games\Fallout New Vegas\Data',
  '--output', 'D:\RearCar-NVForever-Test'
)
python -B tools/prepare_instance.py @paths --check
```

목록에 있는 활성 모드 폴더와 플러그인 실물을 찾습니다. 플러그인마다 TES4 헤더의 MAST 항목을 읽어 마스터 누락과 순서도 검사합니다. 대상 파일이 시험한 버전과 다르거나 MO2의 `overwrite`가 패치 대상을 덮으면 중단합니다. 실패 원인을 확인하기 전에 원본 파일을 바꾸지 마세요.

검사에 통과했다면 같은 경로로 생성하고 실행기를 점검합니다.

```powershell
python -B tools/prepare_instance.py @paths
& 'D:\RearCar-NVForever-Test\Start-RearCar.cmd' --check
```

첫 명령은 새 폴더에 프로필과 덮어쓰기 파일을 만듭니다. 두 번째 명령은 경로와 생성된 파일의 무결성을 검사합니다. 모드 전체의 호환성, 화면, 게임 진행은 게임에서 따로 확인해야 합니다.

## 플레이하기

생성한 폴더의 `Start-RearCar.cmd`를 더블클릭해 번호를 고릅니다. 인수로 `1`, `2`, `3`을 넘겨도 됩니다. NVForever 메뉴에서 **새 게임**을 선택하세요.

| 번호 | 이름 | 플러그인 | 시작 방식 |
| --- | --- | ---: | --- |
| 1 | Compat | 171 | 모하비. IRNPC·RAD 사용 |
| 2 | Lite | 168 | 모하비. IRNPC·RAD 제외 |
| 3 | TTW QA | 167 | 새 게임에서 지역 선택. 수도 황무지를 선택해 TTW 시작 |

- 기본 실행기는 NVForever 일반 자막을 유지합니다. 인물 위와 하단에 같은 대사가 보이면 `Start-RearCar-DAD.cmd`를 선택해 보세요. 기본 실행기에 `--no-general-subtitles`를 붙여 실행합니다. 강제 자막이 있는 대사와 DAD가 표시하지 않는 대사는 따로 확인해야 합니다. 대화 메뉴의 자막 옵션은 건드리지 않습니다.
- 저장 위치는 `NVForever-Local\<프로필>\saves`입니다. 설정·로그·캐시·게임에서 바꾼 모드 설정도 해당 프로필 안에 남습니다. 다른 프로필이나 기존 게임에서 사용하던 세이브를 옮겨 쓰는 시험은 하지 않았습니다.
- 한국어와 Sharp를 지정합니다. 기존 NVForever에서 `NotoSansKR-Bold.ttf`를 찾으면 경로만 참조합니다. 글꼴 파일은 설치하거나 배포하지 않습니다.
- TTW QA에만 `sCharGenQuest=001FFFF8`, `sIntroMovie=`를 처음 설정합니다. TTW 플러그인은 세 프로필 모두에 있습니다. 메뉴에서 시작 옵션을 바꾸면 해당 프로필의 설정에 남을 수 있습니다.
- 원래 사용하던 MO2로 돌아가려면 NVForever를 종료하고 기존 MO2를 엽니다. 시험 폴더에서 만든 세이브를 보관하려면 해당 폴더도 유지하세요.

## 무엇이 바뀌는가

[프로필 기준 목록](../profiles/Compat)과 [변경 목록](../profiles/variants.json)을 사용합니다. 사용자의 원본 Mojave 프로필에서는 `fallout.ini`, `falloutprefs.ini`, `falloutcustom.ini`를 읽어 복사합니다. 개인이 바꾼 모드 목록을 자동 병합하지 않습니다.

전용 `ModOrganizer.ini`는 NVForever에서 `--mo2`로 읽는 파일입니다. 원본 `mods`와 `overwrite`를 참조하고, 전용 폴더에 생성한 SILE 두 항목, DAD와 HUD 덮어쓰기를 절대 경로로 먼저 읽도록 구성합니다. 이 폴더에 MO2를 설치할 필요가 없습니다. 폴더나 원본 팩의 위치가 바뀌면 새 출력 경로에 다시 생성하세요.

Compat에서는 MO2에서 우선순위가 가장 높은 IRNPC와 RAD의 숫자 설정이 있을 때만 `NVForever-Local\Compat\mods\GameRoot\data\config`에 초기 사본을 만듭니다. 원본의 `overwrite`에 저장된 RAD 설정도 이 복사 대상에 포함됩니다. 실행할 때마다 새로 복사하지 않습니다.

## 개발용 대조군 만들기

다른 이름의 새 출력 폴더를 지정하고 다음 옵션을 필요에 따라 붙입니다. 비교할 때는 한 가지 조건만 바꾸세요.

| 옵션 | 변경 |
| --- | --- |
| `--without-dad-fix` | 원본 DAD의 개별 이벤트 등록 사용 |
| `--without-ui-fix` | 원본 M.U.X.와 Vanilla UI Extension의 XML 사용 |
| `--without-config` | Compat에서 IRNPC·RAD 초기 설정 복사 생략 |

이전 [ZIP 방식](reproduce.md)은 첫 시험을 재현할 때 사용합니다. 이 문서의 별도 실행 폴더와 섞지 마세요. 생성한 폴더는 로컬 전용입니다. 모드 파일, INI, 로그, 세이브나 그 압축본을 GitHub에 올리지 마세요.

[프로젝트 개요](../README.md)
