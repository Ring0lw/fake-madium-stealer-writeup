# applyNames.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import idc
import ida_name
import ida_nalt
import ida_typeinf

SAMPLES = {
    "00b76fd8175ecc390424934f950cbb9f6aad8705a80e74abb5ad8439abb7ef47": {
        "label": "d4.dat",
        "types": "struct VmScore { int hardHit; int hardwareScore; int softScore; int anyHit; }; struct SmbiosStringTable { char strings[48][96]; int count; };",
        "funcs": [
            (0x346981000, "xorDecode", "void __fastcall xorDecode(const unsigned __int8 *encoded, unsigned __int64 length, char *out)"),
            (0x346981030, "xorDecodeWide", "__int64 __fastcall xorDecodeWide(const unsigned __int8 *encoded, unsigned __int64 length, wchar_t *out, unsigned __int64 capacity)"),
            (0x346981070, "equalsIgnoreCase", "bool __fastcall equalsIgnoreCase(const char *left, const char *right)"),
            (0x3469810D0, "registryKeyExists", "__int64 __fastcall registryKeyExists(const unsigned __int8 *encodedPath, unsigned __int64 length)"),
            (0x346981140, "containsIgnoreCase", "__int64 __fastcall containsIgnoreCase(const char *haystack, const char *needle)"),
            (0x346981230, "smbiosTableContains", "__int64 __fastcall smbiosTableContains(SmbiosStringTable *table, const unsigned __int8 *encodedNeedle, unsigned __int64 length)"),
            (0x3469812B0, "findIgnoreCase", "__int64 __fastcall findIgnoreCase(const char *haystack, const char *needle)"),
            (0x346981350, "trimString", "unsigned __int64 __fastcall trimString(char *text)"),
            (0x3469813F0, "containsEncoded", "__int64 __fastcall containsEncoded(const char *haystack, const unsigned __int8 *encodedNeedle, unsigned __int64 length)"),
            (0x3469814D0, "collectSmbiosString", "void __fastcall collectSmbiosString(const unsigned __int8 *structure, const char *stringSet, unsigned __int64 stringSetLength, __int64 fieldOffset, SmbiosStringTable *table)"),
            (0x346981640, "cpuBrandIsSandbox", "__int64 cpuBrandIsSandbox(void)"),
            (0x346981780, "hypervisorVendorIs", "__int64 __fastcall hypervisorVendorIs(const unsigned __int8 *encodedVendor)"),
            (0x346981820, "scoreProcesses", "void __fastcall scoreProcesses(VmScore *score)"),
            (0x346981AF0, "isServerProductType", "bool isServerProductType(void)"),
            (0x346981D00, "scoreUserAndHost", "void __fastcall scoreUserAndHost(VmScore *score)"),
            (0x346982550, "scoreNetworkAdapters", "void __fastcall scoreNetworkAdapters(VmScore *score, int isHyperVRoot)"),
            (0x346982890, "scoreDisksAndDevices", "void __fastcall scoreDisksAndDevices(VmScore *score)"),
            (0x3469832C0, "scoreFirmwareTables", "void __fastcall scoreFirmwareTables(VmScore *score)"),
            (0x346984330, "allocaProbe", None),
            (0x346984050, "av_check", "bool av_check(void)"),
        ],
        "data": [
            (0x346985000, "adapterNeedleLengths"),
            (0x3469850A0, "adapterNeedles"),
            (0x346985140, "encVmMacPrefixes"),
            (0x346985170, "encEnumSystemFirmwareTables"),
            (0x346985190, "encGetSystemFirmwareTable"),
            (0x3469851A8, "encKernel32"),
            (0x346985300, "encSandboxCpuBrand"),
            (0x346985360, "encEnumUsbTabletKey"),
            (0x3469853C0, "encEnumDisplayKey"),
            (0x346985400, "encEnumMouseKey"),
            (0x346985440, "encEnumKeyboardKey"),
            (0x3469854A8, "encLanmanNt"),
            (0x3469854B0, "encServerNt"),
            (0x3469854B8, "encProductTypeValue"),
            (0x3469854E0, "encProductOptionsKey"),
            (0x346985598, "encVendorBhyve"),
            (0x3469855A8, "encVendorTcg"),
            (0x3469855B8, "encVendorMicrosoftHv"),
            (0x3469855C8, "encVendorXen"),
            (0x3469855D8, "encVendorVbox"),
            (0x3469855E8, "encVendorVmware"),
            (0x3469855F8, "encVendorKvm"),
        ],
    },
    "df3e2606da1e77b5a0bed171d13dcada33afe6b00fb1dec00ef49494fdb00031": {
        "label": "morvay.flu",
        "types": "struct BrowserEntry { const char *imageName; const char *fields[10]; }; struct LoaderParams { unsigned __int8 *statusBlock; void *loadLibraryA; void *getProcAddress; void *virtualAlloc; void *virtualProtect; void *flushInstructionCache; };",
        "funcs": [
            (0x180001370, "legacyElevatorDecrypt", None),
            (0x1800025F0, "getReturnAddress", "unsigned __int64 getReturnAddress(void)"),
            (0x1800029D0, "lookupBrowserByImageName", "BrowserEntry *__fastcall lookupBrowserByImageName(const char *imageName)"),
            (0x180002AA0, "RunStage", "int __fastcall RunStage(void *stageDirectory)"),
            (0x180002AF0, "formatInto", None),
            (0x180002B10, "buildStagePath", None),
            (0x180002BE0, "writeStageOutput", None),
            (0x180002CA0, "readStageFile", None),
            (0x180002DB0, "vlogLine", None),
            (0x180002E40, "logLine", "void logLine(const char *format, ...)"),
            (0x180002E70, "getOwnModuleDirectory", None),
            (0x180002F10, "abeStageThread", "unsigned int __stdcall abeStageThread(void *stageDirectory)"),
        ],
        "data": [
            (0x18000D0C0, "browserTable"),
        ],
    },
    "2f4b5628289abef516f21be65167e256d5f3e1bd0361300cf43d70f0cb3915c6": {
        "label": "d0.dat",
        "types": "",
        "funcs": [
            (0x2D2D82A30, "createHiddenDesktop", None),
            (0x2D2D86000, "handleOperatorCommand", None),
            (0x2D2D87DA0, "captureAndSendFrames", None),
            (0x2D2D88720, "runHvncSession", None),
        ],
        "data": [],
        "byName": [
            ("StartAddress", "hvncThread"),
        ],
    },
}


def brandSample(sample):
    stamped = 0
    missed = []
    if sample["types"]:
        ida_typeinf.idc_parse_types(sample["types"], 0)
    for address, name, prototype in sample["funcs"]:
        if not ida_name.set_name(address, name, ida_name.SN_NOWARN):
            missed.append(name)
            continue
        stamped += 1
        if prototype and not idc.SetType(address, prototype + ";"):
            missed.append(name + " type")
    for address, name in sample["data"]:
        if ida_name.set_name(address, name, ida_name.SN_NOWARN):
            stamped += 1
        else:
            missed.append(name)
    for old, new in sample.get("byName", []):
        address = idc.get_name_ea_simple(old)
        if address != idc.BADADDR and ida_name.set_name(address, new, ida_name.SN_NOWARN):
            stamped += 1
        else:
            missed.append(new)
    return stamped, missed


def main():
    digest = ida_nalt.retrieve_input_file_sha256()
    sample = SAMPLES.get(digest.hex() if digest else "")
    if sample is None:
        print("[!] this isnt one of the haze dlls")
        return
    stamped, missed = brandSample(sample)
    print("[+] " + sample["label"])
    print("[*] names " + str(stamped))
    for name in missed:
        print("[!] missed " + name)


main()
