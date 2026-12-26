# GTX 1650 · 26.12.2026

Этап 0. Проверены fetch, ff-only main до f445a34, обе версии LFS через git lfs fsck, наличие UE 5.6.1, 117/117 пакетов через Scripts/UE.bat assets. Снимок 52ff72a закреплён локальным тегом. Конфигурации DefaultEngine.ini и DefaultInput.ini сохранены побайтно в .git/sfv-local/r17-52ff72a и остаются локально изменёнными. Не выводить их значения и не индексировать.

В docs/Production заведены общие PROJECT_STATE, ROADMAP, TEAM и свои записи. Принято разнести входы, сохранить команды регрессии. Ожидается ответ RTX о владении пакетами главы. Он не требуется для испытаний в отдельном временном мире.

Этап 1. Контрольная точка 4208451. На исходной игровой базе f445a34 команды build и test прошли, Verified 15 named tests в Saved/ProductionChecks/baseline.log. Подготовлены документы по миру, сценарию, шести главам, механикам, звуку, окружению, интерфейсам, архитектуре и передаче. Следом испытать независимый вход на временной сцене и восстановление состояния. Внешнее ревью ещё не получено.

Этап 2 в работе. В Private/Production добавлены SFVProductionMode, Player/SFVExplorer и SFVOperator, Interaction/SFVControl, Save/SFVRunSave, Lab/SFVLabMode, UI/SFVProductionHUD и три теста. Build.cs получил счётчики RHI для Development. Scripts/UE.bat и VerifyAutomation.py разделяют команды архивной и новой игры. Логи Editor и PIE в Saved/ProductionChecks/editor3.log, Saved/CoreTest/20261226-175216-415401 и Saved/CorePIE/20261226-175246-554616. Две первые попытки build остановились на имени локальной переменной и опечатке, обе исправлены. Результат build, coretest и corepie успешный. Независимые изменения AGENTS.md, .agents и .codex не индексировать.
