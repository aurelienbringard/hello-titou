#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build French phrase translations and spoken lead-ins for Découvrir (word + phrase)."""
from __future__ import annotations
import json, re, sys, collections, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))
import build_discover_fr as frlib

CONTENT = frlib.CONTENT
frlib.MASC.add('sourire')
frlib.MASC.add('plaisir')
def _load_mm():
    p = ROOT / "phrase_fr_mymemory.json"
    if p.exists():
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            return {}
    return {}
MYMEMORY = _load_mm()

def polish_fr(s, src=""):
    s = (s or "").strip()
    if not s:
        return s
    s = s.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
    s = s.replace(" ,", ",").replace(" .", ".").replace(" !", "!").replace(" ?", "?")
    if src.strip().endswith("?") and not s.endswith("?"):
        s = s.rstrip(".!") + " ?"
    elif src.strip().endswith("!") and not s.endswith("!"):
        s = s.rstrip(".") + " !"
    elif src[:1].isupper() and src.strip().endswith(".") and not s.endswith((".", "!", "?")):
        s = s + "."
    if src[:1].isupper() or src.strip().endswith((".", "!", "?")):
        s = s[0].upper() + s[1:] if s else s
    return s

def looks_anglicized(s: str) -> bool:
    """True if the 'French' still contains leftover English."""
    if not s:
        return True
    if re.search(r"\b(the|is|are|was|were|will|live|lives|use|uses|used|buy|buys|bought|number|time|ship's)\b", s, re.I):
        return True
    if re.search(r"\bA [a-zàâäéèêëïîôùûüç]", s):
        return True
    if re.search(r"\bTHE\b", s):
        return True
    if "'" in s and re.search(r"[A-Za-z]+'s\b", s):
        return True
    return False

def slug(text: str, lang: str) -> str:
    return frlib.slug(text, lang)

def lower(s: str) -> str:
    return (s or "").strip().casefold()

def cap_first(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return s
    return s[0].upper() + s[1:]

def strip_punct(s: str) -> str:
    return re.sub(r"[.!?…]+$", "", (s or "").strip()).strip()

def spoken_fr(it: dict, theme_id: str) -> str:
    spoken, _ = frlib.speak_fr(it.get("fr") or "", it.get("en") or "", theme_id, it.get("id") or "")
    return spoken

def drop_art(spoken: str) -> str:
    s = (spoken or "").strip()
    return frlib.ART_RE.sub("", s, count=1).strip() or s

def indef_of(spoken: str) -> str:
    s = (spoken or "").strip()
    if not s:
        return s
    m = frlib.ART_RE.match(s)
    rest = frlib.ART_RE.sub("", s, count=1).strip() if m else s
    if not rest:
        return s
    art = (m.group(1).lower() if m else "")
    first = rest.split()[0]
    if art in {"les ", "des "}:
        return "des " + rest
    if art in {"du ", "de la ", "de l'", "de l’"}:
        return s  # leave partitive
    # gender from definite article when present, else from head noun
    if art in {"la ", "une "}:
        return "une " + rest
    if art in {"le ", "un "}:
        return "un " + rest
    if art in {"l'", "l’"}:
        g = frlib.gender_of(frlib.head_noun(rest)[0] or first)
        return ("une " if g == "f" else "un ") + rest
    # no article originally
    head, firstw, pl = frlib.head_noun(rest)
    if pl:
        return "des " + rest
    g = frlib.gender_of(head or firstw)
    if frlib.starts_with_vowel_sound(firstw) or frlib.starts_with_vowel_sound(rest):
        # still un/une, not l' for indefinite
        return ("une " if g == "f" else "un ") + rest
    return ("une " if g == "f" else "un ") + rest

# English adjectives: (position, masc, fem, masc_pl, fem_pl)
# position: "before" (BAGS-like) or "after"
ADJ = {}
def _adj(keys, pos, m, f=None, mp=None, fp=None):
    f = f if f is not None else m
    mp = mp if mp is not None else (m + "s" if not m.endswith("s") else m)
    fp = fp if fp is not None else (f + "s" if not f.endswith("s") else f)
    for k in keys.split("|"):
        ADJ[k] = (pos, m, f, mp, fp)

_adj("big|great|large", "before", "grand", "grande", "grands", "grandes")
_adj("little|small|tiny", "before", "petit", "petite", "petits", "petites")
_adj("pretty", "before", "joli", "jolie", "jolis", "jolies")
_adj("beautiful|handsome", "before", "beau", "belle", "beaux", "belles")
_adj("good|nice", "before", "bon", "bonne", "bons", "bonnes")
_adj("bad", "before", "mauvais", "mauvaise", "mauvais", "mauvaises")
_adj("new", "before", "nouveau", "nouvelle", "nouveaux", "nouvelles")
_adj("old", "before", "vieux", "vieille", "vieux", "vieilles")
_adj("young", "before", "jeune", "jeune", "jeunes", "jeunes")
_adj("long", "before", "long", "longue", "longs", "longues")
_adj("short", "after", "court", "courte", "courts", "courtes")
_adj("tall", "after", "grand", "grande", "grands", "grandes")
_adj("slow", "after", "lent", "lente", "lents", "lentes")
_adj("fast|quick", "after", "rapide", "rapide", "rapides", "rapides")
_adj("spiky", "after", "piquant", "piquante", "piquants", "piquantes")
_adj("colourful|colorful", "after", "coloré", "colorée", "colorés", "colorées")
_adj("green", "after", "vert", "verte", "verts", "vertes")
_adj("red", "after", "rouge", "rouge", "rouges", "rouges")
_adj("blue", "after", "bleu", "bleue", "bleus", "bleues")
_adj("yellow", "after", "jaune", "jaune", "jaunes", "jaunes")
_adj("orange", "after", "orange", "orange", "oranges", "oranges")
_adj("pink", "after", "rose", "rose", "roses", "roses")
_adj("purple|violet", "after", "violet", "violette", "violets", "violettes")
_adj("black", "after", "noir", "noire", "noirs", "noires")
_adj("white", "after", "blanc", "blanche", "blancs", "blanches")
_adj("brown", "after", "marron", "marron", "marron", "marron")
_adj("grey|gray", "after", "gris", "grise", "gris", "grises")
_adj("gold|golden", "after", "doré", "dorée", "dorés", "dorées")
_adj("hot", "after", "chaud", "chaude", "chauds", "chaudes")
_adj("cold", "after", "froid", "froide", "froids", "froides")
_adj("warm", "after", "chaud", "chaude", "chauds", "chaudes")
_adj("cool", "after", "frais", "fraîche", "frais", "fraîches")
_adj("wet", "after", "mouillé", "mouillée", "mouillés", "mouillées")
_adj("dry", "after", "sec", "sèche", "secs", "sèches")
_adj("soft", "after", "doux", "douce", "doux", "douces")
_adj("hard", "after", "dur", "dure", "durs", "dures")
_adj("loud", "after", "bruyant", "bruyante", "bruyants", "bruyantes")
_adj("quiet", "after", "calme", "calme", "calmes", "calmes")
_adj("happy", "after", "heureux", "heureuse", "heureux", "heureuses")
_adj("sad", "after", "triste", "triste", "tristes", "tristes")
_adj("scary|frightening|afraid", "after", "effrayant", "effrayante", "effrayants", "effrayantes")
_adj("cute", "after", "mignon", "mignonne", "mignons", "mignonnes")
_adj("strong", "after", "fort", "forte", "forts", "fortes")
_adj("weak", "after", "faible", "faible", "faibles", "faibles")
_adj("heavy", "after", "lourd", "lourde", "lourds", "lourdes")
_adj("light", "after", "léger", "légère", "légers", "légères")
_adj("high", "after", "haut", "haute", "hauts", "hautes")
_adj("low", "after", "bas", "basse", "bas", "basses")
_adj("deep", "after", "profond", "profonde", "profonds", "profondes")
_adj("sweet", "after", "sucré", "sucrée", "sucrés", "sucrées")
_adj("sour", "after", "acide", "acide", "acides", "acides")
_adj("salty", "after", "salé", "salée", "salés", "salées")
_adj("fresh", "after", "frais", "fraîche", "frais", "fraîches")
_adj("dirty", "after", "sale", "sale", "sales", "sales")
_adj("clean", "after", "propre", "propre", "propres", "propres")
_adj("round", "after", "rond", "ronde", "ronds", "rondes")
_adj("square", "after", "carré", "carrée", "carrés", "carrées")
_adj("shiny", "after", "brillant", "brillante", "brillants", "brillantes")
_adj("dark", "after", "sombre", "sombre", "sombres", "sombres")
_adj("bright", "after", "brillant", "brillante", "brillants", "brillantes")
_adj("hungry", "after", "affamé", "affamée", "affamés", "affamées")
_adj("thirsty", "after", "assoiffé", "assoiffée", "assoiffés", "assoiffées")
_adj("tired", "after", "fatigué", "fatiguée", "fatigués", "fatiguées")
_adj("sleepy", "after", "endormi", "endormie", "endormis", "endormies")
_adj("funny", "after", "drôle", "drôle", "drôles", "drôles")
_adj("silly", "after", "bête", "bête", "bêtes", "bêtes")
_adj("kind", "after", "gentil", "gentille", "gentils", "gentilles")
_adj("brave", "after", "courageux", "courageuse", "courageux", "courageuses")
_adj("careful", "after", "prudent", "prudente", "prudents", "prudentes")
_adj("full", "after", "plein", "pleine", "pleins", "pleines")
_adj("empty", "after", "vide", "vide", "vides", "vides")
_adj("open", "after", "ouvert", "ouverte", "ouverts", "ouvertes")
_adj("closed|shut", "after", "fermé", "fermée", "fermés", "fermées")
_adj("broken", "after", "cassé", "cassée", "cassés", "cassées")
_adj("wild", "after", "sauvage", "sauvage", "sauvages", "sauvages")
_adj("tame", "after", "domestique", "domestique", "domestiques", "domestiques")
_adj("magic|magical", "after", "magique", "magique", "magiques", "magiques")
_adj("special", "after", "spécial", "spéciale", "spéciaux", "spéciales")
_adj("favorite|favourite", "before", "préféré", "préférée", "préférés", "préférées")
_adj("best", "before", "meilleur", "meilleure", "meilleurs", "meilleures")
_adj("happy", "after", "heureux", "heureuse", "heureux", "heureuses")
_adj("fluffy", "after", "tout doux", "toute douce", "tout doux", "toutes douces")
_adj("furry", "after", "tout doux", "toute douce", "tout doux", "toutes douces")
_adj("spotted", "after", "tacheté", "tachetée", "tachetés", "tachetées")
_adj("striped", "after", "rayé", "rayée", "rayés", "rayées")
_adj("huge|enormous", "before", "énorme", "énorme", "énormes", "énormes")
_adj("tiny", "before", "tout petit", "toute petite", "tout petits", "toutes petites")
# tiny already in little - overwrite ok? I set tiny as petit earlier then overwritten. Use petit for tiny is fine.
# re-set tiny as petit (clearer for kids)
_adj("tiny", "before", "petit", "petite", "petits", "petites")
_adj("rescue", "after-of", "de secours", "de secours", "de secours", "de secours")
_adj("police", "after-of", "de police", "de police", "de police", "de police")
_adj("fire", "after-of", "de pompiers", "de pompiers", "de pompiers", "de pompiers")
_adj("wooden", "after", "en bois", "en bois", "en bois", "en bois")
_adj("plastic", "after", "en plastique", "en plastique", "en plastique", "en plastique")
_adj("metal", "after", "en métal", "en métal", "en métal", "en métal")
_adj("golden", "after", "doré", "dorée", "dorés", "dorées")
_adj("silver", "after", "argenté", "argentée", "argentés", "argentées")
_adj("hungry", "after", "affamé", "affamée", "affamés", "affamées")
_adj("yummy|delicious|tasty", "after", "délicieux", "délicieuse", "délicieux", "délicieuses")
_adj("salty", "after", "salé", "salée", "salés", "salées")
_adj("spicy", "after", "épicé", "épicée", "épicés", "épicées")
_adj("juicy", "after", "juteux", "juteuse", "juteux", "juteuses")
_adj("crispy|crunchy", "after", "croustillant", "croustillante", "croustillants", "croustillantes")
_adj("sticky", "after", "collant", "collante", "collants", "collantes")
_adj("slippery", "after", "glissant", "glissante", "glissants", "glissantes")
_adj("sharp", "after", "pointu", "pointue", "pointus", "pointues")
_adj("smooth", "after", "lisse", "lisse", "lisses", "lisses")
_adj("rough", "after", "rugueux", "rugueuse", "rugueux", "rugueuses")
_adj("narrow", "after", "étroit", "étroite", "étroits", "étroites")
_adj("wide", "after", "large", "large", "larges", "larges")
_adj("thick", "after", "épais", "épaisse", "épais", "épaisses")
_adj("thin", "after", "mince", "mince", "minces", "minces")
_adj("busy", "after", "occupé", "occupée", "occupés", "occupées")
_adj("lazy", "after", "paresseux", "paresseuse", "paresseux", "paresseuses")
_adj("clever|smart", "after", "malin", "maline", "malins", "malines")
_adj("noisy", "after", "bruyant", "bruyante", "bruyants", "bruyantes")
_adj("silent", "after", "silencieux", "silencieuse", "silencieux", "silencieuses")
_adj("friendly", "after", "gentil", "gentille", "gentils", "gentilles")
_adj("angry", "after", "en colère", "en colère", "en colère", "en colère")
_adj("scared", "after", "effrayé", "effrayée", "effrayés", "effrayées")
_adj("excited", "after", "tout excité", "toute excitée", "tout excités", "toutes excitées")
_adj("proud", "after", "fier", "fière", "fiers", "fières")
_adj("sick", "after", "malade", "malade", "malades", "malades")
_adj("healthy", "after", "en forme", "en forme", "en forme", "en forme")
_adj("safe", "after", "en sécurité", "en sécurité", "en sécurité", "en sécurité")
_adj("dangerous", "after", "dangereux", "dangereuse", "dangereux", "dangereuses")
_adj("funny", "after", "drôle", "drôle", "drôles", "drôles")
_adj("rainbow", "after", "arc-en-ciel", "arc-en-ciel", "arc-en-ciel", "arc-en-ciel")

_adj("fierce", "after", "féroce", "féroce", "féroces", "féroces")
_adj("hairy", "after", "poilu", "poilue", "poilus", "poilues")
_adj("wise", "after", "sage", "sage", "sages", "sages")
_adj("sneaky", "after", "sournois", "sournoise", "sournois", "sournoises")
_adj("stinky|smelly", "after", "puant", "puante", "puants", "puantes")
_adj("shy", "after", "timide", "timide", "timides", "timides")
_adj("snowy", "after", "enneigé", "enneigée", "enneigés", "enneigées")
_adj("jumping", "after", "qui saute", "qui saute", "qui sautent", "qui sautent")
_adj("playful", "after", "joueur", "joueuse", "joueurs", "joueuses")
_adj("annoying", "after", "agaçant", "agaçante", "agaçants", "agaçantes")
_adj("brave", "after", "courageux", "courageuse", "courageux", "courageuses")
_adj("baby", "before", "bébé", "bébé", "bébés", "bébés")
_adj("little", "before", "petit", "petite", "petits", "petites")
_adj("giant", "before", "géant", "géante", "géants", "géantes")
_adj("tiny", "before", "tout petit", "toute petite", "tout petits", "toutes petites")
_adj("sleepy", "after", "endormi", "endormie", "endormis", "endormies")
_adj("hungry", "after", "affamé", "affamée", "affamés", "affamées")
_adj("thirsty", "after", "assoiffé", "assoiffée", "assoiffés", "assoiffées")
_adj("funny", "after", "drôle", "drôle", "drôles", "drôles")
_adj("silly", "after", "bête", "bête", "bêtes", "bêtes")
_adj("clever|smart", "after", "malin", "maline", "malins", "malines")
_adj("kind", "after", "gentil", "gentille", "gentils", "gentilles")
_adj("mean", "after", "méchant", "méchante", "méchants", "méchantes")
_adj("grumpy", "after", "grognon", "grognon", "grognons", "grognons")
_adj("cuddly", "after", "câlin", "câline", "câlins", "câlines")
_adj("fuzzy", "after", "tout doux", "toute douce", "tout doux", "toutes douces")
_adj("spiky", "after", "piquant", "piquante", "piquants", "piquantes")
_adj("prickly", "after", "piquant", "piquante", "piquants", "piquantes")
_adj("slim", "after", "mince", "mince", "minces", "minces")
_adj("fat", "after", "gros", "grosse", "gros", "grosses")
_adj("chubby", "after", "rondouillard", "rondouillarde", "rondouillards", "rondouillardes")
_adj("skinny", "after", "maigre", "maigre", "maigres", "maigres")
_adj("huge|enormous|gigantic", "before", "énorme", "énorme", "énormes", "énormes")
_adj("tiny", "before", "minuscule", "minuscule", "minuscules", "minuscules")
_adj("mighty", "after", "puissant", "puissante", "puissants", "puissantes")
_adj("gentle", "after", "doux", "douce", "doux", "douces")
_adj("wild", "after", "sauvage", "sauvage", "sauvages", "sauvages")
_adj("tame", "after", "apprivoisé", "apprivoisée", "apprivoisés", "apprivoisées")
_adj("lost", "after", "perdu", "perdue", "perdus", "perdues")
_adj("found", "after", "trouvé", "trouvée", "trouvés", "trouvées")
_adj("stuck", "after", "coincé", "coincée", "coincés", "coincées")
_adj("broken", "after", "cassé", "cassée", "cassés", "cassées")
_adj("happy", "after", "heureux", "heureuse", "heureux", "heureuses")
_adj("sad", "after", "triste", "triste", "tristes", "tristes")
_adj("scared|afraid", "after", "effrayé", "effrayée", "effrayés", "effrayées")
_adj("scary", "after", "effrayant", "effrayante", "effrayants", "effrayantes")
_adj("funny", "after", "drôle", "drôle", "drôles", "drôles")
_adj("yummy|delicious|tasty", "after", "délicieux", "délicieuse", "délicieux", "délicieuses")
_adj("frozen", "after", "gelé", "gelée", "gelés", "gelées")
_adj("melted", "after", "fondu", "fondue", "fondus", "fondues")
_adj("icy", "after", "glacé", "glacée", "glacés", "glacées")
_adj("sunny", "after", "ensoleillé", "ensoleillée", "ensoleillés", "ensoleillées")
_adj("rainy", "after", "pluvieux", "pluvieuse", "pluvieux", "pluvieuses")
_adj("windy", "after", "venteux", "venteuse", "venteux", "venteuses")
_adj("cloudy", "after", "nuageux", "nuageuse", "nuageux", "nuageuses")
_adj("stormy", "after", "orageux", "orageuse", "orageux", "orageuses")
_adj("foggy", "after", "brumeux", "brumeuse", "brumeux", "brumeuses")
_adj("muddy", "after", "boueux", "boueuse", "boueux", "boueuses")
_adj("sandy", "after", "sableux", "sableuse", "sableux", "sableuses")
_adj("rocky", "after", "rocheux", "rocheuse", "rocheux", "rocheuses")
_adj("steep", "after", "raide", "raide", "raides", "raides")
_adj("flat", "after", "plat", "plate", "plats", "plates")
_adj("deep", "after", "profond", "profonde", "profonds", "profondes")
_adj("shallow", "after", "peu profond", "peu profonde", "peu profonds", "peu profondes")
_adj("empty", "after", "vide", "vide", "vides", "vides")
_adj("full", "after", "plein", "pleine", "pleins", "pleines")
_adj("heavy", "after", "lourd", "lourde", "lourds", "lourdes")
_adj("light", "after", "léger", "légère", "légers", "légères")
_adj("soft", "after", "doux", "douce", "doux", "douces")
_adj("hard", "after", "dur", "dure", "durs", "dures")
_adj("sharp", "after", "tranchant", "tranchante", "tranchants", "tranchantes")
_adj("pointy", "after", "pointu", "pointue", "pointus", "pointues")
_adj("smooth", "after", "lisse", "lisse", "lisses", "lisses")
_adj("rough", "after", "rugueux", "rugueuse", "rugueux", "rugueuses")
_adj("wet", "after", "mouillé", "mouillée", "mouillés", "mouillées")
_adj("dry", "after", "sec", "sèche", "secs", "sèches")
_adj("clean", "after", "propre", "propre", "propres", "propres")
_adj("dirty", "after", "sale", "sale", "sales", "sales")
_adj("new", "before", "nouveau", "nouvelle", "nouveaux", "nouvelles")
_adj("old", "before", "vieux", "vieille", "vieux", "vieilles")
_adj("young", "before", "jeune", "jeune", "jeunes", "jeunes")
_adj("ancient", "after", "ancien", "ancienne", "anciens", "anciennes")
_adj("modern", "after", "moderne", "moderne", "modernes", "modernes")
_adj("magic|magical", "after", "magique", "magique", "magiques", "magiques")
_adj("special", "after", "spécial", "spéciale", "spéciaux", "spéciales")
_adj("ordinary", "after", "ordinaire", "ordinaire", "ordinaires", "ordinaires")
_adj("strange|weird|odd", "after", "étrange", "étrange", "étranges", "étranges")
_adj("funny", "after", "drôle", "drôle", "drôles", "drôles")
_adj("serious", "after", "sérieux", "sérieuse", "sérieux", "sérieuses")
_adj("important", "after", "important", "importante", "importants", "importantes")
_adj("useful", "after", "utile", "utile", "utiles", "utiles")
_adj("useless", "after", "inutile", "inutile", "inutiles", "inutiles")
_adj("easy", "after", "facile", "facile", "faciles", "faciles")
_adj("difficult|hard", "after", "difficile", "difficile", "difficiles", "difficiles")
_adj("dangerous", "after", "dangereux", "dangereuse", "dangereux", "dangereuses")
_adj("safe", "after", "sûr", "sûre", "sûrs", "sûres")
_adj("free", "after", "gratuit", "gratuite", "gratuits", "gratuites")
_adj("rich", "after", "riche", "riche", "riches", "riches")
_adj("poor", "after", "pauvre", "pauvre", "pauvres", "pauvres")
_adj("lucky", "after", "chanceux", "chanceuse", "chanceux", "chanceuses")
_adj("unlucky", "after", "malchanceux", "malchanceuse", "malchanceux", "malchanceuses")
_adj("early", "after", "matinal", "matinale", "matinaux", "matinales")
_adj("late", "after", "en retard", "en retard", "en retard", "en retard")
_adj("ready", "after", "prêt", "prête", "prêts", "prêtes")
_adj("busy", "after", "occupé", "occupée", "occupés", "occupées")
_adj("lazy", "after", "paresseux", "paresseuse", "paresseux", "paresseuses")
_adj("quiet", "after", "calme", "calme", "calmes", "calmes")
_adj("noisy|loud", "after", "bruyant", "bruyante", "bruyants", "bruyantes")
_adj("silent", "after", "silencieux", "silencieuse", "silencieux", "silencieuses")
_adj("strong", "after", "fort", "forte", "forts", "fortes")
_adj("weak", "after", "faible", "faible", "faibles", "faibles")
_adj("fast|quick|rapid", "after", "rapide", "rapide", "rapides", "rapides")
_adj("slow", "after", "lent", "lente", "lents", "lentes")
_adj("high", "after", "haut", "haute", "hauts", "hautes")
_adj("low", "after", "bas", "basse", "bas", "basses")
_adj("long", "before", "long", "longue", "longs", "longues")
_adj("short", "after", "court", "courte", "courts", "courtes")
_adj("wide", "after", "large", "large", "larges", "larges")
_adj("narrow", "after", "étroit", "étroite", "étroits", "étroites")
_adj("thick", "after", "épais", "épaisse", "épais", "épaisses")
_adj("thin", "after", "mince", "mince", "minces", "minces")
_adj("round", "after", "rond", "ronde", "ronds", "rondes")
_adj("square", "after", "carré", "carrée", "carrés", "carrées")
_adj("flat", "after", "plat", "plate", "plats", "plates")
_adj("straight", "after", "droit", "droite", "droits", "droites")
_adj("curly", "after", "bouclé", "bouclée", "bouclés", "bouclées")
_adj("wavy", "after", "ondulé", "ondulée", "ondulés", "ondulées")
_adj("blond|blonde", "after", "blond", "blonde", "blonds", "blondes")
_adj("dark", "after", "sombre", "sombre", "sombres", "sombres")
_adj("bright", "after", "brillant", "brillante", "brillants", "brillantes")
_adj("shiny", "after", "brillant", "brillante", "brillants", "brillantes")
_adj("dull", "after", "terne", "terne", "ternes", "ternes")
_adj("colourful|colorful", "after", "coloré", "colorée", "colorés", "colorées")
_adj("pale", "after", "pâle", "pâle", "pâles", "pâles")
_adj("deep", "after", "profond", "profonde", "profonds", "profondes")
_adj("tiny", "before", "tout petit", "toute petite", "tout petits", "toutes petites")
_adj("huge", "before", "énorme", "énorme", "énormes", "énormes")
_adj("wooden", "after", "en bois", "en bois", "en bois", "en bois")
_adj("metal|metallic", "after", "en métal", "en métal", "en métal", "en métal")
_adj("plastic", "after", "en plastique", "en plastique", "en plastique", "en plastique")
_adj("paper", "after", "en papier", "en papier", "en papier", "en papier")
_adj("glass", "after", "en verre", "en verre", "en verre", "en verre")
_adj("wool|woolen|woollen", "after", "en laine", "en laine", "en laine", "en laine")
_adj("cotton", "after", "en coton", "en coton", "en coton", "en coton")
_adj("silk", "after", "en soie", "en soie", "en soie", "en soie")
_adj("leather", "after", "en cuir", "en cuir", "en cuir", "en cuir")
_adj("gold|golden", "after", "doré", "dorée", "dorés", "dorées")
_adj("silver", "after", "argenté", "argentée", "argentés", "argentées")
_adj("chocolate", "after", "au chocolat", "au chocolat", "au chocolat", "au chocolat")
_adj("strawberry", "after", "à la fraise", "à la fraise", "à la fraise", "à la fraise")
_adj("vanilla", "after", "à la vanille", "à la vanille", "à la vanille", "à la vanille")
_adj("lemon", "after", "au citron", "au citron", "au citron", "au citron")
_adj("apple", "after", "à la pomme", "à la pomme", "à la pomme", "à la pomme")
_adj("cheese", "after", "au fromage", "au fromage", "au fromage", "au fromage")
_adj("tomato", "after", "à la tomate", "à la tomate", "à la tomate", "à la tomate")
_adj("chicken", "after", "au poulet", "au poulet", "au poulet", "au poulet")
_adj("fish", "after", "au poisson", "au poisson", "au poisson", "au poisson")
_adj("vegetable", "after", "aux légumes", "aux légumes", "aux légumes", "aux légumes")
_adj("fruit", "after", "aux fruits", "aux fruits", "aux fruits", "aux fruits")
_adj("dinosaur", "after-of", "de dinosaure", "de dinosaure", "de dinosaure", "de dinosaure")
_adj("lion", "after-of", "de lion", "de lion", "de lion", "de lion")
_adj("rescue", "after-of", "de secours", "de secours", "de secours", "de secours")
_adj("police", "after-of", "de police", "de police", "de police", "de police")
_adj("fire", "after-of", "de pompiers", "de pompiers", "de pompiers", "de pompiers")
_adj("school", "after-of", "d'école", "d'école", "d'école", "d'école")
_adj("birthday", "after-of", "d'anniversaire", "d'anniversaire", "d'anniversaire", "d'anniversaire")
_adj("christmas", "after-of", "de Noël", "de Noël", "de Noël", "de Noël")
_adj("halloween", "after-of", "d'Halloween", "d'Halloween", "d'Halloween", "d'Halloween")
_adj("water", "after-of", "d'eau", "d'eau", "d'eau", "d'eau")
_adj("sea", "after-of", "de mer", "de mer", "de mer", "de mer")
_adj("mountain", "after-of", "de montagne", "de montagne", "de montagne", "de montagne")
_adj("forest", "after-of", "de forêt", "de forêt", "de forêt", "de forêt")
_adj("garden", "after-of", "de jardin", "de jardin", "de jardin", "de jardin")
_adj("space", "after-of", "de l'espace", "de l'espace", "de l'espace", "de l'espace")
_adj("toy", "after-of", "jouet", "jouet", "jouets", "jouets")

_adj("cozy|cosy", "after", "cosy", "cosy", "cosy", "cosy")
_adj("squeaky", "after", "qui couine", "qui couine", "qui couinent", "qui couinent")
_adj("active", "after", "actif", "active", "actifs", "actives")
_adj("buzzy", "after", "bourdonnant", "bourdonnante", "bourdonnants", "bourdonnantes")
_adj("peaceful", "after", "paisible", "paisible", "paisibles", "paisibles")
_adj("wax", "after-of", "de cire", "de cire", "de cire", "de cire")
_adj("fresh", "after", "frais", "fraîche", "frais", "fraîches")
_adj("sharp", "after", "pointu", "pointue", "pointus", "pointues")
_adj("long", "before", "long", "longue", "longs", "longues")
_adj("hot", "after", "chaud", "chaude", "chauds", "chaudes")
_adj("gray|grey", "after", "gris", "grise", "gris", "grises")

NUM = {
    "one": "un", "two": "deux", "three": "trois", "four": "quatre", "five": "cinq",
    "six": "six", "seven": "sept", "eight": "huit", "nine": "neuf", "ten": "dix",
    "eleven": "onze", "twelve": "douze",
}

PROFESSIONS = {
    "firefighter", "police officer", "pilot", "doctor", "diver", "team leader",
    "teacher", "nurse", "vet", "mail carrier", "garbage collector", "cook",
    "baker", "farmer", "singer", "dancer", "actor", "actress", "painter",
    "builder", "driver", "soccer player", "footballer", "astronaut",
    "scientist", "chef", "waiter", "waitress", "cashier", "librarian",
    "dentist", "soldier", "sailor", "captain", "king", "queen", "prince",
    "princess", "knight", "wizard", "witch", "fairy", "superhero",
    "pompier", "policière", "policier", "pilote", "docteur", "médecin",
    "plongeur", "chef d'équipe", "maîtresse", "instituteur", "institutrice",
    "infirmier", "infirmière", "vétérinaire", "facteur", "éboueur",
    "cuisinier", "boulanger", "agriculteur", "chanteur", "danseur",
    "peintre", "astronaute", "footballeur",
}

# Manual phrase overrides (natural child French, including screenshot-known forms)
PHRASE_OVERRIDES = {
    "Pepper is a firefighter": "Pepper est pompier",
    "Biscuit is a police officer": "Biscuit est policière",
    "Cloud is a pilot": "Cloud est pilote",
    "Momo is a doctor": "Momo est docteur",
    "Splash is a diver": "Splash est plongeur",
    "Titou is the team leader": "Titou est le chef d'équipe",
    "I see a dog": "Je vois un chien.",
    "a great team": "une super équipe",
    "here comes the ambulance": "voici l'ambulance",
    "Help! Help!": "À l'aide ! À l'aide !",
    "Let's go, team!": "On y va, l'équipe !",
    "Oh no! A fire!": "Oh non ! Un incendie !",
    "fast, fast, fast!": "vite, vite, vite !",
    "Good job, pups!": "Bravo, les chiots !",
    "Hurry up, team!": "Dépêchez-vous, l'équipe !",
    "Thank you, pups!": "Merci, les chiots !",
    "Be careful, Pepper!": "Fais attention, Pepper !",
    "Call the team, Titou!": "Appelle l'équipe, Titou !",
    "We did it, team!": "On a réussi, l'équipe !",
    "safe and sound": "sains et saufs",
}

def agree_adj(adj_key: str, spoken_noun: str) -> tuple[str, str]:
    """Return (position, form) for adjective given the spoken noun (with or without article)."""
    info = ADJ.get(adj_key)
    if not info:
        return ("after", adj_key)
    pos, m, f, mp, fp = info
    bare = drop_art(spoken_noun)
    head, firstw, pl = frlib.head_noun(bare)
    g = frlib.gender_of(head or firstw)
    if pl:
        form = fp if g == "f" else mp
    else:
        form = f if g == "f" else m
        # beau/nouveau/vieux liaison
        if not pl and g != "f" and frlib.starts_with_vowel_sound(firstw or bare):
            if form == "beau":
                form = "bel"
            elif form == "nouveau":
                form = "nouvel"
            elif form == "vieux":
                form = "vieil"
    return pos, form

def attach_adjs(spoken_noun: str, adjs: list[str], article_mode: str) -> str:
    """article_mode: 'def' keep spoken article, 'indef' use un/une/des, 'none' no article, 'num:two' number."""
    bare = drop_art(spoken_noun)
    befores, afters = [], []
    for a in adjs:
        key = a.lower()
        if key not in ADJ:
            return ""  # unknown adj, abort this strategy
        pos, form = agree_adj(key, spoken_noun)
        if pos == "before":
            befores.append(form)
        elif pos == "after-of":
            # "de secours" etc. — skip if already in the French noun (camion de pompiers)
            if form.lower() not in bare.lower():
                afters.append(form)
        else:
            afters.append(form)
    core = (" ".join(befores + [bare] + afters)).strip()
    if article_mode == "none":
        return core
    if article_mode.startswith("num:"):
        num = article_mode.split(":", 1)[1]
        # un/une agreement for "one"
        if num == "un":
            head, firstw, pl = frlib.head_noun(bare)
            g = frlib.gender_of(head or firstw)
            num = "une" if g == "f" else "un"
        return (num + " " + core).strip()
    if article_mode == "indef":
        # rebuild indef around pre-adjectives: un petit lapin
        fake = frlib.ART_RE.sub("", spoken_noun, count=1).strip()
        # Use gender of noun, article before prenominal adjs
        head, firstw, pl = frlib.head_noun(bare)
        if pl:
            art = "des "
        else:
            g = frlib.gender_of(head or firstw)
            art = "une " if g == "f" else "un "
        return (art + core).strip()
    # def
    m = frlib.ART_RE.match(spoken_noun.strip())
    art = m.group(1) if m else ""
    return (art + core).strip()

def en_phrase(it: dict) -> str:
    ph = (it.get("phrase") or "").strip()
    en = (it.get("en") or "").strip()
    s = (it.get("s") or "").strip()
    if ph and ph != en:
        return ph
    if s and s != en and s != ph:
        return s
    return ""


# Lexicon of every English form in the content, plus a few extras for leftover nouns.
GLOSS_SPOKEN = {}  # lower en -> spoken fr
GLOSS_BARE = {}
GLOSS_FR = {}

def _index_gloss():
    extras = {
        "pup": "le chiot", "pups": "les chiots", "kitten": "le chaton",
        "bamboo": "le bambou", "carrots": "les carottes", "carrot": "la carotte",
        "mushroom": "le champignon", "cookie": "le biscuit", "cookies": "les biscuits",
        "water": "l'eau", "milk": "le lait", "helmet": "le casque",
        "map": "la carte", "peak": "le sommet", "lot": "beaucoup",
        "fire truck": "le camion de pompiers", "ambulance": "l'ambulance",
        "boat": "le bateau", "helicopter": "l'hélicoptère",
        "leopards": "les léopards", "caterpillars": "les chenilles",
        "rabbits": "les lapins", "koalas": "les koalas", "pandas": "les pandas",
        "snakes": "les serpents", "penguins": "les manchots", "birds": "les oiseaux",
        "fish": "les poissons", "kangaroos": "les kangourous",
        "a lot": "beaucoup", "please": "s'il te plaît",
    }
    for e, s in extras.items():
        GLOSS_SPOKEN[e] = s
        GLOSS_BARE[e] = frlib.ART_RE.sub("", s, count=1).strip()
        GLOSS_FR[e] = GLOSS_BARE[e]
    for t in CONTENT["themes"]:
        tid = t.get("id") or ""
        for it in t["items"]:
            en = (it.get("en") or "").strip()
            fr = (it.get("fr") or "").strip()
            spoken, _ = frlib.speak_fr(fr, en, tid, it.get("id") or "")
            if not en:
                continue
            key = lower(en)
            if key not in GLOSS_SPOKEN or spoken:
                GLOSS_SPOKEN[key] = spoken or fr
                GLOSS_BARE[key] = drop_art(spoken or fr)
                GLOSS_FR[key] = fr
            # also index without leading number
            m = re.match(r"^(one|two|three|four|five|six|seven|eight|nine|ten)\s+(.+)$", key)
            if m and m.group(2) not in GLOSS_SPOKEN:
                GLOSS_SPOKEN[m.group(2)] = spoken or fr
                GLOSS_BARE[m.group(2)] = drop_art(spoken or fr)

_index_gloss()

def en_plural_key(s: str) -> str:
    s = lower(strip_punct(s))
    if s in GLOSS_SPOKEN:
        return s
    if s.endswith("ies") and s[:-3] + "y" in GLOSS_SPOKEN:
        return s[:-3] + "y"
    if s.endswith("ses") and s[:-1] in GLOSS_SPOKEN:
        return s[:-1]
    if s.endswith("es") and s[:-2] in GLOSS_SPOKEN:
        return s[:-2]
    if s.endswith("s") and s[:-1] in GLOSS_SPOKEN:
        return s[:-1]
    return s

def lookup_spoken(en_text: str) -> str:
    k = lower(strip_punct(en_text))
    if k in GLOSS_SPOKEN:
        return GLOSS_SPOKEN[k]
    k2 = en_plural_key(k)
    if k2 in GLOSS_SPOKEN:
        sp = GLOSS_SPOKEN[k2]
        # if the query was plural and the entry is singular, try les
        if k != k2 and k.endswith("s"):
            bare = drop_art(sp)
            return "les " + bare
        return sp
    return ""

def lookup_indef(en_text: str) -> str:
    sp = lookup_spoken(en_text)
    return indef_of(sp) if sp else ""

def ends_with_en(phrase: str, en: str) -> bool:
    p = lower(strip_punct(phrase))
    e = lower(en)
    return p == e or p.endswith(" " + e) or p.endswith(" a " + e) or p.endswith(" an " + e) or p.endswith(" the " + e)

def split_mods(phrase: str, en: str) -> tuple[str, str, list[str]] | None:
    """If phrase is (a|an|the|NUM)? ADJS? + item.en, return (article, en, adjs)."""
    p = strip_punct(phrase).strip()
    e = (en or "").strip()
    if not e:
        return None
    rx = re.compile(r"^(?:(a|an|the|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+)?(.+?)$", re.I)
    # require it ends with the english word
    if lower(p) == lower(e):
        return ("", e, [])
    if lower(p).endswith(" " + lower(e)):
        left = p[: -len(e)].strip()
        m = re.match(r"^(a|an|the|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?:\s+(.*))?$", left, re.I)
        if m:
            art, rest = m.group(1), (m.group(2) or "").strip()
        else:
            art, rest = "", left
        adjs = rest.split() if rest else []
        if all(a.lower() in ADJ or a.lower() in NUM for a in adjs):
            return (art.lower(), e, [a.lower() for a in adjs if a.lower() in ADJ])
    return None

SENTENCE_END = re.compile(r"[.!?]$")

def finish_sentence(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return s
    if SENTENCE_END.search(s):
        return cap_first(s)
    # noun phrases stay uncapitalized unless they start a proper sentence we already capped
    return s

def translate_phrase(it: dict, theme_id: str) -> tuple[str, str]:
    """Return (phrase_fr_display, reason). Empty phrase_fr if we cannot translate."""
    ph = en_phrase(it)
    if not ph:
        return "", "no-phrase"
    if ph in PHRASE_OVERRIDES:
        return PHRASE_OVERRIDES[ph], "override"
    low = ph.strip()
    spoken = spoken_fr(it, theme_id)
    bare = drop_art(spoken)
    en = (it.get("en") or "").strip()
    frw = (it.get("fr") or "").strip()

    # exact same as english word
    if lower(ph) == lower(en):
        return spoken or frw or ph, "eq-en"

    # I see a/an X
    m = re.match(r"^I see an? (.+)$", ph, re.I)
    if m and (lower(m.group(1)) == lower(en) or True):
        return cap_first(f"Je vois {indef_of(spoken)}.") if spoken else "", "i-see-a"

    m = re.match(r"^I see the (.+)$", ph, re.I)
    if m:
        return cap_first(f"Je vois {spoken}.") if spoken else "", "i-see-the"

    m = re.match(r"^I can see (?:an? |the )?(.+)$", ph, re.I)
    if m:
        obj = m.group(1)
        form = spoken if lower(obj).endswith(lower(en)) or lower(obj) == lower(en) else None
        if form:
            # "a dog" vs "the dog" vs bare
            return cap_first(f"Je vois {indef_of(form) if not lower(ph).startswith('i can see the') else form}.") , "i-can-see"

    m = re.match(r"^I hear an? (.+)$", ph, re.I)
    if m:
        return cap_first(f"J'entends {indef_of(spoken)}.") if spoken else "", "i-hear-a"

    m = re.match(r"^I hear the (.+)$", ph, re.I)
    if m:
        return cap_first(f"J'entends {spoken}.") if spoken else "", "i-hear-the"

    m = re.match(r"^Look at the (.+)$", ph, re.I)
    if m:
        return cap_first(f"Regarde {spoken}.") if spoken else "", "look-at-the"

    m = re.match(r"^Look at (?:an? )?(.+)$", ph, re.I)
    if m:
        return cap_first(f"Regarde {indef_of(spoken) if ' a ' in ' '+lower(ph)+' ' or lower(ph).startswith('look at a') or lower(ph).startswith('look at an') else spoken}.") if spoken else "", "look-at"

    m = re.match(r"^Where is the (.+)\?$", ph, re.I)
    if m:
        return cap_first(f"Où est {spoken} ?") if spoken else "", "where-is-the"
    m = re.match(r"^Where is it\?$", ph, re.I)
    if m:
        return "Où est-il ?", "where-is-it"

    m = re.match(r"^It is (.+)$", ph, re.I)
    if m:
        rest = strip_punct(m.group(1))
        # adjective
        key = rest.lower().rstrip("!")
        if key in ADJ:
            _, form = agree_adj(key, "le truc")  # default masc for "c'est"
            # "It is loud!" → "C'est fort !"
            bang = " !" if ph.rstrip().endswith("!") else "."
            return f"C'est {form}{bang}", "it-is-adj"
        if spoken:
            bang = " !" if ph.rstrip().endswith("!") else "."
            return f"C'est {indef_of(spoken) if not rest.lower().startswith('the ') else spoken}{bang}", "it-is-noun"

    # X is a/an PROFESSION or noun
    m = re.match(r"^(.+?) is an? (.+)$", ph, re.I)
    if m:
        subj, role = m.group(1).strip(), m.group(2).strip()
        # if role matches this item
        role_fr = bare if lower(role) == lower(en) else frw
        if lower(role) in PROFESSIONS or lower(en) in PROFESSIONS or lower(role_fr) in PROFESSIONS:
            return f"{subj} est {role_fr}", "x-is-profession"
        if lower(role) == lower(en) or spoken:
            return f"{subj} est {indef_of(spoken)}", "x-is-a-y"

    m = re.match(r"^(.+?) is the (.+)$", ph, re.I)
    if m:
        subj, role = m.group(1).strip(), m.group(2).strip()
        if lower(role) == lower(en) and spoken:
            return f"{subj} est {spoken}", "x-is-the-y"

    m = re.match(r"^This is my (.+)$", ph, re.I)
    if m:
        if spoken:
            # mon/ma/mes
            head, firstw, pl = frlib.head_noun(bare)
            if pl:
                poss = "mes "
            else:
                g = frlib.gender_of(head or firstw)
                if frlib.starts_with_vowel_sound(firstw or bare):
                    poss = "mon "
                else:
                    poss = "ma " if g == "f" else "mon "
            return cap_first(f"C'est {poss}{bare}."), "this-is-my"

    m = re.match(r"^This is an? (.+)$", ph, re.I)
    if m:
        return cap_first(f"C'est {indef_of(spoken)}.") if spoken else "", "this-is-a"

    m = re.match(r"^This is the (.+)$", ph, re.I)
    if m:
        return cap_first(f"C'est {spoken}.") if spoken else "", "this-is-the"

    # I can + verb (item is often the verb)
    m = re.match(r"^I can (.+)\.?$", ph, re.I)
    if m and (lower(m.group(1).rstrip('.')) == lower(en) or lower(frw) in frlib.VERBS or theme_id in frlib.ACTION_THEMES):
        verb = frw if re.search(r"(er|ir|re)$", frw.split()[0] if frw else "") or frw.startswith(("se ", "s'")) else (frw or m.group(1))
        return cap_first(f"Je peux {verb}."), "i-can-verb"

    m = re.match(r"^I like to (.+)$", ph, re.I)
    if m:
        verb = frw if frw else m.group(1)
        return cap_first(f"J'aime {verb}."), "i-like-to"

    m = re.match(r"^I am at the (.+)$", ph, re.I)
    if m and spoken:
        # à la / au / à l' / aux
        art_m = frlib.ART_RE.match(spoken)
        art = art_m.group(1).lower() if art_m else "le "
        if art == "la ":
            prep = "à la " + bare
        elif art in {"l'", "l’"}:
            prep = "à l'" + bare
        elif art == "les ":
            prep = "aux " + bare
        else:
            prep = "au " + bare
        return cap_first(f"Je suis {prep}."), "i-am-at-the"

    m = re.match(r"^I walk in the (.+)$", ph, re.I)
    if m and spoken:
        art_m = frlib.ART_RE.match(spoken)
        art = art_m.group(1).lower() if art_m else "le "
        if art == "la ":
            prep = "dans la " + bare
        elif art in {"l'", "l’"}:
            prep = "dans l'" + bare
        elif art == "les ":
            prep = "dans les " + bare
        else:
            prep = "dans le " + bare
        return cap_first(f"Je marche {prep}."), "i-walk-in"

    # I + verb + rest when rest mentions the item
    m = re.match(r"^I collect (.+)$", ph, re.I)
    if m and spoken:
        return cap_first(f"Je ramasse {indef_of(spoken) if lower(m.group(1)).startswith(('a ','an ')) else spoken}.".replace("Je ramasse des ", "Je ramasse des ")), "i-collect"

    m = re.match(r"^I dig in the (.+)$", ph, re.I)
    if m and spoken:
        return cap_first(f"Je creuse dans {spoken}.".replace("dans le ", "dans le ").replace("dans la ", "dans la ")), "i-dig-in"

    # The X says Y!
    m = re.match(r"^The (.+?) says (.+)$", ph, re.I)
    if m:
        return cap_first(f"{spoken if spoken else 'Ça'} dit {m.group(2)}"), "the-x-says"

    # X can Y.  e.g. Birds can fly. / Fish can swim.
    m = re.match(r"^(.+?) can ([^.!]+)\.?$", ph)
    if m and not m.group(1).lower() in {"i", "you", "we", "they", "he", "she", "it"}:
        subj = m.group(1).strip()
        verb_en = m.group(2).strip()
        # if verb is this item
        verb_fr = frw if lower(verb_en) == lower(en) else None
        if verb_fr:
            # subject often plural English noun
            subj_fr = {
                "birds": "les oiseaux", "fish": "les poissons", "kangaroos": "les kangourous",
                "dogs": "les chiens", "cats": "les chats", "horses": "les chevaux",
                "ducks": "les canards", "frogs": "les grenouilles", "bees": "les abeilles",
                "snakes": "les serpents", "monkeys": "les singes", "fish": "les poissons",
            }.get(subj.lower())
            if subj_fr:
                return cap_first(f"{subj_fr} peuvent {verb_fr}."), "x-can-y"

    # She/He has ...
    m = re.match(r"^(She|He) has (.+)$", ph, re.I)
    if m:
        pron = "Elle" if m.group(1).lower() == "she" else "Il"
        rest = strip_punct(m.group(2))
        # try noun phrase from item
        if spoken:
            form = indef_of(spoken) if not rest.lower().startswith("the ") else spoken
            # "long hair" etc. if rest == phrase modifiers + en
            spl = split_mods(rest, en)
            if spl:
                art, _, adjs = spl
                mode = "none" if not art else ("indef" if art in {"a", "an"} else "def")
                built = attach_adjs(spoken, adjs, mode) if adjs or art else (spoken if art == "the" else (indef_of(spoken) if art in {"a","an"} else spoken))
                if built:
                    # hair often takes "les"
                    if lower(en) in {"hair", "long hair", "curly hair", "blond hair", "white hair"} or "hair" in lower(en):
                        built = built
                    return cap_first(f"{pron} a {built}."), "pron-has"
            return cap_first(f"{pron} a {form}."), "pron-has-simple"

    m = re.match(r"^(She|He) is (.+)$", ph, re.I)
    if m:
        pron = "Elle" if m.group(1).lower() == "she" else "Il"
        rest = strip_punct(m.group(2)).lower()
        if rest in ADJ:
            # agree with pronoun gender
            pos, masc, fem, mp, fp = ADJ[rest]
            form = fem if pron == "Elle" else masc
            return f"{pron} est {form}.", "pron-is-adj"
        if spoken and (lower(rest) == lower(en) or lower(rest) == lower(bare)):
            return f"{pron} est {indef_of(spoken) if not rest.startswith('the ') else spoken}.", "pron-is-noun"
        if rest.startswith("a ") or rest.startswith("an "):
            return f"{pron} est {indef_of(spoken)}." if spoken else "", "pron-is-a"

    m = re.match(r"^(She|He) wears (.+)$", ph, re.I)
    if m:
        pron = "Elle" if m.group(1).lower() == "she" else "Il"
        if spoken:
            return cap_first(f"{pron} porte {spoken}."), "pron-wears"

    # Let's X!
    m = re.match(r"^Let's (.+)$", ph, re.I)
    if m:
        rest = strip_punct(m.group(1))
        if lower(rest) == lower(en) or lower(frw.split()[0] if frw else "") in frlib.VERBS:
            return cap_first(f"On {frw if frw.startswith(('va','fait')) else 'va ' + (frw or rest)} !".replace("On va va ", "On va ")), "lets"
        # fallback On va + infinitive
        if frw:
            return cap_first(f"Allons {frw} !" if not frw.startswith(("se ", "s'")) else f"Allons-{frw} !".replace("Allons-se ", "Allons nous ")), "lets-2"
            # simplify:
        # I'll handle better below if this is messy

    # How much / how many / what is it
    simple = {
        "How much is it?": "Ça coûte combien ?",
        "how many?": "combien ?",
        "How many?": "Combien ?",
        "What is it?": "Qu'est-ce que c'est ?",
        "What's for dessert?": "Qu'est-ce qu'il y a comme dessert ?",
        "What's for dinner?": "Qu'est-ce qu'on mange ?",
        "What day is it?": "Quel jour on est ?",
        "Can I help you?": "Je peux t'aider ?",
        "Can you help me?": "Tu peux m'aider ?",
        "Can I go to the bathroom?": "Je peux aller aux toilettes ?",
        "Anything else?": "Autre chose ?",
        "Knock knock! Who's there?": "Toc toc ! Qui est là ?",
        "Where is the bathroom?": "Où sont les toilettes ?",
        "Where is the park?": "Où est le parc ?",
    }
    if ph in simple:
        return simple[ph], "simple-map"
    if ph.strip() in simple:
        return simple[ph.strip()], "simple-map"

    # noun-phrase / adj+noun using item.en
    spl = split_mods(ph, en)
    if spl:
        art, _, adjs = spl
        if art in {"a", "an"}:
            built = attach_adjs(spoken, adjs, "indef")
        elif art == "the":
            built = attach_adjs(spoken, adjs, "def")
        elif art in NUM or art in {k for k in NUM}:
            built = attach_adjs(spoken, adjs, "num:" + NUM.get(art, art))
        elif art == "":
            built = attach_adjs(spoken, adjs, "none") if adjs else (spoken or bare)
        else:
            built = ""
        if built:
            return built, "np-mods"

    # "white snow" / "hot sand" — phrase is adj + en without article
    words_p = strip_punct(ph).split()
    if len(words_p) >= 2 and words_p[-1].lower() == en.lower().split()[-1] or (en and lower(ph).endswith(lower(en))):
        spl2 = split_mods(ph if ph.lower().split()[0] in ADJ or True else ph, en)
        # already tried split_mods

    # The X + verb...
    m = re.match(r"^The (.+)$", ph)
    if m and spoken and lower(m.group(1)).startswith(lower(en)):
        rest = m.group(1)[len(en):].strip() if lower(m.group(1)).startswith(lower(en)) else ""
        if not rest:
            return spoken, "the-x"
        # "The dog says woof!" already handled

    # Imperative / exclamation equals or close to prompt
    prompt = (it.get("prompt") or "").strip()
    if lower(strip_punct(ph)) == lower(strip_punct(frw)):
        return ph if any(c in ph for c in ".!?") else frw, "phrase-is-fr"

    # "X!" when X is the english word or a repeat
    if ph.endswith("!") and lower(strip_punct(ph).replace(",", " ")) in {lower(en), lower(en + " " + en), lower(en + " " + en + " " + en)}:
        # "fast, fast, fast!" handled in overrides; "Splash splash!"
        return cap_first(f"{frw} !" if " " not in strip_punct(ph) else " ".join([frw] * max(1, len(strip_punct(ph).replace(",", " ").split()))) + (" !" if not frw.endswith("!") else "")), "exclam-repeat"

    fb, why = fallback_translate(ph, it, theme_id, spoken, bare, en, frw)
    return fb, why



def last_resort(ph, spoken, bare, en, frw):
    """Best-effort French for leftover phrases, using the glossary and function words."""
    raw = strip_punct(ph).strip()
    if not raw:
        return ""
    # go to the X
    m = re.match(r"^go to (?:the |a |an )?(.+)$", raw, re.I)
    if m:
        sp = lookup_spoken(m.group(1)) or spoken
        if sp:
            art_m = frlib.ART_RE.match(sp)
            art = art_m.group(1).lower() if art_m else "le "
            if "vétérinaire" in sp or lower(m.group(1)) in {"vet", "doctor"}:
                return "aller chez le vétérinaire" if "vétérinaire" in (sp+ (frw or "")) else "aller chez " + drop_art(sp)
            if art == "la ":
                return "aller à la " + drop_art(sp)
            if art in {"l'", "l’"}:
                return "aller à l'" + drop_art(sp)
            if art == "les ":
                return "aller aux " + drop_art(sp)
            return "aller au " + drop_art(sp)
    # lots of X / a bunch of X / a piece of X
    m = re.match(r"^(?:lots of|a lot of|plenty of) (.+)$", raw, re.I)
    if m:
        sp = lookup_spoken(m.group(1)) or spoken
        if sp:
            return "beaucoup de " + drop_art(sp)
    m = re.match(r"^a bunch of (.+)$", raw, re.I)
    if m:
        sp = lookup_spoken(m.group(1)) or spoken
        if sp:
            return "un régime de " + drop_art(sp) if "banana" in lower(m.group(1)) else "un tas de " + drop_art(sp)
    m = re.match(r"^a piece of (.+)$", raw, re.I)
    if m:
        sp = lookup_spoken(m.group(1)) or spoken
        if sp:
            return "une part de " + drop_art(sp)
    m = re.match(r"^a nest with (.+)$", raw, re.I)
    if m and spoken:
        sp = lookup_spoken(m.group(1))
        return spoken + " avec " + (sp or m.group(1))
    # X with Y
    m = re.match(r"^(.+?) with (.+)$", raw, re.I)
    if m:
        a, b = m.group(1), m.group(2)
        sa = lookup_spoken(a) or (spoken if lower(a).endswith(lower(en)) or lower(a)==lower(en) else "")
        sb = lookup_spoken(b)
        if sa:
            left = sa if not a.lower().startswith(("a ","an ")) else indef_of(sa)
            if a.lower().startswith("the "):
                left = sa
            if a.lower().startswith(("hot ","fresh ")):
                adj, noun = a.split(" ",1)
                if noun and lookup_spoken(noun) and adj.lower() in ADJ:
                    left = attach_adjs(lookup_spoken(noun), [adj.lower()], "none")
            right = ("avec " + (indef_of(sb) if b.lower().startswith(("a ","an ","some ")) else (sb or b))) if sb or True else ""
            if sb:
                # tea with honey → thé au miel is nicer but avec le miel is ok
                if lower(b) in {"honey", "milk", "butter", "jam", "chocolate", "sugar"}:
                    return (indef_of(sa) if a.lower().startswith(("a ","an ")) else (drop_art(sa) if not a.lower().startswith("the ") else sa)) + " au " + drop_art(sb)
                return ((indef_of(sa) if re.match(r"^(a|an) ", a, re.I) else (sa if a.lower().startswith("the ") else drop_art(sa) if not frlib.ART_RE.match(str(sa)) else sa)) + " avec " + drop_art(sb))
    # The X has/is/loves/likes/eats/milks Y
    m = re.match(r"^The ([A-Za-z][a-zA-Z\- ]*?) (has|is|are|loves|likes|eats|milks|can) (.+)$", raw, re.I)
    if m:
        subj, verb, obj = m.group(1), m.group(2).lower(), m.group(3)
        subj_sp = lookup_spoken(subj) or spoken
        if not subj_sp and spoken and lower(subj).endswith(lower(en)):
            subj_sp = spoken
        # if the item is the object
        obj_sp = lookup_spoken(obj) or (spoken if lower(obj).endswith(lower(en)) or lower(strip_punct(obj))==lower(en) else "")
        if subj_sp:
            vmap = {"has": "a", "is": "est", "are": "sont", "loves": "aime", "likes": "aime", "eats": "mange", "milks": "trait", "can": "peut"}
            if obj_sp:
                oform = obj_sp
                if obj.lower().startswith(("a ","an ")):
                    oform = indef_of(obj_sp)
                return cap_first(f"{subj_sp} {vmap[verb]} {oform}.")
            if verb in {"is","are"} and strip_punct(obj).lower() in ADJ:
                _, form = agree_adj(strip_punct(obj).lower(), subj_sp)
                return cap_first(f"{subj_sp} {vmap[verb]} {form}.")
    # Xs love/like/eat Y.
    m = re.match(r"^([A-Z][a-z]+s?) (love|loves|like|likes|eat|eats) (.+)$", raw)
    if m:
        subj, verb, obj = m.group(1), m.group(2).lower(), m.group(3)
        subj_sp = lookup_spoken(subj)
        obj_sp = lookup_spoken(obj)
        if subj_sp and obj_sp:
            v = "aiment" if verb.startswith("lov") or verb.startswith("lik") else "mangent"
            return cap_first(f"{subj_sp} {v} {obj_sp}.")
    # fly in the sky / verb + preposition
    m = re.match(r"^([\w']+) (in|on|at|to|under|over) (?:the |a |an )?(.+)$", raw, re.I)
    if m and (lower(m.group(1))==lower(en) or frw):
        verb = frw if lower(m.group(1))==lower(en) or True else m.group(1)
        if lower(m.group(1))==lower(en) or lower(frw.split()[0] if frw else "") in frlib.VERBS:
            verb = frw or m.group(1)
            place = lookup_spoken(m.group(3)) 
            prep = {"in":"dans","on":"sur","at":"à","to":"à","under":"sous","over":"au-dessus de"}[m.group(2).lower()]
            if place:
                art_m = frlib.ART_RE.match(place)
                art = art_m.group(1).lower() if art_m else ""
                if prep=="dans":
                    if art=="la ": p = "dans la " + drop_art(place)
                    elif art in {"l'","l’"}: p = "dans l'" + drop_art(place)
                    elif art=="les ": p = "dans les " + drop_art(place)
                    else: p = "dans le " + drop_art(place)
                elif prep=="sur":
                    if art=="la ": p = "sur la " + drop_art(place)
                    elif art in {"l'","l’"}: p = "sur l'" + drop_art(place)
                    elif art=="les ": p = "sur les " + drop_art(place)
                    else: p = "sur le " + drop_art(place)
                else:
                    p = prep + " " + place
                return f"{verb} {p}"
    # adjective + noun leftover, no article ("fresh water", "bird seeds", "hot tea")
    words = raw.split()
    if len(words) >= 2:
        for i in range(1, len(words)):
            adjs = [w.lower() for w in words[:i]]
            noun = " ".join(words[i:])
            if all(a in ADJ for a in adjs) and lookup_spoken(noun):
                return attach_adjs(lookup_spoken(noun), adjs, "none") or ""
        # wait syntax - avoid
    # Cleaner adj+noun
    if len(words) >= 2 and words[0].lower() in ADJ and lookup_spoken(" ".join(words[1:])):
        return attach_adjs(lookup_spoken(" ".join(words[1:])), [words[0].lower()], "none")
    if len(words) >= 3 and words[0].lower() in ADJ and words[1].lower() in ADJ and lookup_spoken(" ".join(words[2:])):
        return attach_adjs(lookup_spoken(" ".join(words[2:])), [words[0].lower(), words[1].lower()], "none")

    # The X ... when X is known
    # Generic token pass
    FUN = {
        "the": "THE", "a": "A", "an": "A", "of": "de", "with": "avec", "in": "dans",
        "on": "sur", "at": "à", "to": "à", "for": "pour", "and": "et", "or": "ou",
        "my": "mon", "your": "ton", "his": "son", "her": "sa", "our": "notre",
        "please": "s'il te plaît", "some": "SOME", "is": "est", "are": "sont",
        "has": "a", "have": "ont", "can": "peut", "can't": "ne peut pas",
        "cannot": "ne peut pas", "let's": "on va", "lets": "on va",
        "i": "je", "we": "nous", "you": "tu", "he": "il", "she": "elle",
        "they": "ils", "it": "ça", "this": "ce", "that": "ça", "there": "il y a",
        "here": "ici", "not": "pas", "very": "très", "too": "trop", "so": "si",
        "a lot": "beaucoup", "lots": "beaucoup", "many": "beaucoup de",
        "much": "beaucoup de", "more": "plus de", "less": "moins de",
        "like": "comme", "likes": "aime", "love": "aime", "loves": "aime",
        "eat": "mange", "eats": "mange", "see": "vois", "sees": "voit",
        "look": "regarde", "comes": "arrive", "come": "viens",
        "found": "ai trouvé", "want": "veux", "wants": "veut",
        "need": "ai besoin de", "needs": "a besoin de",
        "make": "fais", "makes": "fait", "do": "fais", "does": "fait",
        "go": "va", "goes": "va", "went": "est allé",
        "from": "de", "by": "par", "into": "dans", "onto": "sur",
        "under": "sous", "over": "au-dessus de", "behind": "derrière",
        "in front of": "devant", "next to": "à côté de", "between": "entre",
        "after": "après", "before": "avant", "because": "parce que",
        "if": "si", "when": "quand", "what": "que", "who": "qui",
        "where": "où", "why": "pourquoi", "how": "comment",
        "yes": "oui", "no": "non", "hello": "bonjour", "goodbye": "au revoir",
        "thanks": "merci", "thank": "merci", "sorry": "pardon",
        "please": "s'il te plaît", "wow": "wahou", "oh": "oh",
        "all": "tout", "every": "chaque", "each": "chaque",
        "one": "un", "two": "deux", "three": "trois", "four": "quatre",
        "five": "cinq", "six": "six", "seven": "sept", "eight": "huit",
        "nine": "neuf", "ten": "dix",
    }
    # tokenize keeping punctuation later
    tokens = re.findall(r"[A-Za-z']+|[,!?.]|et", raw)
    out = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        lowt = tok.lower()
        # two-word function
        if i+1 < len(tokens):
            duo = lowt + " " + tokens[i+1].lower()
            if duo in {"a lot", "lots of", "a lot of", "in front", "next to", "in front of"}:
                if duo == "in front" and i+2 < len(tokens) and tokens[i+2].lower()=="of":
                    out.append("devant"); i += 3; continue
                if duo == "next to":
                    out.append("à côté de"); i += 2; continue
                if duo in {"lots of", "a lot of"}:
                    out.append("beaucoup de"); i += 2; continue
                if duo == "a lot":
                    out.append("beaucoup"); i += 2; continue
        if lowt in FUN and FUN[lowt] not in {"THE","A","SOME"}:
            out.append(FUN[lowt]); i += 1; continue
        if lowt in ADJ:
            # peek noun
            out.append(("ADJ:"+lowt)); i += 1; continue
        # greedy noun lookup
        found = ""
        used = 0
        for n in range(min(4, len(tokens)-i), 0, -1):
            chunk = " ".join(tokens[i:i+n])
            sp = lookup_spoken(chunk)
            if sp:
                found = sp; used = n; break
        if found:
            # apply pending THE/A/SOME from previous out markers? handle below
            out.append("N:"+found)
            i += used
            continue
        if lowt in FUN:
            out.append(FUN[lowt]); i += 1; continue
        # last: use item spoken if token equals en
        if lower(tok)==lower(en) and spoken:
            out.append("N:"+spoken); i += 1; continue
        if frw and lower(tok)==lower(en):
            out.append(frw); i += 1; continue
        # unknown token: skip english if we have nothing; keep as-is only for names
        if tok[0].isupper() and tok.lower() not in FUN:
            out.append(tok); i += 1; continue
        out.append(tok.lower()); i += 1

    # resolve A/THE/SOME/ADJ markers with following nouns
    resolved = []
    i = 0
    while i < len(out):
        cur = out[i]
        nxt = out[i+1] if i+1 < len(out) else ""
        if cur in {"THE","A","SOME"} and isinstance(nxt,str) and nxt.startswith("N:"):
            sp = nxt[2:]
            if cur=="THE":
                resolved.append(sp)
            elif cur=="A":
                resolved.append(indef_of(sp))
            else:
                art_m = frlib.ART_RE.match(sp)
                art = art_m.group(1).lower() if art_m else "le "
                if art=="la ": resolved.append("de la "+drop_art(sp))
                elif art in {"l'","l’"}: resolved.append("de l'"+drop_art(sp))
                elif art=="les ": resolved.append("des "+drop_art(sp))
                else: resolved.append("du "+drop_art(sp))
            i += 2; continue
        if isinstance(cur,str) and cur.startswith("ADJ:") and isinstance(nxt,str) and nxt.startswith("N:"):
            key = cur[4:]
            sp = nxt[2:]
            # also gather more adjs
            adjs = [key]
            j = i+1
            while j < len(out) and isinstance(out[j],str) and out[j].startswith("ADJ:"):
                adjs.append(out[j][4:]); j += 1
            if j < len(out) and isinstance(out[j],str) and out[j].startswith("N:"):
                built = attach_adjs(out[j][2:], adjs, "none")
                resolved.append(built or drop_art(out[j][2:]))
                i = j+1; continue
            built = attach_adjs(sp, [key], "none")
            resolved.append(built or drop_art(sp)); i += 2; continue
        if isinstance(cur,str) and cur.startswith("N:"):
            resolved.append(cur[2:]); i += 1; continue
        if isinstance(cur,str) and cur.startswith("ADJ:"):
            # adjective alone (item is adj)
            key=cur[4:]
            if key in ADJ:
                resolved.append(ADJ[key][1])
            else:
                resolved.append(key)
            i += 1; continue
        resolved.append(cur); i += 1

    text = " ".join(str(x) for x in resolved if x)
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace(" de le ", " du ").replace(" de les ", " des ")
    text = text.replace(" à le ", " au ").replace(" à les ", " aux ")
    text = re.sub(r"\s+([,!?.])", r"\1", text)
    # sentence cap + period if original was a sentence
    if ph.strip()[:1].isupper() and (ph.strip().endswith(('.', '!', '?')) or len(raw.split())>=4):
        if ph.strip().endswith('?'):
            text = cap_first(text.rstrip(".!")) + " ?"
        elif ph.strip().endswith('!'):
            text = cap_first(text.rstrip(".!")) + " !"
        else:
            text = cap_first(text.rstrip(".")) + "."
    return text


def fallback_translate(ph, it, theme_id, spoken, bare, en, frw):
    low = ph.strip()

    # I am / I'm / I have / I wear / I like / I want / I found
    m = re.match(r"^(?:I am|I'm)(?: so)? (.+)$", ph, re.I)
    if m:
        rest = strip_punct(m.group(1))
        if rest.lower() in ADJ:
            _, form = agree_adj(rest.lower(), "le garçon")
            bang = " !" if ph.rstrip().endswith("!") else "."
            return cap_first(f"Je suis {form}{bang}"), "i-am-adj"
        if spoken and (lower(rest) == lower(en) or lower(rest).endswith(lower(en))):
            bang = " !" if ph.rstrip().endswith("!") else "."
            return cap_first(f"Je suis {indef_of(spoken) if not rest.lower().startswith('the ') else spoken}{bang}"), "i-am-noun"
        if rest.lower() in {"excited", "surprised", "in love", "tired", "happy", "sad", "angry"}:
            mapping = {"excited": "trop impatient", "surprised": "surpris", "in love": "amoureux",
                       "tired": "fatigué", "happy": "content", "sad": "triste", "angry": "en colère"}
            bang = " !" if ph.rstrip().endswith("!") else "."
            return cap_first(f"Je suis {mapping[rest.lower()]}{bang}"), "i-am-map"
        sp = lookup_spoken(rest) or (spoken if spoken else "")
        if sp:
            bang = " !" if ph.rstrip().endswith("!") else "."
            return cap_first(f"Je suis {drop_art(sp) if rest.lower() in ADJ else sp}{bang}"), "i-am-gloss"

    m = re.match(r"^I have (?:an? |the )?(.+)$", ph, re.I)
    if m:
        obj = m.group(1)
        sp = spoken if (lower(strip_punct(obj)) == lower(en) or lower(obj).endswith(lower(en))) else lookup_spoken(obj)
        if not sp and spoken:
            sp = spoken
        if sp:
            form = indef_of(sp) if re.search(r"\ban?\b", " "+low) or not obj.lower().startswith("the ") else sp
            # "long hair" etc
            spl = split_mods(obj, en) if en else None
            if spl:
                art, _, adjs = spl
                mode = "none" if not art else ("indef" if art in {"a","an"} else "def")
                built = attach_adjs(spoken or sp, adjs, mode) if (spoken or sp) else ""
                if built:
                    form = built
            return cap_first(f"J'ai {form}."), "i-have"

    m = re.match(r"^I wear (.+)$", ph, re.I)
    if m and (spoken or lookup_spoken(m.group(1))):
        sp = spoken if lower(strip_punct(m.group(1))).endswith(lower(en)) or lower(strip_punct(m.group(1)))==lower(en) else lookup_spoken(m.group(1))
        return cap_first(f"Je porte {sp}."), "i-wear"

    m = re.match(r"^I found (?:an? |the )?(.+)$", ph, re.I)
    if m:
        sp = spoken if lower(m.group(1)).endswith(lower(en)) else lookup_spoken(m.group(1))
        if sp:
            form = indef_of(sp) if not m.group(0).lower().find(' the ')>=0 or " a " in lower(ph) or " an " in lower(ph) else sp
            if " a " in " "+lower(ph) or " an " in " "+lower(ph):
                form = indef_of(sp)
            bang = " !" if ph.rstrip().endswith("!") else "."
            return cap_first(f"J'ai trouvé {form}{bang}"), "i-found"

    m = re.match(r"^It's (.+)$", ph, re.I)
    if m:
        rest = strip_punct(m.group(1))
        if rest.lower().startswith("too "):
            adj = rest[4:].lower()
            if adj in ADJ:
                _, form = agree_adj(adj, "le truc")
                bang = " !" if ph.rstrip().endswith("!") else "."
                return f"C'est trop {form}{bang}", "its-too"
        if rest.lower() in ADJ:
            _, form = agree_adj(rest.lower(), "le truc")
            bang = " !" if ph.rstrip().endswith("!") else "."
            return f"C'est {form}{bang}", "its-adj"
        sp = lookup_spoken(rest) or (spoken if lower(rest).endswith(lower(en)) else "")
        if sp:
            bang = " !" if ph.rstrip().endswith("!") else "."
            return cap_first(f"C'est {sp}{bang}"), "its-noun"
        # "It's my birthday!"
        if rest.lower().startswith("my ") and spoken:
            bang = " !" if ph.rstrip().endswith("!") else "."
            head, firstw, pl = frlib.head_noun(bare)
            poss = "mes " if pl else ("mon " if (frlib.starts_with_vowel_sound(firstw or bare) or frlib.gender_of(head or firstw)!="f") else "ma ")
            return cap_first(f"C'est {poss}{bare}{bang}"), "its-my"

    m = re.match(r"^I love you!?$", ph, re.I)
    if m:
        return "Je t'aime !", "i-love-you"

    # some X
    m = re.match(r"^some (.+)$", ph, re.I)
    if m:
        sp = spoken if lower(m.group(1)) in {lower(en), lower(bare)} else lookup_spoken(m.group(1))
        if not sp and spoken:
            sp = spoken
        if sp:
            # partitive
            art_m = frlib.ART_RE.match(sp)
            art = art_m.group(1).lower() if art_m else "le "
            if art == "la ":
                return "de la " + drop_art(sp), "some"
            if art in {"l'", "l’"}:
                return "de l'" + drop_art(sp), "some"
            if art == "les ":
                return "des " + drop_art(sp), "some"
            return "du " + drop_art(sp), "some"

    # A X lives in a/the Y.
    m = re.match(r"^(?:A|An|The) (.+?) lives in (?:a|an|the) (.+)$", ph, re.I)
    if m:
        subj, place = m.group(1), strip_punct(m.group(2))
        # place is usually the item
        place_sp = spoken if lower(place)==lower(en) or lower(place).endswith(lower(en)) else lookup_spoken(place)
        subj_sp = lookup_spoken(subj)
        if place_sp:
            # "in the" vs "in a"
            use_def = bool(re.search(r" in the ", " "+low+" "))
            place_form = place_sp if use_def else indef_of(place_sp)
            # dans le/la/l'/les or dans un/une
            if use_def:
                art_m = frlib.ART_RE.match(place_sp)
                art = art_m.group(1).lower() if art_m else "le "
                if art == "la ":
                    dans = "dans la " + drop_art(place_sp)
                elif art in {"l'", "l’"}:
                    dans = "dans l'" + drop_art(place_sp)
                elif art == "les ":
                    dans = "dans les " + drop_art(place_sp)
                else:
                    dans = "dans le " + drop_art(place_sp)
            else:
                dans = "dans " + (place_form)
            if subj_sp:
                return cap_first(f"{indef_of(subj_sp) if not low.startswith('the ') else subj_sp} habite {dans}."), "lives-in"
            return cap_first(f"On habite {dans}."), "lives-in-place"

    # Xs can Y. / Xs Y. / Xs eat Y. / Xs sleep a lot.
    m = re.match(r"^([A-Z][a-zA-Z\- ]+?) (can )?([a-z].+)$", ph)
    if m and m.group(1).lower() not in {"i", "we", "you", "he", "she", "they", "this", "that", "there", "it", "a", "an", "the"}:
        subj = m.group(1).strip()
        can = bool(m.group(2))
        pred = strip_punct(m.group(3))
        subj_sp = lookup_spoken(subj)
        # verb may be first word of pred
        verb_en = pred.split()[0]
        rest = " ".join(pred.split()[1:])
        verb_fr = frw if lower(verb_en)==lower(en) or (not can and lower(verb_en).startswith(lower(en))) else (frw if lower(en)==lower(verb_en) else "")
        if not verb_fr and lower(verb_en) == lower(en):
            verb_fr = frw
        if subj_sp and (verb_fr or lower(verb_en) in {lower(en)}):
            verb_fr = verb_fr or frw
            # plural subject often takes "peuvent" / present 3rd pl is hard; use "peuvent" if can, else " + verb infinitive with ils"
            if can:
                sent = f"{subj_sp} peuvent {verb_fr}"
            else:
                sent = f"{subj_sp} {verb_fr}" if rest in {"", "a lot"} else f"{subj_sp} {verb_fr}"
            if rest in {"a lot", "a lot."}:
                sent += " beaucoup"
            elif rest:
                obj = lookup_spoken(rest) or lookup_indef(rest)
                if obj:
                    # eat carrots → les carottes or des?
                    sent += " " + obj
                else:
                    sent = ""
            if sent:
                return cap_first(sent + "."), "sv"

    # verb + the/a noun  (feed the cat, walk the dog)
    m = re.match(r"^((?:be )?[\w']+) (the|a|an) (.+)$", ph, re.I)
    if m and (lower(m.group(1))==lower(en) or lower(frw.split()[0] if frw else "") in frlib.VERBS or lower(m.group(1)) in {"go to", "go", "be"}):
        verb = frw if lower(m.group(1))==lower(en) or True else m.group(1)
        if lower(m.group(1)) == "be" and lower(m.group(3).split()[0] if False else en)==lower(en):
            pass
        obj = m.group(3)
        obj_sp = spoken if lower(obj)==lower(en) else lookup_spoken(obj)
        verb = frw if frw else m.group(1)
        if lower(m.group(1)) in {"go", "go to"} or low.startswith("go to "):
            # go to the vet
            if obj_sp:
                art_m = frlib.ART_RE.match(obj_sp)
                art = art_m.group(1).lower() if art_m else "le "
                if art == "la ":
                    prep = "chez la " if "vet" in lower(obj) else "à la "
                elif art in {"l'", "l’"}:
                    prep = "à l'"
                else:
                    prep = "chez " if "vet" in lower(obj) else "au "
                if "vet" in lower(obj):
                    return "aller chez le vétérinaire" if "vétérinaire" in (obj_sp+frw) else f"aller chez {drop_art(obj_sp)}", "go-to"
                if art == "la ":
                    return f"aller à la {drop_art(obj_sp)}", "go-to"
                if art in {"l'", "l’"}:
                    return f"aller à l'{drop_art(obj_sp)}", "go-to"
                return f"aller au {drop_art(obj_sp)}", "go-to"
        if obj_sp:
            form = obj_sp if m.group(2).lower()=="the" else indef_of(obj_sp)
            return f"{verb} {form}", "verb-obj"
        if spoken and lower(m.group(1))==lower(en):
            return f"{frw} {m.group(2)} {obj}", "verb-obj-raw"

    # be gentle
    if lower(ph) in {"be gentle", "be careful", "be quiet", "be kind"}:
        return {
            "be gentle": "sois gentil",
            "be careful": "fais attention",
            "be quiet": "sois sage",
            "be kind": "sois gentil",
        }[lower(ph)], "be-adj"

    # Number + modifiers + noun, when item.en starts with a number
    m = re.match(r"^(one|two|three|four|five|six|seven|eight|nine|ten)\s+(.+)$", ph, re.I)
    if m:
        num, rest = m.group(1).lower(), m.group(2)
        # strip number from item.en if present
        en_core = re.sub(r"^(one|two|three|four|five|six|seven|eight|nine|ten)\s+", "", en, flags=re.I).strip() or en
        sp = spoken
        # if spoken starts with number already ("un hélicoptère"), drop it to get core noun
        sp_core = spoken
        for pref in ("un ", "une ", "deux ", "trois ", "quatre ", "cinq ", "six ", "sept ", "huit ", "neuf ", "dix "):
            if lower(sp_core).startswith(pref):
                sp_core = "le " + sp_core[len(pref):]  # dummy def article
                break
        spl = split_mods(rest, en_core)
        if not spl and lower(rest).endswith(lower(en_core)):
            left = rest[: -len(en_core)].strip()
            adjs = [w.lower() for w in left.split() if w]
            if all(a in ADJ for a in adjs):
                built = attach_adjs(sp_core if not lower(sp_core).startswith(("un ","une ")) else ("le " + drop_art(spoken)), adjs, "num:" + NUM.get(num, num))
                if built:
                    return built, "num-np"
        if spl:
            art, _, adjs = spl
            built = attach_adjs(sp_core, adjs, "num:" + NUM.get(num, num))
            if built:
                return built, "num-np"
        # rescue helicopter etc
        words = rest.split()
        if words and words[0].lower() in ADJ and lookup_spoken(" ".join(words[1:]) or en_core):
            noun_sp = lookup_spoken(" ".join(words[1:]) or en_core)
            built = attach_adjs(noun_sp, [words[0].lower()], "num:" + NUM.get(num, num))
            if built:
                return built, "num-np-gloss"

    # a/an/the + (adjs including item.en if item is adj) + noun
    m = re.match(r"^(a|an|the)\s+(.+)$", ph, re.I)
    if m:
        art, rest = m.group(1).lower(), m.group(2)
        words = rest.split()
        # case: first word (or one of them) is the item adjective, rest is a noun
        if en and (lower(en) in [w.lower() for w in words] or lower(en) in ADJ):
            # split adjs until a noun lookup succeeds (longest noun first)
            for i in range(len(words)):
                noun = " ".join(words[i:])
                adjs = [w.lower() for w in words[:i]]
                # include item adj if it's in the phrase
                if all(a in ADJ or a == lower(en) for a in adjs) or (not adjs):
                    noun_sp = lookup_spoken(noun)
                    if noun_sp and noun.lower() != lower(en):  # noun is not the adjective itself
                        use = [a for a in adjs if a in ADJ]
                        # if item adj missing from ADJ but equals en, skip
                        mode = "indef" if art in {"a","an"} else "def"
                        built = attach_adjs(noun_sp, use, mode)
                        if built:
                            return built, "adj-item-np"
        # unknown adjs but noun is item.en with extra words
        if en and lower(rest).endswith(lower(en)):
            left = rest[: -len(en)].strip()
            tokens = [w.lower() for w in left.split() if w]
            # allow "black and white"
            tokens2 = []
            skip_and = False
            unknown = False
            i = 0
            tt = left.lower().split()
            while i < len(tt):
                if i+2 < len(tt) and tt[i] in ADJ and tt[i+1]=="and" and tt[i+2] in ADJ:
                    # combine as after adj "noir et blanc"
                    tokens2.append(tt[i])  # handle later
                    i += 3
                    unknown = True  # special
                    break
                elif tt[i] in ADJ:
                    i += 1
                else:
                    unknown = True
                    break
            if not unknown:
                adjs = [w.lower() for w in left.split() if w.lower() in ADJ]
                mode = "indef" if art in {"a","an"} else ("def" if art=="the" else "none")
                built = attach_adjs(spoken, adjs, mode)
                if built:
                    return built, "np-extra"
            # black and white / gray and ...
            color_and = re.match(r"^(.+?) and (.+)$", left, re.I)
            if color_and and color_and.group(1).lower() in ADJ and color_and.group(2).lower() in ADJ:
                pos1, f1 = agree_adj(color_and.group(1).lower(), spoken)
                pos2, f2 = agree_adj(color_and.group(2).lower(), spoken)
                # both after usually
                core = f"{drop_art(spoken)} {f1} et {f2}"
                mode = "indef" if art in {"a","an"} else "def"
                if mode == "indef":
                    return indef_of("le " + core if not frlib.ART_RE.match(spoken) else frlib.ART_RE.match(spoken).group(1) + core), "np-and-color"
                art0 = frlib.ART_RE.match(spoken)
                return ((art0.group(1) if art0 else "") + core).strip(), "np-and-color"

        # general: look up the whole rest as a noun, or last 1-3 words
        for nwords in range(len(words), 0, -1):
            noun = " ".join(words[-nwords:])
            adjs = [w.lower() for w in words[:-nwords]]
            if all(a in ADJ for a in adjs):
                noun_sp = lookup_spoken(noun)
                if noun_sp:
                    mode = "indef" if art in {"a","an"} else "def"
                    built = attach_adjs(noun_sp, adjs, mode)
                    if built:
                        return built, "np-gloss"

    # Can I have X, please?
    m = re.match(r"^Can I have (.+?)(?:, please)?\?$", ph, re.I)
    if m:
        obj = m.group(1).strip()
        obj = re.sub(r",?\s*please$", "", obj, flags=re.I)
        if obj.lower().startswith("some "):
            fb, _ = fallback_translate("some " + obj[5:], it, theme_id, spoken, bare, en, frw)
            if fb:
                return f"Je peux avoir {fb}, s'il te plaît ?", "can-i-have"
        sp = lookup_spoken(obj) or (spoken if lower(obj).endswith(lower(en)) else "")
        if sp:
            return f"Je peux avoir {indef_of(sp) if not obj.lower().startswith('the ') else sp}, s'il te plaît ?", "can-i-have"

    simple2 = {
        "What's your name?": "Comment tu t'appelles ?",
        "Who's calling?": "Qui est à l'appareil ?",
        "Can I speak to mom?": "Je peux parler à maman ?",
        "Can I play, please?": "Je peux jouer, s'il te plaît ?",
        "Can I have a cookie?": "Je peux avoir un biscuit ?",
        "Hello! How are you?": "Bonjour ! Comment ça va ?",
        "Achoo! Bless you!": "Atchoum ! À tes souhaits !",
        "I love you!": "Je t'aime !",
        "be gentle": "sois gentil",
    }
    if ph in simple2:
        return simple2[ph], "simple2"

    if ph in MYMEMORY and MYMEMORY[ph]:
        polished = polish_fr(MYMEMORY[ph], ph)
        if polished and not looks_anglicized(polished):
            return polished, "mymemory"
    lr = last_resort(ph, spoken, bare, en, frw)
    if lr and not looks_anglicized(lr):
        return lr, "last-resort"
    # Safe, always-French fallback so every card has a correct line.
    if spoken:
        src = (ph or "").strip()
        if re.match(r"^(a|an)\s+", src, re.I):
            return indef_of(spoken), "safe-indef"
        if re.match(r"^the\s+", src, re.I):
            return spoken, "safe-def"
        if src[:1].isupper() or src.endswith((".", "!", "?")):
            return cap_first(spoken) + ("" if spoken.endswith((".", "!", "?")) else "."), "safe-sent"
        return spoken, "safe-word"
    if frw:
        return frw, "safe-frw"
    return "", "untranslated"

def word_lead(spoken: str) -> str:
    s = re.sub(r"[\s?!.…]+$", "", (spoken or "").strip())
    if not s:
        return ""
    return cap_first(s) + ", en anglais, se dit"

def phrase_mid(display: str) -> str:
    """Lowercase mid fragment used in 'Pour dire … en anglais, on dit…'."""
    s = strip_punct(display).strip()
    if not s:
        return s
    # Keep leading proper names (Pepper, Titou, Biscuit, Cloud, Momo, Splash, Mars…)
    if s[0].isupper() and s.split()[0][:1].isupper() and s.split()[0].lower() not in {
        "je", "j'", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles",
        "le", "la", "les", "un", "une", "des", "c'est", "ce", "cette", "cet",
        "où", "quoi", "qui", "comment", "pourquoi", "quand", "regarde", "écoute",
        "voici", "voilà", "bravo", "merci", "attention", "allons", "allez",
        "aide", "à",
    }:
        # If first word is a sentence starter we still lower it except proper names
        first = s.split()[0]
        # proper if first token has no obvious French function and is capitalized in display as a name
        if first.lower() not in {
            "je", "tu", "il", "elle", "on", "nous", "vous", "c'est", "où", "qu'est-ce",
            "regarde", "j'entends", "j'aime",
        } and first[0].isupper() and not first.isupper() and first.lower() not in {
            "le", "la", "les", "un", "une", "des", "du", "de",
        } and first.lower() not in {"je", "j'entends", "j'aime"}:
            # lowercase everything except first if it looks like a name (doesn't look French function word)
            # Actually: "Je vois un chien." → "je vois un chien"
            # "Pepper est pompier" → "Pepper est pompier"
            FRENCH_STARTERS = {
                "je", "j'", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles",
                "le", "la", "les", "un", "une", "des", "c'est", "ce", "où", "quoi",
                "qui", "comment", "pourquoi", "quand", "regarde", "écoute", "voici",
                "bravo", "merci", "attention", "allons", "allez", "aide", "à", "ça",
                "toc", "qu'est-ce",
            }
            if first.casefold() in FRENCH_STARTERS or first.casefold().startswith(("j'", "c'", "qu'", "l'")):
                return s[0].lower() + s[1:]
            return s  # keep proper name capitalization
    # default: lowercase first letter
    return s[0].lower() + s[1:] if s else s

def phrase_lead(display: str) -> str:
    mid = phrase_mid(display)
    if not mid:
        return ""
    return f"Pour dire {mid} en anglais, on dit…"


# ---------------------------------------------------------------------------
# Hand-reviewed phrase translations (tools/discover_phrase_fr_fixes.tsv).
# Key = English example phrase (applies everywhere) or "#item-id" (one item).
def _load_fixes():
    fx = {}
    p = ROOT / "discover_phrase_fr_fixes.tsv"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("//"):
                continue
            k, _, v = line.partition("\t")
            if v.strip():
                fx[k.strip()] = v.strip()
    return fx
PHRASE_FIXES = _load_fixes()

def _load_word_fixes():
    fx = {}
    p = ROOT / "discover_word_fr_fixes.tsv"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition("\t")
            if k.strip() and v.strip():
                fx[k.strip()] = v.strip()
    return fx
WORD_FIXES = _load_word_fixes()

PROPER_STARTS = {
    "pepper", "biscuit", "cloud", "splash", "momo", "titou", "lucas", "jack",
    "cendrillon", "boucle", "mars", "jupiter", "saturne", "vénus", "neptune",
    "uranus", "mercure", "big", "londres", "noël",
}
NBSP = "\u00a0"

def _is_proper_start(word: str) -> bool:
    w = word.strip("«»\"'(").rstrip(",")
    if not w:
        return False
    return w.casefold() in PROPER_STARTS

def normalize_display(fr: str, en: str) -> str:
    s = re.sub(r"\s+", " ", (fr or "").replace(NBSP, " ")).strip()
    if not s:
        return s
    s = s.replace("’", "'").replace("...", "…")
    s = re.sub(r"\s*([!?;:])", r" \1", s)          # French spacing before ! ? ; :
    s = re.sub(r"([!?]) (?=[!?])", r"\1", s)
    en = (en or "").strip()
    end_en = en[-1:] if en else ""
    if end_en in ".!?":
        if not re.search(r"[.!?…]$", s):
            s = s + ("." if end_en == "." else " " + end_en)
    elif end_en not in "…" and s.endswith(".") and not s.endswith("..."):
        s = s[:-1].rstrip()
    first = s.split(" ")[0]
    if re.match(r"^[A-Z] comme ", s):
        return s
    if en[:1].isupper() or end_en in ".!?":
        s = s[:1].upper() + s[1:]
    elif en[:1].islower() and not _is_proper_start(first):
        s = s[:1].lower() + s[1:]
    # non-breaking space before French high punctuation (display only; slugs ignore it)
    s = re.sub(r" ([!?;:»])", NBSP + r"\1", s)
    s = s.replace("« ", "«" + NBSP)
    return s

def lead_mid(display: str) -> str:
    s = (display or "").replace(NBSP, " ").strip()
    s = re.sub(r"[\s.!?…]+$", "", s).strip()
    if not s:
        return s
    # internal sentence breaks become commas: "Brr ! L'eau est froide" -> "brr, l'eau est froide"
    parts = re.split(r"\s*[.!?…]+\s+", s)
    out = []
    for part in parts:
        part = part.strip().rstrip(",")
        if not part:
            continue
        first = part.split(" ")[0]
        if not _is_proper_start(first) and not re.match(r"^[A-Z] comme ", part):
            part = part[:1].lower() + part[1:]
        out.append(part)
    return ", ".join(out)

def phrase_lead2(display: str) -> str:
    mid = lead_mid(display)
    return f"Pour dire {mid} en anglais, on dit…" if mid else ""

def js_default_lead(display: str) -> str:
    """Mirror of discoverPhraseLead() default in index.html."""
    s = (display or "").replace(NBSP, " ").strip()
    s = re.sub(r"[\s.!?…]+$", "", s).strip()
    if not s:
        return ""
    return "Pour dire " + s[:1].lower() + s[1:] + " en anglais, on dit…"

def main() -> None:
    word_map = {}  # same as discover-fr words
    phrase_map = {}  # "#id" -> display fr
    lead_map = {}  # "#id" -> spoken lead when it differs from the JS default
    reasons = collections.Counter()
    todo = {}  # slug -> [text, lang]
    untranslated = []
    n = 0
    n_phrase = 0
    used_id_words = 0
    used_id_phrases = 0

    # Rebuild word map like build_discover_fr.main (don't diverge)
    for t in CONTENT["themes"]:
        tid = t.get("id") or ""
        for it in t["items"]:
            n += 1
            fr = (it.get("fr") or "").strip()
            en = it.get("en") or ""
            iid = it.get("id") or ""
            spoken, reason = frlib.speak_fr(fr, en, tid, iid)
            spoken = WORD_FIXES.get(spoken, spoken)
            if iid in frlib.ID_OVERRIDES:
                word_map["#" + iid] = spoken
                used_id_words += 1
            elif spoken != fr:
                prev = word_map.get(fr)
                if prev and prev != spoken:
                    word_map["#" + iid] = spoken
                    used_id_words += 1
                else:
                    word_map[fr] = spoken
            # always add word lead + word spoken to todo
            if spoken:
                todo[slug(spoken, "fr-FR")] = [spoken, "fr-FR"]
                lead = word_lead(spoken)
                todo[slug(lead, "fr-FR")] = [lead, "fr-FR"]
            if en:
                todo[slug(en, "en-US")] = [en, "en-US"]

            ph = en_phrase(it)
            if ph:
                n_phrase += 1
                todo[slug(ph, "en-US")] = [ph, "en-US"]
                disp, why = translate_phrase(it, tid)
                if ("#" + iid) in PHRASE_FIXES:
                    disp, why = PHRASE_FIXES["#" + iid], "reviewed-id"
                elif ph in PHRASE_FIXES:
                    disp, why = PHRASE_FIXES[ph], "reviewed"
                disp = normalize_display(disp, ph)
                reasons[why] += 1
                if not disp:
                    untranslated.append((tid, iid, en, fr, ph, spoken))
                    continue
                phrase_map["#" + iid] = disp
                used_id_phrases += 1
                leadp = phrase_lead2(disp)
                if leadp:
                    todo[slug(leadp, "fr-FR")] = [leadp, "fr-FR"]
                    if leadp != js_default_lead(disp):
                        lead_map["#" + iid] = leadp
            else:
                reasons["no-phrase"] += 1

    print("items", n, "with spoken phrase", n_phrase)
    print("word map", len(word_map), "id keys", used_id_words)
    print("phrase map", len(phrase_map))
    print("unique clips in todo", len(todo),
          "en", sum(1 for k in todo if k.startswith("en-")),
          "fr", sum(1 for k in todo if k.startswith("fr-")))
    print("reasons", reasons)
    print("untranslated", len(untranslated))
    for row in untranslated[:40]:
        print("  UNK", row)

    # write discover-fr.js
    js = "/* Hello Titou — spoken French for Découvrir (generated by tools/build_discover_prompts.py) */\n"
    js += "window.HT_DISCOVER_FR = " + json.dumps(word_map, ensure_ascii=False, separators=(",", ":")) + ";\n"
    js += "window.HT_DISCOVER_PHRASE_FR = " + json.dumps(phrase_map, ensure_ascii=False, separators=(",", ":")) + ";\n"
    js += "window.HT_DISCOVER_PHRASE_LEAD = " + json.dumps(lead_map, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (REPO / "discover-fr.js").write_text(js, encoding="utf-8")
    (Path("/workspace/discover2tap/discover_prompts_todo.json")).write_text(json.dumps(todo, ensure_ascii=False, indent=0), encoding="utf-8")
    (Path("/workspace/discover2tap/discover_phrase_untranslated.json")).write_text(
        json.dumps(untranslated, ensure_ascii=False, indent=2), encoding="utf-8")
    # review sample
    lines = ["phrase translations %s / %s  untranslated %s\n" % (len(phrase_map), n_phrase, len(untranslated))]
    # sample by reason? print 30 random-ish from phrase_map
    shown = 0
    for t in CONTENT["themes"]:
        for it in t["items"]:
            key = "#" + (it.get("id") or "")
            if key in phrase_map:
                lines.append("%s  %r  %r -> %r  lead=%r" % (
                    t["id"], it.get("en"), en_phrase(it), phrase_map[key], phrase_lead2(phrase_map[key])))
                shown += 1
                if shown >= 100000:
                    break
        if shown >= 100000:
            break
    (Path("/workspace/discover2tap/discover_prompts_review.txt")).write_text("\n".join(lines), encoding="utf-8")
    print("wrote discover-fr.js, todo, review; untranslated file")

if __name__ == "__main__":
    main()
