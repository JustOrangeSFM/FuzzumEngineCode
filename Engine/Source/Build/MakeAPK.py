import os
import sys
import zlib
import struct
import datetime
import subprocess
import urllib.request

try:
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
except ImportError:
    print("[MakeAPK.py] Installing missing dependency: cryptography...")
    py_dir = os.path.dirname(sys.executable)
    for fname in os.listdir(py_dir):
        if fname.endswith("._pth"):
            pth_path = os.path.join(py_dir, fname)
            with open(pth_path, "r", encoding="utf-8") as f:
                content = f.read()
            if "Lib\\site-packages" not in content:
                content = content.replace("#import site", "Lib\\site-packages\nimport site")
                with open(pth_path, "w", encoding="utf-8") as f:
                    f.write(content)
            site_dir = os.path.join(py_dir, "Lib", "site-packages")
            os.makedirs(site_dir, exist_ok=True)
            if site_dir not in sys.path:
                sys.path.append(site_dir)

    try:
        subprocess.check_call([sys.executable, "-m", "pip", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        get_pip = os.path.join(py_dir, "get-pip.py")
        urllib.request.urlretrieve("https://bootstrap." + "pypa.io/get-pip.py", get_pip)
        subprocess.check_call([sys.executable, get_pip])
        if os.path.exists(get_pip):
            os.remove(get_pip)

    subprocess.check_call([sys.executable, "-m", "pip", "install", "cryptography"])
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa, padding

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
        0x01010001, # 0: label
        0x01010003, # 1: name
        0x0101000c, # 2: hasCode
        0x01010010, # 3: exported
        0x0101001f, # 4: configChanges
        0x01010024, # 5: value
        0x0101020c, # 6: minSdkVersion
        0x0101021b, # 7: versionCode
        0x0101021c, # 8: versionName
        0x01010270, # 9: targetSdkVersion
    ]
    NS_URI = "http://" + "schemas." + "android.com" + "/apk/res/android"
    strings = [
        "label", "name", "hasCode", "exported", "configChanges",
        "value", "minSdkVersion", "versionCode", "versionName", "targetSdkVersion",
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
        xml_body.extend(struct.pack(
            "<HHIIIIIHHHHHH",
            0x0102, 16, size, 1, NONE, NONE, idx[name],
            20, 20, len(attrs), 0, 0, 0
        ))
        for ns, nm, raw, vt, vd in attrs:
            xml_body.extend(struct.pack("<IIIHBBI", ns, nm, raw, 8, 0, vt, vd))

    def end_tag(name):
        xml_body.extend(struct.pack("<HHIIIII", 0x0103, 16, 24, 1, NONE, NONE, idx[name]))

    start_ns()
    start_tag("manifest", [
        (NS, idx["versionCode"], NONE, T_INT, 1),
        (NS, idx["versionName"], idx["1.0"], T_STR, idx["1.0"]),
        (NONE, idx["package"], idx[Config.package], T_STR, idx[Config.package]),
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
        (NS, idx["exported"], NONE, T_BOOL, 0xFFFFFFFF),
        (NS, idx["configChanges"], NONE, T_INT, 0x000004a0),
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

    return buf, central_dir, len(files_to_pack)

def SignApkV2(zip_data: bytearray, central_dir: bytearray, num_entries: int) -> bytes:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "FuzzumEngine")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=3650))
        .sign(key, hashes.SHA256())
    )

    cert_der = cert.public_bytes(serialization.Encoding.DER)
    pub_der = key.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo
    )

    def get_chunk_digests(blob: bytes) -> list[bytes]:
        digests = []
        chunk_size = 1024 * 1024
        total_len = len(blob)
        offsets = range(0, total_len, chunk_size) if total_len > 0 else [0]
        for offset in offsets:
            chunk = blob[offset:offset + chunk_size]
            h = hashes.Hash(hashes.SHA256())
            h.update(b"\xa5" + struct.pack("<I", len(chunk)) + chunk)
            digests.append(h.finalize())
        return digests

    eocd_stub = struct.pack(
        "<IHHHHIIH", 0x06054b50, 0, 0, num_entries, num_entries,
        len(central_dir), len(zip_data), 0
    )

    all_digests = (
        get_chunk_digests(zip_data) +
        get_chunk_digests(central_dir) +
        get_chunk_digests(eocd_stub)
    )

    top_hash = hashes.Hash(hashes.SHA256())
    top_hash.update(b"\x5a" + struct.pack("<I", len(all_digests)))
    for d in all_digests:
        top_hash.update(d)
    root_digest = top_hash.finalize()

    def lp(data: bytes) -> bytes:
        return struct.pack("<I", len(data)) + data

    ALG_RSA_SHA256 = 0x0103
    digests_seq = lp(struct.pack("<I", ALG_RSA_SHA256) + lp(root_digest))
    certs_seq = lp(cert_der)
    attrs_seq = b""

    signed_data = lp(digests_seq) + lp(certs_seq) + lp(attrs_seq)
    signature = key.sign(signed_data, padding.PKCS1v15(), hashes.SHA256())
    sigs_seq = lp(struct.pack("<I", ALG_RSA_SHA256) + lp(signature))

    signer = lp(signed_data) + lp(sigs_seq) + lp(pub_der)
    v2_block = lp(lp(signer))

    V2_SCHEME_ID = 0x7109871a
    pair = struct.pack("<QI", 4 + len(v2_block), V2_SCHEME_ID) + v2_block
    block_size = len(pair) + 8 + 16
    sig_block = (
        struct.pack("<Q", block_size) +
        pair +
        struct.pack("<Q", block_size) +
        b"APK Sig Block 42"
    )

    new_cd_offset = len(zip_data) + len(sig_block)
    final_eocd = struct.pack(
        "<IHHHHIIH", 0x06054b50, 0, 0, num_entries, num_entries,
        len(central_dir), new_cd_offset, 0
    )

    return bytes(zip_data) + sig_block + bytes(central_dir) + final_eocd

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
    zip_data, central_dir, count = BuildAlignedZip(files)
    final_apk = SignApkV2(zip_data, central_dir, count)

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
