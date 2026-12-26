# Р-17 · производственный набор

| Пакеты | Назначение и исходники |
| --- | --- |
| SM_Station, SM_Breaker, SM_Tray, SM_Cage, SM_Fixture, SM_Print* | Радиопульт, приборы, подвесы и маркировка из Station.py |
| SM_Warden* | Десять частей смотрителя. Watchman.py задаёт центры вращения, SFVWatchman.cpp собирает их |
| SM_Files, SM_Rack | Шкафы глубиной 55 см, шириной 84 см и высотой 218 см из Storage.py |
| SM_Chair, SM_Phone, SM_Coffee, SM_Extinguisher, SM_Tools | Предметы рабочего места из Desk.py |
| M_Station, MI_*, T_* | Surfaces.py и Print.py готовят исходники. BC в sRGB, N и ORM линейные, отдельный атлас приборов и бумаг |
| SW_Station, SW_Step*, SW_Breath, SW_Alarm | Фоновая петля, моноэффекты, шаги. Исходные WAV в ArtSource/R17/Audio |
| L_R17 | Сцена на диске в Content/SFV/Maps. Оформление и связи в [паспорте](LOCATION_R17.md) |

Пути пакетов и типы указаны в [манифесте](ASSET_MANIFEST.csv). [Происхождение](ASSET_LICENSES.md). Сценарии находятся в Scripts/R17. Из корня запускать Blender 5.3.1 с `--background --factory-startup --python-exit-code 1 --python Scripts/R17/Station.py` и аналогично для Storage, Watchman и Desk. Для создания текстур и обработки звука используются Python 3.11, NumPy, SciPy и Pillow. Вывод в Saved/R17 исключён из Git.

Командлет UE `-run=pythonscript -script=<абсолютный путь к Import.py> -nullrhi -unattended` импортирует отсутствующие ресурсы и переназначает материалы. Level.py создаёт карту заново, запускать только на согласованной чистой копии. В новом клоне достаточно получить готовые пакеты через LFS. Редактируемые сцены Blender находятся в ArtSource/R17/Blender. Для повторного импорта звука запустите Scripts/R17/Sound.py с NumPy и SciPy. Он читает WAV из ArtSource/R17/Audio и сохраняет подготовленные SW_*.wav в Saved/R17/Audio. Скрипты Surfaces.py и Print.py восстанавливают исходные карты поверхностей и атлас надписей для импорта.

## Новая игра · материалы вне Content

[Библиотека окружения и результаты импорта](Production/Environment/KIT.md) · [Реестр SFV-008, SFV-009 и SFV-016](ASSET_LICENSES.md). В ArtSource/Production лежат 18 моделей TransferKit и 12 исходных карт. FBX воспроизводятся через Scripts/Production/Kit/Build.py. Старые пакеты и ASSET_MANIFEST.csv без изменений.

[Объёмный макет, 12 кадров и команды проверки](Production/Environment/Views/README.md) · SFV-010. В DescentStudy.blend собраны модули, эскизная мебель, приборы, освещение и камеры. Эскизы предметов не экспортируются как готовые игровые меши.
