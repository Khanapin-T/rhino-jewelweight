"""Build JewelWeight.rui: a Rhino toolbar file with one JewelWeight button.

The layout follows McNeel's own plug-in RUI files (RhinoUI major_ver 3):
toolbar group -> toolbar -> button -> macro -> bitmap. Button images are
PNG strips, one item tall per icon; we have one icon, so each strip is a
single square PNG (src/icons/toolbar/toolbar-16/24/32.png).

The ids are fixed on purpose: a newer installer then refers to the same
toolbar instead of adding a second copy.

Usage: python tools/make_rui.py [output path]
"""

import base64
import os
import sys
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, "src", "icons", "toolbar")

FILE_ID = "ae183295-d7c9-497b-8c54-63efe2838769"
MENU_ID = "005c70b8-13d9-46cd-a1b4-0d1c1cbf9027"
GROUP_ID = "2bef280e-866e-4a6c-a715-45241f54af09"
GROUP_ITEM_ID = "f85cf836-43e8-4bea-9569-c7918d4a06c5"
TOOLBAR_ID = "76ae16a6-24d2-456b-8b0a-7287c7e2d19b"
BUTTON_ID = "6c86c9f9-c01c-4bd5-aaa7-97bf6e82408f"
MACRO_ID = "cf6cde97-21d3-40ea-a5a2-b511db324638"
BITMAP_ID = "e876d700-ee0f-437e-b222-3bf48ff79555"

NAME = "JewelWeight"
TOOLTIP = "JewelWeight — вес изделия"
SCRIPT = "! JewelWeight"


def _text(value, indent):
    pad = " " * indent
    return "{0}<text>\n{0}  <locale_1033>{1}</locale_1033>\n{0}</text>".format(pad, escape(value))


def _locale(tag, value, indent):
    pad = " " * indent
    return "{0}<{1}>\n{0}  <locale_1033>{2}</locale_1033>\n{0}</{1}>".format(pad, tag, escape(value))


def _png_base64(size):
    with open(os.path.join(ICONS, "toolbar-{0}.png".format(size)), "rb") as stream:
        data = base64.b64encode(stream.read()).decode("ascii")
    return "\n".join(data[i:i + 76] for i in range(0, len(data), 76))  # as Rhino writes it


def _bitmap(tag, size):
    return ('    <{0} item_width="{1}" item_height="{1}">\n'
            '      <bitmap_item guid="{2}" index="0" />\n'
            '      <bitmap>{3}</bitmap>\n'
            '    </{0}>').format(tag, size, BITMAP_ID, _png_base64(size))


def build_rui():
    """Return the .rui file text."""
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<RhinoUI major_ver="3" minor_ver="0" guid="{0}" '
        'plug_in_guid="00000000-0000-0000-0000-000000000000" localize="False" '
        'default_language_id="1033" dpi_scale="100">'.format(FILE_ID),
        '  <extend_rhino_menus>',
        '    <menu guid="{0}">'.format(MENU_ID),
        _text("Extend Rhino Menus", 6),
        '    </menu>',
        '  </extend_rhino_menus>',
        '  <menus />',
        '  <tool_bar_groups>',
        '    <tool_bar_group guid="{0}" dock_bar_guid32="00000000-0000-0000-0000-000000000000" '
        'dock_bar_guid64="{0}" active_tool_bar_group="{1}" single_file="False" '
        'hide_single_tab="False" point_floating="400,200">'.format(GROUP_ID, GROUP_ITEM_ID),
        _text(NAME, 6),
        '      <tool_bar_group_item guid="{0}" major_version="1" minor_version="1">'.format(
            GROUP_ITEM_ID),
        _text(NAME, 8),
        '        <tool_bar_id>{0}</tool_bar_id>'.format(TOOLBAR_ID),
        '      </tool_bar_group_item>',
        '      <dock_bar_info dpi_scale="100" dock_bar="False" docking="False" horz="False" '
        'visible="True" floating="True" mru_float_style="8192" bar_id="59500" mru_width="60" '
        'point_pos="-2,-2" float_point="400,200" rect_mru_dock_pos="0,0,0,0" '
        'dock_location_u="59420" dock_location="top" float_size="120,60" />',
        '    </tool_bar_group>',
        '  </tool_bar_groups>',
        '  <tool_bars>',
        '    <tool_bar guid="{0}">'.format(TOOLBAR_ID),
        _text(NAME, 6),
        '      <tool_bar_item guid="{0}">'.format(BUTTON_ID),
        '        <left_macro_id>{0}</left_macro_id>'.format(MACRO_ID),
        '      </tool_bar_item>',
        '    </tool_bar>',
        '  </tool_bars>',
        '  <macros>',
        '    <macro_item guid="{0}" bitmap_id="{1}">'.format(MACRO_ID, BITMAP_ID),
        _text(NAME, 6),
        _locale("tooltip", TOOLTIP, 6),
        _locale("help_text", TOOLTIP, 6),
        _locale("button_text", NAME, 6),
        _locale("menu_text", NAME, 6),
        '      <script>{0}</script>'.format(escape(SCRIPT)),
        '    </macro_item>',
        '  </macros>',
        '  <bitmaps>',
        _bitmap("small_bitmap", 16),
        _bitmap("normal_bitmap", 24),
        _bitmap("large_bitmap", 32),
        '  </bitmaps>',
        '  <scripts />',
        '</RhinoUI>',
        '',
    ]
    return "\n".join(parts)


def write_rui(path):
    with open(path, "w", encoding="utf-8-sig", newline="\r\n") as stream:  # BOM, like Rhino
        stream.write(build_rui())
    return path


if __name__ == "__main__":
    print(write_rui(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist", "JewelWeight.rui")))
