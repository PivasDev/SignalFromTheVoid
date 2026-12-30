# Правила разработки

Работайте из корня с SignalFromTheVoid.uproject. Сборку выполняет UnrealBuildTool (UBT). Не редактируйте сгенерированные файлы, локальный пример CMake и настройки пользователя. Не меняйте версию UE, плагины, лицензии и графический минимум без обсуждения с командой.

## Имена и размещение

- C++ в Source/SignalFromTheVoid/Private по функции. Имена PascalCase, префикс UE перед SFV. Примеры — ASFVGameMode, USFVReceiverComponent, FSFVSignalSample, ESFVSignalState, ISFVInteractable и парный USFVInteractable. Файлы SFVGameMode.h/.cpp без префикса типа. Логические поля bIsTuned. Для UHT заголовок .generated.h подключайте последним.
- Контент только в /Game/SFV/<Feature>. Латиница, без пробелов. Шаблон Type_Subject[_Variant]. Карта L_Relay, Blueprint BP_Receiver, виджет WBP_Dial, меши SM_Antenna и SK_Hands, материалы M_Metal и MI_Metal_Rust, текстуры T_Radio_BC, T_Radio_N, T_Radio_ORM, звуки SW_Static и SC_Radio, данные DA_Channel.
- Перемещайте ассеты в редакторе. Исправляйте redirectors и проверяйте ссылки до коммита. Текст игрока оформляйте через FText.

## Перед передачей изменений

1. Создайте короткую ветку feature/<тема> или fix/<тема> от main. Одна задача на изменение. Согласуйте владельца карты или Blueprint до редактирования. Git LFS хранит бинарные файлы, автоматического разрешения конфликтов нет.
2. Запишите источники новых материалов в docs/ASSET_LICENSES.md. Не добавляйте ключи, кэши, сборки и файлы движка. Проверьте git status, git lfs status и git diff --cached --check.
3. Закройте редактор, соберите Editor через Scripts/UE.bat build. Проверьте затронутый сценарий в PIE (Play In Editor). Для изменений графики приложите замер на одинаковом маршруте.
4. В описании укажите команду, результат, непроверенные случаи и способ отката. Обновите PROJECT_STATE при смене этапа. Получите ревью второго участника. Не публикуйте и не переписывайте историю без согласования.

<!-- GENESIS-MODEL-ROUTER:BEGIN -->
## Automatic model routing (Codex) — Astra-first v3

GPT-6.3 Astra is the default family for useful project work. GPT-6.2 Sol High is reserved for microscopic tasks only. This is a deliberate quality-first preference, not a cheapest-possible routing policy. Choose the primary session model manually when starting a session (Astra Ultra for primary development and the hardest bugs). A primary agent cannot reliably replace its own active model mid-turn; use named project agents for appropriate independent work.

| Task tier | Role | Model / effort |
|---|---|---|
| Microscopic exact lookup, very short log read, simple count or factual check | genesis_scout | GPT-6.2 Sol / High |
| Light work: easy edits, simple code, small scripts, standard conversions | genesis_quick | GPT-6.3 Astra / Low (Light) |
| Ordinary curated asset search and metadata/cache preparation | asset_specialist | GPT-6.3 Astra / Low (Light) |
| Medium tasks: Blueprint, normal gameplay features, editor tools, medium code | genesis_engineer | GPT-6.3 Astra / Medium |
| Routine/medium review and regression analysis | genesis_reviewer | GPT-6.3 Astra / Medium |
| Main development, core systems, difficult code, substantial integration | genesis_core | GPT-6.3 Astra / Ultra |
| Hardest bugs, complex engine or architecture/rendering problems | genesis_expert | GPT-6.3 Astra / Ultra |
| Severe blocker or especially critical technical decision | genesis_critical | GPT-6.3 Astra / Ultra |

Rules:
- Sol High is only for truly tiny tasks; easy but meaningful work uses Astra Low. Medium/Blueprint work uses Astra Medium. Main game code and complicated engineering, toughest bugs and critical fixes use Astra Ultra directly, not mandatory cheaper preliminary runs. Max is a fallback if Ultra is unsupported, not the default for these tasks.
- A simple known single-file/asset lookup can stay in primary or use Sol High. For >=3 genuinely missing props if independent of current production, launch one asset_specialist automatically using the SimReady skill. Asset selection/preparation is Astra Low; if complex USD/Blueprint integration becomes medium or deep, route it to the appropriate Astra role. Only the main editor/assigned owner imports and places models.
- Short sequential work can stay in the current primary session if matching the task tier. Delegate bounded independent tasks when meaningful, at most two concurrent subagents by default (usually one). Do not force unnecessary agents for every tiny operation: a subagent itself consumes quota. No recursive delegation, duplicate work or simultaneous edits to the same shared binary map/file. Specify scope, output, rights and checks.
- If task complexity changes, route the remaining independent task to the intended higher/lower role; do not claim a mid-turn primary model switch. If the model+effort is rejected by the actual client/account, record the exact rejection once. Ultra -> Astra Max -> supported Astra High/Medium where appropriate; Low -> supported Astra Medium if Low not offered; Sol High -> supported Sol or primary. If Astra itself is unavailable, use the best supported appropriate fallback and say what happened. Do not retry an identical unsupported configuration or claim unavailable models were used.
- Give the subagent relevant paths, actual requirements, known error/repro, tested facts and desired deliverables. Respect explicit model choice. Wait for and review returned work, run actual tests as appropriate, record changed files. Never equate spawn or a generated file with verified functionality.
- Respect available quota and stop at a safe checkpoint if running low; no unnecessary retries, additional agents, expensive builds unrelated to the current task or unsupported quota predictions. Use existing code and scene conventions; these rules grant no additional permissions or authority to change engine version, accounts, approval settings, or unrelated project files.

For SimReady asset sourcing read `.agents/skills/simready-ue-pipeline/SKILL.md`. If a stricter project-specific rule applies, honor it.
<!-- GENESIS-MODEL-ROUTER:END -->

## NVIDIA SimReady для Signal From The Void

- При создании локации сначала сверяйте требования сцены с имеющимися моделями и выявляйте недостающие. Для двух и более разных недостающих объектов запускайте одного `asset_specialist` по правилам GENESIS v3 параллельно с независимой работой над локацией. Передавайте путь к скиллу, назначение и размеры объектов, лимиты партии и правила лицензирования. Для разового пробного поиска по явному запросу можно делегировать один объект.
- Главный агент согласует владельца карты, оформляет допуск по `docs/ASSET_LICENSES.md` и отвечает за импорт в редакторе, расстановку, материалы, коллизии, оптимизацию и PIE. Размещайте нативные ассеты в `/Game/SFV/<Feature>` по правилам проекта. Изменение плагинов требует обсуждения с командой.
- Используйте один кэш за пределами репозитория. Путь по умолчанию общий для агентов одного пользователя Windows. Передавайте `catalog.py` явный `--cache` с абсолютным путём из `SIMREADY_CACHE_DIR` или, если переменная не задана, `%LOCALAPPDATA%\SignalFromTheVoid\SimReadyCache`. Задайте общий путь через `SIMREADY_CACHE_DIR`, если работают несколько пользователей. Между машинами передавайте одинаковые ревизии пакетов. Назначайте одного агента на запись в кэш за раз.

<!-- GENESIS-CHAPTER01-DEMO-PLAN:BEGIN -->
## Производство демо Chapter 01

В начале сессии сверить ветку, SHA и рабочее дерево. Рабочую роль брать из указания владельца или файла `sfv-station` в общем Git-каталоге этой копии (`git rev-parse --path-format=absolute --git-common-dir`). Сверить [назначения станций](docs/Production/TEAM.md), [мастер-план v2](docs/Production/DEMO_MASTER_PLAN.md) и STATE/NEXT своей станции. GPU в журналах испытаний указывать по фактическому адаптеру.

RTX 3050 ведёт текущий локальный черновик ядра главы и стендовую QA. GTX 1650 выполняет [план для Claude Opus](docs/Production/TEAM/GTX1650_OPUS_PLAN.md) на переданных срезах, закрывает игровые задачи закреплённого участка и подтверждает LOW на физической GTX 1650. RTX 5070 единолично строит и оформляет `L_Descent` в своей ветке. Начинать с первого пробела на закреплённом участке. J01 остаётся условием приёмки.

После каждой итерации подтвердить изменение в PIE, зафиксировать проверенный шаг по правилам команды и обновить STATE/NEXT. Для ядра указать, что теперь делает игрок и как запустить. Для изменений карты приложить кадры до/после и короткий проход. Проверять цену изменившейся графики на сопоставимом участке. Повторные замеры прежней нагрузки нужны при изменившихся условиях, конкретной проблеме или приёмке. Тупики, потерю прогресса и краши исправлять в затронутом сценарии, остальные дефекты записывать и двигать маршрут дальше.

Независимое ревью обязательно для критического C++, сложных багов, архитектуры, сохранений, коллизий, интеграции и приёмки J01–J05. При отсутствии второго проверяющего передать владельцу ID, SHA, команду, критерии и короткую инструкцию. Зависимую приёмку держать открытой до доказательств, независимые участки продолжать. Действуют правила GENESIS Router v3, один владелец каждого бинарного пакета, UE 5.6.1, графический минимум, лицензии и ограничения на push/merge.
<!-- GENESIS-CHAPTER01-DEMO-PLAN:END -->
