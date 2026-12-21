"""Let the existing local MTB travel quest run its own exit branch."""
from hashlib import sha256

from build_overlay import crlf
from pack_check import masters

FOLDER = "RearCar NVForever Truck"
BASE = "MTB.esm"
PATCH = "Mobile Truck Base patch.esp"
DEPENDENTS = {PATCH, "MyNavmeshCompatibilityPatch.esm"}
HASHES = {
    BASE: "85461de55bd50a54e85ed17248162391900d7801a69aba13c32649c31d27516b",
    PATCH: "8e00ad8d7664a74be12630296828e126064dc0d5fab33ee5c35673f7b73bc001",
}
REGISTER = "NVSE/plugins/scripts/gr_rcf_localtrip.txt"
CALLBACK = "NVSE/user_defined_functions/RCF_LocalTrip.gek"
# Zero starts another 2-hour leg. A negative value ends the active leg.
# bSound is set only once travel is underway. Leave fuel, markers, controls
# and all long-distance travel logic entirely to the original quests.
FILES = {
    REGISTER: crlf('''Ref rRCFTrip = CompileScript "RCF_LocalTrip.gek"
If Eval rRCFTrip
    SetGameMainLoopCallback rRCFTrip 1 1
EndIf'''.splitlines()),
    CALLBACK: crlf('''Begin Function {}
    If Eval (GetQuestRunning tdxVanTravelQuest) && (tdxVanTravelQuest.bSound == 1)
        If Eval (tdxVanTravelQuest.fTimer >= 0) && (tdxVanTravelQuest.fTimer <= 0.05)
            Set tdxVanTravelQuest.fTimer To -0.01
        EndIf
    EndIf
End'''.splitlines()),
}


def additions(layer, dirs, plugins):
    for name, expected in HASHES.items():
        if name not in plugins or sha256(layer.original(dirs, name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Check the tested version of {name} before applying the travel fix")
    dependents = {name for name in plugins[plugins.index(BASE) + 1:]
                  if BASE.casefold() in masters(layer.original(dirs, name, allow_overwrite=True))}
    if dependents != DEPENDENTS:
        raise ValueError("Check additional Mobile Truck Base overrides")
    for rel, buf in FILES.items():
        if any((d / rel).exists() for d in dirs):
            raise ValueError(f"An existing script already uses {rel}")
        yield f"mods/{FOLDER}/{rel}", buf
