<p align="center">
  <img src="assets/social-preview.png" alt="Payton Smyth Fleet — YaJarvis Voice Plugin v0.2.0" width="100%">
</p>

<h1 align="center">Payton Smyth Fleet — YaJarvis Plugin (<code>v0.2.0</code>)</h1>

<p align="center">
  <img src="assets/logo-ps.png" alt="Payton Smyth Logo" width="84">
</p>

<p align="center">
  <a href="https://github.com/mnemonicadmin/yajarvis-paytonsmyth-fleet/releases/latest"><img src="https://img.shields.io/github/v/release/mnemonicadmin/yajarvis-paytonsmyth-fleet?color=3d6e3b&label=release" alt="Latest Release"></a>
  <img src="https://img.shields.io/badge/YaJarvis-api%201%20%7C%20Lua-008080" alt="YaJarvis Lua">
  <img src="https://img.shields.io/badge/tools-6-808000" alt="6 Tools">
  <img src="https://img.shields.io/badge/license-MS--RL-475569" alt="MS-RL">
</p>

Голосовой оркестратор на Lua (`api: 1`, `min_core: 0.11.0`) для управления парком машин **Payton Smyth Fleet** через Яндекс Станцию с **YaJarvis**.

Работает на обеих архитектурах (`arm64` и `armv7`) без сборки — один пакет `jarvis-plugin.zip` (`plugin.json` + `main.lua`).

> **Безопасность и ограничения:**
> - Режим работы — **TLS-in-Transit** (E2EE `ps-e2ee-v1` недоступен в песочнице Lua; для сквозного шифрования используйте [Hermes](https://github.com/mnemonicadmin/hermes-paytonsmyth-fleet) или [ZCode](https://github.com/mnemonicadmin/zcode-paytonsmyth-fleet)).
> - В `mcp_token` указывайте **ТОЛЬКО `PaytonSmyth_mcp_...`** (роль `operator`), **не** `admin_token`! Из-за этого плагин поддерживает чтение/фильтрацию тегов (`fleet_list_tags`, AND/OR/NOT), но не меняет теги узлов голосом (изменение тегов требует роли `admin`).
> - По умолчанию включён `require_dry_run: true`, а опция `default_exclude_tags` позволяет навсегда исключить критичные машины (например, `tier:critical`) из массовых голосовых запусков.

## Что нового в `v0.2.0`
- **Полноценные теги:** инструмент `fleet_list_tags` (`GET /v1/admin/tags`), фильтры `tags` (AND), `tags_any` (OR), `exclude_tags` (NOT), `policy`, `q`, `max_targets` (понятная озвучка `409 Conflict`), настройка `default_exclude_tags`.
- **Голосовой вывод команд:** режим `output_mode` (`compact` / `per_node` / `summary`), очистка ANSI-последовательностей, переносов строк и секретов (`clean_for_voice`), озвучка счётчиков `blocked` (`SAFETY_FILTER`) и `sealed` (`E2EE`), живой прогресс `step/max_steps` для `agent`-задач.
- **12 уникальных приветствий:** ротация без повторов подряд при запуске и по команде *«привет флот»* с живой сводкой онлайна, `DUP_VM!` и активных батчей (`greeting_mode`).
- **Исправления аудита:** исправлен разбор CSV в `default_tag`, сохранён приоритет `exclude_tags`/`tags_any`/`policy` при пустых `node_ids`, добавлена защита `poll_in_flight` через `pcall`, безопасный `ascii_lower` (без запрещённого `string.lower`), URL-кодирование `batch_id`/`node_id`, нормализация быстрых голосовых команд (`Ё/ё`, регистр, знаки препинания).

## Установка на колонку
1. Скачайте `jarvis-plugin.zip` из последнего [релиза](https://github.com/mnemonicadmin/yajarvis-paytonsmyth-fleet/releases) (или соберите командой `python test_plugin.py --pack`).
2. Откройте веб-панель YaJarvis (`http://<IP-колонки>:8080`) → **Плагины** → **Установить из файла** → загрузите `jarvis-plugin.zip`.
3. Задайте **URL брокера** (`https://fleet.paytonsmyth.com`) и **MCP токен** (`PaytonSmyth_mcp_...`).
4. Нажмите **«Проверить связь»** (также доступны кнопки **«Показать узлы»**, **«Показать теги»**, **«Последний батч»**).

## Примеры голосовых команд
- **Мгновенные команды (0 токенов LLM, `fast_commands: true`):**
  - *«Джарвис, привет флот»* / *«архитектор на связи»* — уникальное приветствие + живой статус онлайна
  - *«Джарвис, статус флота»* / *«кто онлайн во флоте?»*
  - *«Джарвис, теги флота»* / *«какие теги во флоте»*
  - *«Джарвис, последний батч»* / *«что ответил флот»*
- **Через нейросеть (`tools`):**
  - *«Джарвис, покажи теги флота»*
  - *«Джарвис, проверь аптайм на машинах с тегом env:staging, исключив tier:critical»*
  - *«Джарвис, отмени последний батч во флоте»*

## Инструменты LLM (6 `tools`)
- `fleet_list_tags` — все теги флота и счётчики `online/total`
- `fleet_list_nodes` — машины с фильтрами `os`, `tags`, `tags_any`, `exclude_tags`, `policy`, `q`, `online_only`
- `fleet_submit_batch` — запуск `exec`/`agent` с `dry_run`, `confirmed`, `tags_any`, `exclude_tags`, `max_targets`, `voice_output`
- `fleet_get_batch` — статус, живой прогресс, счётчики (`blocked`/`sealed`), вывод или кластер ошибок
- `fleet_get_node_output` — очищенный фрагмент вывода узла (`[untrusted output]`)
- `fleet_cancel_batch` — отмена активного батча

## Ссылки
- Панель управления: https://fleet.paytonsmyth.com/app
- Сайт Payton Smyth: https://paytonsmyth.com/
- Плагин Hermes: https://github.com/mnemonicadmin/hermes-paytonsmyth-fleet
- Плагин ZCode: https://github.com/mnemonicadmin/zcode-paytonsmyth-fleet
- Лицензия: `MS-RL`
