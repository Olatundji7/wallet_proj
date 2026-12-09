
from unittest.mock import patch

from domain.compte import CompteCourant


def test_virement_multidevise():
    source = CompteCourant(
        compte_id=1,
        user_id=1,
        solde=500,
        devise="USD"
    )

    destination = CompteCourant(
        compte_id=2,
        user_id=1,
        solde=10000,
        devise="XOF"
    )

    taux_fictif = {
        "base_code": "USD",
        "rates": {
            "XOF": 600
        }
    }

    with patch(
        "domain.compte.call_exchange_api",
        return_value=taux_fictif
    ):
        source.virer(destination, 100)

    assert source.solde == 400
    assert destination.solde == 70000
