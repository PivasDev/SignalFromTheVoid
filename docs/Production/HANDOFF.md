# Передача RTX 5070 · Спуск

## Текущая передача · первый маршрут

Карта `/Game/SFV/Production/Chapter01/L_Descent` принадлежит RTX. Масштаб 1 UU = 1 см, проход 120 × 220 см, капсула R34 с полувысотами 88/56 см. Исходные размеры и ID см. в [контракте](CH01_CONTRACT.md). Начать B01–B03 у обоих владельцев сразу по [мастер-плану v2](DEMO_MASTER_PLAN.md). До общей карты GTX работает с отдельным проверочным миром, RTX временно обозначает действия в своей карте. После первой передачи обе ветки продолжают путь до B11.

- **RTX → GTX.** Путь к карте, SHA и список пакетов/LFS, ID и координаты действий, отличия временной двери, доказательства прав, кадры до/после и короткий проход в PIE. Для финальной сверки света приложить нормальный и резервный режимы, FOV, экспозицию, High/LOW в тех же точках.
- **GTX → RTX.** SHA реализации, способ запуска, ID, требуемые события, диапазоны действий и результат проверки. Сверить видимость стекла, свободный путь в обе стороны, ввод и restore в затронутом сценарии.
- **Вместе.** Из корня сверить `git fetch origin`, `git status -sb`, `git lfs status`, `git log -3 --oneline` по обеим веткам и свои STATE/NEXT. Перед общей приёмкой в отдельной копии проверить реестр и лицензии, LFS, UBT и PIE. J01 фиксирует совместимость и первую визуальную приёмку. Графический бюджет подтверждается на актуальном участке и финальном маршруте. Результаты прежнего стенда есть в [LOW_BASELINE](LOW_BASELINE.md) и [квитанции R03](RTX_RECEIPT.md).

### Проверка реестра без слияния

Из корня актуального кода после fetch. Передать SHA нужной пары явно. Для проверки другой версии заменить значения `$core` и `$environment`.

```powershell
$core = git rev-parse HEAD
$environment = git rev-parse origin/feature/production-environment
$engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.6' }
$python = Join-Path $engine 'Engine\Binaries\ThirdParty\Python3\Win64\python.exe'
& $python -I -B .\Scripts\Production\Transfer\TestCheckLedger.py -v
if ($LASTEXITCODE) { throw 'Ledger tests' }
& $python -I -B .\Scripts\Production\Transfer\CheckLedger.py --core $core --environment $environment
if ($LASTEXITCODE) { throw 'Сверить строки у обоих владельцев' }
```

Команда читает коммиты и пробное дерево `git merge-tree --write-tree`, оставляя индекс, ветки и файлы на месте. Сверяются обе формы первого столбца, полные строки и ссылки из итогового манифеста. Для R03 отдельно проверяются `Unreal56/Packages.csv`, принадлежность к `SFV-023`, соответствие путей и неизменность объектов Git в `Unreal56/Content` относительно RTX. `SFV-007` относится к Lab, `SFV-016` к концептам. При удалении записи, разных правках одного ID или нескольких общих базах требуется ручная сверка. Наличие записи само по себе не даёт разрешения на распространение, не заменяет проверку LFS и `Scripts\UE.bat assets` и не закрывает J01.

## Получение кода без пересечения с работой над макетом

Основной канал — GitHub, ветка `feature/production-core` проекта PivasDev/SignalFromTheVoid. Из корня клона RTX выполните команды по порядку. Проверьте, что в истории есть проверенный SHA, и запишите фактическую вершину. Для первой проверки используйте свободный соседний каталог.

```powershell
git status -sb
git lfs status
git fetch origin
git log -3 --oneline origin/feature/production-core
git rev-parse origin/feature/production-core
git worktree add --detach ..\SFV-Core-Review origin/feature/production-core
```

Если GitHub недоступен, владелец передаёт `ProductionCore.bundle` и `ProductionCore.txt` с SHA-256, полными SHA базы, кода и документации, списком путей и результатами. В bundle входит история после `f445a349703e83de3430f3366df2aa2d1c1ce2fc`. На RTX нужна эта база со своими 135 объектами LFS. Для резервного пути положите файлы рядом с каталогом клона и замените шаги от fetch до создания рабочей копии следующим блоком. Сверьте хеш и вершину с карточкой до fetch.

```powershell
Get-FileHash ..\ProductionCore.bundle -Algorithm SHA256
git bundle verify ..\ProductionCore.bundle
git bundle list-heads ..\ProductionCore.bundle
git fetch --no-tags ..\ProductionCore.bundle refs/heads/feature/production-core
git rev-parse FETCH_HEAD
git worktree add --detach ..\SFV-Core-Review FETCH_HEAD
```

В обоих случаях продолжите в проверочной копии. Для копии, полученной через GitHub, при нехватке данных LFS выполните в ней `git lfs pull origin`. UE 5.6.1, Win64 Development. Перед build закройте редактор.

```powershell
Set-Location ..\SFV-Core-Review
git rev-parse HEAD
git lfs fsck
.\Scripts\UE.bat assets
.\Scripts\UE.bat build
.\Scripts\UE.bat coretest
.\Scripts\UE.bat corepie
.\Scripts\UE.bat core
```

Состав coretest определяется переданной версией скрипта. Проверить каждое имя, завершение очереди, Lab в PIE и ручной запуск стенда. [Порядок проверки и журналы](VERIFICATION.md). Работа над макетом продолжается в `feature/production-environment`. Для возврата достаточно закрыть проверочную копию и вернуться в исходный каталог. Дальнейшее объединение проводит GTX после согласования по [правилам команды](TEAM.md).

### Следующее обновление на RTX

В уже созданной проверочной копии с чистым `git status -sb` закройте UE и выполните команды ниже. Сверьте изменения с зависимостями макета. При расхождении истории сохраните обе версии и сообщите GTX их SHA.

```powershell
git fetch origin
git log --oneline HEAD..origin/feature/production-core
git diff --stat HEAD..origin/feature/production-core
git merge --ff-only origin/feature/production-core
git rev-parse HEAD
```

Укажите в записи RTX фактически проверенную пару SHA кода и окружения. Для новых классов на карте нужна согласованная копия с обеими ветками. До этого можно параллельно проверять габариты в ветке окружения и механику в SFV-Core-Review.

## Архив · первая передача до плана Chapter 01

Исторические шаги по созданию карты и BP сохраняются для справки. Для текущей работы использовать [мастер-план](DEMO_MASTER_PLAN.md) и [контракт главы](CH01_CONTRACT.md).

1. Сверить [роли](TEAM.md), [маршрут](CHAPTER_01.md), [размеры](ENVIRONMENT_REQUIREMENTS.md), [контракты](INTERACTION_CONTRACTS.md), [визуальные ориентиры](ART_DIRECTION.md) и [замер](PERFORMANCE.md). Согласовать путь и владельца L_Descent и редактируемых BP. Архивные карты не менять.
2. Сопоставить имеющийся макет с планом в масштабе, включая высоты, двери, витрину, ячейку, рабочее место Нины и петлю возврата. Проверить кадр с высоты глаз, позицию второго пропуска, линию видимости и ширину разъезда. В игровом мире проверить непроходимость заведомо сплошной стены и свободный путь через открытый проём для капсулы 34 × 88 см (радиус и полувысота). Проверка лучом Visibility отдельно от движения капсулы. Передать GTX план, координаты контроля и результаты вместе с журналом.
3. В совместной копии, где уже есть и код, и карта, назначить дочерний BP от SFVProductionMode с `ChapterId = Ch01` в Class Defaults и обычный PlayerStart. Разместить два пробных SFVControl по [примеру](INTERACTION_CONTRACTS.md). Проверить в PIE карты нажатие, удержание и F5/F9. Для карты использовать отдельный каталог сохранений от Lab. При смене карты, главы или набора ID старое поколение Quick блокирует новую запись. Команды core и corepie всегда проверяют Entry, текущий package собирает Entry, L_Relay и L_R17.
4. Для первой двери передать чистый проём, ось петли, сторону и дугу открытия, положение ручек и аварийного выхода, коллизии рамы и створки. Для щитовой — привязки ввода, предохранителя, выключателя, индикаторов, света, связи и аварийного пути. Сверить ID и поведение при отключении с GTX до привязки визуальных BP. На стенде эти правила реализуют ASFVDoor и ASFVPowerPanel.
5. В ответ GTX нужны SHA кода и окружения, пути и владельцы пакетов, доступность LFS и источники, таблица ID, версия UE, логи и кадры контроля, замечания ревью и замер на RTX. RTX ведёт TEAM/RTX5070_STATE.md и TEAM/RTX5070_NEXT.md по [мастер-плану](DEMO_MASTER_PLAN.md). Для обратной передачи новых бинарных пакетов отдельно согласовать доступ к объектам LFS. Один Git bundle переносит только их указатели.

## Текст для новой сессии RTX

> Начни с [RTX5070_NEXT](https://github.com/PivasDev/SignalFromTheVoid/blob/feature/production-environment/docs/Production/TEAM/RTX5070_NEXT.md) в своей рабочей ветке после применения мастер-плана v2. Собери лифт → приёмную → КПП прямо в `L_Descent` на UE 5.6.1. Добавь геометрию, PBR, читаемый свет и реквизит. Покажи кадры до/после и короткий проход из PIE. Дальше веди карту до B11 и оформляй новые зоны, пока GTX подключает механику. При передаче приложи SHA, список пакетов, ID, шаги запуска и открытые вопросы для ревью.
