# Проверки этапа 3 · передача 27.12.2026

Локальные журналы от 26.12 в Saved/ProductionChecks, время UTC+3. Первая сборка оборудования предшествует поздним исправлениям. Последняя проверенная версия в Git — ac16bcd.

| Итерация | Результат | Журнал |
| --- | --- | --- |
| ac16bcd | build успешен, coretest 2/2 и corepie 1/1 на двух исходных щитах | Action1-build.log, Action1-coretest.log, Action1-corepie.log |
| Equipment1, рабочая копия | package завершён с кодом 0. UBT Editor и Game успешны, test 15/15, coretest 3/3 Equipment, Lab и Saves, cook 556/556 | Equipment1-package.log, Saved/CoreTest/20261226-221513-550355/Run.log |
| Equipment1 | corepie 1/1, Lab | Equipment1-corepie.log, Saved/CorePIE/20261226-221812-094939/Run.log |
| Equipment1 | coreqa не зачтён, цепочка остановилась перед corecontinue | Equipment1-coreqa.log, Saved/CoreQA/20261226-221902-708247/Run.log |

В coreqa процесс вернул 0 и все три случая имеют Success, но файл обрывается на EndEvents для Saves. Отсутствует Automation Test Queue Empty 3 tests performed. Валидатор вернул 1 с Missing or failed: []. Quick A (2882 байта) и кадры остались в каталоге прогона. Просмотрены LabOverload, LabPower, LabDoor. Маркер Verified.txt вручную не создавать. Возможная причина — завершение процесса до сброса буфера. В исходниках UE подтверждён параметр -forcelogflush, добавлен в скрипт для видимых тестов вместе с диагностикой количества результатов и очереди. Эффект ещё не проверен.

После поздних правок нет результатов build, game, package, coretest, corepie, coreqa, corecontinue и corebench. Текущий exe в Builds/Production/Windows относится к Equipment1. Повторить по [GTX1650_NEXT](TEAM/GTX1650_NEXT.md). В coreqa теперь требуется шесть PNG — LabEntry, LabOverload, LabPower, LabDoor, LabExit, LabRestored. Для сравнения использовать маршрут этапа 2 ниже. Предыдущий подтверждённый Quick из Saved/CoreQA/20261226-213433-894843 нужен для проверки миграции. Ручные данные игрока не трогать.

## Архив проверок этапа 2 · старые количества тестов и состав стенда

# Воспроизведение · независимый фундамент

Работать из корня с SignalFromTheVoid.uproject. Нужны Git LFS, UE 5.6.1, Windows, инструменты C++ и SDK. Пример CLion/CMake не участвует. Запуски используют штатные средства UE и поставляемый с движком Python. Перед сборкой закрыть редактор и завершить игру. Старые руководства и логи описывают старый каталог упаковки.

## Результат на GTX 1650 · 26.12.2026

Код `b6b5c13`, UE 5.6.1, Win64 Development. Каталоги ниже указаны относительно `Saved/` на GTX. Все времена в именах запусков местные (UTC+3). Журналы и кадры хранятся локально. В `ProductionChecks/package3.log` видна компиляция SFVProductionHUD.cpp для обеих целей. Запуск `package` включает обязательные assets, build, test, coretest и game. Отдельные запуски этих пяти команд не понадобились.

| Проверка | Результат | Подтверждение |
| --- | --- | --- |
| assets, build, game | 117/117, 0 ошибок. UBT Editor и Game — Succeeded | `ProductionChecks/package3.log` |
| coretest | 2/2, Lab и Saves, NullRHI | `CoreTest/20261226-213157-367219/Run.log` |
| corepie | 1/1, Lab, создан UEDPIE_0_Entry | `CorePIE/20261226-213529-966971/Run.log` |
| package | 556/556 cook, 0 ошибок и 0 предупреждений cook, UAT ExitCode=0, создан Play-Production.bat | `ProductionChecks/package3.log` |
| coreqa | 2/2, Lab и Saves. Verified.txt, Quick A, кадры LabEntry и LabRestored | `CoreQA/20261226-213433-894843/Run.log` |
| corecontinue | 1/1, Lab в новом процессе с -SFVContinue. Копия Quick побайтово совпала с coreqa, 2596 байт | `CoreContinue/20261226-213514-401785/Run.log` |
| corebench | 1/1, Benchmark.Lab, три профиля из трёх. [Время кадра](PROJECT_STATE.md#замер-стенда) | `CoreBench/20261226-213622-668917/Run.log` и GPU.csv |
| test | 15/15 SFV.Prototype в сборке Editor, включая Witness и WorldTravel | `ProductionChecks/package3.log` |
| qa | 15/15 SFV.Prototype в Windows-пакете cf379e9 | `FoundationQA/20261226-181142-070320/Run.log`, `ProductionChecks/package2.log` |
| pie, nav | По 1/1 на 0b3dac0. Witness в UEDPIE_0_L_Relay, Navigation с SFV_NAV completed round trip | `ProductionChecks/game1.log`, `PIEQA/Saved/Logs/SignalFromTheVoid.log`, `NavQA/Saved/Logs/SignalFromTheVoid.log` |
| SFV.R17.Smoke | 1/1 на L_R17 из итогового Windows-пакета. Найден смотритель, проверены пломба и ИК, получены пять кадров | `ProductionChecks/R17-20261226-214137/Run.log` |

В строках qa, pie и nav использованы ранее успешные журналы. Состав и число тестов повторно сверены с VerifyAutomation.py. В исходниках после 0b3dac0 менялись только производственные сохранения, стенд, его тесты и HUD. После cf379e9 изменилось только расположение элементов производственного HUD. Архивные сценарии используют собственные классы.

Smoke запускается отдельно от SFV.Prototype. В архивном DX11-журнале от 25.12 и в итоговом Smoke есть предупреждение об отсутствующем владельце зацикленного SW_Station. Во время итогового теста XAudio2 записал предупреждение 0x88880001 при смене устройства вывода. Обе смены завершились successful Swap, поток перезапустился. Непрерывность звука на слух не проверялась.

При просмотре кадров 1280×720 в cf379e9 подсказка частично перекрывала опущенную рукоять. На итоговом LabEntry рукоять видна целиком. На LabRestored видны оба поднятых рычага, сообщение о восстановлении и подсказка обратного действия. В corecontinue тест проверяет оба факта, оба положения, возврат игрока после смещения и фокус на правом щите. Ручная оценка управления, звука и других разрешений остаётся открытой.

## Команды

Каждая строка таблицы — аргумент `.\Scripts\UE.bat`. При ошибке сначала изучить лог. Зелёный код процесса UE сам по себе не считается прохождением. VerifyAutomation.py разбирает имена, итог каждого теста и количество завершений.

| Команда | Назначение | След проверки |
| --- | --- | --- |
| assets | Внутренняя проверка валидатора и всех пакетов Content по манифесту, LFS и реестру источников | Числа пакетов на диске и в манифесте должны совпасть, ошибок 0 |
| build / game | UBT для Editor и Game Win64 Development | Успешный выход. Команда game не запускает окно |
| core | Интерактивное окно Editor в режиме игры, DX11, 1280×720 | Временный стенд, две рукояти. Игровые данные отдельно от QA |
| coretest | Два теста новой игры с NullRHI | `Saved/CoreTest/<запуск>/Run.log`, Lab и Saves |
| corepie | Редактор создаёт копию Entry, локальное переопределение режима только для процесса | `Saved/CorePIE/<запуск>/Run.log`, SFV.Production.Lab и `UEDPIE_*_Entry` |
| test / pie / nav | Архивная регрессия, Witness в PIE и проверка движения по NavMesh | Saved/Logs, Saved/PIEQA и Saved/NavQA. Тест навигации требует завершения пути в обе стороны |
| package | assets → build → test → coretest → game → RunUAT BuildCookRun → создание запускающего BAT | Builds/Production/Windows. Упаковка остаётся общей с архивными картами. Для новой игры запускать Play-Production.bat |
| coreqa | Готовая Windows-игра в отдельном окне с DX11. Создаёт Quick в уникальном каталоге | `Saved/CoreQA/<запуск>/Run.log`, снимки LabEntry и LabRestored, контрольная точка и Verified.txt |
| corecontinue | Копия точки последнего успешного coreqa в отдельный каталог. Запуск нового процесса, перемещение от исходной позиции, F9 | `Saved/CoreContinue/<запуск>/Run.log`. Проверить оба факта, положения рукоятей, позицию и фокус взгляда |
| qa | Архивный SFV.Prototype.* в том же пакете, со звуком и внеэкранным рендером | `Saved/FoundationQA/<запуск>/Run.log` |
| corebench | Сравнение профилей нового стенда в пакете. Требуется доступная nvidia-smi | `Saved/CoreBench/<запуск>/Run.log` и GPU.csv. [Методика](PERFORMANCE.md) |
| profiles | Отдельное историческое сравнение профилей старой комнаты | Saved/FoundationBench. Не объединять с новым маршрутом |

Для отдельной проверки Р-17 после упаковки используйте PowerShell из корня. В новом каталоге `$run` сверить `SFVGameMode`, мир L_R17, единственный `Test Completed. Result={Success}` с путём `SFV.R17.Smoke` и завершение очереди с одним тестом.

```powershell
$run = Join-Path $PWD ("Saved\ProductionChecks\R17-" + (Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory -Path $run -ErrorAction Stop
$game = Resolve-Path .\Builds\Production\Windows\SignalFromTheVoid.exe
$options = '/Game/SFV/Maps/L_R17 -dx11 -windowed -ResX=1280 -ResY=720 -RenderOffscreen -nosplash -unattended -nop4 -UserDir="{0}" -abslog="{0}\Run.log" -ExecCmds="Automation RunTests SFV.R17.Smoke" -TestExit="Automation Test Queue Empty"' -f $run
$result = Start-Process -FilePath $game.Path -WorkingDirectory (Split-Path $game.Path) -ArgumentList $options -WindowStyle Hidden -Wait -PassThru
$result.ExitCode
```

Путь для запуска новой игры внутри UE — `/Engine/Maps/Entry?game=/Script/SignalFromTheVoid.SFVLabMode`. Один и тот же пустой пакет используется в архивном тесте переходов с другим режимом. Имена карт и координаты лаборатории не участвуют в игровых правилах. Глобальный режим, EditorStartupMap и GameDefaultMap оставлены ради старых команд. Техническую сцену и движок сохранять через редактор не нужно.

## Контроль глазами и руками

1. Сначала убедиться, что виден стенд и подсказка левого щита. Походить WASD, попробовать диагональ, обход щитов и углы. Сравнить высоту глаз при удержании левого Alt, тихий ход на левом Ctrl и расход сил при беге на левом Shift. Следить за полом и стенами. P ставит паузу, повторное P продолжает сеанс.
2. Навести на правый рычаг раньше времени. Он показывает условие. Отойти от левого дальше двух метров и нажать E. Вернуться, снять блокировку нажатием E. Повтор не возвращает блокировку.
3. На правом щите отпустить E до завершения удержания. Повторить с отведением взгляда. Рычаг остаётся на месте. Затем удерживать E не менее 0,65 с до срабатывания. Переключение обратимо.
4. Стоя на полу, нажать F5. Опустить рычаг, отвернуться и отойти. Нажать F9. Проверить положение, направление, оба щита, отсутствие диагностического режима F5. Выйти, запустить тем же способом, нажать F9. Ручная запись хранится в %LOCALAPPDATA%/SignalFromTheVoid/Production/Saved/SaveGames. Ручные запуски core и Play-Production.bat используют один каталог.
5. Для проверки порчи использовать только тест Saves с временным GUID. Он проверяет пустой и повторный ID, отказ на приседании, чужую схему, повреждение байтов, большой и обрезанный файл, занятую позицию и защиту единственной доступной копии. Не изменять файлы игрока. Блокировка записи при неизвестном формате намеренная. Миграция и восстановление такого слота через меню ещё не сделаны.

Автоматизация подаёт ввод в контроллер игры, не нажимает системные клавиши. Измерение времени кадра и успешный тест не заменяют оценку удобства человеком, проверку звука, прохождение первой главы и проверку на RTX.
