# Передача RTX 5070 · Спуск

Общее основание — `f445a34`. GTX получила историю `origin/feature/production-environment` до `3a46e54`, в том числе диагностику `c18d6c3` и исправления `1b21bed`, замеры мерцания и шесть проб через контроллер. Предварительная проверка merge-tree с `9805580` прошла без конфликта. [Проверка прохода из C++](POST01_CHECK.md) воспроизводит причины упоров на старой оси. Актуальный персонаж Production имеет капсулу R34 × H176, глаза 160, шаг 45, уклон 44,77°, дальность 200, MinCosine 0,97. Контрольные позиции у проёмов — по оси и при смещении на ±20 см. Номинальный проём 120 × 220.

Эксперимент Post01 живёт отдельно на UE 5.9.0. В отдельную копию получены 320 объектов LFS. Для совместной проверки нужны согласованные исходники и импорт под 5.6.1, владелец каждого пакета, список ID и проверка LFS. Карта, модели, коллизии, свет, материалы, визуальные Blueprint и личные журналы RTX остаются за RTX. Условия и способ подключения — в [контрактах](INTERACTION_CONTRACTS.md).

Свежие контрольные точки GTX локальные. До согласованной передачи зафиксируйте фактический SHA доступной версии. Ветка на сервере и старый bundle могут отставать от [журнала GTX](TEAM/GTX1650_STATE.md). Для проверки используйте отдельное дерево на переданном SHA. Приведённые ниже команды для GitHub относятся к моменту после передачи.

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

## Первый пакет

1. Сверить [роли](TEAM.md), [маршрут](CHAPTER_01.md), [размеры](ENVIRONMENT_REQUIREMENTS.md), [контракты](INTERACTION_CONTRACTS.md), [визуальные ориентиры](ART_DIRECTION.md) и [замер](PERFORMANCE.md). Согласовать путь и владельца L_Descent и редактируемых BP. Архивные карты не менять.
2. Сопоставить имеющийся макет с планом в масштабе, включая высоты, двери, витрину, ячейку, рабочее место Нины и петлю возврата. Проверить кадр с высоты глаз, позицию второго пропуска, линию видимости и ширину разъезда. В игровом мире проверить непроходимость заведомо сплошной стены и свободный путь через открытый проём для капсулы 34 × 88 см (радиус и полувысота). Проверка лучом Visibility отдельно от движения капсулы. Передать GTX план, координаты контроля и результаты вместе с журналом.
3. В совместной копии, где уже есть и код, и карта, назначить дочерний BP от SFVProductionMode с `ChapterId = Ch01` в Class Defaults и обычный PlayerStart. Разместить два пробных SFVControl по [примеру](INTERACTION_CONTRACTS.md). Проверить в PIE карты нажатие, удержание и F5/F9. Для карты использовать отдельный каталог сохранений от Lab. При смене карты, главы или набора ID старое поколение Quick блокирует новую запись. Команды core и corepie всегда проверяют Entry, текущий package собирает Entry, L_Relay и L_R17.
4. Для первой двери передать чистый проём, ось петли, сторону и дугу открытия, положение ручек и аварийного выхода, коллизии рамы и створки. Для щитовой — привязки ввода, предохранителя, выключателя, индикаторов, света, связи и аварийного пути. Сверить ID и поведение при отключении с GTX до привязки визуальных BP. На стенде эти правила реализуют ASFVDoor и ASFVPowerPanel.
5. В ответ GTX нужны SHA кода и окружения, пути и владельцы пакетов, доступность LFS и источники, таблица ID, версия UE, логи и кадры контроля, замечания ревью и замер на RTX. RTX ведёт TEAM/RTX5070_STATE.md и TEAM/RTX5070_NEXT.md по шаблону из TEAM.md. Для обратной передачи новых бинарных пакетов отдельно согласовать доступ к объектам LFS. Один Git bundle переносит только их указатели.

## Текст для новой сессии RTX

> Работай как разработчик окружения SIGNAL FROM THE VOID на RTX 5070 с UE 5.6.1. Начни с git status -sb, git lfs status, git fetch origin и git log -3 --oneline origin/feature/production-core. Сохрани макет и кадры. Прочти git show origin/feature/production-core:docs/Production/HANDOFF.md и проверь код отдельно в SFV-Core-Review. Прочти AGENTS.md и docs/Production/TEAM.md, PROJECT_STATE.md, CHAPTER_01.md, ENVIRONMENT_REQUIREMENTS.md и INTERACTION_CONTRACTS.md из переданной версии. Продолжи макет главы в feature/production-environment. Согласуй владение картой и BP до редактирования. Проверь стену, открытый проём, луч Visibility и размеры. Оставь C++, настройки, архивные карты и общие документы их владельцам. Обнови свои TEAM/RTX5070_STATE.md и TEAM/RTX5070_NEXT.md. Каждую готовую часть закрепляй отдельным коммитом и сверяй с GTX по SHA. Передавай источники, результаты, блокеры и следующий шаг. Публикация ветки окружения требует разрешения владельца.
