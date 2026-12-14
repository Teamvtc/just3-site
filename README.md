# just3.fr

Le site de JUST 3 : chaque matin à 8 h, 3 infos. Pas plus.

Le site se reconstruit tout seul (GitHub Actions, `.github/workflows/site.yml`) à partir des éditions du dépôt `Teamvtc/just3`, chaque matin après 8 h (heure de Paris).

- `site.py` : lit les éditions, écrit le site dans `_site/`.
- `modele.html` : la page (accueil, archives, méthode, mentions légales).
- `polices/` : Anton et Inter, hébergées sur le site.

Construire à la main : `JUST3=../just3 SORTIE=_site python3 site.py`

## Reel test Instagram

`reel_test.py` (lancé par `.github/workflows/reel-test.yml`) programme chaque matin dans Buffer le Reel test du jour, montré seulement aux non-abonnés, à 18 h. Il lit la vidéo `reels/actu-DATE.mp4` et la légende `editions/DATE/legende-instagram.txt` du dépôt `Teamvtc/just3`. La clé de l'API Buffer est le secret `BUFFER_API_KEY` du dépôt (Settings → Secrets and variables → Actions) ; elle n'est écrite nulle part ailleurs.
