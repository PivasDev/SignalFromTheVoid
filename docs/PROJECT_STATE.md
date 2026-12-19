# Состояние на 20 декабря 2026 года

## GAME FOUNDATION

Исходная точка main — 6247191. Рабочая ветка feature/game-foundation. Текущий статус и проверки по каждому коммиту в [журнале](CHECKPOINT.md), API и ограничения в [руководстве](FOUNDATION.md), [передача следующей сессии](NEXT_SESSION_PROMPT.md). Всё ниже описывает демоверсию до выделения общих систем.

## GAMEPLAY EVOLUTION · «Контрольная пломба»

В Windows Development на L_Relay реализована связка 05, 06 и 09. [Управление](../README.md) · [Маршрут и финал](GAME_DESIGN.md) · [Оценка 11 механик](GAMEPLAY_EVOLUTION.md) · [Архитектура](ARCHITECTURE.md).

**Запуск новой версии** — `C:\Users\befor\CLionProjects\untitled\Builds\GameplayEvolution\Windows\SignalFromTheVoid.exe`. Для проверки прежнего варианта открыть `Builds\Prototype\Windows\SignalFromTheVoid.exe`. Хранить вместе с папками этого же выпуска. Карта, бинарные ассеты, настройки движка и плагины прежние. Пульт добавляется при запуске. Упаковка направлена в отдельный каталог. Для перехода на старую версию достаточно открыть её exe, ничего удалять не нужно.

| Запуск из корня | Фактический результат и локальный журнал в Saved/Logs |
| --- | --- |
| `.\Scripts\UE.bat build` | Editor Win64 Development успешно. EvoEditor.log |
| `.\Scripts\UE.bat test` | Итоговый прогон без рендера и звука. Controls, Session и Witness успешны, 3/3. EvoHeadless.log |
| `.\Scripts\UE.bat pie` | PIE, копия UEDPIE_0_L_Relay, без рендера, Witness успешен. EvoPIE.log. На первой попытке тест ошибся при поиске мира. После перехода на AutomationCommon::GetAnyGameWorld повтор прошёл |
| `.\Scripts\UE.bat package` | Editor и Game успешны, cook 470 пакетов, 0 ошибок, 0 предупреждений, BUILD SUCCESSFUL. EvoPackage.log |
| Упакованная игра, -dx11 -RenderOffscreen -ResX=1280 -ResY=720 -SFVScreenshots, звук включён | Три теста SFV.Prototype. успешны. Код 0. В EvolutionWin.log есть запуск 13 импульсов SoundWaveProcedural. Прослушивание человеком не проводилось |
| `.\Scripts\UE.bat db` | База команд CLion обновлена для 12 единиц компиляции. EvoDB.log |

В Saved/EvolutionQA/Saved/Screenshots/Windows сохранены кадры WitnessSeal, WitnessArchive, WitnessReturn, WitnessMismatch, WitnessSearch и WitnessEnd. При первом осмотре пульт засвечивался. После добавления ближнего режима фонаря в повторных ракурсах различимы обе половины пломбы и ключ ритма.

На GTX 1650 с DX11, 1280×720, -RenderOffscreen, -nosound, t.MaxFPS 60 повторён один короткий маршрут Controls с одинаковыми командами. В интервале от Test Started до Test Completed у прежней сборки 151 кадр за 3,301 с (45,7 кадра/с), у новой 155 за 3,326 с (46,6 кадра/с). Источники — RoutePrototype.log и RouteGameplayEvolution.log. В новой сборке для фрагмента Witness измерены 551 полный кадр CSV, строки данных 400–950. Среднее FrameTime 21,49 мс, 95-й процентиль 30,37 мс. Локальный файл Saved/RouteGameplayEvolution/Saved/Profiling/CSV/Profile(20261220_012915).csv. Игра завершилась по окончании тестов раньше окончания запрошенного захвата CSV, последний неполный фрагмент исключён. Это разовая проверка, она не подтверждает стабильность FPS в игровом окне или прирост производительности.

**Ограничения.** Witness переставляет игрока между точками и проверяет ввод через контроллер UE. Полное ручное прохождение, удобство подсказок, аудиобаланс, длинный замер в окне и RTX 5070 ещё не проверены. В логе PIE перед инициализацией редактора остаются пять прежних строк LogAutomationTest «Condition failed» без имён кейсов. Сам тест Witness после запуска PIE имеет Result={Success}. Поиск оператора ограничен таймером. NPC, диалоги, сохранения и открытие решётки отложены.

**Git.** Локальная ветка feature/gameplay-evolution. До начала работы не было коммитов и ссылки main, поэтому создана новая ветка из текущего состояния. Исходные файлы пока untracked. Коммитов и публикации нет. Перед первым коммитом проверить локальные ключи в конфигурации, настроить хранение секретов и получить ревью участника команды. Автоматический просмотр кода не заменяет это ревью.

## Архив на 19 декабря 2026 года

**OPERATION 003.** Первый игровой прототип. Цели Editor и Game собраны на UE 5.6.1 для Win64 Development. Стартовая карта L_Relay. Управление и проверка описаны в [руководстве](BUILD_GUIDE.md).

## Проверки игрового прототипа

На карте есть два помещения и коридор. WASD управляет персонажем, мышь вращает камеру, F переключает фонарь. Свет включён на старте, заряд пока не расходуется. Решётка в конце коридора неподвижна.

Тест SFV.Prototype.Controls прошёл в игровом мире UE. Проверены появление на полу, обзор от первого лица, движение вперёд и в стороны, назад по диагонали, скорость, переключение света при удержании и повторном нажатии, направление луча и проходимость маршрута капсулой до дальней стены. После коррекции двойного масштабирования осей тестовые смещения мыши 30 и −20 дали поворот 3,6° и наклон 2,4°. В первом тесте с рендером получены кадры с фонарём и без него на GTX 1650, DX11. Для теней фонаря выбран уровень sg.ShadowQuality=1.

## Локальная сборка для теста

Команда `.\Scripts\UE.bat package` завершилась с BUILD SUCCESSFUL. Cook прошёл без ошибок и предупреждений. Запущен `Builds\Prototype\Windows\SignalFromTheVoid.exe` в режиме Development с DirectX 11 и рендером вне экрана. Загружены L_Relay и SFVGameMode. SFV.Prototype.Controls завершился с Result={Success}, код выхода 0. Кадры RelayOn.png и RelayOff.png проверены. Звук и ручной ввод в этом запуске не проверяли.

Локальные результаты хранятся в Saved/Logs/PrototypePackage.log, Saved/Logs/PackagedControls.log и Saved/PackagedQA/Saved/Screenshots/Windows. Эти папки и Builds исключены из Git. База команд CLion обновлена для пяти исходников.

## Визуальная доработка L_Relay

Обновлены материалы, освещение, вывески и оборудование. M_Weathered использует проекцию в мировых координатах. Текстуры C содержат линейный цвет, NR хранят наклон нормали в RG и шероховатость в B. Объёмный туман рассчитан на короткие дистанции в помещении. При просадках на GTX 1650 можно проверить в консоли sg.ReflectionQuality 0 и r.ScreenPercentage 85, затем sg.ShadowQuality 0 (отключит туман и тени). Цель 30 FPS требует отдельного замера.

Windows Development повторно упакована и прошла SFV.Prototype.Controls с рендером D3D11. Новые снимки на этой машине в Saved/LightingQA/Saved/Screenshots/Windows. Предыдущий прототип и исходники до доработки находятся в Saved/BeforeLighting. Эти локальные копии не входят в Git.

## Рабочее место

| Проверка | Результат |
| --- | --- |
| Исходная папка | Локальный пример CLion untitled, без Git и UE. CMakeLists.txt, main.cpp, .idea и cmake-build-debug сохранены и игнорируются |
| ОС и оборудование | Windows 11 Home, Ryzen 5 4600H, GTX 1650 и встроенная Radeon, около 15,4 ГиБ доступной системе физической памяти. После освобождения места на C доступно около 132 ГиБ до установки UE |
| Git | 2.56.1.windows.1, LFS 3.8.1. Ветка feature/first-playable. Нет коммита, удалённого сервера или резервной копии |
| IDE | CLion 2026.3.0.2, встроенный CMake. IDE распознала базу команд. Завершение индексации не подтверждено |
| Visual Studio | vswhere обнаружил Build Tools 2022 17.14.37906.3 и MSBuild. Установлен MSVC v143 14.38.33130. Проверены cl 19.38.33145, компоновка и запуск C++20 с GetSystemInfo |
| SDK | Windows SDK 10.0.22621.0, x64 rc.exe и kernel32.lib проверены. Системный dotnet без SDK. UBT использовал комплектный .NET 8.0.300. Установлен .NET Framework 4.8 SDK для SwarmInterface |
| Движок | Установлен Epic Games Launcher. UE 5.6.1, CL 44394996. Запуск проверен через UnrealEditor.exe. Launcher подтвердил завершение установки UE 5.6.1 |

Созданы дескриптор, цели Editor и Game, модуль Runtime, класс режима игры, настройки Windows и каталоги контента. Scripts/UE.bat ищет движок через UE_ROOT, реестр и стандартный путь. Команды build и game вызывают UBT для Win64 Development. Команда clion генерирует базу команд и передаёт её IDE.

## Архив OPERATION 002 до создания карты

| Проверка | Результат |
| --- | --- |
| Scripts/UE.bat build | После установки NetFxSDK успешно, 8/8, 215,05 с. Binaries/Win64/UnrealEditor-SignalFromTheVoid.dll |
| Scripts/UE.bat game | Успешно, 11/11, 118,35 с. Binaries/Win64/SignalFromTheVoid.exe. Не упаковано |
| Scripts/UE.bat db | UBT создал compile_commands.json для SignalFromTheVoid.cpp. clang-cl 19.1.5 проверил синтаксис с параметрами UBT без записи объектного файла |
| Scripts/UE.bat editor | GTX 1650, D3D11, /Engine/Maps/Entry. Время запуска редактора по журналу 69,889 с |

Локальные журналы Saved/Logs/FirstEditorBuild.log, FirstGameBuild.log и SignalFromTheVoid.log исключены из Git. В журнале перед инициализацией Engine зарегистрированы пять LogAutomationTest: Error: Condition failed без идентификатора теста. Причина не установлена. UBT также предупредил об отсутствии Visual Studio SDK для интеграции с IDE Visual Studio.

Остаётся проверить индексацию CLion, PIE и производительность на длинном маршруте. Результаты автоматических тестов относятся к запуску в режиме игры.
