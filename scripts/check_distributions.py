"""Check built distribution metadata and license bytes without extracting archives."""

import sys
import tarfile
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile


def check(folder: Path) -> None:
    license_text = Path("LICENSE").read_bytes()
    (wheel,) = folder.glob("*.whl")
    (source,) = folder.glob("*.tar.gz")
    with ZipFile(wheel) as package:
        (metadata,) = (n for n in package.namelist() if n.endswith(".dist-info/METADATA"))
        wheel_license = package.read(metadata.removesuffix("METADATA") + "licenses/LICENSE")
        wheel_info = package.read(metadata)
        if any(
            not member.startswith(("clarion_engine/", "clarion_engine-"))
            for member in package.namelist()
        ):
            raise ValueError("Unexpected wheel contents")
    with tarfile.open(source) as archive:
        root = source.name.removesuffix(".tar.gz")
        source_license = archive.extractfile(root + "/LICENSE").read()
        source_info = archive.extractfile(root + "/PKG-INFO").read()
        if any(".cache" in Path(member).parts for member in archive.getnames()):
            raise ValueError("Cache in source distribution")
    for info, notice in ((wheel_info, wheel_license), (source_info, source_license)):
        fields = BytesParser().parsebytes(info)
        if fields["License-Expression"] != "Apache-2.0" or fields["License-File"] != "LICENSE":
            raise ValueError("Missing Apache-2.0 package metadata")
        if notice != license_text:
            raise ValueError("License differs from repository")
    print("Source and wheel license checks passed")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dist"))
