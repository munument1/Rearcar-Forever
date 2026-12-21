"""Interactive entry point copied to a private instance by prepare_instance.py."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def launch(root, mode, no_general_subtitles=False, check_assets=False):
    prefs = json.loads((root / "NVForever-Local/paths.json").read_text(encoding="utf8"))
    if Path(prefs["instance"]).resolve() != root.resolve():
        raise ValueError("경로가 달라졌습니다. 원래 위치로 돌리거나 별도 폴더에 다시 생성하세요.")
    label = prefs["labels"][int(mode)-1]
    profile = prefs["prefix"] + label
    exe, data = Path(prefs["exe"]), Path(prefs["data"])
    home = root / "NVForever-Local" / label
    for item in [exe, data / "FalloutNV.esm", home / "NVForever.ini"]:
        if not item.is_file():
            raise FileNotFoundError(item)
    if not (Path(prefs["pack"]) / "mods").is_dir():
        raise ValueError("원본 리어카팩의 mods 폴더를 찾을 수 없습니다.")
    for name in prefs.get("excluded", []):
        if (root / name).exists():
            raise ValueError(f"제외한 설정 파일이 다시 생겼습니다. {name}")
    files = prefs["files"]
    if check_assets:
        files.update(prefs.get("assets", {}))
    for name, digest in files.items():
        if sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"생성 후 파일이 바뀌었습니다. 변경 사항을 확인하세요. {name}")
    cmd = [str(exe), "--mo2", str(root), "--profile", profile, "--data", str(data),
           "--play", "--menu"]
    if no_general_subtitles:
        cmd.append("--no-general-subtitles")
    return cmd, dict(os.environ, NVFOREVER_HOME=str(home))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", choices=("1", "2", "3"))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--no-general-subtitles", action="store_true",
                        help="Disable NVForever overheard subtitles for this launch")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    mode = args.mode
    if not mode and not args.check:
        print("리어카팩 3.0 × NVForever   |   전용 저장 폴더 사용")
        print("1   Compat    모하비 · 기본 구성")
        print("2   Lite      모하비 · IRNPC와 RAD 제외")
        print("3   TTW QA    새 게임에서 시작 지역 선택")
        print("리어카팩 MO2를 닫고 실행하세요. 첫 시험은 새 게임을 권장합니다.")
        mode = input("실행할 번호 [1]  ").strip() or "1"
    if mode and mode not in ("1", "2", "3"):
        parser.error("1, 2, 3 중에서 선택하세요.")
    for index, choice in enumerate([mode] if mode else ["1", "2", "3"]):
        cmd, env = launch(root, choice, args.no_general_subtitles, args.check and index == 0)
        print(cmd[4], flush=True)
        if not args.check:
            if os.name == "nt":
                tasks = subprocess.check_output(
                    ["tasklist.exe", "/fi", "imagename eq nvforever.exe", "/fo", "csv", "/nh"])
                if b"nvforever.exe" in tasks.lower():
                    raise ValueError("이미 실행 중인 NVForever를 종료한 뒤 다시 시도하세요.")
            return subprocess.call(cmd, cwd=Path(cmd[0]).parent, env=env)
    print("OK")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
