
import json
import logging
from pathlib import Path

import requests

from dependencies.helpers import EXCHANGE_RATE


logger = logging.getLogger(__name__)

# Dossier contenant les fichiers de secours
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def get_fallback_file(currency: str) -> Path:
    """Retourne le fichier de secours correspondant à une devise."""
    return DATA_DIR / f"exchange_rates_{currency.upper()}.json"


def call_exchange_api(currency: str) -> dict:
    """
    Récupère les taux de change depuis l'API.
    En cas d'indisponibilité, utilise le dernier taux sauvegardé.
    """

    currency = currency.upper()

    if len(currency) != 3 or not currency.isalpha():
        raise ValueError("Code devise invalide.")

    if not EXCHANGE_RATE:
        raise ValueError("EXCHANGE_RATE_URL n'est pas configurée.")

    fallback_file = get_fallback_file(currency)

    # 1. Tentative de récupération depuis l'API
    try:
        exchange_url = f"{EXCHANGE_RATE.rstrip('/')}/{currency}"

        logger.info("Récupération des taux : %s", exchange_url)

        response = requests.get(exchange_url, timeout=5)
        response.raise_for_status()

        data = response.json()

        if data.get("result") != "success":
            raise ValueError("L'API a retourné une réponse invalide.")

        if not isinstance(data.get("rates"), dict):
            raise ValueError("Les taux de change sont absents.")

        # 2. Sauvegarder les taux pour une utilisation ultérieure
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        fallback_file.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

        logger.info("Taux sauvegardés dans %s", fallback_file)

        return data

    except (requests.RequestException, ValueError, OSError) as error:

        logger.warning(
            "API de change indisponible : %s",
            error
        )

        # 3. Utiliser le fichier de secours
        if fallback_file.exists():
            try:
                data = json.loads(
                    fallback_file.read_text(encoding="utf-8")
                )

                if (
                    data.get("result") == "success"
                    and isinstance(data.get("rates"), dict)
                ):
                    logger.warning("Utilisation des taux de secours.")
                    return data

            except (json.JSONDecodeError, OSError):
                logger.exception("Fichier de secours illisible.")

        raise RuntimeError(
            f"Impossible de récupérer les taux pour {currency}. "
            "L'API est indisponible et aucun fichier de secours valide "
            "n'existe."
        ) from error
