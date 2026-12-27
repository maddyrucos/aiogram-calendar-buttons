# Development rules

OpenSpec defines the public behavior. Update requirements and tests with any
change to render, callback wire format, security checks, localization, or package
API. Public API is typed; preserve `py.typed` in the wheel. No token, bot startup,
network calls or business database integration in the library itself. Tests use
in-process aiogram updates and mock Telegram methods. Do not publish/release to
PyPI without explicit maintainer approval. Keep package version in sync and use
an isolated install of built artifacts before a release.
