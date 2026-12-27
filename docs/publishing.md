# Publish on PyPI / Публикация на PyPI

[Русский](#русский) · [English](#english)

## Русский

### 1. Проверить название, исходники и версию

Предлагаемое имя distribution `maddyrucos-aiogram-calendar`, импорт Python
`maddyrucos_aiogram_calendar`. Проверка публичного JSON API PyPI
`https://pypi.org/pypi/maddyrucos-aiogram-calendar/json` 27.12.2026 вернула
404: на тот момент публичный проект с таким именем не найден. Это **не
резервирование, не разрешение на имя и не гарантия его доступности** к моменту
публикации. Проверьте повторно; PyPI также применяет правила именования.
Если имя изменится, обновите `project.name`, команды установки и release docs.

После ревью/слияния feature-ветки убедитесь, что исходники, README, MIT LICENSE,
`py.typed`, зависимости, URL репозитория и версия `0.1.0` готовы к публичному
распространению. PyPI-публикация делает содержимое wheel/sdist публичным даже
при закрытом GitHub. Не включайте рабочие данные и токены. Сверьте версии в
`pyproject.toml` и `__init__.py`. При следующем релизе увеличьте version по
SemVer/PEP 440, обновите `uv.lock`, повторите проверки; PyPI запрещает заменять
уже загруженные файлы тем же именем/версией.

### 2. Собрать и проверить артефакты

Из чистого checkout проверенного коммита, в отдельном окружении. Не загружайте
старые файлы из `dist`; используйте свежий каталог.

```bash
uv sync --locked
uv run --locked ruff check src tests
uv run --locked pytest
RELEASE_DIST=$(mktemp -d)
uv run --locked python -m build --outdir "$RELEASE_DIST"
uv run --locked twine check --strict "$RELEASE_DIST"/*
ls -lh "$RELEASE_DIST"
```

Ожидаются один `.tar.gz` (sdist) и универсальный `.whl` (pure Python). Проверьте
список файлов обоих артефактов и установку колеса в совершенно новом venv:

```bash
RELEASE_TEST=$(mktemp -d)
python3 -m venv "$RELEASE_TEST/venv"
"$RELEASE_TEST/venv/bin/python" -m pip install "$RELEASE_DIST"/*.whl
(cd "$RELEASE_TEST" && "$RELEASE_TEST/venv/bin/python" -c \
 'from maddyrucos_aiogram_calendar import InlineCalendar; print(InlineCalendar().render(2026, 2).inline_keyboard[0][0].text)')
```

Проверьте также установку из sdist в другом свежем venv и убедитесь, что тесты
не используют checkout вместо установленного пакета. Для выпусков держите
архивы и их SHA-256 отдельно от исходного дерева. Не копируйте реальные токены
в терминальные аргументы, скрипты или историю команд.

### 3. Сначала TestPyPI (учебный отдельный индекс)

Зарегистрируйтесь/авторизуйтесь на [test.pypi.org](https://test.pypi.org/),
подтвердите email и настройте 2FA. Создайте API token там же либо настройте
Trusted Publishing. Для первой загрузки вручную, если проект ещё не существует,
может потребоваться account-scoped token; отзовите его после регистрации
и используйте project-scoped token для последующих выпусков. Храните в
защищённом менеджере секретов или системном keyring; не в `.pypirc` открытым
текстом, Git, чате или CLI-аргументах. Twine умеет запросить токен скрыто.

Только когда проверены содержимое, имя, версия и вы действительно хотите
разместить пакет на тестовом индексе, выполните:

```bash
uv run --locked twine upload --repository testpypi "$RELEASE_DIST"/*
# Username: __token__
# Password: API token TestPyPI; вводится в скрытом prompt.
```

PyPI/TestPyPI имеют отдельные аккаунты/токены. Проверка установки из TestPyPI
без смешивания индексов (не добавляйте `--extra-index-url` для обхода ошибок):

```bash
TEST_INSTALL=$(mktemp -d)
python3 -m venv "$TEST_INSTALL/venv"
"$TEST_INSTALL/venv/bin/python" -m pip install 'aiogram>=3.32,<4'
"$TEST_INSTALL/venv/bin/python" -m pip install --no-deps \
  --index-url https://test.pypi.org/simple/ maddyrucos-aiogram-calendar==0.1.0
(cd "$TEST_INSTALL" && "$TEST_INSTALL/venv/bin/python" -c \
 'import maddyrucos_aiogram_calendar; print(maddyrucos_aiogram_calendar.__version__)')
```

### 4. Первый выпуск production PyPI

Отдельно на [pypi.org](https://pypi.org/) создайте/авторизуйте аккаунт,
подтвердите email, включите 2FA. Используйте Trusted Publisher или API token.
Для токена используйте `__token__` как username, сам секрет — hidden prompt
или безопасный keyring, например `keyring set https://upload.pypi.org/legacy/ __token__`
(токен вводится скрыто; убедитесь, что ваш backend keyring защищён).

После проверки TestPyPI и разрешения на публичный релиз загружайте **те же**
проверенные wheel/sdist, не пересобирая их скрыто:

```bash
uv run --locked twine upload --repository pypi "$RELEASE_DIST"/*
```

Проверьте страницу проекта и оба файла, страницу версии, sha256 и pip-установку
в чистом venv из основного индекса. Тег `v0.1.0` привяжите к проверенному коммиту,
обновите release notes. Если загрузка завершилась частично/с таймаутом, сначала
проверьте PyPI и хэши каждого файла; не делайте слепых повторов.

### 5. Предпочтительный постоянный способ — Trusted Publishing

OIDC не требует постоянного PyPI токена в GitHub. В настройках аккаунта PyPI
создайте [pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
для первого выпуска, а для уже существующего проекта — обычный publisher.
Укажите **точное** имя пакета, owner `maddyrucos`, репозиторий
`calendar_inline_keyboard_aiogram2`, выбранный файл workflow (например
`release.yml`) и защищённое GitHub environment `pypi`. Не переименовывайте
репозиторий/файл без обновления этой настройки. Настройте ручное подтверждение
публикации и ограничение тегов/веток в environment. Pending publisher не
резервирует имя до успешной публикации.

В будущей CI-схеме отдельный build/test job без OIDC формирует артефакты, а
отдельный publish job получает только проверенные artifacts, использует
`id-token: write` и официальный
[`pypa/gh-action-pypi-publish`](https://github.com/pypa/gh-action-pypi-publish)
без `password`/долгоживущего токена. По возможности закрепите action по
проверенному commit SHA. Не предоставляйте publish permissions на PR или
непроверенный код; environment должен ограничивать исполнение. Проверенный
workflow можно добавить как отдельное изменение после явного решения о
публичной публикации. В этой ветке нет auto-publish workflow и не выполнялось
ни TestPyPI, ни production upload.

## English

Provisional distribution `maddyrucos-aiogram-calendar`, import
`maddyrucos_aiogram_calendar`, version `0.1.0`. Public PyPI JSON returned 404
on 2026-12-27; this is not a reservation or guarantee. Review package contents
and MIT license, merge the reviewed source, use an unused version, build in a
fresh directory, run `twine check --strict`, and install both wheel and sdist
in separate clean venvs. See steps 1–2 above for executable commands.

Create independent verified accounts on TestPyPI and PyPI, configure 2FA and
use separate access tokens or Trusted Publishers. For a manual first upload,
a new account-scoped token might be needed; revoke it after project creation
and use a project-scoped token afterwards. Use secure hidden prompts or the
OS credential store, never paste tokens into chat, repo files, command-line
arguments, or plaintext configuration.

After an explicit release decision, upload reviewed artifacts to TestPyPI
first (`twine upload --repository testpypi ...`), then install the test package
using `--index-url https://test.pypi.org/simple/ --no-deps` with dependencies
installed previously from production PyPI. Avoid mixed untrusted indexes.
Upload the exact same tested artifacts to production (`twine upload
--repository pypi ...`), verify listing and hashes and install in a clean venv.
The package is not released yet; no credentials have been requested or stored.

Prefer GitHub OIDC Trusted Publishing for regular releases: create a pending
publisher for the first release, configure exact repository/workflow/environment
identity, use a protected release environment and separate build/test and
publish jobs. `id-token: write` belongs only to the reviewed publish job. Use
PyPA's official publishing action with no long-lived token. No auto-publishing
workflow is enabled here. Uploads are public and version files cannot be silently
replaced, so future fixes require a new version and verification.

Official references:

- [PyPA Packaging Python Projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
- [Publishing to PyPI](https://docs.pypi.org/publishing/publishing-to-pypi/)
- [Twine authentication and checking](https://twine.readthedocs.io/en/stable/)
- [Create a project with an OIDC Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
- [Using a Trusted Publisher](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
