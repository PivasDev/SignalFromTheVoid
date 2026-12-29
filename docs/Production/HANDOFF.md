# Передача RTX 5070 · Спуск

## Этап A · граница приёмки

[Мастер-план](DEMO_MASTER_PLAN.md) задаёт порядок G/R/J. Сначала сверить обе вершины через `git fetch origin`, `git status -sb`, `git lfs status`, `git log -3 --oneline origin/feature/production-core` и `git log -3 --oneline origin/feature/production-environment`. Для проверки взять чистый срез на зафиксированном SHA. Сверить [журнал GTX](TEAM/GTX1650_STATE.md) и личный журнал RTX в ветке окружения.

- **R02 VERIFIED.** [Проверка RTX на 18cfec4](https://github.com/PivasDev/SignalFromTheVoid/blob/18cfec49eb41c5671b4caece82aa521453398ab9/docs/Production/Environment/Compatibility/R02-retest.md) подтвердила код `c1a8149c37e399a605a82e8c0437f82624ce9ca8`. На этой паре штатный `coretest` прошёл трижды 6/6, PIE 3/3, DX11 окно и offscreen 6/6, новый процесс F9 1/1, архив 15/15. Временный импорт 20 мешей вернул тот же SHA-256, что и у GTX. Проверка очень короткого ввода и возврата с нажатой E идёт отдельно.
- **R03 VERIFIED на стенде.** [Поставка `7995489` и приёмка GTX](RTX_RECEIPT.md) подтвердили 74 пакета UE 5.6.1, Game, PIE и DX11. На GTX получено по 793 успешные проверки и три отрезка ходьбы в каждом процессе. Реальный присед в движении и действие E у стекла требуют отдельной проверки персонажем Production. Пакеты лабораторий 5.9 не переносить в проект.
- **R04 на RTX.** Воспроизвести кадры 1–2 из §5 и непрерывный проход с разворотом и взаимодействием. Приложить координаты, поворот камеры, FOV и экспозицию, High 2560×1440 при 100% и LOW из тех же точек, рабочий и резервный свет. Приложить профиль, версии, фактическое разрешение, статистику кадра, GPU и текстур. Сохранить сравнения до и после правок геометрии, PBR, отражений, свечения, объёмного света и цвета. При пикселизации проверить одну причину за раз. В FarPortal дополнительно нужна фиксированная камера. В Trays проверить, различимы ли стекло, ручка и пломба без подсказки на LOW.
- **J01 BLOCKED.** Владелец подтвердил [контракт](CH01_CONTRACT.md) на `/Game/SFV/Production/Chapter01/L_Descent`, единственный редактор RTX. Масштаб 1 UU = 1 см, проход 120 × 220 см, капсула R34 с полувысотами 88/56 см. RTX сверяет эти условия. Нужны R04 с независимым ревью и оценкой человека, контроль [LOW](LOW_BASELINE.md) в активном окне. До решения оставляем раздельные стенды. G05 и R06 ждут J01.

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

Исторические шаги по созданию карты и BP сохраняются для справки. Текущую очередь определяют этап A и [контракт главы](CH01_CONTRACT.md).

1. Сверить [роли](TEAM.md), [маршрут](CHAPTER_01.md), [размеры](ENVIRONMENT_REQUIREMENTS.md), [контракты](INTERACTION_CONTRACTS.md), [визуальные ориентиры](ART_DIRECTION.md) и [замер](PERFORMANCE.md). Согласовать путь и владельца L_Descent и редактируемых BP. Архивные карты не менять.
2. Сопоставить имеющийся макет с планом в масштабе, включая высоты, двери, витрину, ячейку, рабочее место Нины и петлю возврата. Проверить кадр с высоты глаз, позицию второго пропуска, линию видимости и ширину разъезда. В игровом мире проверить непроходимость заведомо сплошной стены и свободный путь через открытый проём для капсулы 34 × 88 см (радиус и полувысота). Проверка лучом Visibility отдельно от движения капсулы. Передать GTX план, координаты контроля и результаты вместе с журналом.
3. В совместной копии, где уже есть и код, и карта, назначить дочерний BP от SFVProductionMode с `ChapterId = Ch01` в Class Defaults и обычный PlayerStart. Разместить два пробных SFVControl по [примеру](INTERACTION_CONTRACTS.md). Проверить в PIE карты нажатие, удержание и F5/F9. Для карты использовать отдельный каталог сохранений от Lab. При смене карты, главы или набора ID старое поколение Quick блокирует новую запись. Команды core и corepie всегда проверяют Entry, текущий package собирает Entry, L_Relay и L_R17.
4. Для первой двери передать чистый проём, ось петли, сторону и дугу открытия, положение ручек и аварийного выхода, коллизии рамы и створки. Для щитовой — привязки ввода, предохранителя, выключателя, индикаторов, света, связи и аварийного пути. Сверить ID и поведение при отключении с GTX до привязки визуальных BP. На стенде эти правила реализуют ASFVDoor и ASFVPowerPanel.
5. В ответ GTX нужны SHA кода и окружения, пути и владельцы пакетов, доступность LFS и источники, таблица ID, версия UE, логи и кадры контроля, замечания ревью и замер на RTX. RTX ведёт TEAM/RTX5070_STATE.md и TEAM/RTX5070_NEXT.md по шаблону из TEAM.md. Для обратной передачи новых бинарных пакетов отдельно согласовать доступ к объектам LFS. Один Git bundle переносит только их указатели.

## Текст для новой сессии RTX

> RTX 5070, R04, UE 5.6.1. Сверь рабочее дерево и обе вершины через git fetch origin. Прочти AGENTS.md, актуальный мастер-план, личные STATE/NEXT, CH01_CONTRACT.md и RTX_RECEIPT.md из feature/production-core. Поставку R03 на GTX получили. В feature/production-environment продолжи эталон КПП, зафиксируй одинаковые камеры и экспозицию, два режима света, кадры High/LOW и непрерывный проход. Сверь FarPortal, стекло и ручку. Подтверди размеры и владение L_Descent. Не создавай общую карту до J01. Для R02 перепроверь P1 после получения исправления GTX. Обнови журнал RTX с парой SHA, командами, результатами и ограничениями. Публикация ветки окружения требует разрешения её владельца.
