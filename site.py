"""Construit le site just3.fr à partir des éditions du dépôt teamvtc/just3.

Lancé par GitHub Actions chaque matin après 8 h (voir .github/workflows/site.yml), ou à la main :
    JUST3=../just3 SORTIE=_site python3 site.py
Une édition n'apparaît qu'à partir de 8 h (heure de Paris) le jour de sa publication.
"""
import json, re, sys, glob, os, shutil, subprocess, datetime, hashlib, urllib.parse
from zoneinfo import ZoneInfo

ICI = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.environ.get('JUST3', os.path.join(ICI, '..', 'just3')))
OUT = os.path.abspath(os.environ.get('SORTIE', os.path.join(ICI, '_site')))
sys.path.insert(0, os.path.join(R, 'moteur'))
from just3 import ICONES, C, HBG, HINK  # noqa: E402

NB, NNB = ' ', ' '
DEBUT = '2026-12-07'
JOURS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
        'septembre', 'octobre', 'novembre', 'décembre']
SIGLES = {'STAT': 'STAT News', 'ASH': 'Société américaine d’hématologie'}


def ty(t):
    """Typographie française : apostrophes courbes, espaces insécables."""
    t = t.replace("'", '’')
    t = re.sub(r' ([:;!?»])', NNB + r'\1', t)
    t = re.sub(r'« ', '«' + NB, t)
    t = re.sub(r'(\d) (\d{3})', r'\1' + NNB + r'\2', t)
    t = re.sub(r'(\d) (h|%|€|°C|km|ans?|mois|secondes|minutes|heures|jours?|semaines|milliards?|millions?'
               r'|voix|points?|euros|dollars|personnes|habitants)(?![\w])', r'\1' + NB + r'\2', t)
    t = re.sub(r'(\d) à (\d)', r'\1' + NB + 'à' + NB + r'\2', t)
    return t


def srcs(t):
    return ', '.join(SIGLES.get(x.strip(), x.strip()) for x in t.split(','))


def dessin(d, k):
    """Dessin de l'info k (dessin-1.jpg à dessin-3.jpg, à partir du 16/12), contrôlé puis réencodé en deux tailles.
    Un fichier absent, vide, abîmé ou au mauvais format renvoie None : la carte garde son affichage sans dessin.
    Le nom contient une empreinte du fichier, pour qu'un dessin changé ne reste pas en cache."""
    f = f'{R}/editions/{d}/dessin-{k + 1}.jpg'
    try:
        if not os.path.isfile(f) or os.path.getsize(f) < 2000:
            return None
        w, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                        'stream=width,height', '-of', 'csv=p=0', f], capture_output=True, text=True,
                                       timeout=30, check=True).stdout.split(',')[:2])
        if abs(w / h - 15 / 4) > 0.04:
            raise ValueError(f'{w}×{h} au lieu du rapport 15/4')
        base = f'img/dessins/{d}-{k + 1}-{hashlib.sha1(open(f, "rb").read()).hexdigest()[:8]}'
        os.makedirs(f'{OUT}/img/dessins', exist_ok=True)
        for larg, suf in ((1620, ''), (810, '-810')):
            subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-err_detect', 'explode', '-y', '-i', f,
                            '-vf', f'scale={larg}:-2', '-q:v', '3', f'{OUT}/{base}{suf}.jpg'],
                           check=True, timeout=60, capture_output=True)
        return {'g': base + '.jpg', 'p': base + '-810.jpg'}
    except Exception as err:  # un dessin ne doit jamais faire échouer la construction du site
        print(f'::warning::dessin {d} n°{k + 1} ignoré : {str(err)[:120]}')
        return None


def dessins(d):
    """Les 3 dessins d'une édition, ou aucun : jamais une édition à moitié dessinée."""
    dz = [dessin(d, k) for k in range(3)]
    if all(dz):
        return dz
    if any(dz):
        print(f'::warning::édition {d} : {sum(1 for x in dz if x)} dessin(s) valide(s) sur 3, affichée sans dessin')
        for x in dz:
            for c in (x or {}).values():
                if os.path.exists(f'{OUT}/{c}'):
                    os.remove(f'{OUT}/{c}')
    return [None, None, None]


def ico(n):
    return (f'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">{ICONES[n]}</svg>')


if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(f'{OUT}/img')

maintenant = datetime.datetime.now(ZoneInfo('Europe/Paris'))
limite = maintenant.date().isoformat() if maintenant.hour >= 8 else (maintenant.date() - datetime.timedelta(days=1)).isoformat()

eds = []
for f in sorted(glob.glob(f'{R}/editions/20*/actu.json')):
    d = f.split('/')[-2]
    if d < DEBUT or d > limite:
        continue
    e = json.load(open(f, encoding='utf-8'))
    dt = datetime.date.fromisoformat(d)
    lf = f'{R}/editions/{d}/liens.json'
    liens = json.load(open(lf, encoding='utf-8')) if os.path.exists(lf) else None
    mots = sum(len((i['s'] + ' ' + i.get('d', '')).split()) for i in e['infos'])
    dz = dessins(d)
    court = f'{JOURS[dt.weekday()]} {dt.day}{NB}{MOIS[dt.month - 1]}'
    eds.append({
        'd': d, 'n': len(eds) + 1, 'court': court, 'dl': f'{court} {dt.year}',
        'mois': f'{MOIS[dt.month - 1]} {dt.year}', 'lec': max(1, round(mots / 220)),
        'infos': [{
            'w': ty(i['word']), 's': ty(i['s']), 'det': ty(i.get('d', '')), 'src': ty(srcs(i['src'])),
            'ic': ico(i['ic']), 'corr': i.get('corr'), 'dz': dz[k] if k < 3 else None,
            'l': [{'m': ty(l['media']), 't': ty(l['titre']), 'u': l['url'],
                   'a': bool(l.get('abonnes')), 'en': bool(l.get('anglais'))} for l in liens[k]]
            if liens and k < len(liens) else []
        } for k, i in enumerate(e['infos'])]})
eds.reverse()
if not eds:
    sys.exit('aucune édition à publier')
der = eds[0]['d']

shutil.copytree(os.path.join(ICI, 'polices'), f'{OUT}/polices')
couv = f'{R}/editions/{der}/actu-instagram-1.jpg'
if os.path.exists(couv):
    shutil.copy(couv, f'{OUT}/img/couverture.jpg')

video = None
src = f'{R}/reels/actu-{der}.mp4'
if os.path.exists(src):
    shutil.copy(src, f'{OUT}/video-{der}.mp4')
    try:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '5', '-i', src, '-frames:v', '1',
                        '-vf', 'scale=600:-2', '-q:v', '4', f'{OUT}/img/video-{der}.jpg'], check=True)
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src],
                                   capture_output=True, text=True, check=True).stdout)
        video = {'d': der, 'src': f'video-{der}.mp4', 'poster': f'img/video-{der}.jpg', 'duree': round(dur)}
    except (OSError, subprocess.CalledProcessError, ValueError) as err:
        print('vidéo ignorée :', err)

# Favicon : l'anneau tricolore et le 3
fav = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="31" fill="{HBG}"/>'
       f'<g fill="none" stroke-width="12"><path stroke="{C[0][0]}" d="M32 8A24 24 0 0 1 52.78 44"/>'
       f'<path stroke="{C[1][0]}" d="M52.78 44A24 24 0 0 1 11.22 44"/><path stroke="{C[2][0]}" d="M11.22 44A24 24 0 0 1 32 8"/></g>'
       f'<text x="32" y="41" text-anchor="middle" font-family="Impact,Arial Narrow,sans-serif" font-size="25" fill="{HINK}">3</text></svg>')
favicon = 'data:image/svg+xml,' + urllib.parse.quote(fav)

page = open(os.path.join(ICI, 'modele.html'), encoding='utf-8').read()
page = (page.replace('__DATA__', json.dumps(eds, ensure_ascii=False))
            .replace('__VIDEO__', json.dumps(video, ensure_ascii=False))
            .replace('__FAVICON__', favicon).replace('__HBG__', HBG).replace('__HINK__', HINK))
for k in range(3):
    page = page.replace(f'__F{k}__', C[k][0]).replace(f'__C{k}__', C[k][1])
assert '__' not in re.sub(r'<script>.*?</script>', '', page, flags=re.S), 'marqueur oublié'
open(f'{OUT}/index.html', 'w', encoding='utf-8').write(page)
shutil.copy(f'{OUT}/index.html', f'{OUT}/404.html')
open(f'{OUT}/CNAME', 'w').write('just3.fr\n')
nd = sum(1 for e in eds for i in e['infos'] if i['dz'])
print(len(eds), 'éditions ; dernière', der, '; vidéo', video and video['duree'], 's ;', nd, 'dessins')
