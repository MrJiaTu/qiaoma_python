"""终端只收已提交的文本。Windows 可选用系统编辑框完成一次中文输入。"""

from __future__ import annotations

import sys

from textual.events import Key
from textual.widget import Widget

WINDOWS = sys.platform == "win32"


def committed_text(widget: Widget, event: Key) -> str | None:
    if event.character == "\u3000":
        # str.isprintable() 将全角空格归为分隔符，Textual 默认会忽略它。
        event.stop()
        event.prevent_default()
        return event.character
    if not WINDOWS or event.key != "ctrl+t":
        return None
    event.stop()
    event.prevent_default()
    try:
        return ask_text()
    except (ImportError, OSError, UnicodeError):
        widget.notify(
            "无法打开系统输入框。请用终端的粘贴功能输入。", severity="warning"
        )
        return None


def _dialog_template() -> bytes:
    """标准 DLGTEMPLATE，控件按 DWORD 对齐，文字按 UTF-16 存放。"""
    from struct import pack

    def wide(text: str) -> bytes:
        return (text + "\0").encode("utf-16-le")

    # 可关闭的居中对话框，使用系统字体。EDIT 是第一个 Tab 停靠点。
    controls = (
        ("STATIC", -1, 0, (10, 9, 240, 12), "用输入法选好字，再插入光标处或替换选区。"),
        ("EDIT", 100, 0x00810080, (10, 25, 240, 17), ""),  # 边框、Tab、水平滚动
        ("BUTTON", 1, 0x10001, (131, 52, 57, 18), "插入(&I)"),
        ("BUTTON", 2, 0x10000, (193, 52, 57, 18), "取消"),
    )
    # WS_POPUP | WS_CAPTION | WS_SYSMENU | DS_CENTER | DS_SETFONT | DS_MODALFRAME
    data = bytearray(
        pack("<IIH4hHH", 0x80C808C0, 0, len(controls), 0, 0, 260, 80, 0, 0)
    )
    data += wide("敲码 · 中文输入") + pack("<H", 10) + wide("Microsoft YaHei UI")
    for kind, ident, style, rect, label in controls:
        data += bytes(-len(data) % 4)
        data += pack("<II5h", 0x50000000 | style, 0, *rect, ident)
        data += wide(kind) + wide(label) + b"\0\0"
    return bytes(data)


def ask_text() -> str | None:
    """由 Windows 原生单行编辑框处理候选窗、字体和组合键，不借用剪贴板。"""
    import ctypes as c
    from ctypes import wintypes as w

    api = c.WinDLL("user32", use_last_error=True)
    proc = c.WINFUNCTYPE(c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
    dialog = api.DialogBoxIndirectParamW
    dialog.argtypes = [w.HINSTANCE, c.c_void_p, w.HWND, proc, w.LPARAM]
    dialog.restype = c.c_ssize_t
    api.EndDialog.argtypes = [w.HWND, c.c_ssize_t]
    api.GetDlgItemTextW.argtypes = [w.HWND, c.c_int, w.LPWSTR, c.c_int]
    api.GetDlgItemTextW.restype = w.UINT
    # 明确限制 EDIT 的 UTF-16 长度，为结束符留一位。
    api.SendDlgItemMessageW.argtypes = [w.HWND, c.c_int, w.UINT, w.WPARAM, w.LPARAM]
    api.SendDlgItemMessageW.restype = c.c_ssize_t
    buffer = c.create_unicode_buffer(32768)

    @proc
    def handle(hwnd, message, param, _data):
        if message == 0x0110:  # WM_INITDIALOG，使用默认焦点
            api.SendDlgItemMessageW(
                hwnd, 100, 0x00C5, len(buffer) - 1, 0
            )  # EM_LIMITTEXT
            return 1
        if message == 0x0111:  # WM_COMMAND
            button = param & 0xFFFF
            if button == 1:
                api.GetDlgItemTextW(hwnd, 100, buffer, len(buffer))
            if button in (1, 2):
                return api.EndDialog(hwnd, button)
        return 0

    template = c.create_string_buffer(_dialog_template())
    result = dialog(None, template, None, handle, 0)
    if result == -1:
        raise c.WinError(c.get_last_error())
    if result != 1 or not buffer.value:
        return None
    # 拒绝截断的代理对，不让损坏的字符串进入用户文档。
    buffer.value.encode("utf-8")
    return buffer.value
