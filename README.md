# Puzzle Mobile

Мобильная игра-пазл на Python и Pygame. Игрок переставляет плитки, а на
последних уровнях также вращает их. Фото-награда показывается только после
решения последнего пазла.

## Запуск на компьютере

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Для демонстрационных картинок можно запустить `python create_assets.py`.
Скрипт создаёт изображения локально; медиафайлы в репозиторий не добавляются.

## Как добавить пак с картинками

Создайте `assets/packs/<название-пака>/` и положите туда основные изображения:

```text
assets/packs/<название-пака>/
  1.png
  2.png
  3.png
  4.png
  config.json
  rewards/
    below.png
    above.png
```

Поддерживаются PNG, JPG и JPEG. Имена `1`–`4` задают порядок и сложность:
первые две картинки перемешиваются без вращения, третья и четвёртая —
перемешиваются и вращаются. Клетки перетаскиваются на другие клетки и меняются
местами; касание вращает клетку на двух последних уровнях.

Пример `config.json` с вопросом и вводом числа перед последним пазлом:

```json
{
  "confirm_last": 11,
  "confirm_message": "На какую сумму вознаградите создателя?"
}
```

Число-порог не показывается игроку. Число, равное порогу или меньше него,
выбирает `rewards/below.png`; число больше порога выбирает `rewards/above.png`.
Для текущего пака Azura полный путь — `assets/packs/Azura/rewards/`.
Наградные фото должны находиться в этой папке. Текст вопроса редактируется в
`assets/packs/Azura/config.json`, в поле `confirm_message`; у другого пака путь
будет `assets/packs/<название-пака>/config.json`. После изменения JSON на
компьютере перезапустите игру; для Android пересоберите APK. Награды не
показываются в предпросмотре — только после решения пазла. При повторном запуске
последнего пазла вопрос и ввод числа появляются снова; чтобы увидеть награду
повторно, нужно снова решить пазл.

Любой пройденный пазл можно запустить повторно. Повторное решение не увеличивает
счётчик прогресса.

Чтобы запускать последний пазл без ввода числа, используйте:

```json
{
  "confirm_last": "none"
}
```

Числовой вопрос с порогом включён только для пака Azura. Для остальных паков
укажите `"confirm_last": "none"` или не добавляйте параметр.

## Сборка APK для Android (Windows + WSL2)

Buildozer запускается в Linux, не в обычном Windows Python. Если WSL2 ещё не
установлен, откройте PowerShell от администратора и выполните:

```powershell
wsl --install -d Ubuntu
```

Перезапустите компьютер, откройте Ubuntu и установите зависимости:

```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3 python3-venv \
  build-essential autoconf libtool pkg-config zlib1g-dev libffi-dev libssl-dev
```

Скопируйте проект в файловую систему WSL (где находятся проектные фото):
находясь в Ubuntu, выполните:

```bash
cp -r /mnt/c/AI_projects/mobile_puzzle ~/mobile_puzzle
cd ~/mobile_puzzle
python3 -m venv venv311
source venv311/bin/activate
pip install --upgrade pip
pip install buildozer cython==0.29.36
buildozer android debug
```

При первом запуске Buildozer скачает Android SDK/NDK и соберёт debug APK в
`bin/`. Установите APK на телефон или передайте его через USB. При изменении
кода, JSON или изображений снова выполните `buildozer android debug`.
Ресурсы `assets/packs/*` включены в APK; изображения держите в своих папках
локально. `build_variants.sh` для текущей структуры паков не нужен.

## Медиафайлы

Фотографии и другие PNG/JPG-файлы не хранятся в этом репозитории. Добавьте свои
изображения локально в соответствующие папки `assets/packs/`.
