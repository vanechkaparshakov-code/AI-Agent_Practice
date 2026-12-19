# Ershov AI для OpenCode V2

Папка содержит воспроизводимый patch интеграции Ershov AI с OpenCode, собранный относительно upstream-коммита `ba9db8e75524c7f8fa9306582dc3ca1805aec6fa`.

## Состав

- `patches/opencode-v2.patch.gz` — исходный код Ershov UI и OpenCode Runtime: Orchestrator, Local Agent, Script Agent и External Agent, JSON handoff, инструменты, подтверждения операций, отображение вызванных агентов и их последних инструментов, desktop branding и проверки.
- `apply.sh` — проверяет точный базовый commit и чистоту checkout, затем проверяет и применяет patch.
- `external-integrations.jsonc` — профиль OpenCode V2 для Jira Cloud, Google Calendar, Google Drive и модели через OpenAI-совместимый API.
- `LICENSE.OpenCode-MIT` и `NOTICE.md` — лицензия и уведомления об исходном OpenCode.

Размер сжатого patch: 2 281 852 байт. SHA-256: `6a20fdb8c15b00ce5e03ed270870f2982d58f9600bc6fef6ab789aaa1ac7fbc0`.

Все инструкции агентов хранятся в Markdown-файлах. Для HTTP API нужно задать `OPENCODE_EXTERNAL_API_HOSTS` со списком HTTPS-хостов. Учётные данные через HTTP URL и заголовки не принимаются; авторизованные интеграции подключайте через MCP. Local Agent и Script Agent выполняют операции в Docker после проверки Validator.

### Docker-песочница

Запустите Docker Desktop в режиме Linux-контейнеров или локальный Docker Engine. Из корня `AI-Agent_Practice` соберите образ, затем запустите Ershov AI и выберите отдельную папку проекта.

```sh
docker build -t ershov-sandbox:local .
```

Для каждого разрешённого вызова Runtime создаёт временный снимок проекта и запускает новый контейнер без сети и без доступа к Docker-сокету. После успешной операции Runtime проверяет изменения и переносит обычные файлы в проект. Неудачный или отменённый запуск не переносит результат. Символические ссылки, типовые файлы с секретами и `node_modules` исключаются. Лимит снимка — 64 МиБ и 8192 записи, лимит команды — 45 секунд. Изменения пустых каталогов отдельно не переносятся.

В Docker доступны Bash, PowerShell, локальный `git status` и коммит уже подготовленных изменений в обычном Git-репозитории. Сетевой `git pull` возвращает `blocked`. Скриптам доступны пути Linux под `/workspace`, внешние API и MCP обслуживает External Agent через Runtime.

Чтобы увидеть запуск, откройте PowerShell и перед отправкой задачи выполните:

```powershell
docker events --filter "type=container" --filter "image=ershov-sandbox:local" --format "{{.Action}} {{.Actor.Attributes.name}}"
```

Для контейнеров `ershov-job-…` появятся события `create`, `start`, `die` и `destroy`. Контейнер удаляется после работы, поэтому короткий вызов легко пропустить в списке запущенных контейнеров. Чтобы остановить просмотр событий, нажмите Ctrl+C.

Отдельного Ershov-аудита задач нет. Экран «Логи» показывает историю сессии, а файловые логи пишет стандартная система OpenCode в logfmt под каталогом данных OpenCode.

## Автоматический Validator

Перед вызовом инструмента Local, Script или External хук `tool.execute.before` передаёт снимок параметров модулю Validator в Runtime. Он применяет политику без дополнительных LLM-запросов. Разрешённый вызов продолжается, сомнительный ожидает подтверждения в блоке «Разрешения», запрещённый блокируется. Хук `execute.after` сохраняет результат проверки в метаданных исходного вызова.

Промпт находится в `packages/core/src/plugin/prompts/validator_agent.md`. Политика хранится в `packages/core/src/ershov/rules/{denylist,asklist,allowlist}.json`. Правило задаёт `tool` и необязательный точный массив `argv`. Приоритет — чёрный список, запрет, обязательные ограничения, подтверждение, разрешение. Неизвестные допустимые операции требуют подтверждения. По умолчанию чтение, list_directory, git_status и проверка синтаксиса разрешены. Запись, запуск скриптов, Git commit/pull, HTTP и MCP запрашивают подтверждение.

Запросы и исходы сохраняются в KV OpenCode в пространстве плагина `ershov.agents` с ключами `validator/request/`, `validator/outcome/`, постоянный чёрный список — `validator/blacklist/`. Запросы включают полные аргументы и текст проверяемого скрипта. Это записи базы данных OpenCode, а не отдельные файловые логи. Подтверждение действует пять минут и привязано к одному вызову. Изменение скрипта во время ожидания блокирует запуск. Содержимое произвольных скриптов проверяется пользователем при подтверждении.

Кнопка «Отмена» и запрет валидатора останавливают текущий запрос оркестратора. Runtime хранит причину остановки в `validator/cancelled/` и блокирует дальнейшие вызовы для этого сообщения, даже если отчёт субагента снова активирует сессию. Следующее сообщение пользователя открывает новый запрос, к которому снова применяется политика валидатора.

Запреты на команды Bash и PowerShell проверяются и при создании скрипта, и перед запуском существующего скрипта. В списке есть принудительное рекурсивное удаление, форматирование и очистка дисков, выключение и перезагрузка системы. Например, `rm -rf` и `Remove-Item -Recurse -Force` получают `DENY_RULE`. Неразбираемые скрипты блокируются с `COMMAND_CONSTRAINT`. Статическая проверка дополняет подтверждение пользователя перед запуском.

Проверки валидатора запускаются из `packages/core` командой `bun run test -- test/ershov-validator.test.ts`. Опасные примеры в тестах не исполняются.

## Получение и применение

Из корня командного репозитория:

```sh
git clone --branch main https://github.com/vanechkaparshakov-code/AI-Agent_Practice.git AI-Agent_Practice
git clone https://github.com/anomalyco/opencode.git opencode-v2
git -C opencode-v2 checkout --detach ba9db8e75524c7f8fa9306582dc3ca1805aec6fa
./AI-Agent_Practice/ershov-ai/apply.sh ./opencode-v2
cd opencode-v2
bun install --frozen-lockfile
bun run dev:desktop
```

Скрипт откажется работать, если OpenCode не на требуемом commit или checkout имеет локальные изменения. Сначала запускается `git apply --check`.

## Проверки

После применения patch:

```sh
cd packages/core && bun typecheck
cd ../app && bun typecheck
cd ../.. && bun run lint:changed
```

Полноценные E2E и интеграционные тесты, запросы к реальному LLM и внешним API требуют отдельного запуска и не считаются подтверждёнными только на основании typecheck или lint.

### LLM TeamoRouter

Конфигурация регистрирует provider `teamorouter` и модели `deepseek-v4-flash-free` и `deepseek-v4-pro`; платная модель не выбирается автоматически. Ключ в проект не включён. Задайте `TEAMOROUTER_API_KEY` для процесса OpenCode или подключите provider штатной авторизацией OpenCode.

## Интеграции из ТЗ

Профиль подключает Jira Cloud через официальный [Atlassian MCP](https://support.atlassian.com/atlassian-ai-gateway/docs/get-started-with-the-atlassian-remote-mcp-server/), Google Calendar через официальный [Calendar MCP](https://developers.google.com/workspace/calendar/api/guides/configure-mcp-server) и TeamoRouter как OpenAI-совместимый провайдер для модели оркестратора и субагентов. Для календаря выбраны разрешения на чтение списка календарей и событий. External Agent вызывает Jira и календарь через `mcp_call`. Валидатор запрашивает подтверждение перед вызовом.

1. Для Jira подготовьте аккаунт на сайте Jira Cloud. Для Google создайте OAuth-клиент типа Web application с опцией **Use this client for an AI-powered agent**, включите Calendar API и Calendar MCP и зарегистрируйте URI `http://127.0.0.1:19876/callback`. Настройте `GOOGLE_CALENDAR_MCP_CLIENT_ID` и `GOOGLE_CALENDAR_MCP_CLIENT_SECRET` в окружении запуска Runtime. Google выдаёт токен обновления при предоставлении доступа offline.
2. Задайте `OPENCODE_CONFIG` абсолютным путём к профилю. Пример для локального checkout в PowerShell.

   ```powershell
   cd 'C:\Users\Иван\opencode-v2'
   $env:OPENCODE_CONFIG = (Resolve-Path '.\packages\AI-Agent_Practice\ershov-ai\external-integrations.jsonc').Path
   bun run dev:desktop
   ```

   Если репозитории клонированы рядом, укажите путь `..\AI-Agent_Practice\ershov-ai\external-integrations.jsonc`. При уже работающем фоновом Runtime завершите его штатно перед новым запуском, чтобы он получил переменные окружения. Если `OPENCODE_CONFIG` уже указывает на ваш профиль, перенесите в него нужные записи вместо замены пути.
3. В Ershov AI откройте **Настройки → Открыть исходный интерфейс и настройки провайдеров**. Откройте сессию нужного проекта, нажмите **Ctrl+;** и войдите в `jira` и `google-calendar`. Для Jira выберите свой сайт, а для календаря — свою учётную запись Google. [Хранение и обновление токенов в OpenCode](https://opencode.ai/docs/mcp-servers/#oauth)
4. Начните с чтения. Примеры запросов:

   - «Через External Agent используй MCP-сервер `jira` и покажи заголовок и статус задачи `PROJ-123` на моём сайте Jira». Подставьте реальный ключ задачи и, если у вас несколько сайтов, её URL.
   - «Через External Agent используй `google-calendar` и покажи ближайшие три события моего основного календаря».

Для демонстрации прямого HTTPS-запроса без OAuth дополнительно задайте `OPENCODE_EXTERNAL_API_HOSTS=api.github.com` в окружении Runtime и попросите External Agent сделать `GET https://api.github.com/repos/octocat/Hello-World`. Разрешённые хосты задаются точными именами через запятую. Для Jira, Google Calendar и Google Drive используется MCP.

### Google Drive

1. В Google Cloud включите **Google Drive API** и **Drive MCP API**. Создайте OAuth-клиент типа **Web application** с опцией **Use this client for an AI-powered agent**. В **Authorized redirect URIs** добавьте `http://127.0.0.1:19877/callback`. Для личного аккаунта можно пройти настройку в Personal mode. Профиль запрашивает доступ `drive.readonly`. [Руководство Google](https://developers.google.com/workspace/drive/api/guides/configure-mcp-server)
2. Закройте Ershov AI. В PowerShell из корня OpenCode задайте профиль и введите ID и секрет. Запустите Ershov AI из этого же окна, чтобы Desktop Runtime получил эти переменные.

   ```powershell
   $env:OPENCODE_CONFIG = (Resolve-Path '.\packages\AI-Agent_Practice\ershov-ai\external-integrations.jsonc').Path
   $env:GOOGLE_DRIVE_MCP_CLIENT_ID = Read-Host 'Google Drive OAuth Client ID'
   $driveClientSecret = Read-Host 'Google Drive OAuth Client Secret' -AsSecureString
   $env:GOOGLE_DRIVE_MCP_CLIENT_SECRET = [System.Net.NetworkCredential]::new('', $driveClientSecret).Password
   Remove-Variable driveClientSecret
   bun run dev:desktop
   ```

3. В Ershov AI откройте **Настройки → Открыть исходный интерфейс и настройки провайдеров**. В сессии нажмите **Ctrl+;**, выберите `google-drive` и подтвердите вход в браузере. Убедитесь, что сервер подключён. У Desktop dev-сборки свой Runtime, поэтому состояние MCP из отдельно запущенного CLI может отличаться.

4. В Google Drive вручную создайте личный тестовый документ с названием `Ershov MCP Test`. В новой задаче Ershov AI попросите:

   > Через External Agent вызови MCP-сервер `google-drive`, инструмент `search_files`. Используй запрос `title = 'Ershov MCP Test' and owner = 'me'` и параметр `excludeContentSnippets: true`. Покажи только название и ID.

   Подтвердите запрос Validator. В интерфейсе должны появиться **External** и вызов **mcp_call**, а в ответе — название и ID файла из Drive. [Справка по `search_files`](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/search_files)
