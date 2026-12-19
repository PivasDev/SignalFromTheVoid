# Установка и первая сборка на Windows 11

## Подготовка

1. Сверьте свободное место через `Get-PSDrive C`. Сложите оценки загрузчиков для всех выбранных компонентов и оставьте дополнительно хотя бы 30 ГиБ под кэш шейдеров, Intermediate и пробные сборки. Это рабочий резерв команды. При нехватке места используйте другой SSD или согласуйте очистку. Не удаляйте системные каталоги.
2. Откройте **Visual Studio Installer → Build Tools 2022 → Изменить**. Выберите «Разработка классических приложений на C++». В отдельных компонентах добавьте **MSVC v143 - VS 2022 C++ x64/x86 build tools (v14.38-17.8)** и **Windows 11 SDK (10.0.22621.0)** либо более новый SDK. Также выберите **.NET Framework 4.8 SDK** (Microsoft.Net.Component.4.8.SDK) для SwarmInterface, стандартные MSVC v143 x64/x86 и C++ Clang tools for Windows для базы команд. Комплектный .NET 8 не содержит NetFxSDK. Сохраните имеющиеся компоненты. Нажмите «Изменить», перезагрузитесь по запросу. Если старый набор скрыт, проверьте фильтр неподдерживаемых компонентов. Сверьте версии с [матрицей Epic для 5.6](https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine?application_version=5.6).
3. В **x64 Native Tools Command Prompt for VS 2022** выполните `where cl`, `cl /Bv`, `where rc`, `echo %WindowsSDKVersion%`. Нужны компилятор x64, заголовки и библиотеки SDK. При нескольких версиях проверьте выбранный toolchain в журнале UBT. Для UE 5.6 нужен .NET 8. Сначала используйте поставляемый с движком SDK. При ошибке его обнаружения проверьте установку движка через Verify, при необходимости установите [SDK .NET 8 x64](https://dotnet.microsoft.com/en-us/download/dotnet/8.0) и проверьте `dotnet --list-sdks`.
4. Скачайте [Epic Games Launcher](https://www.unrealengine.com/download), войдите, откройте Unreal Engine → Library → Engine Versions → +. Выберите последнюю доступную **5.6.x**. В Options оставьте обязательные компоненты и Windows, отключите отладочные символы редактора, Starter Content и ненужные платформы. Сверьте размер и нажмите Install. Запишите точную версию в PROJECT_STATE для остальных участников. [Инструкция Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/install-unreal-engine).
5. Для новой машины установите [Git for Windows](https://git-scm.com/download/win) с Git LFS. В клоне проверьте `git lfs version`, выполните `git lfs install --local` и `git lfs pull` при наличии сервера. На текущей машине локальная настройка уже выполнена.

## PowerShell из корня

Скрипт сначала проверяет UE_ROOT, затем запись UE 5.6 в реестре Windows. Резервный путь — C:\Program Files\Epic Games\UE_5.6. Если выбран другой каталог, задайте путь к папке, содержащей Engine, в текущем терминале.

```powershell
$env:UE_ROOT = 'D:\Epic\UE_5.6'  # только пример нестандартного пути
```

```powershell
.\Scripts\UE.bat build
if ($LASTEXITCODE -eq 0) { .\Scripts\UE.bat editor }
```

Скрипт собирает SignalFromTheVoidEditor Win64 Development с двумя параллельными действиями. Первый запуск может долго компилировать шейдеры. Проверьте Saved/Logs, журнал UBT в %LOCALAPPDATA%\UnrealBuildTool\Log.txt, загрузку L_Relay и запуск PIE. Для отдельной цели Game выполните `.\Scripts\UE.bat game`.

## Проверка прототипа

После сборки Editor выполните `.\Scripts\UE.bat play` для локального запуска через движок в окне 1280×720 с DirectX 11. В отдельном окне выход через Alt+F4. В PIE используйте Default Player Start и режим Play, без симуляции. Для захвата мыши щёлкните в игровом окне, для освобождения в PIE нажмите Shift+F1.

1. На старте виден знак 01, фонарь включён. Проверьте мышью потолок и пол. Центр светового пятна должен перемещаться вместе с камерой.
2. Пройдите на W через проём. Нажмите и удерживайте F. Луч должен погаснуть один раз. Отпустите F и нажмите ещё раз.
3. Дойдите до 02, обойдите ящики на A и D, попробуйте пройти сквозь решётку. Вернитесь задним ходом на S. Решётка и ящики должны останавливать персонажа.

4. Для проверки «Контрольной пломбы» пройдите [маршрут](GAME_DESIGN.md). Перед повторной попыткой с начала перезапустите карту. Встаньте рядом с пультом и отвернитесь. Яркость должна плавно вернуться к обычной. Проверьте чтение штрихов с фонарём и без него.

После сборки Editor запустите `.\Scripts\UE.bat test`. Ожидаются три строки `Result={Success}` и `3 tests performed`. Контекст — отдельный игровой мир с -game -nullrhi без звука. Обязательно проверьте число тестов, поскольку пустая очередь тоже может дать нулевой код.

| Тест | Что покрывает |
| --- | --- |
| SFV.Prototype.Controls | Обычная камера, движение, коллизии маршрута и F |
| SFV.Prototype.Session | Логика без мира, границы настройки, целостность пломбы и записи, запрет повторов, ложный ответ, истечение таймера и восстановление |
| SFV.Prototype.Witness | Ввод в контроллер UE, направление, отсутствие контакта издали, оба поста, сохранение рычага под взглядом, смена вне поля, отказ и повтор, завершение. Между точками тест переставляет персонажа |

Для отдельной проверки внутри редактора запустите `.\Scripts\UE.bat pie`. В отдельном процессе команда поднимает PIE через AutomationOpenMap, тестирует Witness и завершается. Ищите в выводе Starting PIE, UEDPIE_0_L_Relay и `Result={Success}`. Используется локальный профиль Saved/PIEQA. Для получения кадров в режиме игры замените в команде из секции test флаг -nullrhi на -dx11 -RenderOffscreen -windowed -ResX=1280 -ResY=720 -SFVScreenshots. Снимки появятся в Saved/Screenshots/WindowsEditor.

Для сборки под Windows закройте редактор и запустите `.\Scripts\UE.bat package`. Скрипт собирает обе цели и запускает RunUAT BuildCookRun для L_Relay. Папку Builds/GameplayEvolution используйте только для результата сборки. Запускайте верхний SignalFromTheVoid.exe в каталоге Windows, сохраняя всё содержимое рядом. Обычная команда game не подготавливает контент.

Для проверки именно упакованной Development-сборки из корня проекта выполните в PowerShell

```powershell
$game = '.\Builds\GameplayEvolution\Windows\SignalFromTheVoid.exe'
$options = '-dx11 -RenderOffscreen -windowed -ResX=1280 -ResY=720 -unattended -nosound -SFVScreenshots -ExecCmds="Automation RunTests SFV.Prototype." -TestExit="Automation Test Queue Empty" -UserDir="' + (Get-Location).Path + '\Saved\EvolutionQA"'
Start-Process -FilePath $game -ArgumentList $options -WindowStyle Hidden -Wait
Select-String -Path .\Saved\EvolutionQA\Saved\Logs\SignalFromTheVoid.log -Pattern 'Test Completed|tests performed'
```

Для прослушивания уберите -nosound. Оценивать слышимость отдельно в обычном игровом окне, автоматические проверки не измеряют качество звука.

## CLion

После первой успешной сборки Editor запустите `.\Scripts\UE.bat clion`. Скрипт ищет clion64.exe в Program Files\JetBrains, генерирует базу и передаёт файл IDE. Для нестандартной установки задайте $env:CLION_EXE полным путём к clion64.exe. Команда `.\Scripts\UE.bat db` только генерирует базу. Режим UBT GenerateClangDatabase записывает compile_commands.json в корень. Для экономии памяти фильтр оставляет исходники Source/SignalFromTheVoid. Заголовки UHT должны быть созданы предыдущей сборкой Editor. База ссылается на файлы .rsp внутри Intermediate. После новой сборки обновите базу. Если UBT сообщает, что не найден clang, добавьте C++ Clang tools for Windows через Visual Studio Installer и повторите. Ошибка этого шага не препятствует работе через build и editor.

Если CLion показывает запрос выбора режима, выберите Open as Project. Если остался старый CMake-проект, сохраните изменения и откройте базу с экрана приветствия через File → Open → compile_commands.json → Open as Project. Используйте toolchain Visual Studio x64. Проверьте переход от ASFVGameMode к AGameModeBase и разрешение SFVGameMode.generated.h. Обновляйте базу после добавления файлов или зависимостей. При нехватке памяти закройте редактор на время первой индексации. Для сборки используйте терминал либо Settings → Tools → External Tools с программой cmd.exe, аргументами `/c Scripts\UE.bat build` и каталогом `$ProjectFileDir$`. При нестандартном пути задайте UE_ROOT также для процесса IDE.

[CLion поддерживает базу команд компиляции](https://www.jetbrains.com/help/clion/compilation-database.html). Этот способ не гарантирует навигацию по Blueprint или полную поддержку макросов UE. До коммерческого применения проверьте [условия CLion](https://www.jetbrains.com/clion/). Бесплатный режим для некоммерческой работы не следует считать разрешением для студии. IDE необязательна для сборки.
