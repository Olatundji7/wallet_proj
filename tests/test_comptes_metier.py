
from domain.compte import (
    Client,
    CompteCourant,
    CompteEpargne
)


def test_operations_comptes():
    client = Client(1, "Ola Abou", "olaabou@example.com")

    courant = CompteCourant(
        compte_id=101,
        user_id=1,
        solde=100000,
        overdraft_limit=20000
    )

    epargne = CompteEpargne(
        compte_id=102,
        user_id=1,
        solde=50000,
        interest_rate=2
    )

    client.ajouter_compte(courant)
    client.ajouter_compte(epargne)

    courant.deposer(10000)
    assert courant.solde == 110000

    courant.retirer(5000)
    assert courant.solde == 105000

    courant.virer(epargne, 20000)

    assert courant.solde == 85000
    assert epargne.solde == 70000

    assert len(client.consulter_comptes()) == 2

    assert epargne.calculer_interets() > 0
