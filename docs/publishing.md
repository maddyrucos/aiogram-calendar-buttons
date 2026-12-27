# Publish on PyPI / Публикация на PyPI

[Русский](#русский) · [English](#english)

## Русский

### 1. Название и версия

Новое имя distribution — `aiogram-calendar-buttons`, импорт Python —
`aiogram_calendar_buttons`. На момент проверки 27.12.2026 UTC публичные
[JSON API](https://pypi.org/pypi/aiogram-calendar-buttons/json) и
[Simple Index](https://pypi.org/simple/aiogram-calendar-buttons/) возвращали 404.
Это **не резервирование и не гарантия** возможности регистрации имени: повторите
проверку перед выпуском и учтите правила именования PyPI. Стартовая версия для
нового имени — `0.1.0`.

Миграция: ранее опубликованный `maddyrucos-aiogram-calendar==0.1.0` с импортом
`maddyrucos_aiogram_calendar` — отдельный distribution. Его релиз не заменяется
и не удаляется. Пользователь библиотеки меняет зависимость и импорт на новые.

Выпуск на PyPI делает содержимое wheel/sdist публичным даже при закрытом GitHub.
Проверьте исходники, README, MIT LICENSE, `py.typed`, зависимости, URL репозитория
и отсутствие токенов/данных. Для следующих релизов этого нового distribution
изменяйте version в `pyproject.toml` и `__init__.py`, обновляйте `uv.lock`, заново
собирайте и проверяйте артефакты. PyPI не позволяет перезаписывать файлы уже
выпущенной версии.

### 2. Сборка из main в отдельный свежий каталог

Выполняйте из проверенного чистого checkout:

```bash
git switch main
git pull --ff-only origin main
git status --short --branch
uv sync --locked
uv run --locked ruff check src tests
uv run --locked pytest
RELEASE_DIST=$(mktemp -d)
uv run --locked python -m build --outdir "$RELEASE_DIST"
uv run --locked twine check --strict "$RELEASE_DIST"/*
ls -lh "$RELEASE_DIST"
```

Ожидаются ровно два файла текущего имени:

- `aiogram_calendar_buttons-0.1.0-py3-none-any.whl`
- `aiogram_calendar_buttons-0.1.0.tar.gz`

Не используйте общий `dist/*` от предыдущих выпусков: в нём могут остаться
архивы под старым именем. Сохраните путь `$RELEASE_DIST` в этой shell-сессии;
проверьте содержимое обоих архивов и их SHA-256 перед загрузкой (`shasum -a 256`
на Mac или `sha256sum` на Linux).

Проверьте wheel в отдельном venv:

```bash
RELEASE_TEST=$(mktemp -d)
python3 -m venv "$RELEASE_TEST/venv"
"$RELEASE_TEST/venv/bin/python" -m pip install "$RELEASE_DIST"/*.whl
(cd "$RELEASE_TEST" && "$RELEASE_TEST/venv/bin/python" -c \
 'from aiogram_calendar_buttons import InlineCalendar; print(InlineCalendar().render(2026, 2).inline_keyboard[0][0].text)')
```

Также проверьте установку sdist в другом свежем venv (`pip install
"$RELEASE_DIST"/*.tar.gz`), исключая импорт из checkout. Проверенные архивы
не пересобирайте скрыто между тестом и публикацией.

### 3. Прямая публикация на production PyPI (осознанный шаг владельца)

**TestPyPI необязателен.** Если wheel/sdist и содержимое уже успешно проверены,
можно публиковать сразу в основной индекс. На [pypi.org](https://pypi.org/)
войдите в свой подтверждённый аккаунт с 2FA и выберите API token либо Trusted
Publishing. Для ручной первой загрузки нового проекта может потребоваться
account-scoped token; отзовите его после регистрации проекта и используйте
проектный token для следующих релизов. Не передавайте токен в чат, Git,
командные аргументы или историю терминала и не храните в открытом `.pypirc`.
Предпочтительно вводить секрет в скрытом prompt Twine или хранить его в
защищённом системном keyring. Перед отправкой убедитесь, что `$RELEASE_DIST`
содержит только проверенные два файла нового distribution.

```bash
uv run --locked twine upload --repository pypi "$RELEASE_DIST"/*
# Username: __token__
# Password: API token PyPI, скрытый интерактивный ввод.
```

Это фактическая публичная публикация! Выполняйте только после осознанного
решения о выпуске. Для сохранения токена в keyring с защищённым backend:
`keyring set https://upload.pypi.org/legacy/ __token__` (секрет вводится в
скрытом prompt). Если команда загрузки завершилась с ошибкой/таймаутом после
начала отправки, сначала проверьте опубликованную версию и хэши, не повторяйте
слепо.

После успешной загрузки проверьте страницу
<https://pypi.org/project/aiogram-calendar-buttons/> и установку в чистый venv:

```bash
PUBLISHED_TEST=$(mktemp -d)
python3 -m venv "$PUBLISHED_TEST/venv"
"$PUBLISHED_TEST/venv/bin/python" -m pip install aiogram-calendar-buttons==0.1.0
(cd "$PUBLISHED_TEST" && "$PUBLISHED_TEST/venv/bin/python" -c \
 'import aiogram_calendar_buttons; print(aiogram_calendar_buttons.__version__)')
```

Тег `v0.1.0` привяжите к правильному commit для нового имени (если тег уже занят
первым выпуском, выберите однозначный тег, например `calendar-buttons-v0.1.0`,
не передвигайте существующие теги). Публикация в этой ветке не выполнялась.

### 4. Необязательная проверка TestPyPI

При желании прогнать весь процесс без production-публикации существует отдельный
[test.pypi.org](https://test.pypi.org/). Нужен отдельный аккаунт/подтверждение
email/2FA и токен TestPyPI (или отдельный trusted publisher); production-токен не
используется. После сборки и проверок из шага 2:

```bash
uv run --locked twine upload --repository testpypi "$RELEASE_DIST"/*
```

Далее используйте отдельное тестовое окружение. Чтобы не смешивать индексы и
не рисковать зависимостями с совпадающими именами, сначала установите зависимости
с production PyPI, затем сам тестовый пакет без зависимостей:

```bash
TEST_INSTALL=$(mktemp -d)
python3 -m venv "$TEST_INSTALL/venv"
"$TEST_INSTALL/venv/bin/python" -m pip install 'aiogram>=3.32,<4' 'pydantic>=2,<3'
"$TEST_INSTALL/venv/bin/python" -m pip install --no-deps \
  --index-url https://test.pypi.org/simple/ aiogram-calendar-buttons==0.1.0
```

Если проверка успешна, переходите к шагу 3, используя те же артефакты.

### 5. Trusted Publishing для последующих выпусков

OIDC не требует постоянного PyPI токена в GitHub. Для первого выпуска можно
создать [pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/),
для зарегистрированного проекта — обычный publisher. Настройте точное имя
`aiogram-calendar-buttons`, owner `maddyrucos`, репозиторий
`calendar_inline_keyboard_aiogram2`, выбранный файл workflow (например
`release.yml`) и защищённое GitHub environment `pypi`. Pending publisher не
резервирует имя до успешной публикации. Настройте ручное подтверждение и
ограничения веток/тегов выпуска; workflow build/test не должен иметь OIDC
permissions. Отдельный publish job получает только проверенные артефакты,
`id-token: write` и использует официальный
[`pypa/gh-action-pypi-publish`](https://github.com/pypa/gh-action-pypi-publish)
без `password`/долгоживущего токена. По возможности закрепите action по
проверенному commit SHA. Автопубликация в текущем репозитории не включена.

## English

New distribution `aiogram-calendar-buttons`, module `aiogram_calendar_buttons`,
version `0.1.0`. Both public PyPI JSON and Simple Index returned 404 when checked;
this is not a reservation or guarantee. Review the package contents and MIT
license, use the reviewed **main** checkout, build into a fresh output directory,
run `twine check --strict`, and install the wheel and sdist in separate clean
venvs. See steps 1–2 for commands. The first release under the previous
package name is a separate PyPI distribution and will not be overwritten.

**TestPyPI is optional.** For a direct production release, log into a verified
PyPI account with 2FA and either configure Trusted Publishing or use an API token.
For the first new project a manual upload may need an account-scoped token;
revoke it after project creation and use project-scoped tokens later. Only
upload the freshly built `aiogram_calendar_buttons` wheel and sdist, after an
explicit publication decision:

```sh
uv run --locked twine upload --repository pypi "$RELEASE_DIST"/*
```

Use username `__token__` and a hidden token prompt or secure OS keyring, never
plaintext files, command-line flags containing secrets or chat. Verify the
production package listing, checksums and installation in a separate clean
environment. No upload is executed by building or running tests.

If you prefer, perform a TestPyPI upload first with separate account and token,
install dependencies from production PyPI before installing the test package
with `--index-url https://test.pypi.org/simple/ --no-deps`, then upload the same
reviewed artifacts to production. Avoid mixing indexes. For regular releases,
use a protected GitHub environment with OIDC Trusted Publishing, separate
build/test and publish jobs, and a pending publisher for the first release under
a new name. Never move an existing tag or overwrite version files. Nothing has
been published to PyPI under the new name by this change.

Official references:

- [PyPA Packaging Python Projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
- [Publishing to PyPI](https://docs.pypi.org/publishing/publishing-to-pypi/)
- [Twine authentication and checking](https://twine.readthedocs.io/en/stable/)
- [Create a project with an OIDC Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
- [Using a Trusted Publisher](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
