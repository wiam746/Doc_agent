"""Tests unitaires pour la configuration."""

import os
from unittest.mock import patch


def test_postgres_dsn_format():
    env = {
        "ANTHROPIC_API_KEY": "sk-ant-test",
        "POSTGRES_PASSWORD": "secret",
        "POSTGRES_USER": "user",
        "POSTGRES_HOST": "localhost",
        "POSTGRES_PORT": "5432",
        "POSTGRES_DB": "testdb",
    }
    with patch.dict(os.environ, env, clear=True):
        # Réimporte pour forcer la relecture de l'env
        import importlib

        import app.core.config as cfg

        importlib.reload(cfg)
        cfg.get_settings.cache_clear()
        settings = cfg.get_settings()
        assert "user" in settings.postgres_dsn
        assert "localhost" in settings.postgres_dsn
        assert "testdb" in settings.postgres_dsn


def test_is_production_false_by_default():
    env = {
        "ANTHROPIC_API_KEY": "sk-ant-test",
        "POSTGRES_PASSWORD": "secret",
        "APP_ENV": "development",
    }
    with patch.dict(os.environ, env, clear=True):
        import importlib

        import app.core.config as cfg

        importlib.reload(cfg)
        cfg.get_settings.cache_clear()
        settings = cfg.get_settings()
        assert not settings.is_production


def test_is_production_true():
    env = {
        "ANTHROPIC_API_KEY": "sk-ant-test",
        "POSTGRES_PASSWORD": "secret",
        "APP_ENV": "production",
    }
    with patch.dict(os.environ, env, clear=True):
        import importlib

        import app.core.config as cfg

        importlib.reload(cfg)
        cfg.get_settings.cache_clear()
        settings = cfg.get_settings()
        assert settings.is_production
