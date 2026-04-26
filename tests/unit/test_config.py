from core.config import AppConfig


def test_appconfig_defaults():
    cfg = AppConfig.from_toml()
    assert cfg.policy.downloads_age_days == 30
    assert cfg.archive.compression == "zip"
