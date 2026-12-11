"""Generate tiny deterministic ELF, PE and Mach-O header fixtures.

Generated binary files belong under tests/aether/corpus/generated/ and are
ignored by Git. Only their reviewed hashes are committed in expected/.
"""

import argparse
import hashlib
import json
import struct
from pathlib import Path

CORPUS_ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT = CORPUS_ROOT / "generated"


def binary_payloads():
    elf_ident = b"\x7fELF" + bytes([2, 1, 1, 0, 0]) + bytes(7)
    elf = struct.pack(
        "<16sHHIQQQIHHHHHH",
        elf_ident,
        2,  # ET_EXEC
        62,  # EM_X86_64
        1,
        0x400000,
        64,
        0,
        0,
        64,
        0,
        0,
        0,
        0,
        0,
    )

    pe = bytearray(0x80 + 4 + 20 + 0xF0)
    pe[:2] = b"MZ"
    struct.pack_into("<I", pe, 0x3C, 0x80)
    pe[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", pe, 0x84, 0x8664, 1, 0, 0, 0, 0xF0, 0x0022)
    struct.pack_into("<H", pe, 0x98, 0x20B)  # PE32+

    macho = struct.pack(
        "<IiiIIIII",
        0xFEEDFACF,  # MH_MAGIC_64, little endian
        0x01000007,  # CPU_TYPE_X86_64
        3,
        2,  # MH_EXECUTE
        0,
        0,
        0,
        0,
    )
    return {
        "sample.elf": ("ELF", elf),
        "sample.exe": ("PE", bytes(pe)),
        "sample.macho": ("Mach-O", macho),
    }


def build_corpus(output_dir=None):
    """Write fixed binary headers and return a stable, hash-only manifest."""
    output = Path(output_dir) if output_dir is not None else DEFAULT_OUTPUT
    output.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, (format_name, payload) in sorted(binary_payloads().items()):
        destination = output / name
        destination.write_bytes(payload)
        entries.append(
            {
                "path": name,
                "format": format_name,
                "size": len(payload),
                "sha256": "sha256:" + hashlib.sha256(payload).hexdigest(),
            }
        )
    return {"schemaVersion": 1, "files": entries}


def digest_tree(root):
    """Hash regular files in stable relative-path order; never follow symlinks."""
    root = Path(root)
    digest = hashlib.sha256()
    if not root.exists():
        return "sha256:" + digest.hexdigest()
    for path in sorted(item for item in root.rglob("*") if item.is_file() and not item.is_symlink()):
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        with path.open("rb") as stream:
            while chunk := stream.read(65_536):
                digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Build deterministic Aether corpus headers")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()
    print(json.dumps(build_corpus(args.output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
