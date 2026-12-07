
from domain.compte import (
    Client,
    CompteCourant,
    CompteEpargne
)

# Création d'un client
client = Client(1, "Ola Abou", "olaabou@example.com")

# Création de deux comptes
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

# Association des comptes au client
client.ajouter_compte(courant)
client.ajouter_compte(epargne)

# Dépôt
courant.deposer(10000)

# Retrait
courant.retirer(5000)

# Virement
courant.virer(epargne, 20000)

print("Nombre de comptes :", len(client.consulter_comptes()))
print("Solde courant :", courant.solde)
print("Solde épargne :", epargne.solde)
print("Intérêts calculés :", epargne.calculer_interets())
