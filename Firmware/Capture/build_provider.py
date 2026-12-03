"""Offline compile for the pinned ISS300 board, using tools already installed on this Mac."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tools/microlab"
CORE_SHA = "86b492aafa3fe353156ff16fcb2a54af860d32a479e7a5e892c53b88ad8787bc"
LIB_SHA = "fb9e52f4c14ef53d42de00b7fcda70f34d1abb101a21a1486dea4fd4c8fcfc66"
GCC_SHA = "d3fcb0976c8efd8a883e4ae82fbb863b14b372c2fff32846f340351d13dc1bda"
CORE = WORK / "data/packages/ISS300/hardware/rp2040/1.4.0"
LIB = WORK / "library/MicroLab"


def verify_image(out, gcc, bits):
    image = out / "V6Acquisition.ino"
    map_text = image.with_suffix(".ino.map").read_text()
    for entry in ("setup1", "loop1"):
        if not re.search(r"\.text\." + entry + r"\s+0x[\da-f]+\s+0x[\da-f]+ [^\n]*/sketch/WaveCard\.cpp\.o", map_text):
            raise SystemExit(f"Worker entry {entry} did not link from WaveCard.cpp.")
    elf = image.with_suffix(".ino.elf")
    symbols = subprocess.check_output([gcc / "bin/arm-none-eabi-nm", "-C", elf], text=True)
    for name in ("setup", "loop", "get_rand_128", "v6_capture_clock", "wave_context(V6Context const&)",
                 "v6_capture_begin_synced", "v6_capture_begin_marked",
                 "MicroLabClass::write(char const*, char const*)", "SdSpiCard::begin(SdSpiConfig)"):
        if not any(line.endswith(" T " + name) for line in symbols.splitlines()):
            raise SystemExit(f"Missing target entry {name}.")
    if "10008000 T __flash_binary_start" not in symbols:
        raise SystemExit("Unexpected application start address for ISS300 1.4.0.")
    layout = subprocess.check_output([gcc / "bin/arm-none-eabi-objdump", "-h", elf], text=True)
    sections = {m[1]: tuple(int(v, 16) for v in m.groups()[1:]) for m in
                re.finditer(r"^\s*\d+\s+(\.\S+)\s+(\w+)\s+(\w+)\s+\w+\s+(\w+)", layout, re.M)}
    size, address, offset = sections[".data"]
    word_modes = [int(a, 16) for a in re.findall(r"^(\w+) \w bits$", symbols, re.M)
                  if address <= int(a, 16) < address + size]
    if len(word_modes) != 1:
        raise SystemExit("Cannot identify the compiled default for v6_bits.")
    at = offset + word_modes[0] - address
    compiled_mode = int.from_bytes(elf.read_bytes()[at:at+4], "little")
    if compiled_mode != int(bits):
        raise SystemExit(f"The linked default is {compiled_mode} bits, requested {bits}.")
    image_bytes = image.with_suffix(".ino.bin").read_bytes()
    report = {"fqbn": "ISS300:rp2040:microlab_rp2350", "default_word_bits": int(bits),
              "bin_bytes": len(image_bytes), "bin_sha256": hashlib.sha256(image_bytes).hexdigest(),
              "archives_sha256": {"core": CORE_SHA, "library": LIB_SHA, "compiler": GCC_SHA},
              "worker_object": "sketch/WaveCard.cpp.o", "application_origin": "0x10008000",
              "static_ram_bytes": {s: sections[s][0] for s in (".ram_vector_table", ".data", ".bss")}}
    sources = sorted((ROOT / "Firmware/MicroLab/V6Acquisition").glob("*"))
    sources += sorted(p for p in (ROOT / "Firmware/Capture").iterdir() if p.suffix in (".c", ".cpp", ".h"))
    report["sources_sha256"] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in sources if p.is_file()}
    (out / "link-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{bits} bit ISS300 application linked, {len(image_bytes):,} bytes. {out / 'link-report.json'}")


def unpack(source, digest, destination):
    if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"Missing or different provider archive: {source}. See Firmware/Capture/README.md.")
    marker = destination / ".v6-archive-sha256"
    if marker.exists() and marker.read_text() == digest:
        return
    with zipfile.ZipFile(source) as z:
        for item in z.infolist():
            name = item.filename.replace(chr(92), "/")
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(relative)
            target = destination.joinpath(*relative.parts[1:])
            if name.endswith("/"):
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(item) as src, target.open("wb") as out:
                    shutil.copyfileobj(src, out)
    marker.write_text(digest)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--bits", choices=("16", "24"), default="16")
    args.add_argument("--clean", action="store_true", help="Rebuild the selected project's private output.")
    args = args.parse_args()
    arduino = Path("/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli")
    installed = Path.home() / "Library/Arduino15"
    pico = Path.home() / ".pico-sdk"
    gcc = WORK / "arm-none-eabi"
    archive = WORK / "pqt-gcc.tar.gz"
    if not archive.exists() or hashlib.sha256(archive.read_bytes()).hexdigest() != GCC_SHA:
        raise SystemExit("The pinned ISS300 compiler archive is required. See Firmware/Capture/README.md.")
    marker = gcc / ".v6-archive-sha256"
    if not marker.is_file() or marker.read_text() != GCC_SHA:
        with tarfile.open(archive) as tar:
            tar.extractall(WORK, filter="data")
        marker.write_text(GCC_SHA)
    picotool = pico / "picotool/2.3.1/picotool/picotool"
    if not arduino.is_file() or not picotool.is_file():
        raise SystemExit("This Mac build needs the existing Arduino IDE CLI and Pico SDK picotool 2.3.1.")
    unpack(WORK / "core.zip", CORE_SHA, CORE)
    unpack(WORK / "library.zip", LIB_SHA, LIB)
    # Private metadata prevents the CLI's discovery and update caches touching a user's install.
    data = WORK / "data"
    for item in ("package_index.json", "library_index.json"):
        if not (data / item).exists():
            shutil.copyfile(installed / item, data / item)
    if (WORK / "package_ISS300_index.json").is_file():
        shutil.copyfile(WORK / "package_ISS300_index.json", data / "package_ISS300_index.json")
    builtins = data / "packages/builtin"
    if not builtins.is_dir():
        shutil.copytree(installed / "packages/builtin", builtins)
    for name in ("downloads", "sketchbook", "temp", "cache"):
        (WORK / name).mkdir(exist_ok=True)
    config = WORK / "arduino.yaml"
    config.write_text("directories:\n" + "".join(f"  {key}: {json.dumps(str(value))}\n" for key, value in
                       [("data", data), ("downloads", WORK / "downloads"), ("user", WORK / "sketchbook")])
                       + "updater:\n  enable_notification: false\n")
    out = WORK / ("iss300-" + args.bits)
    env = dict(os.environ, TMPDIR=str(WORK / "temp"), XDG_CACHE_HOME=str(WORK / "cache"),
               ARDUINO_BUILD_CACHE_PATH=str(WORK / "cache"), PYTHONDONTWRITEBYTECODE="1")
    cmd = [arduino, "compile", "--config-file", config, "--fqbn", "ISS300:rp2040:microlab_rp2350",
           "--build-path", out, "--jobs", "8", "--library", str(ROOT / "Firmware/Capture"), "--library", str(LIB)]
    if args.clean:
        cmd.append("--clean")
    for key, value in [("runtime.tools.pqt-gcc.path", gcc), ("runtime.tools.pqt-picotool.path", picotool.parent),
                       ("runtime.tools.pqt-python3.path", Path("/usr/bin")),
                       ("compiler.cpp.extra_flags", "-DV6_DEFAULT_BITS=" + args.bits)]:
        cmd += ["--build-property", f"{key}={value}"]
    subprocess.run([*cmd, ROOT / "Firmware/MicroLab/V6Acquisition"], env=env, check=True)
    verify_image(out, gcc, args.bits)


if __name__ == "__main__":
    main()
