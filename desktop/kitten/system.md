# Что настроено

| Что | Где | Откатить |
|---|---|---|
| Акула в панели: меню, сессии, звуки | `~/.config/omarchy/plugins/akulka.kit/` | `<команда хаба> widgets remove` |
| Кэт в панели | `~/.config/omarchy/plugins/akulka.kitten/` | то же |
| Хуки сессий (действуют только внутри хабов) | `~/.claude/settings.json` | то же; копии рядом: `settings.json.bak.*` |
| Раскладка окон стола | меню Кэт, `kitten layout` | Super+L |
| Репозитории, fetch, аккаунты | `~/kitten/scripts/repos.py`; выбор аккаунта в `~/.config/akulka/accounts.json` | удалить файл с выбором |
| Сочетания клавиш | блок `akulka keys` в `~/.config/hypr/bindings.lua`, `kitten keys` | `kitten keys remove` |
| Что показывают виджеты | `~/.config/akulka/ui.json`, вкладка «Вид», `kitten ui` | удалить файл |
| «Скопировать как путь» | `~/.local/share/nautilus-python/extensions/copy_path.py` | `<команда хаба> widgets remove` |
| Экран входа с выбором пользователя | `/usr/share/sddm/themes/akulka/`, `/etc/sddm.conf.d/zz-akulka-theme.conf`, исходник `~/kitten/sddm/` | `kitten greeter remove` |
| Звуки сессий и предупреждения о лимите (80 и 95%) | `~/.config/omarchy/plugins/akulka.kit/sounds/`, `kitten sounds` | кнопка «звуки выкл» в меню акулы |
| Список хабов | `~/.config/akulka/hubs.json` | — |

Копии панели: `~/.config/omarchy/shell.json.bak.*`.
