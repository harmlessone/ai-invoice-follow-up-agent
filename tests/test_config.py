import pytest

from invoice_agent.config import load_settings


def test_development_defaults():
    settings = load_settings({})
    assert settings.max_reminders == 3
    assert settings.environment == "development"


def test_production_requires_long_secrets():
    with pytest.raises(ValueError, match="API_KEY"):
        load_settings({"ENVIRONMENT": "production"})


def test_production_configuration():
    settings = load_settings(
        {
            "ENVIRONMENT": "production",
            "API_KEY": "a" * 32,
            "WEBHOOK_SECRET": "b" * 32,
            "IDENTITY_KEY": "c" * 32,
        }
    )
    assert settings.is_production


@pytest.mark.parametrize(
    "values,match",
    [
        ({"ENVIRONMENT": "invalid"}, "ENVIRONMENT"),
        ({"MAX_REMINDERS": "x"}, "integer"),
        ({"MAX_REQUEST_BYTES": "1"}, "1024"),
    ],
)
def test_invalid_configuration(values, match):
    with pytest.raises(ValueError, match=match):
        load_settings(values)
