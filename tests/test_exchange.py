
from unittest.mock import patch
import requests

from services.exchange import call_exchange_api


def test_fallback_taux_change():
    with patch(
        "services.exchange.requests.get",
        side_effect=requests.exceptions.ConnectionError(
            "API indisponible"
        )
    ):
        taux = call_exchange_api("USD")

        assert taux["base_code"] == "USD"
        assert "EUR" in taux["rates"]
        assert taux["rates"]["EUR"] > 0
