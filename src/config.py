"""Configuration manager for the blog engine.

Reads, validates, and exposes settings from a YAML configuration file.
Centralizes all blog settings so the engine is reusable for other blogs
without changes to the source code.
"""

import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import SplitResult, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import yaml


class ConfigError(Exception):
    """Raised when the configuration file is missing or invalid."""


@dataclass(frozen=True)
class OrganizationConfig:
    name: str
    logo: str
    same_as: list[str]


@dataclass(frozen=True)
class BlogConfig:
    site_title: str
    site_url: str
    author: str
    posts_dir: Path
    build_dir: Path
    assets_dir: Path
    robots_file: Path
    languages: list[str]
    reading_time_labels: dict[str, str]
    last_edition_labels: dict[str, str]
    back_labels: dict[str, str]
    meta_descriptions: dict[str, str]
    not_found_labels: dict[str, str]
    not_found_home_labels: dict[str, str]
    default_timezone: ZoneInfo
    default_publish_hour: int
    template_file: Path
    style_file: Path
    favicon_emoji: str
    organization: OrganizationConfig | None = None
    open_graph_image: str | None = None
    open_graph_fallback_image: str | None = None


def _require_section(data: dict[str, Any], section: str) -> dict[str, Any]:
    if section not in data:
        raise ConfigError(
            f"Missing section '{section}' in configuration. "
            f"Add a top-level '{section}:' block to the YAML file."
        )
    value: Any = data[section]
    if not isinstance(value, dict):
        raise ConfigError(
            f"Section '{section}' must be a mapping, got {type(value).__name__}."
        )
    return value


def _require_field(section: dict[str, Any], section_name: str, field: str) -> Any:
    if field not in section or section[field] is None:
        raise ConfigError(
            f"Missing field '{field}' in section '{section_name}'. "
            f"Add '{field}: <value>' under the '{section_name}:' block."
        )
    return section[field]


def _require_str(section: dict[str, Any], section_name: str, field: str) -> str:
    value: Any = _require_field(section, section_name, field)
    if not isinstance(value, str) or not value:
        raise ConfigError(
            f"Field '{section_name}.{field}' must be a non-empty string."
        )
    return value


def _require_int(section: dict[str, Any], section_name: str, field: str) -> int:
    value: Any = _require_field(section, section_name, field)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ConfigError(
            f"Field '{section_name}.{field}' must be an integer."
        )
    return value


def _require_lang_map(
    section: dict[str, Any],
    section_name: str,
    field: str,
    languages: list[str],
) -> dict[str, str]:
    value: Any = _require_field(section, section_name, field)
    if not isinstance(value, dict):
        raise ConfigError(
            f"Field '{section_name}.{field}' must be a mapping of language code to label."
        )
    result: dict[str, str] = {}
    for lang in languages:
        if lang not in value:
            raise ConfigError(
                f"Missing label for language '{lang}' in '{section_name}.{field}'. "
                f"Add '{lang}: <label>' under '{section_name}.{field}'."
            )
        label: Any = value[lang]
        if not isinstance(label, str) or not label:
            raise ConfigError(
                f"Label '{section_name}.{field}.{lang}' must be a non-empty string."
            )
        result[lang] = label
    return result


def _validate_favicon_emoji(value: str) -> str:
    """Validate that ``value`` is a single emoji grapheme cluster."""
    if any(c.isspace() for c in value):
        raise ConfigError(
            "Field 'theme.favicon_emoji' must not contain whitespace."
        )
    if len(value) > 8:
        raise ConfigError(
            "Field 'theme.favicon_emoji' must be a single emoji "
            "(up to 8 codepoints for ZWJ sequences)."
        )
    if not any(unicodedata.category(c).startswith("S") for c in value):
        raise ConfigError(
            "Field 'theme.favicon_emoji' must be a single emoji character "
            f"(got {value!r})."
        )
    return value


def _parse_timezone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError as exc:
        raise ConfigError(
            f"Unknown timezone '{name}' in 'publish.default_timezone'. "
            f"Use an IANA timezone identifier such as 'Europe/Brussels' or 'UTC'."
        ) from exc


def _require_http_url(value: Any, field: str) -> str:
    if isinstance(value, str) and not any(char.isspace() for char in value):
        try:
            parts: SplitResult = urlsplit(value)
            if parts.scheme in ("http", "https") and parts.hostname:
                return value
        except ValueError as exc:
            raise ConfigError(f"'{field}' must be an absolute HTTP(S) URL.") from exc
    raise ConfigError(f"'{field}' must be an absolute HTTP(S) URL.")


def _load_organization(seo: dict[str, Any]) -> OrganizationConfig | None:
    if "organization" not in seo:
        return None
    organization: dict[str, Any] = _require_section(seo, "organization")
    field: str = "seo.organization"
    name: str = _require_str(organization, field, "name").strip()
    if not name:
        raise ConfigError(f"Field '{field}.name' must be a non-empty string.")
    logo: str = _require_http_url(_require_field(organization, field, "logo"), f"{field}.logo")
    profiles: Any = _require_field(organization, field, "same_as")
    if not isinstance(profiles, list) or not profiles:
        raise ConfigError(f"Field '{field}.same_as' must be a non-empty list of official URLs.")
    same_as: list[str] = [
        _require_http_url(profile, f"{field}.same_as[{index}]")
        for index, profile in enumerate(profiles)
    ]
    return OrganizationConfig(name=name, logo=logo, same_as=same_as)


def load_config(config_path: Path) -> BlogConfig:
    """Read and validate a configuration file. Raises ConfigError on failure."""
    if not config_path.is_file():
        raise ConfigError(
            f"Configuration file not found: {config_path}. "
            f"Create it or pass a different path with --config."
        )
    raw_text: str = config_path.read_text(encoding="utf-8")
    try:
        data: Any = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise ConfigError(
            f"Could not parse YAML in {config_path}: {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise ConfigError(
            f"Configuration root in {config_path} must be a mapping."
        )

    general: dict[str, Any] = _require_section(data, "general")
    seo: dict[str, Any] = _require_section(data, "seo")
    languages_section: dict[str, Any] = _require_section(data, "languages")
    publish: dict[str, Any] = _require_section(data, "publish")
    theme: dict[str, Any] = _require_section(data, "theme")

    site_title: str = _require_str(general, "general", "site_title")
    site_url: str = _require_http_url(
        _require_field(general, "general", "site_url"), "general.site_url"
    ).rstrip("/")
    if "?" in site_url or "#" in site_url:
        raise ConfigError("'general.site_url' must not contain a query or fragment.")
    author: str = _require_str(general, "general", "author")
    posts_dir: Path = Path(_require_str(general, "general", "posts_dir"))
    build_dir: Path = Path(_require_str(general, "general", "build_dir"))
    assets_dir: Path = Path(_require_str(general, "general", "assets_dir"))

    robots_file: Path = Path(_require_str(seo, "seo", "robots_file"))
    open_graph_image: str | None = None
    if "open_graph_image" in seo:
        open_graph_image = _require_http_url(seo["open_graph_image"], "seo.open_graph_image")
    open_graph_fallback_image: str | None = None
    if "open_graph_fallback_image" in seo:
        open_graph_fallback_image = _require_http_url(
            seo["open_graph_fallback_image"], "seo.open_graph_fallback_image"
        )

    codes_value: Any = _require_field(languages_section, "languages", "codes")
    if not isinstance(codes_value, list) or not codes_value:
        raise ConfigError(
            "Field 'languages.codes' must be a non-empty list of language codes."
        )
    languages: list[str] = []
    for entry in codes_value:
        if not isinstance(entry, str) or not entry:
            raise ConfigError(
                "Each entry in 'languages.codes' must be a non-empty string."
            )
        languages.append(entry)

    reading_time_labels: dict[str, str] = _require_lang_map(
        languages_section, "languages", "reading_time_labels", languages
    )
    last_edition_labels: dict[str, str] = _require_lang_map(
        languages_section, "languages", "last_edition_labels", languages
    )
    back_labels: dict[str, str] = _require_lang_map(
        languages_section, "languages", "back_labels", languages
    )
    meta_descriptions: dict[str, str] = _require_lang_map(
        languages_section, "languages", "meta_descriptions", languages
    )
    not_found_labels: dict[str, str] = _require_lang_map(
        languages_section, "languages", "not_found_labels", languages
    )
    not_found_home_labels: dict[str, str] = _require_lang_map(
        languages_section, "languages", "not_found_home_labels", languages
    )

    timezone_name: str = _require_str(publish, "publish", "default_timezone")
    default_timezone: ZoneInfo = _parse_timezone(timezone_name)
    default_publish_hour: int = _require_int(publish, "publish", "default_publish_hour")
    if not 0 <= default_publish_hour <= 23:
        raise ConfigError(
            "Field 'publish.default_publish_hour' must be between 0 and 23."
        )

    template_file: Path = Path(_require_str(theme, "theme", "template_file"))
    style_file: Path = Path(_require_str(theme, "theme", "style_file"))
    favicon_emoji: str = _validate_favicon_emoji(
        _require_str(theme, "theme", "favicon_emoji")
    )

    return BlogConfig(
        site_title=site_title,
        site_url=site_url,
        author=author,
        favicon_emoji=favicon_emoji,
        posts_dir=posts_dir,
        build_dir=build_dir,
        assets_dir=assets_dir,
        robots_file=robots_file,
        languages=languages,
        reading_time_labels=reading_time_labels,
        last_edition_labels=last_edition_labels,
        back_labels=back_labels,
        meta_descriptions=meta_descriptions,
        not_found_labels=not_found_labels,
        not_found_home_labels=not_found_home_labels,
        default_timezone=default_timezone,
        default_publish_hour=default_publish_hour,
        template_file=template_file,
        style_file=style_file,
        organization=_load_organization(seo),
        open_graph_image=open_graph_image,
        open_graph_fallback_image=open_graph_fallback_image,
    )
