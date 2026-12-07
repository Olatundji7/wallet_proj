
from unittest.mock import patch
import requests

from services.exchange import call_exchange_api

print("--- TEST DU FICHIER DE SECOURS ---")

with patch(
    "services.exchange.requests.get",
    side_effect=requests.exceptions.ConnectionError("API indisponible")
):
    try:
        taux = call_exchange_api("USD")

        print("Secours fonctionnel !")
        print("Devise :", taux["base_code"])
        print("Taux EUR :", taux["rates"]["EUR"])

    except Exception as erreur:
        print("Échec du secours :", repr(erreur))
