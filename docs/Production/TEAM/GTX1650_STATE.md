# GTX 1650 · журнал производства · 26.12.2026

**Рабочее место** — Windows, UE 5.6.1, MSVC 14.38, Windows SDK 10.0.22621, GTX 1650 4 ГБ, RAM 16 ГБ. Техническая ветка feature/production-core. Общая сводка и порядок отката в [PROJECT_STATE](../PROJECT_STATE.md), дальнейший запуск в [GTX1650_NEXT](GTX1650_NEXT.md).

## Что изменено

| Группа | Создано или обновлено | Решение |
| --- | --- | --- |
| Контроль исходников | Тег archive/r17-52ff72a локальный. main обновлена ff-only с 6247191 до f445a34. После fetch origin/main совпадает с базой | Перед первой сборкой проверены две версии LFS, 135 объектов на новой базе. Личные изменения в Config/DefaultEngine.ini и Config/DefaultInput.ini сохранены вне индекса и побайтно в .git/sfv-local/r17-52ff72a |
| Предпроизводство | docs/Production, README, docs/ASSET_LICENSES, пустые каталоги Content/SFV/Production/Shared и Chapter01 | Общие документы ведёт GTX. Маршрут и новые сцены предложены для проверки на макете |
| Код | В Private/Production пары SFVProductionMode, Player/SFVExplorer, Player/SFVOperator, Interaction/SFVControl, Save/SFVRunSave, Lab/SFVLabMode и UI/SFVProductionHUD | Временная геометрия только у Lab. Состояние мира отделено от фактов GameInstance. Управление через Enhanced Input. Канал Visibility и реестр точек используются повторно. Свои слот, версия, CRC, проверка опоры и поколений |
| Проверка | Tests/SFVLabTest.cpp, SFVLabRouteTest.cpp и SFVRunSaveTest.cpp под Production. Обновлены SignalFromTheVoid.Build.cs, Scripts/UE.bat и Scripts/VerifyAutomation.py | Счётчики RenderCore и RHI только Development. Изолированные каталоги QA. Ручной запуск через core или Play-Production.bat имеет свой постоянный каталог. Команды и признаки успеха в [VERIFICATION](../VERIFICATION.md) |

Системные настройки не менялись. Имя автора локальных контрольных точек SFV Production GTX1650 задавалось только для отдельных процессов Git. Персональная конфигурация Git не изменена. Параллельные локальные изменения AGENTS.md, .agents и .codex не относятся к техническим коммитам. Не индексировать их или INI по инерции.

## Проверки и исправления

- На исходном игровом коде Editor и test 15/15, Saved/ProductionChecks/baseline.log. Аудит 4208451. Предпроизводство 2469d41. Ссылки проверены локально.
- До 0b3dac0 исправлены конфликт с AActor::Owner и ошибка переименования в SFVOperator. Прошли build, coretest 2/2 и corepie 1/1, Saved/ProductionChecks/editor3.log. На 0b3dac0 Game и Editor собраны, архивные pie и nav по 1/1 в Saved/ProductionChecks/game1.log.
- При техническом ревью обнаружена перезапись доступной точки, если более свежую перекрыло препятствие. В e006321 исправлены выбор поколения и выделение памяти при слишком большом файле. Проверки добавлены в Saves, контроль видимости, камеры и переноса позиции в Lab. Saved/ProductionChecks/check2.log подтверждает build, coretest и corepie. Первый пакет и загрузка в новом процессе прошли, Saved/ProductionChecks/package1.log. Визуальная проверка выявила шахматную сетку на щитах.
- В cf379e9 стенд использует общие экземпляры BasicShapeMaterial, а подсказки сдвинуты от рукоятей. Вне этой сцены графические параметры не менялись. Измерения относятся только к лаборатории.
- При продолжении с cf379e9 сверены ProductionChecks/package2.log и журналы UE. Для изменившегося стенда закрыта пропущенная проверка corepie (20261226-212834-449978). В LabEntry обнаружено оставшееся перекрытие нижнего края рукояти. В b6b5c13 сдвинуты подсказка, полоса удержания и строка субтитров. На итоговых LabEntry и LabRestored положение проверено в 1280×720.
- Этап 2 на GTX закрыт локально. Код b6b5c13 проверен через package со встроенными build, test, coretest и game, затем coreqa, corecontinue, corepie и corebench. [Точная матрица проверок](../VERIFICATION.md) включает архивные qa, pie и nav из предыдущих запусков. [Замер](../PROJECT_STATE.md#замер-стенда) зафиксировал семь кадров дольше 50 мс на Balanced, причина открыта.
- На итоговом Windows-пакете дополнительно прошёл SFV.R17.Smoke 1/1. Предупреждения по SW_Station и смене аудиоустройства зафиксированы в VERIFICATION.
- При статической сверке контрактов уточнены обязательный ChapterId наследника режима, одна штатная Point на SFVControl, коллизия стекла и изоляция Quick. По решению владельца о параллельной работе выбран обмен через origin/feature/production-core. Резерв — локальный Git bundle относительно f445a34 и карточка с SHA. Для сверки использовать [порядок команды](../TEAM.md).

## Зависимости

По сообщению владельца работа на RTX приостановлена. Её личные документы и модель не получены через Git. Подготовлена [передача](../HANDOFF.md) с проверкой контрольной стены и открытого проёма. Нужны SHA окружения с LFS, подтверждение версии UE, владельцы пакетов, независимое ревью и замер на RTX. Отсутствие среды RTX не мешает проверкам на стенде GTX.
