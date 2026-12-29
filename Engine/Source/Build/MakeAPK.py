import os
import sys
import zlib
import struct

class Config:
    soPath = ""
    assetsDir = ""
    outApk = "app.apk"
    package = "com.fuzzum.game"
    appName = "FuzzumGame"
    libName = "Game"
    minSdk = 24
    targetSdk = 34

def Usage():
    print("[MakeAPK.py] Usage: MakeAPK.py soPath:... assetsDir:... [outApk:...] [package:...] [appName:...] [libName:...]")

def ParseArgs():
    args = sys.argv[1:]
    if not args:
        return False

    mapping = {
        "sopath":    "soPath",
        "assetsdir": "assetsDir",
        "outapk":    "outApk",
        "package":   "package",
        "appname":   "appName",
        "libname":   "libName"
    }

    for arg in args:
        if ":" not in arg:
            print(f"[MakeAPK.py] [ParseArgs] Invalid format: {arg}")
            return False

        key, val = arg.split(":", 1)
        key = key.lower()

        if key in mapping:
            setattr(Config, mapping[key], val)
        else:
            print(f"[MakeAPK.py] [ParseArgs] Unknown argument: {key}")
            return False

    if not Config.soPath or not os.path.isfile(Config.soPath):
        print(f"[MakeAPK.py] [ParseArgs] Error: valid soPath is required! Checked: '{os.path.abspath(Config.soPath)}'")
        return False

    return True

def BuildBinaryManifest():
    ATTR_IDS = [
        0x0101020c, 0x01010270, 0x0101021b, 0x0101021c, 0x01010001,
        0x0101000c, 0x01010003, 0x0101001f, 0x01010010, 0x01010024,
    ]
    NS_URI = "http://android.com"
    strings = [
        "minSdkVersion", "targetSdkVersion", "versionCode", "versionName",
        "label", "hasCode", "name", "configChanges", "exported", "value",
        NS_URI, "android",
        "manifest", "package", Config.package, "1.0",
        "uses-sdk", "application", Config.appName,
        "activity", "android.app.NativeActivity",
        "meta-data", "android.app.lib_name", Config.libName,
        "intent-filter", "action", "android.intent.action.MAIN",
        "category", "android.intent.category.LAUNCHER"
    ]
    idx = {s: i for i, s in enumerate(strings)}

    str_data = bytearray()
    offsets = []
    for s in strings:
        offsets.append(len(str_data))
        str_data += struct.pack("<H", len(s)) + s.encode("utf-16le") + b"\x00\x00"
    while len(str_data) % 4 != 0:
        str_data += b"\x00"

    sp_header_size = 28
    offsets_size = len(strings) * 4
    sp_total_size = sp_header_size + offsets_size + len(str_data)
    string_pool = struct.pack(
        "<HHIIIIII", 0x0001, sp_header_size, sp_total_size,
        len(strings), 0, 0, sp_header_size + offsets_size, 0
    ) + struct.pack(f"<{len(strings)}I", *offsets) + str_data

    res_map = struct.pack("<HHI", 0x0180, 8, 8 + len(ATTR_IDS) * 4) + struct.pack(f"<{len(ATTR_IDS)}I", *ATTR_IDS)

    xml_body = bytearray()
    NS, NONE = idx[NS_URI], 0xFFFFFFFF
    T_STR, T_INT, T_BOOL = 0x03, 0x10, 0x12

    def start_ns():
        xml_body.extend(struct.pack("<HHIIIII", 0x0100, 16, 24, 1, NONE, idx["android"], NS))
    def end_ns():
        xml_body.extend(struct.pack("<HHIIIII", 0x0101, 16, 24, 1, NONE, idx["android"], NS))
    def start_tag(name, attrs):
        size = 36 + len(attrs) * 20
        xml_body.extend(struct.pack("<HHIIIIIIHHH", 0x0102, 16, size, 1, NONE, NONE, idx[name], 20, len(attrs), 0, 0))
        xml_body.extend(b"\x00\x00")
        for ns, nm, raw, vt, vd in attrs:
            xml_body.extend(struct.pack("<IIIHBBI", ns, nm, raw, 8, 0, vt, vd))
    def end_tag(name):
        xml_body.extend(struct.pack("<HHIIIII", 0x0103, 16, 24, 1, NONE, NONE, idx[name]))

    start_ns()
    start_tag("manifest", [
        (NONE, idx["package"], idx[Config.package], T_STR, idx[Config.package]),
        (NS, idx["versionCode"], NONE, T_INT, 1),
        (NS, idx["versionName"], idx["1.0"], T_STR, idx["1.0"]),
    ])
    start_tag("uses-sdk", [
        (NS, idx["minSdkVersion"], NONE, T_INT, Config.minSdk),
        (NS, idx["targetSdkVersion"], NONE, T_INT, Config.targetSdk),
    ])
    end_tag("uses-sdk")

    start_tag("application", [
        (NS, idx["label"], idx[Config.appName], T_STR, idx[Config.appName]),
        (NS, idx["hasCode"], NONE, T_BOOL, 0),
    ])
    start_tag("activity", [
        (NS, idx["name"], idx["android.app.NativeActivity"], T_STR, idx["android.app.NativeActivity"]),
        (NS, idx["configChanges"], NONE, T_INT, 0x000004a0),
        (NS, idx["exported"], NONE, T_BOOL, 0xFFFFFFFF),
    ])
    start_tag("meta-data", [
        (NS, idx["name"], idx["android.app.lib_name"], T_STR, idx["android.app.lib_name"]),
        (NS, idx["value"], idx[Config.libName], T_STR, idx[Config.libName]),
    ])
    end_tag("meta-data")
    start_tag("intent-filter", [])
    start_tag("action", [(NS, idx["name"], idx["android.intent.action.MAIN"], T_STR, idx["android.intent.action.MAIN"])])
    end_tag("action")
    start_tag("category", [(NS, idx["name"], idx["android.intent.category.LAUNCHER"], T_STR, idx["android.intent.category.LAUNCHER"])])
    end_tag("category")
    end_tag("intent-filter")
    end_tag("activity")
    end_tag("application")
    end_tag("manifest")
    end_ns()

    total = 8 + len(string_pool) + len(res_map) + len(xml_body)
    return struct.pack("<HHI", 0x0003, 8, total) + string_pool + res_map + xml_body

def BuildAlignedZip(files_to_pack):
    buf = bytearray()
    central_dir = bytearray()

    for arcname, data, compress, align in files_to_pack:
        name_bytes = arcname.encode("utf-8")
        crc = zlib.crc32(data) & 0xFFFFFFFF
        uncomp_size = len(data)
        
        if compress:
            comp_obj = zlib.compressobj(zlib.Z_DEFAULT_COMPRESSION, zlib.DEFLATED, -15)
            comp_data = comp_obj.compress(data) + comp_obj.flush()
            method = 8
        else:
            comp_data = data
            method = 0

        comp_size = len(comp_data)
        local_offset = len(buf)

        extra_len = 0
        if align > 1:
            data_start = local_offset + 30 + len(name_bytes)
            rem = data_start % align
            if rem != 0:
                extra_len = align - rem

        extra = b"\x00" * extra_len
        local_header = struct.pack(
            "<IHHHHHIIIHH", 0x04034b50, 20, 0, method, 0, 0,
            crc, comp_size, uncomp_size, len(name_bytes), extra_len
        )
        buf.extend(local_header + name_bytes + extra + comp_data)

        cd_header = struct.pack(
            "<IHHHHHHIIIHHHHHII", 0x02014b50, 20, 20, 0, method, 0, 0,
            crc, comp_size, uncomp_size, len(name_bytes), 0, 0, 0, 0, 0, local_offset
        )
        central_dir.extend(cd_header + name_bytes)

    eocd = struct.pack(
        "<IHHHHIIH", 0x06054b50, 0, 0,
        len(files_to_pack), len(files_to_pack),
        len(central_dir), len(buf), 0
    )
    return bytes(buf) + bytes(central_dir) + eocd

def MakeAPK():
    files = []
    files.append(("AndroidManifest.xml", BuildBinaryManifest(), True, 1))

    so_filename = os.path.basename(Config.soPath)
    with open(Config.soPath, "rb") as f:
        files.append((f"lib/arm64-v8a/{so_filename}", f.read(), False, 4096))

    if Config.assetsDir and os.path.isdir(Config.assetsDir):
        for root, _, filenames in os.walk(Config.assetsDir):
            for fname in filenames:
                full_path = os.path.join(root, fname)
                rel_path = os.path.relpath(full_path, Config.assetsDir).replace("\\", "/")
                with open(full_path, "rb") as f:
                    files.append((f"assets/{rel_path}", f.read(), True, 1))

    print(f"[MakeAPK.py] [MakeAPK] Packing {len(files)} files...")
    final_apk = BuildAlignedZip(files)

    with open(Config.outApk, "wb") as f:
        f.write(final_apk)

    print(f"[MakeAPK.py] [MakeAPK] Success! Saved to {Config.outApk}")
    return True

if __name__ == "__main__":
    print("[MakeAPK.py] [main] Starting making APK")
    if not ParseArgs():
        Usage()
        sys.exit(1)
    if not MakeAPK():
        sys.exit(1)