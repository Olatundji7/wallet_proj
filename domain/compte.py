
from datetime import datetime
from decimal import Decimal
from abc import ABC, abstractmethod
from services.exchange import call_exchange_api


class Compte(ABC):
    """Classe de base représentant un compte bancaire."""

    def __init__(
        self,
        compte_id: int,
        user_id: int,
        solde: float = 0,
        devise: str = "EUR"
    ):
        montant = Decimal(str(solde))

        if montant < 0:
            raise ValueError("Le solde initial ne peut pas être négatif.")

        self.compte_id = compte_id
        self.user_id = user_id
        self._solde = montant
        self.devise = devise
        self.created_at = datetime.now()

    @property
    def solde(self):
        """Permet de consulter le solde sans le modifier directement."""
        return self._solde

    def deposer(self, montant: float):
        montant = Decimal(str(montant))

        if montant <= 0:
            raise ValueError("Le dépôt doit être positif.")

        self._solde += montant
        return self._solde

    def _debiter(self, montant: Decimal):
        if montant <= 0:
            raise ValueError("Le montant doit être positif.")

        if self._solde - montant < self.solde_minimum:
            raise ValueError("Solde minimum dépassé.")

        self._solde -= montant

    @property
    @abstractmethod
    def solde_minimum(self):
        """Solde minimum autorisé par le type de compte."""
        pass

    def retirer(self, montant: float):
        montant = Decimal(str(montant))
        self._debiter(montant)
        return self._solde

    
    def virer(self, destination, montant: float):
        montant = Decimal(str(montant))

        if not isinstance(destination, Compte):
            raise ValueError("Compte destinataire invalide.")

        if destination is self:
            raise ValueError("Impossible de virer vers le même compte.")

        if montant <= 0:
            raise ValueError("Le montant doit être positif.")

        # Vérifier que le compte source peut effectuer le débit.
        if self._solde - montant < self.solde_minimum:
            raise ValueError("Solde minimum dépassé.")

        # Virement dans la même devise : aucune conversion.
        if destination.devise == self.devise:
            montant_recu = montant
            taux = Decimal("1")

        else:
            # Récupérer les taux de change de la devise source.
            taux_data = call_exchange_api(self.devise)

            if taux_data.get("base_code") != self.devise:
                raise ValueError("La devise de base retournée est incorrecte.")

            taux_destination = taux_data["rates"].get(destination.devise)

            if taux_destination is None:
                raise ValueError(
                    f"Taux indisponible pour {destination.devise}."
                )

            taux = Decimal(str(taux_destination))
            montant_recu = montant * taux

            # Arrondir à deux décimales.
            montant_recu = montant_recu.quantize(Decimal("0.01"))

        # Effectuer les opérations seulement après validation.
        self._solde -= montant
        destination._solde += montant_recu

        return {
            "montant_envoye": montant,
            "devise_source": self.devise,
            "montant_recu": montant_recu,
            "devise_destination": destination.devise,
            "taux_change": taux,
            "solde_source": self._solde,
            "solde_destination": destination._solde
        }


class CompteCourant(Compte):
    """Compte courant autorisant un découvert limité."""

    def __init__(
        self,
        compte_id: int,
        user_id: int,
        solde: float = 0,
        overdraft_limit: float = 0,
        devise: str = "EUR"
    ):
        self.overdraft_limit = Decimal(str(overdraft_limit))

        if self.overdraft_limit < 0:
            raise ValueError("Le découvert autorisé ne peut pas être négatif.")

        super().__init__(compte_id, user_id, solde, devise)

    @property
    def solde_minimum(self):
        return -self.overdraft_limit


class CompteEpargne(Compte):
    """Compte épargne ne permettant pas de découvert."""

    def __init__(
        self,
        compte_id: int,
        user_id: int,
        solde: float = 0,
        interest_rate: float = 0.02,
        devise: str = "EUR"
    ):
        self.interest_rate = Decimal(str(interest_rate))

        if self.interest_rate < 0:
            raise ValueError("Le taux d'intérêt ne peut pas être négatif.")

        super().__init__(compte_id, user_id, solde, devise)

    @property
    def solde_minimum(self):
        return Decimal("0")

    def calculer_interets(self):
        interets = self._solde * self.interest_rate / Decimal("100")
        return interets

    def appliquer_interets(self):
        interets = self.calculer_interets()
        self._solde += interets
        return interets


class Client:
    """Client possédant un ou plusieurs comptes."""

    def __init__(
        self,
        client_id: int,
        nom: str,
        email: str
    ):
        self.client_id = client_id
        self.nom = nom
        self.email = email
        self.comptes = []

    def ajouter_compte(self, compte: Compte):
        if not isinstance(compte, Compte):
            raise ValueError("Le compte doit être un compte bancaire valide.")

        if compte.user_id != self.client_id:
            raise ValueError("Ce compte appartient à un autre client.")

        if any(c.compte_id == compte.compte_id for c in self.comptes):
            raise ValueError("Ce compte est déjà enregistré.")

        self.comptes.append(compte)

    def consulter_comptes(self):
        return self.comptes
