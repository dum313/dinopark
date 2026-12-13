# ДиноПарк · DinoPark

**[Скачать для Android · Download APK](https://github.com/dum313/dinopark/releases/latest/download/DinoPark.apk)** · **[Версия для браузера · Download HTML](https://github.com/dum313/dinopark/releases/latest/download/DinoPark.html)** · [Все выпуски · Releases](https://github.com/dum313/dinopark/releases)

![ДиноПарк с десятью динозаврами](docs/field.jpg)

## Русский

Десять динозавров, три пейзажа и остров с заданиями для детей, которые ещё не читают. Все игровые подсказки озвучены. Игра работает без интернета. Язык можно переключить кнопкой **EN** или **RU**. Посмотрите [моргание и рычание](https://github.com/dum313/dinopark/releases/download/v2.0/Faces.mp4) и [походку всех десяти](https://github.com/dum313/dinopark/releases/download/v2.0/Dinosaurs.mp4).

- Коснитесь динозавра, чтобы услышать его голос. Проведите пальцем вбок, чтобы повернуть модель в 3D. Повторное нажатие на тот же портрет вернёт исходный ракурс.
- Синие следы запускают ходьбу. Лупа приближает особую примету. Угостите динозавра листочком, мясом или рыбой.
- На карте с флажком выберите портрет, найдите нужную часть тела и подберите корм. Медали остаются на устройстве. Когда соберёте десять, коснитесь яйца.
- Зелёная кнопка запускает показ шести или десяти динозавров с топотом и голосами. В «Угадай!» можно искать по примете, по имени или по звуку.

Откройте APK через «Файлы» на Android 7 или новее. При переходе с 1.2 выберите «Обновить». Для поворота нужен WebGL 2. На устройствах без него доступны готовые анимации. На компьютере скачайте HTML и откройте в современном браузере. Если звук не запустился сразу, коснитесь динозавра.

### Обновления и приватность

Взрослым нужно нажать на логотип и выбрать **«Обновления · GitHub»**. По умолчанию приложение проверяет стабильный выпуск при запуске раз в сутки. Для автоматической установки разрешите установку из ДиноПарка, если Android предложит эту настройку. На Android 12 и новее игра может установить обновление сама в безлимитной сети. Система может запросить подтверждение. На старых версиях и при запросе подтверждения используйте «Проверить» в этом меню. О точном поведении системы читайте в [документации Android](https://developer.android.com/reference/android/content/pm/PackageInstaller.SessionParams#setRequireUserAction(int)). Можно отключить проверки. HTML обновляется повторным скачиванием.

В игре нет рекламы, аналитики, покупок и регистрации. Медали и выбор языка сохраняются локально. Встроенная страница Android не имеет доступа к сети. Отдельный модуль обновления обращается к GitHub, который получает обычные сетевые данные запроса, включая IP-адрес. Данные игры ему не передаются.

![Карта заданий](docs/island.jpg)

## English

DinoPark is an offline dinosaur game for children who are learning to read or haven't started yet. Ten animals, three landscapes and a treasure island come with 130 spoken prompts in each language. Choose **RU** or **EN** to switch languages.

- Tap a dinosaur to hear it call. Swipe to rotate the 3D model. Tap the same portrait to reset the view.
- Explore footsteps, feeding and close-ups. Follow the map, find a feature and feed each dinosaur. Collect ten medals to hatch the egg.
- Play the [six or ten animal parade](https://github.com/dum313/dinopark/releases/download/v2.0/Dinosaurs.mp4) with footsteps and calls. Try guessing by name, feature or sound. [Watch the facial animation up close](https://github.com/dum313/dinopark/releases/download/v2.0/Faces.mp4).

Open the APK on Android 7 or newer. For 3D rotation use a WebView with WebGL 2. Pre-rendered animations are included for older devices. On a computer, download the HTML file and open it in a browser. Tap once to start audio if necessary.

### Updates and privacy

Parents can tap the logo and select **Updates · GitHub**. The Android app checks the latest stable release at launch once per day by default. Grant the system permission to install from DinoPark if you want automatic installs. On Android 12 or newer the app can update itself on an unmetered network. Android may still ask for confirmation. On earlier versions, or if Android requires confirmation, use **Check now** in that menu. You can disable automatic checks. Download the HTML again to update the browser edition.

There are no ads, accounts, purchases or analytics. Language and medals are stored on this device. The Android WebView cannot access the network. The native updater contacts GitHub, which receives normal network request information including the IP address. The game sends no progress or personal profile. The updater verifies the package name, version, SHA-256 digest and signing certificate before Android handles installation.

## Build and test

Install Node.js, npm and Python 3. The models, animations and speech files are included. Run the following from the repository root.

```sh
npm ci --ignore-scripts
npm run build
./android/build.sh
```

The outputs are `ДиноПарк.html` and `ДиноПарк.apk`. See the [Android build and release guide](android/README.md) for prerequisites and signing. With Playwright for Python and Chromium installed, run `python3 tests/island.py`, `python3 tests/island.py --en --lite`, `python3 tests/parade.py`, `python3 tests/parade.py --six --lite`, `python3 tests/journey.py`, `python3 tests/rotation.py` and `python3 tests/acoustics.py`. Rendering the ten-animal film also needs FFmpeg and NumPy.

## Источники · Credits

The voices of extinct animals, their appearance, motion and habitats are artistic interpretations. Species are shown at different scales. The illustrations and the [close-up preview](docs/faces.png) are for learning about the game.

- Tyrannosaurus rex model and animations by [Animal Animator](https://animalanimator.com/free-3d-animated-t-rex-reference/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adapted movement, jaws, gaze, blinking, ground contact and lighting.
- Other models by [Mint](https://mint.gg/free-3d-models/style/realistic/dinosaurs) under CC0, with custom poses, rigging, faces and animation. [Model notes](docs/models.md).
- [Sound sources](sounds/SOURCES.md), [English speech](docs/english-voice.md), [in-game credits and reference links](src/credits.txt), [Nunito license](src/OFL.txt). Russian narration was synthesized locally with Silero Xenia and normalized. Please observe [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) for the Russian narration. See the [Silero license](https://github.com/snakers4/silero-models/blob/master/LICENSE).
- Scenery and map illustrations made with OpenAI ImageGen. [Background prompts](output/imagegen/v2/prompts.json) and [map prompt](output/imagegen/v2/island-prompt.txt).
