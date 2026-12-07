
from domain.compte import CompteCourant

# Compte source en USD
source = CompteCourant(
    compte_id=1,
    user_id=1,
    solde=500,
    devise="USD"
)

# Compte destinataire en XOF
destination = CompteCourant(
    compte_id=2,
    user_id=1,
    solde=10000,
    devise="XOF"
)

print("AVANT LE VIREMENT")
print("Source :", source.solde, source.devise)
print("Destination :", destination.solde, destination.devise)

resultat = source.virer(destination, 100)

print("\nRESULTAT DU VIREMENT")
for cle, valeur in resultat.items():
    print(f"{cle} : {valeur}")

print("\nAPRES LE VIREMENT")
print("Source :", source.solde, source.devise)
print("Destination :", destination.solde, destination.devise)
