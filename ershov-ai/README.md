# Ershov AI для OpenCode V2

Эта папка содержит интеграционный пакет Ershov AI для командного репозитория. Полный checkout OpenCode сюда не копируется: приложение остаётся модификацией OpenCode V2, а `patches/opencode-v2.patch` воспроизводит исходные изменения на закреплённой версии upstream.

## Состав пакета

- `patches/opencode-v2.patch.gz` — сжатый patch Ershov AI относительно базового OpenCode commit `ba9db8e75524c7f8fa9306582dc3ca1805aec6fa`. Включает интерфейс Electron/SolidJS, подключение сессий OpenCode, Orchestrator и Local Agent, строгий handoff, безопасный `ershov_text_stats`, заблокированный без Docker `ershov_git_status`, журнал, TeamoRouter-конфигурацию, тесты и нужные графические ресурсы.
- `LICENSE.OpenCode-MIT` и `NOTICE.md` — лицензия и происхождение модифицируемых частей OpenCode.

Patch содержит только отслеживаемые изменения локального checkout. Он не включает `.git`, `node_modules`, сборки, кеши, локальные базы, `.env`, ключи и неотслеживаемые резервные файлы. API-ключ TeamoRouter в patch отсутствует.

SHA-256 patch: `659245d577091708d67bd59b5e36a845e69020327daab4dfd0c85cf4619e1c76`.

## Применение

Нужен чистый checkout OpenCode V2 с указанного базового commit. Из корня этого командного репозитория выполните:

```sh
git clone --branch dev https://github.com/anomalyco/opencode.git opencode-v2
git -C opencode-v2 checkout --detach ba9db8e75524c7f8fa9306582dc3ca1805aec6fa
gzip -dc "$PWD/ershov-ai/patches/opencode-v2.patch.gz" | git -C opencode-v2 apply --check
gzip -dc "$PWD/ershov-ai/patches/opencode-v2.patch.gz" | git -C opencode-v2 apply
cd opencode-v2
bun install --frozen-lockfile
bun run dev:desktop
```

Сначала проверяйте `git apply --check`; применяйте patch только в чистом checkout точно указанного commit.

## Запуск и проверка

В локальной/dev-сборке флаг `ershov_agents` включён по умолчанию. В UI откройте Ershov AI, выберите проект, при необходимости выберите модель справа в карточке «Выполнение» и создайте задачу. Для теста делегации попросите посчитать слова в переданном тексте. OpenCode TestLLM подтверждает эту цепочку без сети и платных запросов:

```sh
cd packages/core
bun run test -- ershov-runtime.test.ts
bun run test -- subagent-idle-e2e.test.ts --test-name-pattern 'Ershov orchestrator delegates'
```

Из корня OpenCode доступны общие проверки `bun run check` и `bun run lint:changed`.

### TeamoRouter

Provider `teamorouter` и модели `deepseek-v4-flash-free` / `deepseek-v4-pro` добавляются конфигурацией OpenCode. Ключ не включён в репозиторий. Перед запуском процесса задайте `TEAMOROUTER_API_KEY` безопасным способом или используйте авторизацию OpenCode. Стоимость и доступность модели следует проверить у провайдера; в этой интеграции реальный запрос не выполнялся.

### Docker Sandbox

Local Agent умеет запросить только read-only `git status` в ограниченном контейнере. Если Docker daemon или локальный образ `agent-sandbox:latest` отсутствует, операция возвращает `blocked`; запуск команды на хосте не используется. Архивный `sandbox_executor.py` не подключён, потому что он исполняет произвольный `bash -c` и копирует файлы проекта в контейнер и обратно. В этой среде Docker не обнаружен, поэтому контейнерная операция пока не проверена.

## Проверенное состояние исходного пакета

- `bun run check`: 37 задач завершились успешно.
- Целевой тест Orchestrator → Local Agent → `ershov_text_stats` и тесты адаптеров прошли с TestLLM.
- Полный `subagent-idle-e2e.test.ts` имел два сбоя в отдельных сценариях удаления сессий: таймаут `native.subscribe` файлового watcher; они воспроизводились и при отдельном запуске.
- Реальная LLM, TeamoRouter API и Docker Sandbox сквозным запросом не проверялись.
