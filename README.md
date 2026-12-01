# akulka — тема Omarchy с акулкой и котёнком

## Установка
```bash
omarchy theme install https://github.com/l1lG1tPain/omarchy-akulka-theme.git
bash ~/.config/omarchy/themes/akulka/install.sh
```
Первая команда ставит цвета и обои. Omarchy не даёт темам запускать код, поэтому всё остальное
подключает вторая: она показывает список изменений и спрашивает подтверждение.

Установка из каталога тем Omarchy приносит только цвета, обои и картинки, `install.sh` в ней нет.
Чтобы получить остальное, выполни обе команды выше (с адресом репозитория).

Что добавляется: акула и Кэт в панели, сочетания Super+Alt+H и Super+Alt+C (с Shift — сразу агент),
«Скопировать как путь», кнопка меню, «О системе», экран блокировки, меню звука («Не беспокоить», звуки) и батареи (выход, перезагрузка, выключение), первый хаб, звуки сессий
и экран входа с выбором пользователя (спросит пароль администратора).

Новые пользователи, созданные из меню Кэт, получают это оформление сами при первом входе.
Меню Кэт также создаёт, удаляет и переключает пользователей.

Убрать: `bash ~/.config/omarchy/themes/akulka/install.sh remove`

Нужны Omarchy, Python 3 и Claude Code. Экран блокировки ставится только на той версии Omarchy,
для которой он сделан; на другой остаётся штатный.

## Лицензия
Код — MIT ([LICENSE](LICENSE)). Кэт — MIT с запретом продажи ([LICENSE-KITTEN](LICENSE-KITTEN)).
Обои и рисунки — CC BY-NC 4.0, только некоммерческое использование ([LICENSE-ART](LICENSE-ART)).

## English
```bash
omarchy theme install https://github.com/l1lG1tPain/omarchy-akulka-theme.git
bash ~/.config/omarchy/themes/akulka/install.sh
```
The first command installs colors and wallpaper. Omarchy does not let themes run code, so the second
one adds the rest after showing the list and asking: shark and Cat bar widgets, shortcuts, Copy as Path,
menu button, About screen, lock screen, sound menu (Do not disturb, sounds) and battery menu (log out, reboot, shut down), a first hub, session sounds and a login screen with a user
picker (asks for the admin password). Users created from the Cat menu get this setup at their first login;
the menu also switches and deletes users. Undo with `install.sh remove`.
Requires Omarchy, Python 3 and Claude Code. The lock screen is installed only on the Omarchy version
it was made for; otherwise the stock one stays.

Installing from the Omarchy theme catalog brings only colors, wallpaper and images, without `install.sh`.
For everything else, run both commands above (with the repository URL).

## License
Code: MIT ([LICENSE](LICENSE)). Kitten: MIT, selling not allowed ([LICENSE-KITTEN](LICENSE-KITTEN)).
Wallpapers and artwork: CC BY-NC 4.0, non-commercial only ([LICENSE-ART](LICENSE-ART)).
