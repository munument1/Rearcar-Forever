# 검은 화면 두 가지와 한글 UI

**12월 21일 후속 기록**에서 [UI 경고 비교, 대화 처리와 세이브 복원](qa-20261221.md)을 확인할 수 있습니다.

2026-12-19 KST 작업 기록, 당시 화면 캡처와 실행 이벤트를 12월 20일에 대조했습니다. 화면은 960×540의 별도 시험에서 얻었습니다. 수동 저장·재로드 성공 여부는 Compat의 다른 실행에서 확인했습니다. 실행 번호는 [측정표](hitches.md)와 같습니다.

## 1. 미첼 박사 집의 조명

`GSDocMitchellHouse` 복도에서 HUD가 보이는데 벽과 바닥이 거의 안 보였습니다. 같은 구도의 네 화면에서 실내 밝기를 비교했습니다.

| 05 · 팩 없이 직접 진입 | 06 · 팩 기본값 |
| --- | --- |
| ![팩 없이 보이는 복도](images/vanilla-interior.png) | ![팩 적용 후 어두워진 복도](images/pack-interior.png) |
| **08 · SILE 제외** | **09 · SILE 유지, 배율 두 개 변경** |
| ![SILE를 제외한 복도](images/pack-interior-nosile.png) | ![두 배율을 복원한 복도](images/pack-interior-lightfix.png) |

09에서는 SILE의 다른 색감 설정을 유지했습니다. 다음 두 값은 원래 각각 `0`이었습니다. 두 값 중 어느 하나만으로 충분한지는 별도 시험이 필요합니다.

```ini
[Lights]
fRadiusMult = 1.0
fFadeMult = 1.0
```

그 전에 적용했던 Script Runner 문법 수정도 유지합니다. 대상은 `nvse/plugins/scripts/gr_SILE.txt`의 조건식 일부입니다.

```diff
-GetCellFlag rCell 0 == ||
+(GetCellFlag rCell 0) == 0 ||
```

Compat 10에서 수동 저장을 기록했고, 11에서 같은 세이브와 엔진 상태를 복원한 뒤 `GSDocMitchellHouse`에서 `playing` 상태로 돌아왔습니다. 굿스프링스 야외는 별도 직접 진입으로 확인했습니다. 실내에서 문을 통해 야외로 이동하는 과정은 이 자료로 검증할 수 없습니다.

## 2. TTW 시작 지역 선택창

세 실행 14~16의 시험용 `NVForever.ini`는 바이트 단위로 같았습니다. 아래 설정은 TTW 시작 퀘스트를 선택합니다. 모하비 시작에서도 TTW 플러그인은 유지됩니다.

```ini
[General]
sCharGenQuest=001FFFF8
sIntroMovie=
```

| 14 · Lite에 같은 TTW 시작 설정, Quick Start 켬 | 15 · TTW QA, 본체와 한국어 패치 끔 |
| --- | --- |
| ![대기 셀에서 HUD만 보이는 화면](images/ttw-start-42s.png) | ![수도 황무지와 모하비 선택창](images/ttw-noquickstart.png) |

- 14에서 `TTWStart`가 실행되고 `TTWPlayerHoldingCell`에 도달했습니다. 40초 넘게 기다린 기록이 있지만 `TTWStartMessage` 이벤트가 없었습니다.
- 15에서 `TTWStartMessage`가 나타났습니다. 16에서는 첫 번째 버튼인 수도 황무지를 선택했고, 오프닝이 시작됐습니다. 로그에 12.4초 지점에서 건너뛴 기록이 있습니다.
- 16의 마지막 확인 지점은 `Vault101d`의 `CG00ChooseSexMessage`입니다. 성별 선택을 완료한 뒤의 진행은 미검증입니다.

Lite에서 TTW QA로 바뀐 두 항목은 `NewVegasQuickStart`와 `NewVegasQuickStart kor patch`입니다. 플러그인 목록에서는 `NewVegasQuickStart.esp` 하나가 빠집니다. 두 항목을 함께 바꿨기 때문에 어느 쪽이 영향을 줬는지는 아직 모릅니다.

## 3. HUD 경고를 좁히는 순서

`language=ko`와 `menu-font=Sharp`를 사용했습니다. Compat에는 `M.U.X. Series - Interface Overhaul 8.2b`가 켜져 있고 `M.U.X. Interface Overhaul Fix And Tweaks`가 꺼져 있습니다. 한글 HUD와 시작 지역 선택지는 보입니다. 전체 메뉴·글꼴·번역 품질은 아직 평가하지 않았습니다.

| 확인 대상 | 팩 적용 기록 16개 | 팩 없는 기록 05 |
| --- | --- | --- |
| `menus/main/hud_main_menu.xml` | 46행의 `_Unarmed`와 `_range`, 1365행의 `_visible`과 `visible_` 닫는 태그 불일치 | 486행의 다른 경고 |
| `menus/globals.xml` | 69행의 `_VUI+ScreenRatio`와 `_VUI+ScreenHeight` 불일치 | 해당 경고 미관찰 |
| `VUI+\Image_Outline.dds` | include 대상을 찾지 못함 | 해당 경고 미관찰 |
| `menus/generic/quest_added.xml` | 158행 태그 경고 | 같은 경고가 있음 |

같은 실행에서 경고가 여러 번 나와도 한 번으로 셌습니다. 로그의 행 번호는 그 실행의 입력을 가리킵니다. 이 자료만으로 화면 이상이 발생했는지, 어느 모드가 해당 파일을 제공했는지는 판단할 수 없습니다.

1. MO2의 Data 탭 또는 `fnvtool vfs mods`로 실제 적용되는 HUD XML과 리소스의 제공 모드를 확인합니다. `overwrite`도 확인합니다.
2. 같은 해상도와 언어, 장소에서 기본 HUD와 퀘스트 알림을 캡처합니다. 글자가 잘리거나 겹치는 위치가 있다면 함께 표시합니다.
3. 복제 프로필에서 확인된 한 항목만 바꾸고 같은 장면을 비교합니다. 경고 변화와 화면 변화를 따로 기록합니다. 원본 XML·DDS 대신 차이와 화면만 공유합니다.

## 4. 남은 경고와 의존성

- **Titans of the New West**에서 `WeapUniqueA321PlasmaRifle`을 유효한 `2HA` 무기로 인식하지 못했다는 경고가 남았습니다. 해당 장비와 연동 패치를 먼저 확인합니다.
- **IRNPC·RAD**의 설정 무시 경고가 Compat 10에 있었습니다. Lite 12에서는 관련 모드를 꺼서 경고가 사라졌습니다. 두 모드의 설정 처리를 수정한 것은 아닙니다.
- **이동식 트럭 기지**의 `MTB.esm`은 당시 기록상 `MyNavmeshCompatibilityPatch.esm`이 요구합니다. 두 항목을 유지했습니다. 이 자료에는 원본 플러그인이 없어 마스터 정보를 다시 읽거나 탑승·이동을 시험하지 못했습니다.
- 초기 구성에서 플러그인 스크립트 2,384개 중 2,383개를 소스로 컴파일했고 1개는 바이트코드 경로를 사용했다는 작업 기록이 있습니다. Script Runner 440개도 초기 구성의 검사 수치입니다. 이후 세 프로필의 실행 성공률로 환산하지 않습니다.

[처음으로](../README.md) · [프로필 재현](reproduce.md)
