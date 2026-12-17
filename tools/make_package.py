"""Build the installer packages in dist/:

- JewelWeight-Setup-<version>.py: one file with everything embedded.
  Drag it onto a Rhino 8 viewport to install or update. Main way.
- JewelWeight-<version>.zip: the same files unpacked (install.py + app/).

Usage: python tools/make_package.py
"""

import base64
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_rui  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIBRARY = os.path.join(ROOT, "src", "lib", "jewelweight")


def read_version():
    with open(os.path.join(LIBRARY, "__init__.py"), encoding="utf-8") as stream:
        match = re.search(r'^__version__ = "([^"]+)"', stream.read(), re.MULTILINE)
    if not match:
        raise RuntimeError("__version__ not found in jewelweight/__init__.py")
    return match.group(1)


def package_files():
    """(source path, path inside the package) pairs."""
    installer = os.path.join(ROOT, "installer")
    yield os.path.join(installer, "README.txt"), "README.txt"
    yield os.path.join(installer, "install.py"), "install.py"
    yield os.path.join(installer, "uninstall.py"), "uninstall.py"
    yield os.path.join(installer, "uninstall.py"), "app/uninstall.py"  # stays after install
    yield os.path.join(ROOT, "src", "commands", "JewelWeight.py"), "app/commands/JewelWeight.py"
    icons = os.path.join(ROOT, "src", "icons")
    for name in sorted(os.listdir(icons)):
        if name.endswith(".svg"):
            yield os.path.join(icons, name), "app/icons/" + name  # for a toolbar button
    for name in sorted(os.listdir(LIBRARY)):
        if name.endswith(".py"):
            yield os.path.join(LIBRARY, name), "app/lib/jewelweight/" + name


def build(out_dir=os.path.join(ROOT, "dist")):
    version = read_version()
    top = "JewelWeight-{0}".format(version)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, top + ".zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for source, name in package_files():
            archive.write(source, top + "/" + name)
        archive.writestr(top + "/" + RUI_NAME, make_rui.build_rui().encode("utf-8-sig"))
    return path


RUI_NAME = "JewelWeight.rui"
_PAYLOAD_LINE = "_PAYLOAD = None  # {relative path: base64 data}; filled in by tools/make_package.py"


def payload():
    """{path inside the package: base64 text} for every installed file."""
    files = {}
    for source, name in package_files():
        if name.startswith("app/"):
            with open(source, "rb") as stream:
                files[name] = base64.b64encode(stream.read()).decode("ascii")
    files[RUI_NAME] = base64.b64encode(make_rui.build_rui().encode("utf-8-sig")).decode("ascii")
    return files


def build_setup(out_dir=os.path.join(ROOT, "dist")):
    """install.py with all files embedded: one file to drop onto Rhino."""
    with open(os.path.join(ROOT, "installer", "install.py"), encoding="utf-8") as stream:
        script = stream.read()
    if script.count(_PAYLOAD_LINE) != 1:
        raise RuntimeError("payload line not found in installer/install.py")
    lines = ["_PAYLOAD = {"]
    for name, data in sorted(payload().items()):
        lines.append("    {0!r}: (".format(name))
        lines += ["        {0!r}".format(data[i:i + 100]) for i in range(0, len(data), 100)]
        lines.append("    ),")
    lines.append("}")
    script = script.replace(_PAYLOAD_LINE, "\n".join(lines))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "JewelWeight-Setup-{0}.py".format(read_version()))
    with open(path, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(script)
    return path


if __name__ == "__main__":
    print(build_setup(*sys.argv[1:2]))
    print(build(*sys.argv[1:2]))
