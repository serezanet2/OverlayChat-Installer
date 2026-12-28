[English](README.md) | [Русский](README.ru.md)

# OverlayChat-Installer

Исходный код мастера установки и удаления для **[OverlayChat](https://github.com/serezanet2/OverlayChat)** на Windows, написанный на **PyQt6** и **PyQt-Fluent-Widgets**.

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6.svg)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg)

---

## Возможности

- **Современный Fluent-интерфейс:** безрамочное тёмное окно с плавной анимацией страниц и прогресс-бара (`PyQt-Fluent-Widgets`).
- **Два языка:** встроенный переключатель **Русский / English**.
- **Определение версии и статуса сборки:** читает `version.txt` (`Version = "x.y.z"`) и автоматически показывает, является ли сборка **Релизом** (`x.y.0`) или **Превью** (`x.y.1+`) с соответствующим предупреждением.
- **Шаг лицензии GPLv3:** отображение условий лицензии GNU GPLv3 перед установкой.
- **Ярлыки и автозагрузка:** выбор папки установки (по умолчанию `%LOCALAPPDATA%\Programs\OverlayChat`) и создание ярлыков на рабочем столе, в меню «Пуск» и автозагрузке Windows через COM (`IShellLinkW`).
- **Встроенное удаление:** при повторном запуске, если `OverlayChat.exe` уже установлен, сразу открывается режим удаления программы и всех ярлыков.

---

## Структура проекта

```text
OverlayChat-Installer/
├── installer.py       # Мастер установки и удаления
├── build.bat          # Скрипт сборки (зашивает OverlayChat.exe + version.txt + icon.ico)
├── icon.ico           # Иконка установщика
├── requirements.txt   # Зависимости Python
├── .gitignore
├── LICENSE            # Лицензия GNU GPLv3
├── README.md
└── README.ru.md
```

---

## Запуск и сборка

> Примечание: в этом репозитории хранится только исходный код (без вкладки Releases). Готовые сборки публикуются в **[serezanet2/OverlayChat/releases](https://github.com/serezanet2/OverlayChat/releases)**.

### Установка зависимостей

```bash
pip install -r requirements.txt
```

### Запуск из исходников

```bash
python installer.py
```

### Сборка `.exe` (PyInstaller)

Положите `OverlayChat.exe` и `version.txt` (`Version = "1.0.0"`) рядом с `installer.py` (либо используйте `build.bat` вместе с папкой `src/` из основного репозитория):

```bash
pip install pyinstaller
python -m PyInstaller --noconsole --onefile --icon=icon.ico --add-data "OverlayChat.exe;." --add-data "version.txt;." --add-data "icon.ico;." --name=OverlayChat-Installer installer.py
```

---

## Лицензия

Этот проект распространяется под лицензией **GNU General Public License v3.0 (GPLv3)** — подробности смотрите в файле [LICENSE](LICENSE).
