# Передача RTX 5070 · КПП 01

Рабочая ветка окружения `feature/production-environment`. Код GTX 1650 живёт в `feature/production-core`. Основная карта и Blueprint ожидают согласования. До оценки КПП производство остаётся в пределах одного участка.

[Состояние и проверенные SHA](RTX5070_STATE.md) · [Проверка проёмов](../Environment/Checkpoint/Thresholds.md) · [Сравнение в браузере](../Environment/Checkpoint/Compare.html) · [Запуск](../Environment/Checkpoint/README.md)

## Получение на втором компьютере

Из корня репозитория с настроенными origin и Git LFS. Создать отдельную проверочную копию при первом получении. Эти команды оставляют рабочие файлы разработчика GTX в его ветке.

```powershell
git fetch origin
git worktree add --detach ..\SFV-Environment-Review origin/feature/production-environment
Set-Location ..\SFV-Environment-Review
git lfs pull origin
git lfs fsck
git rev-parse HEAD
git status -sb
```

При следующем обновлении закрыть UE и выполнять команды в проверочной копии. Команда обновления прервётся при обнаружении правок или расхождения истории.

```powershell
if (git status --porcelain) { throw 'Сохраните локальные изменения в собственной ветке' }
git fetch origin
if ($LASTEXITCODE) { throw 'Не удалось получить данные Git' }
git merge --ff-only origin/feature/production-environment
if ($LASTEXITCODE) { throw 'Сверьте обе версии по SHA' }
git lfs pull origin
git lfs fsck
git rev-parse HEAD
git ls-remote origin refs/heads/feature/production-environment
```

В проверочной копии открыть `docs/Production/Environment/Checkpoint/Compare.html`. Для визуального ревью достаточно браузера и загруженных файлов LFS. Командный движок 5.6.1 не открывает лабораторные пакеты 5.9. Для автономной игры нужен соответствующий движок лаборатории и C++ Build Tools. Запускать `Scripts\Production\Checkpoint\Play-Post01.bat`. Тест запуска доступен с аргументом `--test`.

## Порядок работы на RTX

В начале сессии и перед зависимым изменением выполнить `git fetch origin`, сверить обе вершины с STATE и изучить изменения кода и контрактов. Для проверки совместимости использовать `git merge-tree --write-tree HEAD origin/feature/production-core`. Эта команда не меняет рабочее дерево. Совпадение Git не доказывает совместимость движков или игровой логики.

По решению владельца проекта каждая готовая проверенная часть окружения получает отдельный коммит и отправляется в `origin/feature/production-environment` с Git LFS. Индексировать только свои пути, сверять `git diff --cached --check`, `git status -sb`, `git lfs status` и целостность LFS. После отправки сравнивать локальный SHA и ответ `git ls-remote`. При расхождении сохранять обе истории, без принудительной отправки и без изменений main или ветки GTX. Участники сверяют, какой SHA уже получен и какой фактически запущен.

Следующий совместный шаг после ревью — согласовать владельца и путь карты. Для переноса в 5.6.1 использовать исходники, повторить контроль стены, проёма и луча Visibility при капсуле 34 × 88 см. На GTX повторить замер. До согласования не менять командные классы, плагины, конфигурацию и пакеты.
