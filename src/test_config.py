"""Unit tests for the configuration manager."""

from pathlib import Path

import pytest

import config


VALID_CONFIG: str = """\
general:
  site_title: "Test Blog"
  site_url: "https://test.example"
  author: "Tester"
  posts_dir: "posts"
  build_dir: "build"
  assets_dir: "assets"
seo:
  robots_file: "seo/robots.txt"
languages:
  codes: [en, fr]
  reading_time_labels:
    en: "min read"
    fr: "min de lecture"
  last_edition_labels:
    en: "last edition"
    fr: "dernière mise à jour"
  back_labels:
    en: "Back"
    fr: "Retour"
  meta_descriptions:
    en: "Test blog in English."
    fr: "Blog de test en français."
  not_found_labels:
    en: "Page not found"
    fr: "Page introuvable"
  not_found_home_labels:
    en: "Go to homepage"
    fr: "Aller à l'accueil"
publish:
  default_timezone: "Europe/Brussels"
  default_publish_hour: 13
theme:
  template_file: "theme/template.html"
  style_file: "theme/style.css"
  favicon_emoji: "🌟"
"""

ORGANIZATION: str = """\
  organization:
    name: "Test Organization"
    logo: "https://test.example/logo.svg"
    same_as:
      - "https://profiles.example/test"
      - "https://social.example/test"
"""


def _write(tmp_path: Path, content: str) -> Path:
    cfg_path: Path = tmp_path / "config.yml"
    cfg_path.write_text(content)
    return cfg_path


def test_load_valid_config(tmp_path: Path) -> None:
    cfg: config.BlogConfig = config.load_config(_write(tmp_path, VALID_CONFIG))
    assert cfg.site_title == "Test Blog"
    assert cfg.site_url == "https://test.example"
    assert cfg.author == "Tester"
    assert cfg.favicon_emoji == "🌟"
    assert cfg.posts_dir == Path("posts")
    assert cfg.build_dir == Path("build")
    assert cfg.assets_dir == Path("assets")
    assert cfg.robots_file == Path("seo/robots.txt")
    assert cfg.organization is None
    assert cfg.open_graph_image is None
    assert cfg.languages == ["en", "fr"]
    assert cfg.reading_time_labels == {"en": "min read", "fr": "min de lecture"}
    assert cfg.last_edition_labels == {"en": "last edition", "fr": "dernière mise à jour"}
    assert cfg.back_labels == {"en": "Back", "fr": "Retour"}
    assert cfg.meta_descriptions == {
        "en": "Test blog in English.", "fr": "Blog de test en français."
    }
    assert cfg.not_found_labels == {"en": "Page not found", "fr": "Page introuvable"}
    assert cfg.not_found_home_labels == {
        "en": "Go to homepage", "fr": "Aller à l'accueil"
    }
    assert str(cfg.default_timezone) == "Europe/Brussels"
    assert cfg.default_publish_hour == 13
    assert cfg.template_file == Path("theme/template.html")
    assert cfg.style_file == Path("theme/style.css")


def test_load_organization(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace("seo:\n", "seo:\n" + ORGANIZATION)
    cfg: config.BlogConfig = config.load_config(_write(tmp_path, text))
    assert cfg.organization == config.OrganizationConfig(
        name="Test Organization",
        logo="https://test.example/logo.svg",
        same_as=["https://profiles.example/test", "https://social.example/test"],
    )


def test_load_open_graph_image_and_site_base_path(tmp_path: Path) -> None:
    image: str = "https://cdn.example/social.png?w=1200&h=630"
    text: str = VALID_CONFIG.replace("seo:\n", f'seo:\n  open_graph_image: "{image}"\n')
    text = text.replace("https://test.example", "http://test.example/blog/")
    cfg: config.BlogConfig = config.load_config(_write(tmp_path, text))
    assert cfg.site_url == "http://test.example/blog"
    assert cfg.open_graph_image == image


@pytest.mark.parametrize("field", ["open_graph_image", "open_graph_fallback_image"])
@pytest.mark.parametrize("image", ["/preview.png", "//example.com/preview.png",
                                   "ftp://example.com/preview.png", "https://", ""])
def test_reject_invalid_open_graph_image(tmp_path: Path, field: str, image: str) -> None:
    text: str = VALID_CONFIG.replace("seo:\n", f'seo:\n  {field}: "{image}"\n')
    with pytest.raises(config.ConfigError, match=rf"seo\.{field}.*absolute HTTP"):
        config.load_config(_write(tmp_path, text))


@pytest.mark.parametrize("site_url", ["test.example", "ftp://test.example",
                                      "https://test.example/?a=b", "https://test.example/#blog"])
def test_reject_invalid_site_base_url(tmp_path: Path, site_url: str) -> None:
    text: str = VALID_CONFIG.replace("https://test.example", site_url)
    with pytest.raises(config.ConfigError, match=r"general\.site_url"):
        config.load_config(_write(tmp_path, text))


@pytest.mark.parametrize(("original", "replacement", "field"), [
    ('name: "Test Organization"', 'name: " "', r"seo\.organization\.name"),
    ("https://test.example/logo.svg", "/logo.svg", r"seo\.organization\.logo"),
    ("https://profiles.example/test", "https://", r"seo\.organization\.same_as\[0\]"),
    ("https://social.example/test", "ftp://profiles.example/test", r"seo\.organization\.same_as"),
    (
        'same_as:\n      - "https://profiles.example/test"\n      - "https://social.example/test"',
        "same_as: []",
        r"seo\.organization\.same_as",
    ),
])
def test_reject_invalid_organization(
    tmp_path: Path, original: str, replacement: str, field: str
) -> None:
    text: str = VALID_CONFIG.replace("seo:\n", "seo:\n" + ORGANIZATION)
    with pytest.raises(config.ConfigError, match=field):
        config.load_config(_write(tmp_path, text.replace(original, replacement)))


def test_load_missing_file(tmp_path: Path) -> None:
    with pytest.raises(config.ConfigError, match="not found"):
        config.load_config(tmp_path / "missing.yml")


def test_load_missing_section(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace("general:", "general_oops:")
    with pytest.raises(config.ConfigError, match="Missing section 'general'"):
        config.load_config(_write(tmp_path, text))


def test_load_missing_field(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('  site_title: "Test Blog"\n', "")
    with pytest.raises(config.ConfigError, match="Missing field 'site_title'"):
        config.load_config(_write(tmp_path, text))


def test_load_missing_author(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('  author: "Tester"\n', "")
    with pytest.raises(config.ConfigError, match="Missing field 'author'"):
        config.load_config(_write(tmp_path, text))


def test_load_missing_favicon_emoji(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('  favicon_emoji: "🌟"\n', "")
    with pytest.raises(
        config.ConfigError, match="Missing field 'favicon_emoji'"
    ):
        config.load_config(_write(tmp_path, text))


def test_load_invalid_favicon_emoji_alpha(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('favicon_emoji: "🌟"', 'favicon_emoji: "x"')
    with pytest.raises(
        config.ConfigError, match="must be a single emoji character"
    ):
        config.load_config(_write(tmp_path, text))


def test_load_invalid_favicon_emoji_too_long(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace(
        'favicon_emoji: "🌟"', 'favicon_emoji: "🌟🌟🌟🌟🌟🌟🌟🌟🌟🌟"'
    )
    with pytest.raises(
        config.ConfigError, match="up to 8 codepoints"
    ):
        config.load_config(_write(tmp_path, text))


def test_load_invalid_favicon_emoji_whitespace(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('favicon_emoji: "🌟"', 'favicon_emoji: "🌟 "')
    with pytest.raises(
        config.ConfigError, match="must not contain whitespace"
    ):
        config.load_config(_write(tmp_path, text))


def test_load_missing_language_label(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('    fr: "min de lecture"\n', "")
    with pytest.raises(
        config.ConfigError, match="Missing label for language 'fr'"
    ):
        config.load_config(_write(tmp_path, text))


def test_load_missing_back_label(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('    fr: "Retour"\n', "")
    with pytest.raises(
        config.ConfigError, match="Missing label for language 'fr'"
    ):
        config.load_config(_write(tmp_path, text))


def test_load_missing_last_edition_label(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('    fr: "dernière mise à jour"\n', "")
    with pytest.raises(
        config.ConfigError,
        match=r"Missing label for language 'fr' in 'languages\.last_edition_labels'",
    ):
        config.load_config(_write(tmp_path, text))


def test_load_missing_meta_description(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('    fr: "Blog de test en français."\n', "")
    with pytest.raises(config.ConfigError, match="Missing label for language 'fr'"):
        config.load_config(_write(tmp_path, text))


def test_load_missing_not_found_label(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('    fr: "Page introuvable"\n', "")
    with pytest.raises(
        config.ConfigError, match="Missing label for language 'fr'"
    ):
        config.load_config(_write(tmp_path, text))


def test_load_missing_not_found_home_label(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace('    fr: "Aller à l\'accueil"\n', "")
    with pytest.raises(
        config.ConfigError, match="Missing label for language 'fr'"
    ):
        config.load_config(_write(tmp_path, text))


def test_load_invalid_timezone(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace("Europe/Brussels", "Mars/Olympus")
    with pytest.raises(config.ConfigError, match="Unknown timezone"):
        config.load_config(_write(tmp_path, text))


def test_load_invalid_publish_hour(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace("default_publish_hour: 13", "default_publish_hour: 42")
    with pytest.raises(config.ConfigError, match="between 0 and 23"):
        config.load_config(_write(tmp_path, text))


def test_load_empty_languages(tmp_path: Path) -> None:
    text: str = VALID_CONFIG.replace("codes: [en, fr]", "codes: []")
    with pytest.raises(config.ConfigError, match="non-empty list"):
        config.load_config(_write(tmp_path, text))


def test_load_invalid_yaml(tmp_path: Path) -> None:
    cfg_path: Path = tmp_path / "bad.yml"
    cfg_path.write_text("general: : :\n  - not valid")
    with pytest.raises(config.ConfigError, match="Could not parse YAML"):
        config.load_config(cfg_path)


def test_default_config_file_is_valid() -> None:
    """The shipped config/config.yml must load without errors."""
    project_root: Path = Path(__file__).resolve().parent.parent
    cfg: config.BlogConfig = config.load_config(project_root / "config" / "config.yml")
    assert cfg.languages == ["en", "fr", "nl"]
    assert cfg.site_title
