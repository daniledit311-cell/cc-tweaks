# CC Tweaks: YouTube Music / SoundCloud Playlist Player

Этот проект добавляет воспроизведение плейлистов в ComputerCraft (CC:Tweaked) через внешний bridge-сервер.

## Что умеет
- Принимает ссылку на плейлист YouTube Music/YouTube или SoundCloud.
- Разбирает плейлист через `yt-dlp`.
- Конвертирует треки в `dfpwm` (формат, который понимает `speaker` в CC:Tweaked).
- Проигрывает треки по очереди прямо в игре.

## Файлы
- `player.lua` — клиентский скрипт для компьютера в Minecraft.
- `bridge.py` — HTTP bridge между CC и источником музыки.

## Установка bridge
```bash
python -m venv .venv
source .venv/bin/activate
pip install flask yt-dlp
# Также нужен ffmpeg в системе
python bridge.py
```

По умолчанию bridge слушает `0.0.0.0:8080`.

## Настройка в ComputerCraft
1. Убедись, что рядом с компьютером подключён `speaker`.
2. Включи HTTP API в конфиге CC:Tweaked.
3. Скачай скрипт:
   ```lua
   wget http://<ip_сервера>:8080/static/player.lua player.lua
   ```
4. Укажи адрес bridge:
   ```lua
   set playlist.bridge http://<ip_сервера>:8080
   ```
5. Запусти:
   ```lua
   player.lua "https://music.youtube.com/playlist?list=..."
   ```
   или
   ```lua
   player.lua "https://soundcloud.com/.../sets/..."
   ```

## Ограничения
- Нужен внешний сервер (из-за ограничений CC и лицензирования потоков).
- Первый запуск трека может быть медленным (скачивание + транскодинг).
- Некоторые плейлисты/треки могут требовать авторизацию и не будут доступны без cookies для `yt-dlp`.
