#!/usr/bin/env python3
"""Package a verified Linux aarch64 Axon ELF for Ayo's staged-tree format."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("binary", type=Path)
parser.add_argument("--output", type=Path, default=Path("dist/ayo-aarch64"))
parser.add_argument("--version", default="1.0.1")
args = parser.parse_args()
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+~-]*", args.version):
    parser.error("invalid package version")
blob = args.binary.read_bytes()
if len(blob) < 64 or blob[:6] != b"\x7fELF\x02\x01" or int.from_bytes(blob[18:20], "little") != 183:
    parser.error("binary must be a 64-bit little-endian Linux aarch64 ELF")
if int.from_bytes(blob[16:18], "little") != 2:
    parser.error("expected a static executable (ELF ET_EXEC)")
source = Path(__file__).resolve().parents[1]
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
name = f"axon-{args.version}.kpkg"
payload = {
    "usr/bin/axon": (blob, 0o755),
    "usr/local/libexec/axon-pam": ((source/"libexec/axon-pam").read_bytes(), 0o755),
    "etc/pam.d/axon": ((source/"pam.d/axon").read_bytes(), 0o644),
    "etc/pam.d/axon-autologin": ((source/"pam.d/axon-autologin").read_bytes(), 0o644),
    "usr/share/doc/axon/README.md": ((source/"README.md").read_bytes(), 0o644),
    "usr/share/licenses/axon/LICENSE": ((source/"LICENSE").read_bytes(), 0o644),
    "usr/share/doc/axon/config.example": (
        b"animation=unimatrix\nsave_session=on\n# autologin is disabled unless configured\n", 0o644),
    "usr/share/doc/axon/package.json": (json.dumps({
        "name": "axon", "version": args.version, "architecture": "aarch64",
        "runtime": ["python3 with ctypes", "linux-pam with libpam_misc", "coreutils", "POSIX shell"],
    }, indent=2).encode() + b"\n", 0o644),
}
# Ayo extracts directly into its staging root. Do not add a control file,
# configuration overwrites, boot-service hooks, or a wrapper directory.
with (out/name).open("wb") as stream:
    with gzip.GzipFile(fileobj=stream, mode="wb", filename="", mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for path, (data, mode) in sorted(payload.items()):
                entry = tarfile.TarInfo("./" + path)
                entry.size, entry.mode, entry.mtime = len(data), mode, 0
                entry.uid = entry.gid = 0
                tar.addfile(entry, io.BytesIO(data))
checksum = hashlib.sha256((out/name).read_bytes()).hexdigest()
(out/"index").write_text(f"axon {args.version} {checksum} {name}\n")
(out/(name+".sha256")).write_text(f"{checksum}  {name}\n")
recipe = out/"tree/axon/recipe.ks"
recipe.parent.mkdir(parents=True, exist_ok=True)
recipe.write_text(f'''# Runtime dependencies are provided by the KryptOS base image.
name="axon"
version="{args.version}"
source=""
depends=()
build() {{
    echo "Install the prebuilt aarch64 Axon package." >&2
    return 1
}}
''')
installer = out/"install-with-ayo.sh"
installer.write_bytes((source/"packaging/ayo/install-with-ayo.sh").read_bytes())
installer.chmod(0o755)
print(out/name)
print("sha256: " + checksum)
