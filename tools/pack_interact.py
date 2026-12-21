"""Keep the original out-of-combat gate in the 90 known weapon pickup files."""
from hashlib import sha256

from build_overlay import crlf

MOD = "Hit - B42 Interact - Weapons"
FOLDER = "RearCar NVForever Weapon Interact"
EDID = "Meshes/B42Interact/EdID"
RUNNER = "NVSE/plugins/scripts/ln_B42Interact.txt"
RUNNER_HASH = "2a634b4bf7161ece95a758fbc70452506ed437dd679cf160d8b31a880d794e3c"
CONDITION_HASH = "f0c8e979f798e025379be21214e6d613d53db422b25468d9aa11173b5aa2b6d1"
PATHS_HASH = "15a740ccf2d2a7015e892702316e65ce0eb6a37ec0dde986a2526749a517643d"
# The original did not use the value it read into rSrc. Write its combat
# predicate directly. Avoid %q / %r expansion inside the console string.
CONDITION = crlf(["[0]", '0=Goo1.AuxVarSetFlt "*_OK" (Player.IsInCombat == 0)'])


def targets(layer, dirs):
    base = layer.mods / MOD
    if base not in dirs or sha256(layer.original(dirs, RUNNER).read_bytes()).hexdigest() != RUNNER_HASH:
        raise ValueError("Expected the tested B42 Interact runner and Weapons pack")
    sources = list((base / EDID).glob("*/Add/Once/cnd.ini"))
    names = [f.relative_to(base).as_posix() for f in sources]
    index = "\n".join(sorted(s.casefold() for s in names))
    if sha256(index.encode("utf8")).hexdigest() != PATHS_HASH:
        raise ValueError("B42 Interact weapon pickup list changed")
    relevant = [p for p in dirs if (p / EDID).is_dir()]
    for name, source in zip(names, sources):
        if (layer.original(relevant, name) != source
                or sha256(source.read_bytes()).hexdigest() != CONDITION_HASH):
            raise ValueError(f"Unexpected weapon condition or priority for {name}")
        yield f"mods/{FOLDER}/{name}", CONDITION
