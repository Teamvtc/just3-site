# just3.fr

Le site de JUST 3 : chaque matin à 8 h, 3 infos. Pas plus.

Le site se reconstruit tout seul (GitHub Actions, `.github/workflows/site.yml`) à partir des éditions du dépôt `Teamvtc/just3`, chaque matin après 8 h (heure de Paris).

- `site.py` : lit les éditions, écrit le site dans `_site/`.
- `modele.html` : la page (accueil, archives, méthode, mentions légales).
- `polices/` : Anton et Inter, hébergées sur le site.

Construire à la main : `JUST3=../just3 SORTIE=_site python3 site.py`
