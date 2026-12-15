"""Programme dans Buffer le Reel test Instagram du jour (montré seulement aux non-abonnés).

Lancé par GitHub Actions (.github/workflows/reel-test.yml). Le connecteur Buffer de Claude ne sait pas
cocher « Trial reel » ; l'API de Buffer, si : trialReelGraduationStrategy = manual.
Variables : BUFFER_API_KEY (secret GitHub, jamais écrit ailleurs), JUST3 (dossier du dépôt just3),
DATE (facultatif, AAAA-MM-JJ), BROUILLON=1 pour un essai en brouillon.
"""
import os, sys, json, datetime, urllib.request, urllib.error
from zoneinfo import ZoneInfo

API = 'https://api.buffer.com'
INSTAGRAM = '6b1494658541f09ecb5da098'  # @just3.actu
PARIS = ZoneInfo('Europe/Paris')

cle = os.environ.get('BUFFER_API_KEY', '').strip()
if not cle:
    sys.exit('BUFFER_API_KEY manquante (secret GitHub du dépôt just3-site)')
R = os.environ.get('JUST3', 'just3')
brouillon = os.environ.get('BROUILLON') == '1'
# TRIAL=oui : Reel test (non-abonnés seulement, 200 abonnés minimum) ; TRIAL=non : Reel classique hors grille
essai = os.environ.get('TRIAL', 'oui').strip().lower() == 'oui'
maintenant = datetime.datetime.now(PARIS)
d = (os.environ.get('DATE') or '').strip() or maintenant.date().isoformat()
marque = f'reels-test/{d}.json'

if os.path.exists(marque) and not brouillon:
    print('Reel test déjà programmé pour', d); sys.exit(0)
depart = datetime.datetime.fromisoformat(f'{d} 18:00').replace(tzinfo=PARIS)
if not brouillon and maintenant > depart - datetime.timedelta(minutes=20):
    print('Trop tard pour programmer le Reel test de', d); sys.exit(0)

video = f'https://teamvtc.github.io/just3/reels/actu-{d}.mp4'
try:
    urllib.request.urlopen(urllib.request.Request(video, method='HEAD'), timeout=30)
except urllib.error.URLError as err:
    print('Vidéo pas encore en ligne :', video, err); sys.exit(0)

fl = f'{R}/editions/{d}/legende-instagram.txt'
if os.path.exists(fl):
    legende = open(fl, encoding='utf-8').read().strip()
elif brouillon:
    legende = 'ESSAI Reel test (brouillon, à supprimer)'
else:
    print('Légende pas encore écrite :', fl); sys.exit(0)

entree = {
    'channelId': INSTAGRAM, 'text': legende, 'schedulingType': 'automatic',
    'mode': 'customScheduled', 'dueAt': depart.astimezone(datetime.timezone.utc).isoformat().replace('+00:00', 'Z'),
    'saveToDraft': brouillon, 'aiAssisted': True,
    'assets': [{'video': {'url': video, 'metadata': {'thumbnailOffset': 2000}}}],
    'metadata': {'instagram': {'type': 'reel', 'shouldShareToFeed': False, 'isAiGenerated': True}},
}
if essai:
    entree['metadata']['instagram']['trialReelGraduationStrategy'] = 'manual'
requete = '''mutation Programmer($input: CreatePostInput!) {
  createPost(input: $input) {
    __typename
    ... on PostActionSuccess { post { id status dueAt metadata { __typename ... on InstagramPostMetadata { type shouldShareToFeed trialReelGraduationStrategy } } } }
    ... on MutationError { message }
  }
}'''
corps = json.dumps({'query': requete, 'variables': {'input': entree}}).encode()
req = urllib.request.Request(API, data=corps, headers={
    'Authorization': f'Bearer {cle}', 'Content-Type': 'application/json', 'User-Agent': 'just3-site'})
try:
    rep = json.load(urllib.request.urlopen(req, timeout=60))
except urllib.error.HTTPError as err:
    sys.exit(f'Buffer a refusé la requête : HTTP {err.code} {err.read()[:500]!r}')

if rep.get('errors'):
    sys.exit('Erreur GraphQL : ' + json.dumps(rep['errors'], ensure_ascii=False)[:800])
res = rep['data']['createPost']
if res.get('__typename') != 'PostActionSuccess':
    sys.exit('Buffer a refusé le Reel test : ' + json.dumps(res, ensure_ascii=False))
post = res['post']
meta = post.get('metadata') or {}
print(json.dumps(post, ensure_ascii=False))
if essai and meta.get('trialReelGraduationStrategy') != 'manual':
    sys.exit("ATTENTION : Buffer n'a pas gardé l'option Trial reel (manual). Supprimer ce post dans Buffer : " + post['id'])
if not brouillon:
    os.makedirs('reels-test', exist_ok=True)
    json.dump({'date': d, 'post': post['id'], 'dueAt': post.get('dueAt')}, open(marque, 'w'), ensure_ascii=False)
print('Reel test' if essai else 'Reel classique (hors grille)', 'en brouillon' if brouillon else 'programmé', 'pour', d, '18 h :', post['id'])
