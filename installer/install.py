#! python3
"""JewelWeight installer for Rhino 8.

Drag this file onto a Rhino 8 viewport (Rhino 8.10+ runs dropped .py files),
or open it in ScriptEditor and press Run.

Copies the program to %APPDATA%\\JewelWeight\\app, adds the JewelWeight
command alias and opens a toolbar with a JewelWeight button. Settings and
history in %APPDATA%\\JewelWeight stay untouched, so running a newer
installer is also how the plugin is updated.

The release file JewelWeight-Setup-<version>.py is this script with all
program files embedded in _PAYLOAD (see tools/make_package.py). With
_PAYLOAD = None it installs from the "app" folder next to it instead.
"""

import base64
import os
import shutil
import tempfile

ALIAS = "JewelWeight"
APP_FOLDER_NAME = "app"
RUI_NAME = "JewelWeight.rui"
_WINDOW_STICKY_KEY = "JewelWeight.window"

_PAYLOAD = None  # {relative path: base64 data}; filled in by tools/make_package.py


def base_folder():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "JewelWeight")


def app_folder():
    return os.path.join(base_folder(), APP_FOLDER_NAME)


def package_folder():
    return os.path.dirname(os.path.abspath(__file__))


def unpack(payload, folder):
    """Write embedded files into folder, refusing paths that leave it."""
    root = os.path.abspath(folder)
    for relative, data in payload.items():
        path = os.path.abspath(os.path.join(root, *relative.split("/")))
        if not path.startswith(root + os.sep):
            raise ValueError("Unexpected file in package: " + relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as stream:
            stream.write(base64.b64decode(data))


def copy_app(source, target):
    """Replace the target app folder with a fresh copy of source."""
    if os.path.basename(os.path.normpath(target)) != APP_FOLDER_NAME:
        raise ValueError("Unexpected install folder: " + target)  # never wipe anything else
    if os.path.isdir(target):
        shutil.rmtree(target)
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def command_macro(target):
    script = os.path.join(target, "commands", "JewelWeight.py").replace("/", "\\")
    return '! _-ScriptEditor _Run "{0}"'.format(script)


def close_open_window():
    """Close a running JewelWeight window so the new code is loaded next time."""
    import scriptcontext as sc

    window = sc.sticky.get(_WINDOW_STICKY_KEY)
    if window is not None:
        try:
            window.form.Close()
        except Exception:
            pass  # already closed


def install_toolbar(source_rui, target_rui):
    """Open the JewelWeight toolbar once; later installs only show it again.

    Returns None on success, otherwise an error text.
    """
    import Rhino

    files = Rhino.RhinoApp.ToolbarFiles
    toolbar_file = files.FindByPath(target_rui)
    if toolbar_file is None:
        if not os.path.isfile(source_rui):
            return "в пакете нет файла панели"
        shutil.copyfile(source_rui, target_rui)
        toolbar_file = files.Open(target_rui)
        if toolbar_file is None:
            return "Rhino не открыл файл панели"
    try:
        group = toolbar_file.GetGroup(0)
        if group is not None:
            group.Visible = True
    except Exception:
        pass  # the toolbar is open; showing it is only a convenience
    return None


def report(text):
    import Eto.Forms as forms
    import Rhino

    Rhino.RhinoApp.WriteLine(text)
    forms.MessageBox.Show(text, "JewelWeight", forms.MessageBoxType.Information)


def main():
    import Rhino

    if Rhino.RhinoApp.Version.Major != 8:
        report("JewelWeight работает только в Rhino 8. Установка отменена.")
        return

    temp = None
    if _PAYLOAD is not None:
        temp = tempfile.mkdtemp(prefix="JewelWeight-setup-")
        unpack(_PAYLOAD, temp)
        package = temp
    else:
        package = package_folder()
    try:
        source = os.path.join(package, APP_FOLDER_NAME)
        if not os.path.isdir(source):
            report("Рядом с install.py нет папки app. Распакуйте архив целиком и запустите install.py снова.")
            return

        target = app_folder()
        close_open_window()
        copy_app(source, target)

        aliases = Rhino.ApplicationSettings.CommandAliasList
        macro = command_macro(target)
        if aliases.IsAlias(ALIAS):
            aliases.SetMacro(ALIAS, macro)
        else:
            aliases.Add(ALIAS, macro)

        try:
            toolbar_error = install_toolbar(os.path.join(package, RUI_NAME),
                                            os.path.join(base_folder(), RUI_NAME))
        except Exception as err:
            toolbar_error = str(err)
    finally:
        if temp is not None:
            shutil.rmtree(temp, ignore_errors=True)

    if toolbar_error:
        toolbar_text = ("Панель с кнопкой добавить не удалось ({0}). "
                        "Команда JewelWeight всё равно работает.".format(toolbar_error))
    else:
        toolbar_text = "Появилась панель с кнопкой JewelWeight — её можно перетащить к другим панелям."
    report("JewelWeight установлен.\n\n{0}\n\nСвои сплавы и настройки сохранены.".format(toolbar_text))


if __name__ == "__main__":
    main()
