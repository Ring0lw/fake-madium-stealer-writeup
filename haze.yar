// haze.yar
// Made by Ring0 at 2026-12-20
// Updated at 2026-12-20

rule hazeJar
{
    meta:
        author = "ring0"
    strings:
        $vaultIndex = "assets/haze/data/idx.txt"
        $vaultKey = "org/json/data/k0.dat"
        $package = "hazexd/"
    condition:
        uint32(0) == 0x04034b50 and all of them
}

rule hazeClass
{
    meta:
        author = "ring0"
    strings:
        $watermark = "Hashira 2.0.0 MorvayFlu"
    condition:
        uint32be(0) == 0xcafebabe and $watermark
}

rule hazeVaultPart
{
    meta:
        author = "ring0"
    condition:
        uint32be(0) == 0x485a4231 and uint32be(8) == 0x4e4d5343
}

rule hazeDropperAsar
{
    meta:
        author = "ring0"
    strings:
        $main = "\"main\": \"dropper.js\""
        $zip = "adm-zip"
        $jar = "flu.morvay"
        $runtime = "app.zip"
    condition:
        filesize < 5MB and all of them
}

rule hazeAbeInjector
{
    meta:
        author = "ring0"
    strings:
        $slot = "slot from typelib=%u (cfg said %s)"
        $roundtrip = "roundtrip match=1 dec_len=%lu try=%s"
        $walk = "walk done decrypt=%u encrypt=%u"
        $stageIn = "sp.in" wide
        $stageCfg = "sp.cfg" wide
    condition:
        uint16(0) == 0x5a4d and 3 of them
}

rule hazeAvCheck
{
    meta:
        author = "ring0"
    strings:
        $export = "av_check"
        $vmware = "VMwareVMware" xor(0xa5)
        $sandboxAccount = "wdagutilityaccount" xor(0xa5)
        $firmware = "GetSystemFirmwareTable" xor(0xa5)
    condition:
        uint16(0) == 0x5a4d and filesize < 200KB and all of them
}

rule hazeHvnc
{
    meta:
        author = "ring0"
    strings:
        $desk = "desk create x err=%lu"
        $capture = "cap windows=%d refreshed=%d sent=%d"
        $explorer = "restart_explorer"
        $loader = "Bootstrap"
    condition:
        uint16(0) == 0x5a4d and all of them
}

rule hazeMedia
{
    meta:
        author = "ring0"
    strings:
        $camera = "media_start_camera"
        $mic = "media_start_mic"
        $audio = "media_start_audio"
        $loader = "Bootstrap"
    condition:
        uint16(0) == 0x5a4d and filesize < 500KB and all of them
}

rule hazeVnc
{
    meta:
        author = "ring0"
    strings:
        $key = "K %d %d %d"
        $mouse = "M %d %d %d %d %d"
        $monitors = "monitors=%s;sel=%d"
        $focus = "win_focus "
        $loader = "Bootstrap"
    condition:
        uint16(0) == 0x5a4d and all of them
}
