import os

from gi.repository import GObject, Gio, Nautilus


def labels():
    try:
        with open(os.path.expanduser("~/.config/omarchy/language"), encoding="utf-8") as f:
            if f.read().strip().startswith("ru"):
                return "Скопировать как путь", "Скопировать как пути"
    except OSError:
        pass
    return "Copy as Path", "Copy as Paths"


class CopyAsPathAction(GObject.GObject, Nautilus.MenuProvider):
    """Пункт «Скопировать как путь» для файлов, папок и пустого места в папке."""

    def _copy(self, _menu, paths):
        Gio.Subprocess.new(["wl-copy", "--", "\n".join(paths)], Gio.SubprocessFlags.NONE)

    def _items(self, files, name):
        paths = [f.get_location().get_path() for f in files]
        paths = [p for p in paths if p]
        if not paths:
            return []
        one, many = labels()
        label = one if len(paths) == 1 else many
        item = Nautilus.MenuItem(name=name, label=label)
        item.connect("activate", self._copy, paths)
        return [item]

    def get_file_items(self, *args):
        return self._items(args[-1], "AkulkaNautilus::copy_path")

    def get_background_items(self, *args):
        return self._items([args[-1]], "AkulkaNautilus::copy_folder_path")
