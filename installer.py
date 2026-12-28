# OverlayChat-Installer — setup wizard for OverlayChat.
# Copyright (C) 2026 serezanet2
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import os
import sys
import re
import shutil
import time
import ctypes
import subprocess
from ctypes import wintypes

from PyQt6.QtCore import QThread, pyqtSignal, QEasingCurve, QPropertyAnimation
from PyQt6.QtGui import QColor, QIcon
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget, QFileDialog
)
from qfluentwidgets import (
    PrimaryPushButton, PushButton, TitleLabel, SubtitleLabel,
    BodyLabel, CaptionLabel, LineEdit, TextEdit, CheckBox, ComboBox,
    ProgressBar, setTheme, Theme
)
from qframelesswindow import FramelessWindow, StandardTitleBar

APP_NAME = "OverlayChat"
EXE_NAME = "OverlayChat.exe"
LNK_NAME = "OverlayChat.lnk"
VERSION_FILE = "version.txt"

# ---------- COM ярлыки ----------
ole32 = ctypes.windll.ole32
ole32.CoInitialize(None)


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    def __init__(self, s):
        super().__init__()
        parts = s.strip("{}").split("-")
        self.Data1 = int(parts[0], 16)
        self.Data2 = int(parts[1], 16)
        self.Data3 = int(parts[2], 16)
        tail = parts[3] + parts[4]
        for i in range(8):
            self.Data4[i] = int(tail[i * 2:i * 2 + 2], 16)


CLSID_ShellLink = GUID("{00021401-0000-0000-C000-000000000046}")
IID_IShellLinkW = GUID("{000214F9-0000-0000-C000-000000000046}")
IID_IPersistFile = GUID("{0000010b-0000-0000-C000-000000000046}")


def create_shortcut(lnk_path, target):
    try:
        os.makedirs(os.path.dirname(lnk_path), exist_ok=True)
        unk = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(
            ctypes.byref(CLSID_ShellLink), None, 1,
            ctypes.byref(IID_IShellLinkW), ctypes.byref(unk)
        )
        if hr != 0 or not unk:
            return
        vtbl = ctypes.cast(unk, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, wintypes.LPCWSTR)(vtbl[20])(unk, target)
        ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, wintypes.LPCWSTR)(vtbl[9])(unk, os.path.dirname(target))
        ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_int)(vtbl[17])(unk, target, 0)
        QI = ctypes.WINFUNCTYPE(
            ctypes.c_longlong, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)
        )(vtbl[0])
        pf = ctypes.c_void_p()
        QI(unk, ctypes.byref(IID_IPersistFile), ctypes.byref(pf))
        if pf:
            pv = ctypes.cast(pf, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, wintypes.LPCWSTR, wintypes.BOOL)(pv[6])(pf, lnk_path, 1)
            ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(pv[2])(pf)
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])(unk)
    except Exception:
        pass


# ---------- Пути и версия ----------
def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


APP_DIR = app_dir()
MEIPASS = getattr(sys, "_MEIPASS", APP_DIR)

DEFAULT_INSTALL = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Programs", APP_NAME
)
DESKTOP = os.path.join(os.environ.get("USERPROFILE", os.path.expanduser("~")), "Desktop")
START_MENU = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")
AUTOSTART = os.path.join(START_MENU, "Startup")


def find_icon_path():
    for base in (MEIPASS, APP_DIR):
        p = os.path.join(base, "icon.ico")
        if os.path.exists(p):
            return p
    return None


def find_src_exe():
    for base in (MEIPASS, APP_DIR, os.path.join(APP_DIR, "dist")):
        p = os.path.join(base, EXE_NAME)
        if os.path.exists(p):
            return p
    return None


def read_bundled_version():
    for base in (MEIPASS, APP_DIR):
        p = os.path.join(base, VERSION_FILE)
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    raw = f.read()
                m = re.search(r'Version\s*=\s*["\']([^"\']+)["\']', raw, re.IGNORECASE)
                if m:
                    return m.group(1).strip()
            except Exception:
                pass
    main_py = os.path.join(APP_DIR, "scr", "main.py")
    if os.path.exists(main_py):
        try:
            with open(main_py, "r", encoding="utf-8") as f:
                m = re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', f.read(), re.MULTILINE)
            if m:
                return m.group(1).strip()
        except Exception:
            pass
    return "1.0.0"


def is_preview_version(ver: str) -> bool:
    parts = ver.strip().split(".")
    if len(parts) >= 3:
        try:
            return int(parts[2]) > 0
        except ValueError:
            return True
    return False


# ---------- Worker ----------
class Worker(QThread):
    progress = pyqtSignal(int, str)
    done = pyqtSignal(bool, str)

    def __init__(self, mode, install_dir, desktop=True, autostart=True, lang="ru"):
        super().__init__()
        self.mode = mode
        self.install_dir = install_dir
        self.desktop = desktop
        self.autostart = autostart
        self.lang = lang

    def _tr(self, ru, en):
        return en if self.lang == "en" else ru

    def run(self):
        if self.mode == "install":
            self._install()
        else:
            self._uninstall()

    def _install(self):
        try:
            src_exe = find_src_exe()
            if not src_exe:
                self.done.emit(
                    False,
                    self._tr(f"{EXE_NAME} не найден", f"{EXE_NAME} not found")
                )
                return

            os.makedirs(self.install_dir, exist_ok=True)
            self.progress.emit(5, self._tr("Создание папки...", "Creating folder..."))
            time.sleep(0.15)

            dst = os.path.join(self.install_dir, EXE_NAME)
            total = os.path.getsize(src_exe)
            copied = 0
            with open(src_exe, "rb") as fsrc, open(dst, "wb") as fdst:
                while True:
                    buf = fsrc.read(1024 * 256)
                    if not buf:
                        break
                    fdst.write(buf)
                    copied += len(buf)
                    pct = 5 + int(65 * copied / max(1, total))
                    self.progress.emit(pct, self._tr(f"Распаковка {EXE_NAME}...", f"Extracting {EXE_NAME}..."))

            self.progress.emit(75, self._tr("Создание ярлыков...", "Creating shortcuts..."))
            time.sleep(0.15)

            if self.desktop:
                create_shortcut(os.path.join(DESKTOP, LNK_NAME), dst)
            create_shortcut(os.path.join(START_MENU, APP_NAME, LNK_NAME), dst)
            if self.autostart:
                create_shortcut(os.path.join(AUTOSTART, LNK_NAME), dst)

            self.progress.emit(100, self._tr("Установка завершена!", "Installation complete!"))
            self.done.emit(True, self._tr("Установка завершена!", "Installation complete!"))
        except Exception as e:
            self.done.emit(False, str(e))

    def _kill_process(self):
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/IM", EXE_NAME],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creationflags,
                timeout=5,
            )
        except Exception:
            pass

    def _uninstall(self):
        try:
            self.progress.emit(10, self._tr("Удаление файлов...", "Removing files..."))
            time.sleep(0.15)
            if os.path.exists(self.install_dir):
                shutil.rmtree(self.install_dir, ignore_errors=True)
                if os.path.exists(self.install_dir):
                    self.progress.emit(
                        25,
                        self._tr(
                            f"Закрытие {APP_NAME} и повторное удаление...",
                            f"Closing {APP_NAME} and retrying...",
                        ),
                    )
                    for _ in range(8):
                        self._kill_process()
                        time.sleep(0.3)
                        shutil.rmtree(self.install_dir, ignore_errors=True)
                        if not os.path.exists(self.install_dir):
                            break
                if os.path.exists(self.install_dir):
                    shutil.rmtree(self.install_dir)
            self.progress.emit(50, self._tr("Удаление ярлыков...", "Removing shortcuts..."))
            for p in (
                os.path.join(DESKTOP, LNK_NAME),
                os.path.join(AUTOSTART, LNK_NAME),
                os.path.join(START_MENU, APP_NAME, LNK_NAME),
                os.path.join(START_MENU, APP_NAME),
            ):
                try:
                    if os.path.isdir(p):
                        shutil.rmtree(p, ignore_errors=True)
                    elif os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass
            self.progress.emit(100, self._tr("Удаление завершено!", "Uninstall complete!"))
            self.done.emit(True, self._tr("Удаление завершено!", "Uninstall complete!"))
        except Exception as e:
            self.done.emit(False, str(e))


class InstallerWindow(FramelessWindow):
    def __init__(self):
        super().__init__()
        self.lang = "ru"
        self.app_version = read_bundled_version()
        self.is_preview = is_preview_version(self.app_version)

        self.setTitleBar(StandardTitleBar(self))
        self.titleBar.raise_()
        self.resize(620, 460)
        self.setFixedSize(620, 460)

        white = QColor(255, 255, 255)
        for btn in (self.titleBar.minBtn, self.titleBar.maxBtn, self.titleBar.closeBtn):
            btn.setNormalColor(white)
            btn.setHoverColor(white)
            btn.setPressedColor(white)
        self.titleBar.titleLabel.setStyleSheet("color: white; background: transparent; padding-left: 8px;")
        self.titleBar.maxBtn.hide()

        icon_path = find_icon_path()
        if icon_path:
            self.setWindowIcon(QIcon(icon_path))

        self.installed = os.path.exists(os.path.join(DEFAULT_INSTALL, EXE_NAME))
        self.worker = None
        self.install_dir = DEFAULT_INSTALL
        self.anim = None
        self._finish_mode = "install"

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(32, 44, 32, 24)
        self.main_layout.setSpacing(12)

        top_row = QHBoxLayout()
        top_row.addStretch(1)
        self.lang_combo = ComboBox(self)
        self.lang_combo.addItems(["Русский", "English"])
        self.lang_combo.setFixedWidth(130)
        self.lang_combo.currentIndexChanged.connect(self.on_lang_changed)
        top_row.addWidget(self.lang_combo)
        self.main_layout.addLayout(top_row)

        self.pages = QStackedWidget(self)
        self.pages.addWidget(self.create_welcome_page())          # 0
        self.pages.addWidget(self.create_license_page())          # 1
        self.pages.addWidget(self.create_hints_page())            # 2
        self.pages.addWidget(self.create_path_page())             # 3
        self.pages.addWidget(self.create_progress_page())         # 4
        self.pages.addWidget(self.create_finish_page())           # 5
        self.pages.addWidget(self.create_uninstall_start_page())  # 6
        self.main_layout.addWidget(self.pages)

        self.nav_layout = QHBoxLayout()
        self.nav_layout.setSpacing(10)

        self.step_label = CaptionLabel("", self)
        self.nav_layout.addWidget(self.step_label)
        self.nav_layout.addStretch(1)

        self.back_btn = PushButton("", self)
        self.back_btn.setFixedWidth(100)
        self.back_btn.setEnabled(False)
        self.back_btn.clicked.connect(self.prev_page)

        self.next_btn = PrimaryPushButton("", self)
        self.next_btn.setFixedWidth(105)
        self.next_btn.clicked.connect(self.next_page)

        self.cancel_btn = PushButton("", self)
        self.cancel_btn.setFixedWidth(100)
        self.cancel_btn.clicked.connect(self.close)

        self.nav_layout.addWidget(self.back_btn)
        self.nav_layout.addWidget(self.next_btn)
        self.nav_layout.addWidget(self.cancel_btn)
        self.main_layout.addLayout(self.nav_layout)

        if self.installed:
            self.pages.setCurrentIndex(6)
            self.back_btn.hide()
            self.cancel_btn.hide()
            self._wire_next(self.start_uninstall)
        else:
            self.pages.setCurrentIndex(0)

        self.retranslate_ui()

    def _tr(self, ru, en):
        return en if self.lang == "en" else ru

    def on_lang_changed(self, idx):
        self.lang = "en" if idx == 1 else "ru"
        self.retranslate_ui()

    # ---------- Страницы ----------
    def create_welcome_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(12)

        self.welcome_title = TitleLabel("", page)
        self.welcome_desc = BodyLabel("", page)
        self.welcome_desc.setWordWrap(True)

        self.version_notice = BodyLabel("", page)
        self.version_notice.setWordWrap(True)
        if self.is_preview:
            self.version_notice.setStyleSheet(
                "background-color: rgba(245, 205, 48, 0.14);"
                "border: 1px solid rgba(245, 205, 48, 0.55);"
                "border-radius: 8px; padding: 10px 12px; color: #ffe999;"
            )
        else:
            self.version_notice.setStyleSheet(
                "background-color: rgba(2, 184, 87, 0.14);"
                "border: 1px solid rgba(2, 184, 87, 0.45);"
                "border-radius: 8px; padding: 10px 12px; color: #b7f5d0;"
            )

        self.version_info = CaptionLabel("", page)

        layout.addWidget(self.welcome_title)
        layout.addWidget(self.welcome_desc)
        layout.addWidget(self.version_notice)
        layout.addStretch(1)
        layout.addWidget(self.version_info)
        return page

    def create_license_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(10)

        self.license_title = SubtitleLabel("", page)
        self.license_box = TextEdit(page)
        self.license_box.setReadOnly(True)
        self.agree_cb = CheckBox("", page)
        self.agree_cb.setChecked(False)
        self.agree_cb.stateChanged.connect(lambda _: self.update_controls())

        layout.addWidget(self.license_title)
        layout.addWidget(self.license_box)
        layout.addWidget(self.agree_cb)
        return page

    def create_hints_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(12)

        self.hints_title = SubtitleLabel("", page)
        self.hints_box = TextEdit(page)
        self.hints_box.setReadOnly(True)

        layout.addWidget(self.hints_title)
        layout.addWidget(self.hints_box)
        layout.addStretch(1)
        return page

    def create_path_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(12)

        self.path_title = SubtitleLabel("", page)
        self.path_sub = BodyLabel("", page)

        path_row = QHBoxLayout()
        self.path_input = LineEdit(page)
        self.path_input.setText(self.install_dir)
        self.browse_btn = PushButton("", page)
        self.browse_btn.setFixedWidth(100)
        self.browse_btn.clicked.connect(self.browse_dir)
        path_row.addWidget(self.path_input)
        path_row.addWidget(self.browse_btn)

        self.desktop_cb = CheckBox("", page)
        self.desktop_cb.setChecked(True)
        self.autostart_cb = CheckBox("", page)
        self.autostart_cb.setChecked(True)
        self.space_info = CaptionLabel("", page)

        layout.addWidget(self.path_title)
        layout.addWidget(self.path_sub)
        layout.addLayout(path_row)
        layout.addSpacing(8)
        layout.addWidget(self.desktop_cb)
        layout.addWidget(self.autostart_cb)
        layout.addStretch(1)
        layout.addWidget(self.space_info)
        return page

    def create_progress_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(14)

        self.progress_title = SubtitleLabel("", page)
        self.progress_status = BodyLabel("", page)
        self.progress_bar = ProgressBar(page)
        self.progress_bar.setValue(0)
        self.progress_details = CaptionLabel("", page)

        layout.addWidget(self.progress_title)
        layout.addSpacing(10)
        layout.addWidget(self.progress_status)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.progress_details)
        layout.addStretch(1)
        return page

    def create_finish_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(12)

        self.finish_title = TitleLabel("", page)
        self.finish_desc = BodyLabel("", page)
        self.finish_desc.setWordWrap(True)
        self.launch_cb = CheckBox("", page)
        self.launch_cb.setChecked(True)

        layout.addWidget(self.finish_title)
        layout.addWidget(self.finish_desc)
        layout.addSpacing(8)
        layout.addWidget(self.launch_cb)
        layout.addStretch(1)
        return page

    def create_uninstall_start_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(12)

        self.uninst_title = TitleLabel("", page)
        self.uninst_desc = BodyLabel("", page)
        self.uninst_desc.setWordWrap(True)

        layout.addWidget(self.uninst_title)
        layout.addWidget(self.uninst_desc)
        layout.addStretch(1)
        return page

    # ---------- Перевод интерфейса ----------
    def retranslate_ui(self):
        self.setWindowTitle(self._tr(f"Установка {APP_NAME}", f"{APP_NAME} Setup"))

        # Page 0
        self.welcome_title.setText(self._tr("Добро пожаловать в мастер установки", "Welcome to the Setup Wizard"))
        self.welcome_desc.setText(self._tr(
            f"Этот мастер установит {APP_NAME} на ваш компьютер.\n"
            "Перед началом рекомендуется закрыть все остальные приложения.",
            f"This wizard will install {APP_NAME} on your computer.\n"
            "It is recommended to close all other applications before continuing."
        ))

        if self.is_preview:
            self.version_notice.setText(self._tr(
                f"⚠️ Версия {self.app_version} — это ПРЕВЬЮ-сборка (тестовая).\n"
                "Она не предназначена для повседневного использования и может содержать ошибки. "
                "Для стабильной работы рекомендуется использовать релизную версию.",
                f"⚠️ Version {self.app_version} is a PREVIEW (test) build.\n"
                "It is not intended for everyday use and may contain bugs. "
                "A Release version is recommended for stable use."
            ))
            self.version_info.setText(self._tr(
                f"Версия сборки: {self.app_version} (Превью, x64) • Windows 10/11",
                f"Build version: {self.app_version} (Preview, x64) • Windows 10/11"
            ))
        else:
            self.version_notice.setText(self._tr(
                f"✅ Версия {self.app_version} — это РЕЛИЗНАЯ сборка.\n"
                "Стабильная и рекомендованная версия для повседневного использования.",
                f"✅ Version {self.app_version} is a RELEASE build.\n"
                "Stable and recommended version for everyday use."
            ))
            self.version_info.setText(self._tr(
                f"Версия сборки: {self.app_version} (Релиз, x64) • Windows 10/11",
                f"Build version: {self.app_version} (Release, x64) • Windows 10/11"
            ))

        # Page 1 (License)
        self.license_title.setText(self._tr("Лицензионное соглашение (GNU GPLv3)", "License Agreement (GNU GPLv3)"))
        self.license_box.setPlainText(self._tr(
            f"{APP_NAME} распространяется как свободное программное обеспечение под лицензией GNU General Public License v3.0 (GPLv3).\n\n"
            "• Вы можете свободно использовать, изучать, изменять и распространять программу.\n"
            "• При распространении модифицированных или скомпилированных версий необходимо сохранять лицензию GPLv3 и предоставлять исходный код.\n"
            "• Программа предоставляется «КАК ЕСТЬ» (AS IS), без каких-либо гарантий.\n\n"
            "Полный текст лицензии доступен в файле LICENSE в репозитории проекта.",
            f"{APP_NAME} is free software distributed under the GNU General Public License v3.0 (GPLv3).\n\n"
            "• You are free to use, study, modify, and redistribute this program.\n"
            "• Any distributed modified or compiled versions must remain under GPLv3 with access to the corresponding source code.\n"
            "• This program is provided \"AS IS\", without any warranty.\n\n"
            "The full license text is available in the LICENSE file in the project repository."
        ))
        self.agree_cb.setText(self._tr(
            "Я ознакомлен(а) с условиями лицензии GNU GPLv3",
            "I acknowledge the terms of the GNU GPLv3 license"
        ))

        # Page 2 (Hints)
        self.hints_title.setText(self._tr("Подсказки перед установкой", "Before Installation"))
        self.hints_box.setPlainText(self._tr(
            f"• Будет создана папка установки и скопирован {EXE_NAME}.\n"
            "• Будут созданы ярлыки: рабочий стол, меню «Пуск».\n"
            f"• При выборе опции будет добавлена автозагрузка {APP_NAME}.\n"
            "• Установщик не регистрирует программу в системе.\n"
            "• При удалении будут удалены программа, ярлыки и автозагрузка.",
            f"• The installation folder will be created and {EXE_NAME} will be copied.\n"
            "• Shortcuts will be created on the Desktop and in the Start Menu.\n"
            f"• Optional autostart with Windows can be enabled for {APP_NAME}.\n"
            "• The installer does not clutter the Windows registry.\n"
            "• Uninstalling removes the application, shortcuts, and autostart."
        ))

        # Page 3 (Path)
        self.path_title.setText(self._tr("Выбор папки установки", "Choose Install Location"))
        self.path_sub.setText(self._tr("Программа будет установлена в:", "The application will be installed to:"))
        self.browse_btn.setText(self._tr("Обзор...", "Browse..."))
        self.desktop_cb.setText(self._tr("Создать ярлык на рабочем столе", "Create a desktop shortcut"))
        self.autostart_cb.setText(self._tr("Запускать вместе с Windows", "Run automatically with Windows"))
        self.space_info.setText(self._tr("Требуется места на диске: ~40 МБ", "Required disk space: ~40 MB"))

        # Page 4 (Progress)
        if self._finish_mode == "uninstall":
            self.progress_title.setText(self._tr("Выполняется удаление...", "Uninstalling..."))
        else:
            self.progress_title.setText(self._tr("Выполняется установка...", "Installing..."))
        if self.progress_bar.value() == 0:
            self.progress_status.setText(self._tr("Подготовка...", "Preparing..."))
        self.progress_details.setText(self._tr("Пожалуйста, подождите.", "Please wait."))

        # Page 5 (Finish)
        if self._finish_mode == "uninstall":
            self.finish_title.setText(self._tr("Удаление завершено", "Uninstall Complete"))
            self.finish_desc.setText(self._tr(
                f"{APP_NAME} удалён.\nНажмите «Готово», чтобы закрыть.",
                f"{APP_NAME} has been removed.\nClick \"Finish\" to close."
            ))
        else:
            self.finish_title.setText(self._tr("Установка завершена", "Installation Complete"))
            self.finish_desc.setText(self._tr(
                "Приложение успешно установлено.\nНажмите «Готово», чтобы закрыть мастер.",
                "The application has been successfully installed.\nClick \"Finish\" to close the wizard."
            ))
        self.launch_cb.setText(self._tr(f"Запустить {APP_NAME} сейчас", f"Launch {APP_NAME} now"))

        # Page 6 (Uninstall start)
        self.uninst_title.setText(self._tr(f"Удаление {APP_NAME}", f"Uninstall {APP_NAME}"))
        self.uninst_desc.setText(self._tr(
            f"{APP_NAME} уже установлен на этом компьютере.\n\n"
            "Нажмите «Удалить», чтобы удалить программу, ярлыки и автозагрузку.",
            f"{APP_NAME} is already installed on this computer.\n\n"
            "Click \"Uninstall\" to remove the program, shortcuts, and autostart."
        ))

        self.back_btn.setText(self._tr("Назад", "Back"))
        self.cancel_btn.setText(self._tr("Отмена", "Cancel"))

        if self.installed and self.pages.currentIndex() == 6:
            self.step_label.setText(self._tr("Удаление", "Uninstall"))
            self.next_btn.setText(self._tr("Удалить", "Uninstall"))
            self.next_btn.setEnabled(True)
        else:
            self.update_controls()

    # ---------- Анимация ----------
    def animate_page(self, new_index):
        old = self.pages.currentWidget()
        new = self.pages.widget(new_index)
        self.pages.setCurrentIndex(new_index)

        start = old.pos()
        new.move(start.x() + 40, start.y())
        self.anim = QPropertyAnimation(new, b"pos", self)
        self.anim.setDuration(180)
        self.anim.setStartValue(new.pos())
        self.anim.setEndValue(start)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.start()

    def animate_progress(self, pct):
        a = QPropertyAnimation(self.progress_bar, b"value", self)
        a.setDuration(150)
        a.setStartValue(self.progress_bar.value())
        a.setEndValue(pct)
        a.start()

    # ---------- Навигация ----------
    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, self._tr("Выберите папку", "Choose folder"))
        if d:
            self.path_input.setText(d)

    def _wire_next(self, fn):
        try:
            self.next_btn.clicked.disconnect()
        except Exception:
            pass
        self.next_btn.clicked.connect(fn)

    def next_page(self):
        idx = self.pages.currentIndex()
        if idx == 3:
            self.install_dir = self.path_input.text().strip() or DEFAULT_INSTALL
            self.start_install()
            return
        if idx < 5:
            self.animate_page(idx + 1)
            self.update_controls()
        else:
            self._finish_clicked()

    def _finish_clicked(self):
        if self._finish_mode == "install":
            if self.launch_cb.isVisible() and self.launch_cb.isChecked():
                dst = os.path.join(self.install_dir, EXE_NAME)
                if os.path.exists(dst):
                    try:
                        subprocess.Popen([dst], cwd=self.install_dir)
                    except Exception:
                        pass
        self.close()

    def prev_page(self):
        idx = self.pages.currentIndex()
        if idx > 0:
            self.animate_page(idx - 1)
            self.update_controls()

    def update_controls(self):
        idx = self.pages.currentIndex()
        if idx == 6:
            self.lang_combo.setVisible(True)
            return

        total = 6  # страницы мастера: 0..5
        self.lang_combo.setVisible(idx == 0)
        self.step_label.setText(self._tr(f"Шаг {idx + 1} из {total}", f"Step {idx + 1} of {total}"))
        self.back_btn.setEnabled(idx in (1, 2, 3))

        if idx == 1:
            self.next_btn.setText(self._tr("Далее", "Next"))
            self.next_btn.setEnabled(self.agree_cb.isChecked())
            self._wire_next(self.next_page)
        elif idx == 3:
            self.next_btn.setText(self._tr("Установить", "Install"))
            self.next_btn.setEnabled(True)
            self._wire_next(self.next_page)
        elif idx == 4:
            self.next_btn.setEnabled(False)
            self.back_btn.setEnabled(False)
            self.cancel_btn.setEnabled(False)
        elif idx == 5:
            self.next_btn.setText(self._tr("Готово", "Finish"))
            self.next_btn.setEnabled(True)
            self.back_btn.setEnabled(False)
            self.cancel_btn.setEnabled(False)
            self._wire_next(self._finish_clicked)
        else:
            self.next_btn.setText(self._tr("Далее", "Next"))
            self.next_btn.setEnabled(True)
            self._wire_next(self.next_page)

    # ---------- Установка / удаление ----------
    def start_install(self):
        self._finish_mode = "install"
        self.lang_combo.setVisible(False)
        self.animate_page(4)
        self.progress_title.setText(self._tr("Выполняется установка...", "Installing..."))
        self.progress_status.setText(self._tr("Подготовка...", "Preparing..."))
        self.progress_bar.setValue(0)
        self.back_btn.setEnabled(False)
        self.next_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.step_label.setText(self._tr("Шаг 5 из 6", "Step 5 of 6"))

        self.worker = Worker(
            "install",
            self.install_dir,
            desktop=self.desktop_cb.isChecked(),
            autostart=self.autostart_cb.isChecked(),
            lang=self.lang,
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.done.connect(self._on_done)
        self.worker.start()

    def start_uninstall(self):
        self._finish_mode = "uninstall"
        self.lang_combo.setVisible(False)
        self.animate_page(4)
        self.progress_title.setText(self._tr("Выполняется удаление...", "Uninstalling..."))
        self.progress_status.setText(self._tr("Удаление...", "Removing..."))
        self.progress_bar.setValue(0)
        self.back_btn.setEnabled(False)
        self.next_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)

        self.worker = Worker("uninstall", DEFAULT_INSTALL, lang=self.lang)
        self.worker.progress.connect(self._on_progress)
        self.worker.done.connect(self._on_uninstall_done)
        self.worker.start()

    def _on_progress(self, pct, text):
        self.animate_progress(pct)
        self.progress_status.setText(text)

    def _on_done(self, ok, msgtext):
        if not ok:
            self.progress_status.setText(self._tr(f"Ошибка: {msgtext}", f"Error: {msgtext}"))
            self.next_btn.setEnabled(True)
            self.next_btn.setText(self._tr("Закрыть", "Close"))
            self._wire_next(self.close)
            return
        self.animate_progress(100)
        self.progress_status.setText(self._tr("Установка завершена!", "Installation complete!"))
        self.animate_page(5)
        self.retranslate_ui()
        self.launch_cb.setVisible(True)

    def _on_uninstall_done(self, ok, msgtext):
        if ok:
            self.animate_progress(100)
            self.progress_status.setText(self._tr("Удаление завершено!", "Uninstall complete!"))
            self.launch_cb.setVisible(False)
            self.animate_page(5)
            self.retranslate_ui()
        else:
            self.progress_status.setText(self._tr(f"Ошибка: {msgtext}", f"Error: {msgtext}"))
            self.next_btn.setEnabled(True)
            self.next_btn.setText(self._tr("Закрыть", "Close"))
            self._wire_next(self.close)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    setTheme(Theme.DARK)
    window = InstallerWindow()
    window.show()
    sys.exit(app.exec())
