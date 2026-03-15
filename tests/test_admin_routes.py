import pytest
from backend import create_app
from backend import db as _db


# Fixture für die Flask-Anwendung
@pytest.fixture(scope='module')
def app():
    """
    Erstellt eine Instanz der Flask-Anwendung für die Tests.
    """
    app = create_app(debug=True)
    return app


# Fixture für den Testclient
@pytest.fixture(scope='module')
def test_client(app):
    """
    Erstellt einen Testclient für die Flask-Anwendung.
    """
    with app.app_context():
        # Flask stellt einen Weg bereit, um Tests mit einem Client durchzuführen.
        testing_client = app.test_client()

        yield testing_client  # dies ist, wo die Testausführung erfolgt


# Fixture für die Initialisierung der Datenbank
@pytest.fixture(scope='module')
def init_database():
    """
    Erstellt die Datenbank und die Datenbanktabellen für Tests.
    """
    _db.create_all()
    yield _db  # dies ist, wo die Testausführung erfolgt
    _db.drop_all()


def login_for_test(test_client):
    """
    Hilfsfunktion zum Simulieren einer Anmeldung
    :param test_client:
    :return:
    """
    with test_client:
        # funktioniert nur im Testmodus (create_app(debug=True))
        test_client.post('/login', data={'username': 'user', 'password': 'passwort'})


def logout_for_test(test_client):
    """
    Hilfsfunktion zum Simulieren einer Abmeldung
    :param test_client:
    :return:
    """
    with test_client:
        # funktioniert nur im Testmodus (create_app(debug=True))
        test_client.get('/logout')


def test_index(test_client):
    """
    Testen, ob die Homepage zugänglich ist.
    """
    response = test_client.get("/")
    assert response.status_code == 302 or response.status_code == 308, "Erwartet wurde eine Weiterleitung (302), " \
                                        "da keine gültige Session vorhanden ist"
    login_for_test(test_client)  # Simuliert eine gültige Login-Session
    response = test_client.get("/admin")
    assert response.status_code == 200, "Erwartet wurde ein Erfolg (200), da eine gültige Session vorhanden ist"
    logout_for_test(test_client)


def test_checkSession(test_client):
    """
    Testen, ob die checkSession-Route zugänglich ist.
    """
    logout_for_test(test_client)
    response = test_client.get('/admin/api/v1/checkSession')

    assert response.status_code == 302, "Erwartet wurde eine Weiterleitung (302), " \
                                        "da keine gültige Session vorhanden ist"
    login_for_test(test_client)  # Simuliert eine gültige Login-Session
    response = test_client.get("/admin/api/v1/checkSession")
    assert response.status_code == 200, "Erwartet wurde ein Erfolg (200), da eine gültige Session vorhanden ist"
    logout_for_test(test_client)


