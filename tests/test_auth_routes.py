import pytest
from backend import create_app
from backend import db as _db


@pytest.fixture(scope='module')
def test_client():
    flask_app = create_app(debug=True)

    # Flask stellt einen Weg bereit, um Tests mit einem Client durchzuführen.
    testing_client = flask_app.test_client()

    # Einen Anwendungskontext für die Tests erstellen
    ctx = flask_app.app_context()
    ctx.push()

    yield testing_client  # dies ist, wo die Testausführung erfolgt

    ctx.pop()


@pytest.fixture(scope='module')
def init_database():
    # Erstellen der Datenbank und der Datenbanktabellen
    _db.create_all()

    yield _db  # dies ist, wo die Testausführung erfolgt

    _db.drop_all()


def test_login_page(test_client):
    """
        Testen, ob Loginseite zugänglich ist.
        """
    response = test_client.get('/login')
    assert response.status_code == 200


def test_logout_page(test_client):
    """
        Testen, ob Logoutseite zugänglich ist.
        """
    response = test_client.get('/logout')
    assert response.status_code == 302  # Weiterleitung


