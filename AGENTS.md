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
