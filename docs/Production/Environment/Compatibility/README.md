# Станция RTX 5070 · совместимость с GTX

[R02 · повтор на G03](R02-retest.md) · [Исходная диагностика NullRHI](R02.md) · [Протокол запусков](R02.txt)

## R01 · проверено 28 декабря 2026

[Выдержки из журналов](R01.txt) · [Проверка GTX](https://github.com/PivasDev/SignalFromTheVoid/blob/4b0ff9d18a88e8cb64ad7dcdbf1c428c9023ce2d/docs/Production/RTX_RECEIPT.md) · [Дальше](../../TEAM/RTX5070_NEXT.md)

На `6166d91` заработала целевая UE 5.6.1 CL 44394996. Проверены 939 развёрнутых файлов LFS и `git lfs fsck`. Сборка Editor выбрала Visual Studio 2022 14.38.33145 и Windows SDK 10.0.22621.0. Результаты трёх команд — 117/117 пакетов, UBT Succeeded за 52,02 с, PIE 1/1 на `L_Relay` с NullRHI. Полные журналы локально в `Saved/ProductionChecks/R01`. Это проверка рабочего места. Стенд Production запускается только из копии кода GTX.

Для повтора в PowerShell из корня игры указать корень установки в текущей оболочке. Настройки системы и версию проекта не менять.

```powershell
$env:UE_ROOT = Join-Path $HOME 'Epic Games\UE_5.6'
$v = Get-Content -Raw "$env:UE_ROOT\Engine\Build\Build.version" | ConvertFrom-Json
if ("$($v.MajorVersion).$($v.MinorVersion).$($v.PatchVersion)" -ne '5.6.1' -or $v.Changelist -ne 44394996) { throw 'Сверьте сборку с GTX' }
foreach ($step in 'assets','build','pie') {
    & .\Scripts\UE.bat $step
    if ($LASTEXITCODE) { throw "Ошибка $step" }
}
git status -sb
```

В исходном окружении были только UE 5.9.0 и Build Tools 2026. Первые попытки `assets` и `build` завершались с кодом 1 до UBT. Независимое ревью подтвердило блокировку и необходимость отдельной копии G02. 5.6.1 и Build Tools 2022 установлены параллельно прежним версиям. Подключены исходники движка, v143 14.38, SDK 22621, .NET Framework SDK 4.8 и Clang. Для повторной установки см. [руководство проекта](../../../BUILD_GUIDE.md), [компоненты Microsoft](https://learn.microsoft.com/en-us/visualstudio/install/workload-component-id-vs-build-tools?view=vs-2022) и [установку Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/install-unreal-engine?application_version=5.6).

Архив плана v1.1 имеет SHA-256 `fa35577d683e18bce46ee9d0a9df416087cf9649ad58e110aa39c86fc931ad54`. Установщик сохранил исходное начало AGENTS.md. До его запуска добавлены Router v3 и раздел SimReady из `7fa6eeb`. Оба конечных документа совпадают с GTX. Независимая проверка указала на три исходных пробела в конце строк 219, 346 и 363 плана. Они сохранены, поскольку повторное применение установщика проверяет точное содержимое.

Откат проверки доступен через отдельную копию `72c8869`. Установки движка независимы. Пакеты `Unreal59` и локальные поля INI в копию G02 не переносить.
