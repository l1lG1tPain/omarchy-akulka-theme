# akulka — тема Omarchy с акулкой и котёнком

## Установка
```bash
omarchy theme install <адрес этого репозитория>
bash ~/.config/omarchy/themes/akulka/install.sh
```
Первая команда ставит цвета и обои. Omarchy не даёт темам запускать код, поэтому всё остальное
подключает вторая: она показывает список изменений и спрашивает подтверждение.

Что добавляется: акула и Кэт в панели, сочетания Super+Alt+H и Super+Alt+C (с Shift — сразу агент),
«Скопировать как путь», кнопка меню, «О системе», экран блокировки, меню звука («Не беспокоить», звуки) и батареи (выход, перезагрузка, выключение), первый хаб, звуки сессий
и экран входа с выбором пользователя (спросит пароль администратора).

Новые пользователи, созданные из меню Кэт, получают это оформление сами при первом входе.
Меню Кэт также создаёт, удаляет и переключает пользователей.

Убрать: `bash ~/.config/omarchy/themes/akulka/install.sh remove`

Нужны Omarchy, Python 3 и Claude Code. Экран блокировки ставится только на той версии Omarchy,
для которой он сделан; на другой остаётся штатный.

## English
```bash
omarchy theme install <this repository URL>
bash ~/.config/omarchy/themes/akulka/install.sh
```
The first command installs colors and wallpaper. Omarchy does not let themes run code, so the second
one adds the rest after showing the list and asking: shark and Cat bar widgets, shortcuts, Copy as Path,
menu button, About screen, lock screen, sound menu (Do not disturb, sounds) and battery menu (log out, reboot, shut down), a first hub, session sounds and a login screen with a user
picker (asks for the admin password). Users created from the Cat menu get this setup at their first login;
the menu also switches and deletes users. Undo with `install.sh remove`.
