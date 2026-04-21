import pytest


@pytest.mark.django_db
def test_admin_login_accessible(client):
    response = client.get("/admin/login/")
    assert response.status_code == 200


def test_settings_language():
    from django.conf import settings

    assert settings.LANGUAGE_CODE == "es-mx"
    assert settings.TIME_ZONE == "America/Mexico_City"
