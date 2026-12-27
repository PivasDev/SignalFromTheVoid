# «Спуск» · получение окружения на GTX · 27.12.2026

| Сторона | Проверенная версия | Область |
| --- | --- | --- |
| GTX | [7fa6eeb8b7dac707bca8a490ccc744fd53e2c255](https://github.com/PivasDev/SignalFromTheVoid/tree/7fa6eeb8b7dac707bca8a490ccc744fd53e2c255) | Код G02, проект UE 5.6.1 |
| RTX | [6166d912ac39df59a45e3d3bbc8646a0bf0c0ede](https://github.com/PivasDev/SignalFromTheVoid/tree/6166d912ac39df59a45e3d3bbc8646a0bf0c0ede) | Исходники Post01, Transit и Arrival, включая обновление 72c8869. Контрольные сцены UE 5.9.0 |

Обновлено только отдельное дерево `SFV-Environment-Review` с отсоединённой вершиной. У окружения в диапазоне `3a46e54..6166d91` пути Source, Config и Content без изменений. У обеих веток один и тот же файл плана v1.1. Пакеты Unreal59 не открывались в командном движке. Ни общая карта, ни ветка RTX не изменены.

## Повторная сверка

В отдельной копии на SHA RTX после `git fetch origin` выполнить следующие команды.

```powershell
git lfs pull origin
git lfs fsck
git lfs ls-files | Measure-Object
git lfs ls-files | Select-String '^[a-f0-9]+ - ' | Measure-Object
python -I -B Scripts/Production/Arrival/CheckDelivery.py --core 7fa6eeb8b7dac707bca8a490ccc744fd53e2c255
git status -sb
```

- **Получение подтверждено.** LFS fsck OK, 939 объектов на диске, 0 указателей вместо файлов, рабочая копия чистая. В Transit 66 модулей, 123 FBX, SHA-256 всех 319 файлов совпали с [Manifest.json](https://github.com/PivasDev/SignalFromTheVoid/blob/6166d912ac39df59a45e3d3bbc8646a0bf0c0ede/ArtSource/Production/Transit/Manifest.json).
- **Поставка Arrival проверена.** Совпали 148 файлов, 348 пакетов с зависимостями и 4 исходных файла взаимодействий G02. На 339 экземплярах проверены 10 соединений и 4 фиксированные точки. Проверка читает уже записанные кадры и результаты RTX. Журналы на GTX в `SFV-Core-Review/Saved/ProductionChecks/G03-Arrival-6166d91.log` и `G03-Transit-6166d91.log`.
- **Пробное дерево.** `git merge-tree --write-tree 7fa6eeb 6166d91` вернуло `281332378853321ea4217f811f4beadd089f7ea1`. В его `docs/ASSET_LICENSES.md` одна запись на каждый номер SFV-001…022, включая SFV-007 за Lab и SFV-016 за концептами. Это проверка сохранности строк. Фактические права и перечень для R05 проверяет владелец окружения.
- **Исходник КПП.** В выгрузке КПП исходные FBX получены заново из Blender. У `ArtSource/Production/Checkpoint/Post01.blend` SHA-256 `23ca4064725623c7de1b3d4fa2f985ecfaadf222aeecb3adaff2c676d21af748`. В Blender 5.3.1 без UI и автозапуска скриптов выгружены копии с UCX, без записи в исходную библиотеку. Четыре FBX проверены по pivot, единичному масштабу, числу треугольников, UV0/UV1 и порядку материалов относительно Post01.json. Итог в `SFV-Core-QA/Saved/GtxTransfer/source-01/Blender.log`.

| Объект | Треугольники | UCX | Положение в системе UE, см |
| --- | ---: | ---: | --- |
| SM_Fabric | 3984 | 28 | 1100 / 0 / −14 |
| SM_Returns | 5064 | 21 | 1226 / −163 / −12 |
| SM_Portals | 9964 | 14 | 1100 / 0 / 0 |
| SM_Desk | 2614 | 1 | 995 / −448 / 0 |

## Что проверить до размещения

1. **Створка Transit.** По `Modules.json` у SM_Leaf появилась другая геометрия относительно стендовой двери. Размер UCX 5,6 × 124,9 × 219,3 см, центр от оси (4,1 / 62,6 / 111,95). У стенда 6 × 110 × 210 см. При сохранении старого объёма край полотна выйдет за пределы проверки препятствий. В G10 согласовать размеры, смещение и свободную дугу до привязки видимого меша. Проверить реальные поворот, зажатие и восстановление рядом с кромкой.
2. **Лифт.** Створки раздвижные, привод один. Точки Doors и Stop на пульте должны однозначно различаться по направлению взгляда. В сравнимых [1440p](https://github.com/PivasDev/SignalFromTheVoid/blob/6166d912ac39df59a45e3d3bbc8646a0bf0c0ede/docs/Production/Environment/Arrival/UE/02_First.png) и [720p](https://github.com/PivasDev/SignalFromTheVoid/blob/6166d912ac39df59a45e3d3bbc8646a0bf0c0ede/docs/Production/Environment/Arrival/Checks/eco/02_First.png) видны таблички, проём, полоса ограждения и дальний ориентир. Стрелки на «Двери» сходятся к центру. В закрытой кабине проверить, что понятна команда на открытие, и давать глагол действия через FText.
3. **Засов.** В [резервном свете 720p](https://github.com/PivasDev/SignalFromTheVoid/blob/6166d912ac39df59a45e3d3bbc8646a0bf0c0ede/docs/Production/Environment/Arrival/Checks/eco/21_ReserveSill.png) выделяются переговорник слева и жёлтая полоса, ручка справа сливается с тёмной стеной. Нужна проба при обычном ходе. Проверить силуэт рукояти, светлую риску хода и читаемость с подхода без опоры на цвет. По одному кадру причину мерцания и качество движения установить нельзя.
4. **КПП.** На [кадре Post01](https://github.com/PivasDev/SignalFromTheVoid/blob/6166d912ac39df59a45e3d3bbc8646a0bf0c0ede/docs/Production/Environment/Checkpoint/UE/03_Post.png) есть два окна, передаточные лотки и отдельная решётка. За стеклом виден осциллограф. Для B03/B04 требуются доступная колодка D-17, осмысленный кадр CCTV и сопоставимое изменение лампы. Пломба и дубликат B08 должны быть в той же ячейке. На стоящей за стеклом цели исключить срабатывание E снаружи.

**Граница проверки.** Для J01 ещё нужны реальная UE 5.6.1 на RTX, R02–R05, получение нативных пакетов через LFS, кадры из одной камеры, проход в обе стороны и решение людей. Визуальные наблюдения выше относятся к кадрам RTX из 5.9.0. Для отката этой сверки достаточно открыть отдельное дерево на `3a46e54`. Результаты и выгрузка находятся вне Content.
