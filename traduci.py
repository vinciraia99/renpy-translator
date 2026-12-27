"""Estrazione dei testi, traduzione con Ollama e scrittura della nuova lingua nel gioco."""
import csv
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import lingua
import ortografia
import rpy
from lingua import T

BASE = Path(__file__).resolve().parent
CATEGORIES = {
    "dialogo": "Dialogue",
    "scelta": "Choices",
    "interfaccia": "Menus and on-screen text",
    "motore": "Ren'Py's own messages",
}
# I nomi italiani sono i valori interni (impostazioni e file di memoria): non cambiarli
LANGS = {"Italiano": "Italian", "Inglese": "English", "Spagnolo": "Spanish",
         "Francese": "French", "Tedesco": "German"}
SOURCES = {"Automatica": "Automatic", "Inglese": "English", "Giapponese": "Japanese", "Russo": "Russian",
           "Cinese": "Chinese", "Coreano": "Korean", "Spagnolo": "Spanish", "Francese": "French", "Tedesco": "German"}
# Cartelle usate di solito in tl/ per ogni lingua
FOLDERS = {"Inglese": ("english", "en", "eng", "english_us", "en_us"), "Giapponese": ("japanese", "jp", "ja", "jpn"),
           "Russo": ("russian", "ru", "rus"), "Spagnolo": ("spanish", "es", "esp"), "Francese": ("french", "fr", "fre"),
           "Tedesco": ("german", "de", "ger"), "Coreano": ("korean", "ko", "kr"),
           "Cinese": ("schinese", "tchinese", "chinese", "simplified_chinese", "cn", "zh", "zh_cn")}
OWN_NAME = {"Italiano": "Italiano", "Inglese": "English", "Spagnolo": "Español", "Francese": "Français", "Tedesco": "Deutsch"}

# "Sigh..." detto da un personaggio è un verso: i modelli lo rendono con un nome ("Sospiro...")
SOUNDS = {"Italian": {"sigh": "uff", "pant": "anf", "gasp": "ah", "sob": "sob", "sniff": "snif", "snore": "ronf"}}

# Errori tipici che i modelli ripetono in una lingua
HINTS = {"Italian": "- \"X likes me\" is \"piaccio a X\", never \"X mi piace\". \"How dare you\" is \"come osi\". "
         "\"To beat a game\" is \"completare\", but \"to beat someone\" is \"battere\". \"For your sake\" is \"per il tuo bene\", \"my, my\" is \"ma guarda\", "
         "\"whatever happens\" is \"qualunque cosa accada\", a \"key\" to press is \"tasto\".\n"
         "- Address one person with \"tu\"; use \"lei\" only when a servant, an employee "
         "or a stranger speaks to a superior, and keep it for the whole dialogue. Never use \"voi\" for one person.\n"}
# Voci che ogni gioco Ren'Py ha: tradotte una volta per tutte, senza chiederle all'AI
FIXED = {"Italiano": {
    "Start": "Inizia", "Load": "Carica", "Save": "Salva", "Load Game": "Carica partita", "Save Game": "Salva partita",
    "New Game": "Nuova partita", "Continue": "Continua", "Return": "Indietro", "Back": "Indietro", "Quit": "Esci", "Exit": "Esci",
    "Main Menu": "Menu principale", "Preferences": "Opzioni", "Prefs": "Opzioni", "Options": "Opzioni", "Settings": "Impostazioni",
    "About": "Informazioni", "Help": "Aiuto", "History": "Cronologia", "Skip": "Salta", "Auto": "Auto", "Menu": "Menu",
    "Q.Save": "Salva rapido", "Q.Load": "Carica rapido", "Q. Save": "Salva rapido", "Q. Load": "Carica rapido",
    "Quick Save": "Salvataggio rapido", "Quick Load": "Caricamento rapido", "Yes": "Sì", "No": "No", "OK": "OK", "Cancel": "Annulla",
    "End Replay": "Fine replay", "Empty Slot.": "Slot vuoto.", "empty slot": "slot vuoto", "Page {}": "Pagina {}",
    "Automatic saves": "Salvataggi automatici", "Quick saves": "Salvataggi rapidi", "Display": "Schermo", "Window": "Finestra",
    "Fullscreen": "Schermo intero", "Rollback Side": "Lato per tornare indietro", "Disable": "Disattiva", "Left": "Sinistra",
    "Right": "Destra", "Unseen Text": "Testo non letto", "After Choices": "Dopo le scelte", "Transitions": "Transizioni",
    "Text Speed": "Velocità del testo", "Auto-Forward Time": "Tempo di avanzamento automatico", "Music Volume": "Volume musica",
    "Sound Volume": "Volume effetti", "Voice Volume": "Volume voci", "Test": "Prova", "Mute All": "Silenzia tutto",
    "Keyboard": "Tastiera", "Mouse": "Mouse", "Gamepad": "Controller", "Gallery": "Galleria",
    "Are you sure?": "Sei sicuro?", "Are you sure you want to quit?": "Vuoi davvero uscire?",
    "Are you sure you want to delete this save?": "Vuoi davvero eliminare questo salvataggio?",
    "Are you sure you want to overwrite your save?": "Vuoi davvero sovrascrivere il salvataggio?",
    "Loading will lose unsaved progress.\nAre you sure you want to do this?":
        "Caricando perderai i progressi non salvati.\nVuoi continuare?",
    "Are you sure you want to return to the main menu?\nThis will lose unsaved progress.":
        "Vuoi davvero tornare al menu principale?\nPerderai i progressi non salvati.",
    "{#weekday}Monday": "{#weekday}Lunedì", "{#weekday}Tuesday": "{#weekday}Martedì", "{#weekday}Wednesday": "{#weekday}Mercoledì",
    "{#weekday}Thursday": "{#weekday}Giovedì", "{#weekday}Friday": "{#weekday}Venerdì", "{#weekday}Saturday": "{#weekday}Sabato",
    "{#weekday}Sunday": "{#weekday}Domenica",
    "{#weekday_short}Mon": "{#weekday_short}Lun", "{#weekday_short}Tue": "{#weekday_short}Mar", "{#weekday_short}Wed": "{#weekday_short}Mer",
    "{#weekday_short}Thu": "{#weekday_short}Gio", "{#weekday_short}Fri": "{#weekday_short}Ven", "{#weekday_short}Sat": "{#weekday_short}Sab",
    "{#weekday_short}Sun": "{#weekday_short}Dom",
    **{f"{{#month}}{a}": f"{{#month}}{b}" for a, b in zip(
        "January February March April May June July August September October November December".split(),
        "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())},
    **{f"{{#month_short}}{a}": f"{{#month_short}}{b}" for a, b in zip(
        "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), "gen feb mar apr mag giu lug ago set ott nov dic".split())},
}}
# Lettere che il font deve avere
ACCENTS = {"Italiano": "àèéìòùÀÈÉÌÒÙ", "Spagnolo": "áéíóúüñÁÉÍÓÚÑ¿¡", "Francese": "àâçèéêëîïôùûœÀÇÈÉÊ", "Tedesco": "äöüßÄÖÜ"}
# Come i personaggi si chiamano fra loro: se cambia da una frase all'altra si nota subito
ADDRESS = ("father mother dad mom mum mama papa mister miss missus mistress master milady madam sir lord doctor professor "
           "teacher boss").split()


class Stopped(Exception):
    pass


# ------------------------------------------------------------------ testo

# {b}, [name], {{, [[, %(name)s e, nelle date, %d
CODE = re.compile(r"\{\{|\[\[|\{[^{}]*\}|\[(?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*\]|%%|%\(\w+\)[sdf]|(?<![\d%])%[aAbBdHIjmMpSyY]\b")
# Codici che il gioco sostituisce con un nome o un numero: fanno parte della frase
VARIABLE = re.compile(r"\[(?!\[)|%\(|%[a-zA-Z]")
LOOP = re.compile(r"(.{4,60}?)\1{3,}", re.S)
# Le parole con l'apostrofo ("dell'", "gliel'") sono abbreviazioni, non errori
WORD = re.compile(r"(?<![^\W_])[^\W\d_]{4,}(?!['’]?[^\W_])")
# Risate e versi: ogni gioco li scrive a modo suo
NOISE = re.compile(r"[aeiouàèéìòùh]+|(?:puf|cof|snif|brr|grr|sss|mmm|uff|anf|ronf)\w?")
# Il "voi" italiano a una persona sola: le indicazioni all'AI non bastano sempre
PLURAL = {"Italian": re.compile(r"\b(voi|vostr[oaie]|siete|siate|avete|abbiate|venite|dite|fate|andate|restate|\w{3,}(?:ate|ete|ite)(?:vi|mi|ci|l[oaie]))\b", re.I)}
# Pause in mezzo a una parola ("Wha{w=.5}t"): lo spezzone non si può tradurre
PAUSE = re.compile(r"(?<=[^\W\d_])(?:\{w(?:=[\d.]+)?\})+(?=[^\W\d_])")
KANA = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\uff66-\uff9d]")
HANGUL = re.compile(r"[\uac00-\ud7a3]")
HAN = re.compile(r"[\u3400-\u9fff]")
CYRILLIC = re.compile(r"[\u0400-\u04ff]")
# Le lingue d'arrivo sono tutte in alfabeto latino: queste lettere nella risposta sono un errore
FOREIGN = re.compile("|".join(r.pattern for r in (KANA, HANGUL, HAN, CYRILLIC)))
EXTENSION = re.compile(r"^\S+\.(png|jpe?g|webp|gif|ogg|opus|mp3|wav|webm|avi|mp4|mkv|txt|rpyc?|rpa|ttf|otf|exe)$", re.I)
PRONOUN = re.compile(r"\b(he|she|him|her|his|hers|girl|boy|man|woman|lady|guy|sister|brother|miss|mrs?)\b|彼|娘|息子|姉|妹|兄|弟|様|君|ちゃん"
                     r"|\b(он|она|его|ему|ей|её|неё|девушк\w*|парень|парн\w*)\b", re.I)


def plain(text):
    return CODE.sub("", text)


def width(text):
    """Larghezza in mezze colonne: i caratteri giapponesi ne occupano due."""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in plain(text))


def protect(text):
    """Sostituisce i codici con segnaposto; quelli ai bordi vengono tolti del tutto."""
    head = tail = ""
    while (m := re.match(r"\s+", text) or CODE.match(text)) and not VARIABLE.match(m[0]):
        head += m[0]
        text = text[m.end():]
    while True:
        ends = [m for m in CODE.finditer(text) if m.end() == len(text) and not VARIABLE.match(m[0])]
        if ends:
            cut = ends[0].start()
        elif text != text.rstrip():
            cut = len(text.rstrip())
        else:
            break
        tail = text[cut:] + tail
        text = text[:cut]
    codes = []

    def sub(m):
        codes.append(m[0])
        return f"<{'v' if VARIABLE.match(m[0]) else 'x'}{len(codes) - 1}>"
    return head, CODE.sub(sub, text), tail, codes


def balanced(text):
    """Vero se ogni {b} è chiuso al posto giusto: altrimenti Ren'Py si ferma con un errore."""
    opened = []
    closed = {m[1:-1].strip("/ ") for m in CODE.findall(text) if m.startswith("{/")}
    for m in CODE.findall(text):
        if m.startswith("{/"):
            if not opened or opened.pop() != m[2:-1].strip():
                return False
        elif m.startswith("{") and m != "{{" and (name := re.match(r"\{([^=}:]*)", m)[1].strip()) in closed:
            opened.append(name)
    return not opened


def repause(source, text):
    """Rimette nella traduzione le pause che nell'originale stanno in mezzo a una parola, in proporzione."""
    size = len(plain(source)) or 1
    for m in reversed([*PAUSE.finditer(source)]):
        seen, goal = 0, round(len(plain(source[:m.start()])) / size * len(plain(text)))
        at = len(text)
        for piece in re.finditer(CODE.pattern + r"|(.)", text, re.S):
            if seen >= goal:
                at = piece.start()
                break
            seen += piece[0] == piece[1]
        text = text[:at] + m[0] + text[at:]
    return text


def is_text(text, cat):
    """Falso per simboli, nomi di file e testi fatti solo di codici o di una lettera ("H", "[page]")."""
    bare = plain(text).strip()
    if EXTENSION.match(bare):
        return False
    letters = sum(ch.isalpha() for ch in bare)
    return letters >= (1 if cat == "dialogo" or FOREIGN.search(bare) else 2)


def guess(texts):
    """Lingua di un elenco di testi, dall'alfabeto. Le lingue in alfabeto latino contano come inglese."""
    count = Counter()
    for t in texts:
        for name, letters in (("Giapponese", KANA), ("Coreano", HANGUL), ("Russo", CYRILLIC), ("Cinese", HAN)):
            if letters.search(t):
                count[name] += 1
                break
        else:
            count["Inglese"] += any(c.isalpha() for c in t)
    # Molte frasi giapponesi sono di soli ideogrammi, quelle cinesi non hanno mai i kana
    if count["Giapponese"] > count["Cinese"] * .2:
        count["Giapponese"] += count.pop("Cinese", 0)
    return count.most_common(1)[0][0] if count else "Inglese"


# ------------------------------------------------------------- estrazione

@dataclass
class Unit:
    file: str
    where: str
    cat: str
    key: str                  # il testo da tradurre, nella lingua d'origine scelta
    old: str                  # il testo nella lingua di base del gioco
    line: object = None       # rpy.Line, per i dialoghi
    name: str = ""            # chi parla, come lo vede il giocatore

    @property
    def speakers(self):
        return frozenset({self.name} if self.name else ())


# ----------------------------------------------------------------- Ollama

class Ollama:
    def __init__(self, url="http://127.0.0.1:11434"):
        self.url = url.rstrip("/")

    def _open(self, path, body=None, timeout=900):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.url + path, data, {"Content-Type": "application/json"})
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Ollama: {e.read().decode(errors='replace')[:300]}") from None

    def alive(self):
        try:
            with self._open("/api/version", timeout=3) as r:
                return json.load(r).get("version")
        except (OSError, ValueError, RuntimeError):
            return None

    def models(self):
        with self._open("/api/tags", timeout=10) as r:
            return sorted(m["name"] for m in json.load(r)["models"])

    def pull(self, model, progress):
        with self._open("/api/pull", {"model": model}) as r:
            for line in r:
                d = json.loads(line)
                if "error" in d:
                    raise RuntimeError(d["error"])
                progress(d.get("status", ""), d.get("completed", 0), d.get("total", 0))

    def load(self, model):
        """Mette il modello in memoria e dice quanta parte sta sulla scheda video (da 0 a 1)."""
        # num_ctx uguale a quello di chat, altrimenti alla prima richiesta verrebbe ricaricato
        with self._open("/api/generate", {"model": model, "keep_alive": "30m", "stream": False,
                                          "options": {"num_ctx": 8192}}) as r:
            r.read()
        with self._open("/api/ps") as r:
            for m in json.load(r)["models"]:
                if m["name"] in (model, model + ":latest"):
                    return m.get("size_vram", 0) / (m.get("size") or 1)
        return 0

    def chat(self, model, system, user, temperature, limit=3000, penalty=1.0):
        # "json" e non uno schema: con lo schema alcuni modelli entrano in ciclo e ripetono parole
        body = {"model": model, "stream": False, "think": False, "format": "json", "keep_alive": "30m",
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "options": {"temperature": temperature, "num_ctx": 8192, "num_predict": limit,
                            "repeat_penalty": penalty}}
        try:
            with self._open("/api/chat", body) as r:
                return json.load(r)["message"]["content"]
        except RuntimeError as e:
            if "repeat limit" in str(e):
                return ""                       # modello incantato: conta come risposta non valida
            raise


# --------------------------------------------------------------- progetto

# File del motore con i messaggi che vede chi gioca; gli altri servono a chi sviluppa
ENGINE = ("00accessibility", "00action_file", "00action_other", "00gallery", "00gui", "00library")
MARK = "_traduzione"


def game_root(path):
    """Cartella che contiene game/: quella scelta, quella sopra o l'unica che sta dentro."""
    path = Path(path)
    is_game = lambda p: (p / "game").is_dir() and any(
        f.suffix in (".rpa", ".rpyc", ".rpy") for f in (p / "game").iterdir())
    if not path.is_dir():
        return None
    if is_game(path):
        return path
    if path.name.lower() == "game" and is_game(path.parent):
        return path.parent
    inside = [p for p in path.iterdir() if p.is_dir() and is_game(p)]
    return inside[0] if len(inside) == 1 else None


def engine_ok(root):
    return (root / "renpy").is_dir() and game_exe(root) is not None


def game_exe(root):
    """Il programma che avvia il gioco: Gioco.exe su Windows, Gioco.sh su Linux."""
    files = sorted(Path(root).glob("*.exe" if os.name == "nt" else "*.sh"), key=lambda p: ("-32" in p.stem, p.name.lower()))
    # Accanto al programma vero c'è sempre un .py con lo stesso nome
    return next((p for p in files if p.with_name(p.stem.replace("-32", "") + ".py").exists()), None)


def check_game(game):
    """-> (utilizzabile, messaggio)"""
    if not Path(game).is_dir():
        return False, T("The game folder does not exist.")
    root = game_root(game)
    if not root:
        return False, T("No \"game\" folder with Ren'Py files found: is this a Ren'Py game?")
    if not engine_ok(root):
        return True, T("Ren'Py game recognized, but its program or the \"renpy\" folder is missing: "
                       "it can be translated, not launched.")
    return True, T("Ren'Py game recognized.")


def check_out(game, out):
    game, out = Path(game_root(game) or game).resolve(), Path(out).resolve()
    if out == game or game in out.parents or out in game.parents:
        return False, T("The output folder must be separate from the game folder.")
    marker = out / MARK / "progetto.json"
    if marker.exists():
        saved = json.loads(marker.read_text("utf-8"))["gioco"]
        if saved != str(game):
            return False, T("This folder already contains the translation of another game: {saved}", saved=saved)
        return True, T("Translation already started: it will resume where you left off.")
    if (out / MARK / "incompleto").exists():
        return True, T("The copy was interrupted last time: it will be completed.")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        return False, T("The output folder is not empty: choose a new one.")
    return True, T("A translated copy will be created here. The original is not touched.")


# Attiva la lingua nuova senza toccare gli script del gioco. Le funzioni ricevono tutto dagli argomenti: nelle
# versioni vecchie di Ren'Py quelle definite in un blocco "hide" non ne vedono le variabili
SETUP = '''# Creato da Ren'Py Translator: attiva la traduzione. Per toglierla cancella questa cartella.
# Salvataggi e preferenze a parte: nell'originale la lingua nuova non esiste
python early:
    if config.save_directory:
        config.save_directory += {saves!r}

init 1600 python hide:
    _new, _source, _fonts = {new!r}, {source!r}, {fonts!r}
    _tl = renpy.game.script.translator

    # Font e stili che il gioco usa per la lingua d'origine valgono anche per quella nuova
    if _source is not None:
        for _kind in ("early_block", "block", "python"):
            _blocks = getattr(_tl, _kind, None)
            if _blocks and _source in _blocks:
                _blocks[_new] = list(_blocks[_source]) + list(_blocks.get(_new, []))
        for _a, _b in list(_tl.strings[_source].translations.items()):
            _tl.strings[_new].translations.setdefault(_a, _b)

    # Quando il gioco chiede la lingua d'origine (dai suoi menu, o all'avvio) parte quella nuova
    def _wrap(change, new, source):
        def changed(language, *args, **kwargs):
            return change(new if language == source else language, *args, **kwargs)
        return changed
    renpy.change_language = _wrap(renpy.change_language, _new, _source)
    if persistent._traduzione != _new:
        persistent._traduzione = _new
        _preferences.language = _new

    # Font senza le lettere accentate: con la lingua nuova si usa quello di Ren'Py
    def _swapper(fonts, new):
        def swap():
            for name in fonts:
                for bold in (False, True):
                    for italic in (False, True):
                        if _preferences.language == new:
                            config.font_replacement_map[name, bold, italic] = ("DejaVuSans.ttf", bold, italic)
                        else:
                            config.font_replacement_map.pop((name, bold, italic), None)
        return swap
    if _fonts:
        config.change_language_callbacks.append(_swapper(_fonts, _new))
'''


class Project:
    def __init__(self, game, out, log=print, target="Italiano"):
        self.game, self.out, self.log = Path(game_root(game) or game).resolve(), Path(out).resolve(), log
        self.work = self.out / MARK
        self.memory = {"names": {}, "texts": {}}
        # names: nomi mostrati dei personaggi; people: nome e genere; terms: parole ricorrenti;
        # context: trama ricavata dall'AI
        self.units, self.files, self.failed = [], {}, {}
        self.source, self.target = "", target
        self.folder = None                     # lingua d'origine in tl/, None = lingua di base del gioco
        self.base = ""                         # lingua di base, se diversa da quella d'origine

    # -- preparazione

    def prepare(self):
        for ok, message in (check_game(self.game), check_out(self.game, self.out)):
            if not ok:
                raise rpy.RpyError(message)
        marker = self.work / "progetto.json"
        if marker.exists():
            self.log(T("Resuming the work already started in this folder."))
        else:
            self.log(T("Copying the game to the output folder (the original is not touched)..."))
            started = self.work / "incompleto"
            self.work.mkdir(parents=True, exist_ok=True)
            started.touch()
            shutil.copytree(self.game, self.out, dirs_exist_ok=True)
            marker.write_text(json.dumps({"gioco": str(self.game)}, ensure_ascii=False), "utf-8")
            started.unlink()
        self.mem_file = self.work / f"memoria_{self.target}.json"
        if self.mem_file.exists():
            self.memory = json.loads(self.mem_file.read_text("utf-8"))

    # -- analisi

    def _load(self):
        """Script del gioco e del motore. I testi si leggono sempre dall'originale."""
        self.files, self.source_files = {}, rpy.Files(self.game / "game", self.log)
        plain_only = []
        for name in self.source_files:
            if name.endswith((".rpyc", ".rpymc")) and not name.startswith("cache/"):
                try:
                    self.files[name] = rpy.Script(name, rpy.load_script(self.source_files.read(name)))
                except (rpy.RpyError, OSError) as e:
                    self.log(T("SKIPPED {rel}: {e}", rel=name, e=e))
            elif name.endswith(".rpy") and name + "c" not in self.source_files.where:
                plain_only.append(name)
        if plain_only and not self.files:
            raise rpy.RpyError(T("This game has only .rpy scripts: launch it once, so that Ren'Py compiles them, then try again."))
        for name in plain_only:
            self.log(T("SKIPPED {rel}: {e}", rel=name, e=T("not compiled: launch the game once and try again")))
        self.engine = {}
        for name in ENGINE:
            p = self.game / "renpy/common" / f"{name}.rpyc"
            if p.exists():
                try:
                    self.engine[name] = rpy.Script(f"renpy/{name}", rpy.load_script(p.read_bytes()))
                except (rpy.RpyError, OSError):
                    pass

    def _choose_source(self, wanted, base, done):
        """-> (lingua, cartella in tl/ o None). done: {cartella: battute già tradotte}"""
        own = guess([plain(ln.say.what) for ln in base.values() if ln.say][:3000])
        named = lambda lang: next((f for f in done if str(f).lower() in FOLDERS.get(lang, ()) and done[f] >= len(base) * .8), None)
        if wanted != "Automatica":
            folder = None if wanted == own else named(wanted)
            return wanted, folder
        # Con l'inglese i modelli sbagliano meno che con le altre lingue
        if own != "Inglese" and (folder := named("Inglese")):
            return "Inglese", folder
        return own, None

    def analyze(self, source="Automatica", cats=tuple(CATEGORIES)):
        self._load()
        scripts = [s for n, s in self.files.items() if not n.startswith("tl/")]
        lines = [ln for s in self.files.values() for ln in s.lines]
        base = {ln.id: ln for s in scripts for ln in s.lines if ln.language is None}
        if not base:
            raise rpy.RpyError(T("No dialogue found: the game may be protected or made with a very old Ren'Py."))
        done = Counter(ln.language for ln in lines if ln.language and ln.id in base)
        self.source, self.folder = self._choose_source(source, base, done)
        own = guess([plain(ln.say.what) for ln in base.values() if ln.say][:3000])
        self.base = own if self.folder else ""
        ready = {ln.id: ln for ln in lines if ln.language == self.folder} if self.folder else {}
        old = {}
        for s in self.files.values():
            old.update({a: b for (lang, a), b in s.old.items() if lang == self.folder and b})
        # Una lingua già presente nel gioco non si sovrascrive
        used = {ln.language for ln in lines} | {lang for s in self.files.values() for lang, _ in s.old}
        name = LANGS[self.target].lower()
        self.code = name if name not in used and not any(f.startswith(f"tl/{name}/") for f in self.source_files) else name + "_ai"
        names = {}
        for s in scripts:
            names.update(s.names)
        shown = lambda who: old.get(n, n) if (n := names.get(who) or rpy.literal(who or "")) else ""
        self.units, speaker, seen = [], "", set()
        for s in scripts:
            for ln in s.lines:
                # Prima della prima etichetta non si arriva mai: sono commenti scritti come testo
                if ln.language is not None or not ln.say or ln.say.what is None or not ln.label:
                    continue
                who = ln.say.who
                speaker = speaker if who == "extend" else shown(who)
                if speaker and not is_text(speaker, "nome"):
                    speaker = ""
                text = ready[ln.id].say.what if ln.id in ready and ready[ln.id].say else ln.say.what
                self.units.append(Unit(ln.file, ln.label, "dialogo", text, ln.say.what, ln, speaker))
        texts = [(t, s.name) for s in scripts for t in s.texts]
        texts += [(rpy.Text(a, "interfaccia", f"tl/{self.folder}", 0), "") for a in old]
        texts += [(rpy.Text(t.text, "motore", t.file, 0), "") for s in self.engine.values() for t in s.texts]
        for t, _ in texts:
            if t.text not in seen:
                seen.add(t.text)
                self.units.append(Unit(t.file, "", t.cat, old.get(t.text, t.text), t.text))
        self.units = [u for u in self.units if (u.cat in cats or u.cat == "nome") and is_text(u.key, u.cat)]
        self._preset()
        n = Counter(u.cat for u in self.units)
        kinds = ", ".join(f"{T(CATEGORIES[c])}: {n[c]}" for c in CATEGORIES if n[c])
        self.log(T("Source language: {lang}. Files read: {files}. Lines: {lines} ({kinds}).", lang=T(SOURCES[self.source]),
                   files=len(self.files), lines=sum(n.values()), kinds=kinds))
        if self.folder:
            self.log(T("The game was written in {base}: that text helps the AI with genders and tone.", base=T(SOURCES[self.base])))
        return n

    def _preset(self):
        """Voci con una traduzione già decisa: quelle comuni a tutti i giochi e il nome della lingua nei menu."""
        fixed = dict(FIXED.get(self.target, {}))
        mine = OWN_NAME.get(self.source, {"Giapponese": "日本語", "Russo": "Русский", "Coreano": "한국어"}.get(self.source, ""))
        fixed.update({mine: OWN_NAME[self.target], SOURCES[self.source]: OWN_NAME[self.target]})
        for u in self.units:
            if u.cat in ("interfaccia", "motore", "scelta") and u.key in fixed:
                self.memory["texts"].setdefault(u.key, fixed[u.key])

    # -- traduzione

    def save_memory(self):
        tmp = self.work / "memoria.tmp"
        tmp.write_text(json.dumps(self.memory, ensure_ascii=False, indent=1), "utf-8")
        tmp.replace(self.mem_file)

    def pending(self):
        """Gruppi di testi diversi ancora da tradurre, uno per scena."""
        groups, seen = {}, set(self.memory["texts"])
        for u in self.units:
            if u.cat == "nome" or u.key in seen:
                continue
            seen.add(u.key)
            groups.setdefault((u.file, u.where), []).append((u.key, u))
        return groups

    def _speakers(self):
        """Nomi mostrati, da tradurre prima dei dialoghi."""
        return dict.fromkeys(u.key for u in self.units if u.cat == "nome")

    def todo(self, glossary=()):
        """Vero se resta qualcosa da tradurre: altrimenti è inutile accendere l'AI."""
        return bool(self.pending() or set(self._speakers()) - set(self.memory["names"]) - set(glossary))

    def translate(self, client, model, glossary=None, notes="",
                  progress=lambda *a: None, stop=lambda: False, batch=12, stage=lambda text: None):
        self.client, self.model = client, model
        self.glossary, self.notes = dict(glossary or {}), notes
        self.failed, self.checked, self.stuck = {}, set(), set()
        speakers = self._speakers()
        self.memory["names"].update({n: self.glossary[n] for n in speakers if n in self.glossary})
        names = [n for n in speakers if n and n not in self.memory["names"]]
        groups = self.pending()
        if groups or names:
            self.understand(stage, stop)
        self.spoken = {}
        for u in self.units:
            if u.cat == "dialogo":
                self.spoken[u.key] = self.spoken.get(u.key, frozenset()) | u.speakers
        same = {PAUSE.sub("", k): t for k, t in self.memory["texts"].items() if not PAUSE.search(k)}
        total = len(names) + sum(map(len, groups.values()))
        done = 0
        self.log(T("To translate: {n} different lines.", n=total))
        try:
            for i in range(0, len(names), 20):
                if stop():
                    raise Stopped
                part = [{"text": n, "kind": "character name", "who": "", "base": ""} for n in names[i:i + 20]]
                for n, t in zip(names[i:i + 20], self._batch(part, [])):
                    if t:
                        self.memory["names"][n] = t.replace("\n", " ")
                done += len(part)
                progress(done, total, "", "")
            for items in groups.values():
                recent = []
                for i in range(0, len(items), batch):
                    if stop():
                        raise Stopped
                    chunk = items[i:i + batch]
                    ask = [{"text": PAUSE.sub("", k), "kind": self._kind(u), "who": self._who(self.spoken.get(k, ())),
                            "base": plain(u.old) if self.folder and u.old != u.key else ""} for k, u in chunk]
                    # La stessa frase con le pause in punti diversi (scritte che tremano) si traduce una volta sola
                    new = [n for n, a in enumerate(ask) if a["text"] not in same and a["text"] not in
                           {b["text"] for b in ask[:n]}]
                    todo = [ask[n] for n in new]
                    for a, t in zip(todo, self._proofed(todo, self._batch(todo, recent[-4:]), recent[-4:]) if todo else ()):
                        if t:
                            same[a["text"]] = t
                    for (key, u), t in zip(chunk, [same.get(a["text"]) for a in ask]):
                        done += 1
                        if t:
                            t = self.memory["texts"][key] = repause(key, t)
                            recent.append((key, t))
                            progress(done, total, key, t)
                        else:
                            self.failed[key] = T("invalid translation: original kept")
                            self.log(T("Failed: {text!r}", text=key[:60]))
                    self.save_memory()
        finally:
            self.save_memory()

    # -- contesto

    def _json(self, system, user, field, limit=1500, empty=False):
        """Domanda all'AI con risposta JSON; se dopo tre tentativi non è valida restituisce None."""
        for temp, penalty in ((.2, 1.0), (.5, 1.1), (.8, 1.2)):
            try:
                value = json.loads(self.client.chat(self.model, system, user, temp, limit, penalty))[field]
            except (ValueError, KeyError, TypeError):
                continue
            if value or empty:
                return value
        return None

    def _sample(self, room=4000, parts=10):
        """Brani di dialogo presi lungo tutto il gioco, con chi parla."""
        lines = []
        for k, u in {u.key: u for u in self.units if u.cat == "dialogo"}.items():
            who = " / ".join(sorted(u.speakers))
            lines.append((f"{who}: " if who else "") + " ".join(plain(k).split()))
        out = []
        for n in range(parts):
            size = 0
            for ln in lines[len(lines) * n // parts:len(lines) * (n + 1) // parts]:
                if (size := size + len(ln)) > room // parts:
                    break
                out.append(ln)
            out.append("---")
        return "\n".join(out)

    def _cast(self):
        """Nomi dei personaggi, dal più loquace."""
        count = Counter(u.name for u in self.units if u.name)
        return ", ".join(n for n, _ in count.most_common(40))

    def understand(self, stage=lambda text: None, stop=lambda: False):
        """Prima di tradurre ricava trama, personaggi e parole ricorrenti. Quello che manca si salta."""
        def check():
            self.save_memory()
            if stop():
                raise Stopped
        src, lang = SOURCES[self.source], LANGS.get(self.target, self.target)
        sample = self._sample()
        if not self.notes.strip() and not self.memory.get("context") and sample.strip("-\n"):
            stage(T("Understanding the story"))
            text = self._json(
                "You prepare the briefing for the translators of a video game. Read the excerpts and work out what the "
                'game is about. Answer only with JSON: {"briefing": "..."}. In at most 120 words of '
                f"{lingua.NAMES[lingua.lang]} write: genre and setting, the plot, the relationships between the main "
                "characters, the tone, and how characters address each other. State only what the excerpts support.",
                f"Characters: {self._cast()}\n\nExcerpts:\n{sample}", "briefing")
            if isinstance(text, str):
                self.memory["context"] = " ".join(text.split())
                self.log(T("No notes about the game: the AI understood this. {text}", text=self.memory["context"]))
            check()
        self._meet(stage)
        check()
        if self.memory.get("terms") is None:
            stage(T("Choosing the recurring words"))
            self.memory["terms"] = self._choose_terms(src, lang)
            check()

    def _about(self):
        """Note dell'utente oppure, se mancano, la trama ricavata dall'AI."""
        return self.notes.strip() or self.memory.get("context", "")

    def _meet(self, stage):
        """Nome e genere di chi parla: in molte lingue cambiano verbi e aggettivi."""
        people = self.memory.setdefault("people", {})
        lines = {}
        for u in self.units:
            for who in u.speakers:
                lines.setdefault(who, {})[" ".join(plain(u.key).split())] = " ".join(plain(u.old).split())
        new = sorted((w for w in lines if w not in people), key=lambda w: -len(lines[w]))
        if not new:
            return
        stage(T("Recognizing the characters"))
        spoken = [ln for some in lines.values() for ln in some]
        for i in range(0, len(new), 15):
            part = new[i:i + 15]
            ask = []
            for n, who in enumerate(part):
                best = sorted(lines[who], key=lambda ln: -len(ln[:90]))[:4]
                about = [ln[:90] for ln in spoken if self._has(who, ln) and PRONOUN.search(ln)][:3]
                entry = {"id": n, "label": who, "lines": [ln[:90] for ln in best], "lines about them": about}
                if self.folder:                # russo e altre lingue mostrano il genere dove l'inglese lo perde
                    entry[f"same lines in {SOURCES[self.base]}"] = [lines[who][ln][:90] for ln in best]
                ask.append(entry)
            found = self._json(
                "You list the characters of a video game for its translators. For each id give the character's name in "
                "Latin letters, without honorifics or symbols, and the gender. If the label matches one of the known "
                "names, use that one, spelled the same way; otherwise transcribe or translate the label, without inventing. "
                'Judge the gender from the label, the name, the lines, their grammar in any language and the game notes. Answer only with JSON: {"characters": [{"id": 0, "name": "...", "gender": "male"}]}. '
                'Gender is "male", "female" or "unknown".',
                f"Game notes: {self._about()}\n\nKnown names: {self._cast()}\n\nCharacters:\n" + json.dumps(ask, ensure_ascii=False), "characters", 2000)
            answer = {str(c.get("id")): c for c in found if isinstance(c, dict)} if isinstance(found, list) else {}
            for n, who in enumerate(part):
                c = answer.get(str(n), {})
                gender = c.get("gender") if c.get("gender") in ("male", "female") else ""
                for mark, sure in (("♀", "female"), ("♂", "male")):
                    if mark in who:
                        gender = sure
                name = str(c.get("name") or "")[:40] or who
                people[who] = {"name": name, "gender": gender}
        # Lo stesso personaggio può avere più etichette: il genere trovato per una vale per tutte
        known = {p["name"].lower(): p["gender"] for p in people.values() if p["gender"]}
        for p in people.values():
            p["gender"] = p["gender"] or known.get(p["name"].lower(), "")
        self.log(T("Characters: {names}.", names=", ".join(
            f"{p['name']} ({ {'male': 'M', 'female': 'F'}.get(p['gender'], '?')})" for p in people.values())))

    def _choose_terms(self, src, lang):
        """Una traduzione unica per le parole che tornano spesso: altrimenti cambia da una frase all'altra."""
        texts = [plain(k) for k in {u.key for u in self.units if u.cat != "motore"}]
        words = re.compile(r"[\u3400-\u9fff々]{2,8}|[\u30a1-\u30faー]{3,}" if self.source == "Giapponese"
                           else r"[\u3400-\u9fff]{2,6}|[\uac00-\ud7a3]{2,}|[^\W\d_]{3,}")
        count = Counter(w.lower() for t in texts for w in set(words.findall(t)))
        often = [w for w, n in count.most_common(400) if n >= 4]
        people = {p["name"].lower() for p in self.memory.get("people", {}).values()} | set(self.memory["people"])
        terms = {}

        def keep(found):
            for t in found if isinstance(found, list) else ():
                a, b = (str(t.get(f) or "").strip() for f in ("source", "translation")) if isinstance(t, dict) else ("", "")
                if 1 < len(a) <= 40 and 0 < len(b) <= 60 and a.lower() not in people - {*ADDRESS} | {b.lower()} and not FOREIGN.search(b) \
                        and any(self._has(a, x) for x in texts):
                    terms.setdefault(a.lower() if self.source == "Inglese" else a, b)
        calls = [w for w in ADDRESS if count[w] > 2] if self.source == "Inglese" else []
        if calls:
            quotes = {w: [" ".join(t.split())[:90] for t in texts if self._has(w, t)][:4] for w in calls}
            keep(self._json(
                f"You translate a video game from {src} into {lang}. Characters call each other with the words below. For each "
                f"one choose the single {lang} word to use in the whole game, natural when spoken to that person: consider "
                "who says it, and the age and gender of who is called so. Two words for the same person may share the same "
                'translation. No articles. Answer only with JSON: {"terms": [{"source": "...", "translation": "..."}]}\n' + HINTS.get(lang, ""),
                f"Game notes: {self._about()}\n\nCharacters: {self._cast()}\n\nWords, with some lines that use them:\n"
                + json.dumps(quotes, ensure_ascii=False), "terms", 1000))
        if some := often[:200]:
            found = self._json(
                f"You prepare the glossary for translating a video game from {src} into {lang}. From the list choose up to "
                "25 concrete nouns that must always be translated the same way: objects, places, rooms, creatures, titles. "
                "No verbs, adjectives, generic words or people's names. Beware of words with several meanings: use "
                f"the excerpts to pick the one meant in this game. Give the usual {lang} word, lowercase unless it is a "
                'proper name. Answer only with JSON: {"terms": [{"source": "...", "translation": "..."}]}',
                f"Game notes: {self._about()}\n\n"
                f"Excerpts:\n{self._sample(2000)}\n\nFrequent words: {', '.join(some)}", "terms", 2000)
            keep(found)
        # Una parola inesistente nel glossario finirebbe in tutto il gioco: meglio nessuna indicazione
        terms = {a: b for a, b in self._proof([*terms.items()], loose=True) if not set(WORD.findall(b.lower())) & self.stuck}
        if terms:
            self.log(T("Recurring words: {terms}.", terms=", ".join(f"{a} = {b}" for a, b in terms.items())))
        return terms

    def _proofed(self, items, results, recent):
        results = [b for _, b in self._proof([(i["text"], t) for i, t in zip(items, results)])]
        for n, t in enumerate(results):
            bad = {w.lower() for w in WORD.findall(CODE.sub(" ", t or ""))} & self.stuck
            if bad:                             # nessuna parola valida al suo posto: la frase si dice in un altro modo
                again = [None] * len(items)
                self._ask([n], items, [protect(i["text"]) for i in items], again, recent, .4,
                          f" These words do not exist, never write them, say it another way: {', '.join(sorted(bad))}.")
                if again[n]:
                    again = self._proof([(items[n]["text"], again[n])])[0][1]
                    if not {w.lower() for w in WORD.findall(CODE.sub(" ", again))} & self.stuck:
                        self.log(T("Spelling corrected: {a!r} → {b!r}", a=t[:60], b=again[:60]))
                        results[n] = again
        return results

    def _proof(self, pairs, loose=False):
        """Corregge le parole storpiate ("seminigrato" per "seminterrato") nelle coppie (originale, traduzione).

        L'AI le scrive senza accorgersene. Gli urli allungati ("aiutooo") non sono errori."""
        lang = LANGS.get(self.target, self.target)
        found = {}
        for n, (a, b) in enumerate(pairs):
            for w in self._words(a, b) - self.checked - self.stuck:
                found.setdefault(w, n)
        wrong = self._misspelled(found, lang)
        self.checked |= set(found) - wrong
        if not wrong:
            return pairs
        right, refused = {}, set(wrong)
        for _ in range(2):                      # al secondo giro si vietano le proposte già scartate
            left = sorted(wrong - set(right))
            if not left:
                break
            ask = [{"id": i, "word": w, "original": pairs[found[w]][0], "translation": pairs[found[w]][1]}
                   for i, w in enumerate(left)]
            fixes = self._json(
                f"Some words of a {lang} translation are misspelled or invented. For each id the word \"word\" does NOT "
                f"exist in {lang}: write three different existing {lang} words, one word each, that could replace it in "
                "that sentence, with the meaning of the original, best first. "
                f"These do not exist, never write them: {', '.join(sorted(refused))}. "
                'Answer only with JSON: {"fixes": [{"id": 0, "right": ["...", "...", "..."]}]}',
                json.dumps(ask, ensure_ascii=False), "fixes")
            offers = {}
            for f in fixes if isinstance(fixes, list) else ():
                if isinstance(f, dict) and str(f.get("id")).isdigit() and int(f["id"]) < len(ask) and isinstance(f.get("right"), list):
                    w = ask[int(f["id"])]["word"]
                    # Una parola molto diversa cambierebbe articoli e accordi, una molto più corta perderebbe un pezzo
                    # ("PASSERAINON" -> "passerai"): allora si ritraduce la frase
                    offers[w] = [
                        x for x in (str(x).strip().lower() for x in f["right"])
                        if x not in refused and (loose or SequenceMatcher(None, x, w).ratio() > .6 and len(x) > len(w) * .75) and re.fullmatch(r"[^\W\d_]+", x) and not FOREIGN.search(x)]
            refused |= self._misspelled({x for some in offers.values() for x in some}, lang)
            right.update({w: next(x for x in some if x not in refused) for w, some in offers.items() if set(some) - refused})
        self.stuck |= wrong - set(right)

        def fix(m):
            new = right.get(m[0].lower())
            if not new:
                return m[0]
            return new.upper() if m[0].isupper() else new.capitalize() if m[0][0].isupper() else new
        out = []
        for a, b in pairs:
            if b:
                # I codici del gioco restano fuori dalla correzione
                codes = CODE.findall(b)
                new = "".join(WORD.sub(fix, t) + c for t, c in zip(CODE.split(b), [*codes, ""]))
                if new != b:
                    self.log(T("Spelling corrected: {a!r} → {b!r}", a=b[:60], b=new[:60]))
                b = new
            out.append((a, b))
        return out

    def _words(self, source, text):
        """Parole da controllare di una traduzione: non i nomi, le parole dell'originale e gli urli allungati."""
        names = " ".join([source, *self.memory["names"].values(), *getattr(self, "glossary", {}).values(),
                          *(p["name"] for p in self.memory.get("people", {}).values())]).lower()
        found = WORD.findall(CODE.sub(" ", PAUSE.sub("", text or "")))
        return {w for w in (w.lower() for w in found if not re.search(r"[^\W\d_][A-ZÀ-Ý][a-zà-ÿ]", w))
                if not NOISE.fullmatch(w) and not re.search(r"(.)\1\1", w) and not re.search(rf"\b{w}\b", names)}

    @staticmethod
    def _unknown(words, lang):
        """Parole che il dizionario non conosce, None se non c'è. Alcune esistono solo maiuscole: "Germania"."""
        known = ortografia.misspelled(words, lang) if words else set()
        return known and known & {w.lower() for w in ortografia.misspelled([w.capitalize() for w in known], lang) or ()}

    def _misspelled(self, words, lang):
        """Le parole dell'elenco che non esistono: decide il dizionario del sistema o, se manca, l'AI."""
        words, wrong = sorted(words), set()
        known = self._unknown(words, lang)
        if known is not None:
            return known
        # Due letture in ordine diverso: secondo le parole vicine qualcuna sfugge
        for some in (words, sorted(words, key=lambda w: w[::-1])):
            for i in range(0, len(some), 60):
                part = some[i:i + 60]
                found = self._json(
                    f"You are a {lang} spell checker. From the list, report only the entries that are not real {lang} words: "
                    "misspelled, invented, or mixed with another language. Conjugated verbs, plurals, words with attached "
                    'pronouns and proper names are fine. Answer only with JSON: {"wrong": ["...", "..."]}. '
                    'If all are fine: {"wrong": []}.', "\n".join(part), "wrong", 800, empty=True)
                if isinstance(found, list):
                    wrong |= {str(w).lower() for w in found} & set(part)
        return wrong

    @staticmethod
    def _has(term, text):
        """Vero se il testo contiene il termine: parola intera, anche al plurale, nelle lingue con gli spazi."""
        if KANA.search(term) or HAN.search(term) or HANGUL.search(term):
            return term in text
        return re.search(rf"(?<![^\W\d_]){re.escape(term)}(?:e?s)?(?![^\W\d_])", text, re.I) is not None

    def _who(self, labels):
        """Chi parla, per l'AI. Più persone possibili = la frase deve andare bene per tutte."""
        people = [self.memory["people"].get(w, {"name": w, "gender": ""}) for w in sorted(labels)]
        if len(people) > 3:
            return "various people, male and female"
        return " or ".join(dict.fromkeys(self.memory["names"].get(w, p["name"]) + f" ({p['gender'] or 'gender unknown'})"
                                         for w, p in zip(sorted(labels), people)))

    @staticmethod
    def _kind(u):
        return {"dialogo": "dialogue", "scelta": "choice for the player", "motore": "message of the game menus",
                }.get(u.cat, "menu entry or text on screen, never longer than the original")

    def _batch(self, items, recent):
        """Traduce un gruppo; quello che non supera i controlli viene ritentato da solo."""
        parts = [protect(i["text"]) for i in items]
        results = [None] * len(items)
        self._ask(range(len(items)), items, parts, results, recent, .2)
        for n, it in enumerate(items):
            # Ogni tentativo scoraggia di più le ripetizioni; l'ultimo è senza contesto
            for temp, penalty, ctx in ((.1, 1.0, recent), (.5, 1.15, recent), (.8, 1.3, [])):
                if results[n] is None:
                    self._ask([n], items, parts, results, ctx, temp, penalty=penalty)
            # Molto più corta dell'originale: di solito manca una frase
            if results[n] and self.source == "Inglese" and len(it["text"]) > 30 and len(results[n]) < len(it["text"]) * .5:
                again = [None] * len(items)
                self._ask([n], items, parts, again, recent, .3, " Translate every sentence, skip nothing.")
                results[n] = max(results[n], again[n] or "", key=len)
            voi = PLURAL.get(LANGS.get(self.target, self.target))
            if results[n] and voi and voi.search(results[n]):
                again = [None] * len(items)
                self._ask([n], items, parts, again, recent, .3,
                          " If this line talks to one person, use the singular (tu or lei), never voi, siate, venite.")
                results[n] = again[n] or results[n]
        return results

    def _ask(self, idx, items, parts, results, recent, temp, extra="", penalty=1.0):
        lang = LANGS.get(self.target, self.target)
        payload = []
        for n in idx:
            entry = {"id": n, "kind": items[n]["kind"], "text": parts[n][1]}
            if items[n]["who"]:
                entry["speaker"] = items[n]["who"]
            if items[n].get("base"):
                entry["original"] = items[n]["base"]
            payload.append(entry)
        text = " ".join(p["text"] for p in payload)
        sounds = SOUNDS.get(lang, {}) if self.source == "Inglese" else {}
        terms = {**sounds, **self.memory["names"], **self.memory.get("terms", {}), **self.glossary}
        terms = {k: v for k, v in terms.items() if k and self._has(k, text)}
        src = SOURCES[self.source]
        tags = "- The source has no tags: never add any.\n"
        if re.search(r"<[xv]\d+>", text):
            tags = (
                "- Tags like <x0> are game codes: copy every tag unchanged, once, at the matching point.\n"
                "- Tags like <v0> become a name or a number in the game: use them as a word of the sentence, with "
                "normal spaces around them, e.g. 'Hi, <v0>!' => 'Ciao, <v0>!' in Italian.\n")
        system = (
            f"You are an expert video game localizer translating a visual novel from {src} into {lang}. "
            f"Write natural, idiomatic {lang} as a native speaker would say it, matching each character's tone. "
            "Lines are consecutive, so use the others as context.\n"
            "Rules:\n"
            '- Answer only with JSON in this form: {"items": [{"id": 0, "text": "translation"}]}\n'
            "- Return exactly one item for each id, translated and never merged with others.\n"
            + tags +
            "- Keep line breaks only where the source has them. Add no notes or explanations.\n"
            "- Menu entries, choices and item names must stay short. Choices are actions the player may take now: "
            f"phrase them as {lang} game menus do, never in the past.\n"
            "- \"speaker\" says who talks: words the speaker uses about themselves agree with that gender. When it lists "
            "people of different genders, an unknown one or none, choose words that fit any gender.\n"
            "- Two similar lines in a row are often alternatives after a choice: translate each on its own.\n"
            "- Translate titles and forms of address too (Sir, Mr., Teacher). Never drop a sentence.\n"
            "- Translate idioms, slang and puns by meaning, not word by word. Sounds and stage directions such as "
            f"\"Sigh\" or \"Gasp\" become the interjection {lang} comics use, not a noun.\n"
            + HINTS.get(lang, "") +
            f"- Use only correct {lang} words: check spelling and agreement, never mix in a third language.\n"
            f"- Do not leave any {src} words untranslated, except proper names, written in Latin letters." + extra)
        if about := self._about():
            system += "\nAbout this game: " + about
        if any("original" in p for p in payload):
            system += (f"\n\"text\" was translated from the {SOURCES[self.base]} line in \"original\": translate \"text\", and use "
                       "\"original\" to understand the gender of the people, who is addressed and the exact meaning")
        if terms:
            system += "\nGlossary, to adapt to the sentence (plural, article, capital letters) and to ignore where the word means something else: " + "; ".join(f"{k} = {v}" for k, v in terms.items())
        user = ""
        if recent:
            user = "Previous lines (context only):\n" + "\n".join(f"{a} => {b}" for a, b in recent) + "\n\n"
        user += "Translate:\n" + json.dumps({"items": payload}, ensure_ascii=False)
        # Tetto proporzionato al testo: qualche modello a volte non si ferma più
        limit = 120 + sum(40 + 3 * len(p["text"]) for p in payload)
        raw = self.client.chat(self.model, system, user, temp, min(limit, 4000), penalty)
        try:
            answer = {int(i["id"]): str(i["text"]) for i in json.loads(raw)["items"]}
        except (ValueError, KeyError, TypeError):
            return
        for n in idx:
            if n in answer and results[n] is None:
                results[n] = self._check(answer[n], parts[n])

    def _check(self, text, part):
        head, source, tail, codes = part
        text = text.replace("\r", "").replace("\\n", "\n").replace("\\", "").strip()
        tags = re.findall(r"<[xv](\d+)>", text)
        if not text or sorted(tags, key=int) != [str(i) for i in range(len(codes))]:
            return None
        # Caratteri di un'altra lingua, a meno che non fossero già nel testo ("Русский" in un menu inglese)
        if FOREIGN.search(text) and (FOREIGN.search(source) is None or SOURCES[self.source] in ("Japanese", "Russian", "Chinese", "Korean")):
            return None
        if source.endswith("]") and not text.endswith("]"):    # "[[close]": la parentesi finale si perde spesso
            text += "]"
        # Parentesi e simboli che l'originale non ha: Ren'Py li leggerebbe come codici
        if any(c in text and c not in source for c in "{}[]^\t|"):
            return None
        if len(text) > 60 + len(source) * 6:
            return None
        if LOOP.search(text) and not LOOP.search(source):
            return None
        bare = re.sub(r"<[xv]\d+>", "", source)
        if len(re.findall(r"[A-Z]", bare)) > 2 and bare == bare.upper():       # le urla restano maiuscole
            text = "".join(t if re.fullmatch(r"<[xv]\d+>", t) else t.upper() for t in re.split(r"(<[xv]\d+>)", text))
        text = head + re.sub(r"<[xv](\d+)>", lambda m: codes[int(m[1])], text) + tail
        whole = head + re.sub(r"<[xv](\d+)>", lambda m: codes[int(m[1])], source) + tail
        return text if balanced(text) or not balanced(whole) else None

    # -- scrittura

    def render(self, u):
        """-> (testo finale o None, avviso)"""
        kind = "names" if u.cat == "nome" else "texts"
        text = self.memory[kind].get(u.key)
        if text is None:
            return None, self.failed.get(u.key, T("not translated yet")) if kind == "texts" else ""
        for a, b in {"“": '"', "”": '"', "’": "'", "‘": "'", "\u00a0": " "}.items():
            if a not in u.key:
                text = text.replace(a, b)
        if not balanced(text) and balanced(u.key):
            return text, T("a text tag such as {{b}} is not closed: the original is used")
        return text, ""

    def problems(self):
        """Testi da controllare: [(Unit, testo finale o None, motivo)]"""
        found, seen = [], set()
        words = {u.key: self._words(u.key, self.memory["texts"].get(u.key)) for u in self.units}
        odd = self._unknown(set().union(*words.values()), LANGS.get(self.target, self.target)) or set()
        for u in self.units:
            if u.key in seen:
                continue
            seen.add(u.key)
            text, warn = self.render(u)
            if not warn and words[u.key] & odd:
                warn = T("not in the dictionary: {words}", words=", ".join(sorted(words[u.key] & odd)))
            if warn:
                found.append((u, text, warn))
        return found

    def _bad_fonts(self):
        """Font del gioco a cui mancano lettere della lingua d'arrivo."""
        need = {ord(c) for c in ACCENTS.get(self.target, "")}
        bad = []
        for f in self.source_files:
            if f.lower().endswith((".ttf", ".otf", ".ttc")) and not f.startswith("tl/"):
                letters = rpy.font_letters(self.source_files.read(f))
                if letters and need - letters:
                    # Ren'Py 8 accetta anche il solo nome dei file nella cartella fonts/
                    bad += [f, f.rsplit("/", 1)[-1]]
        return list(dict.fromkeys(bad))

    def apply(self):
        """Scrive la lingua nuova in game/tl/, la rilegge e la fa controllare a Ren'Py."""
        files, strings, samples, errors, written = {}, {}, [], [], 0
        expect = {}
        for u in self.units:
            text, _ = self.render(u)
            if text is None or not balanced(text) and balanced(u.key):
                text = u.key                   # senza blocco Ren'Py mostrerebbe la lingua di base, non quella d'origine
            if u.line is not None:
                code = rpy.block_code(u.line, text)
                if code is None:
                    self.log(T("SKIPPED {rel}: {e}", rel=f"{u.file}:{u.line.line}", e=T("unusual dialogue block")))
                    continue
                ident = u.line.id.replace(".", "_")
                files.setdefault(re.sub(r"\.rpym?c$", ".rpy", u.file), []).append(
                    f"# {u.file}:{u.line.line}\ntranslate {self.code} {ident}:\n\n" + "".join(f"    {ln}\n" for ln in code))
                expect[ident] = text
                if text != u.key and len(samples) < 400:
                    samples.append((u.key, text))
            elif u.old not in strings:
                strings[u.old] = text
            written += text != u.key
        root = self.out / "game/tl" / self.code
        mark = root / "_traduzione.rpy"
        if root.exists():
            if not mark.exists():
                raise rpy.RpyError(T("The folder {name} already exists and was not created by this program.", name=str(root)))
            shutil.rmtree(root)
        root.mkdir(parents=True)
        # Immagini e altri file che il gioco ha nella lingua d'origine
        if self.folder:
            for f in self.source_files:
                if f.startswith(f"tl/{self.folder}/") and not f.endswith((".rpy", ".rpyc", ".rpym", ".rpymc")):
                    dest = root / f.split("/", 2)[2]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(self.source_files.read(f))
        fonts = self._bad_fonts()
        if fonts:
            self.log(T("Fonts without all the accented letters, replaced with Ren'Py's own: {names}.",
                       names=", ".join(f for f in fonts if "/" in f or f"fonts/{f}" not in fonts)))
        mark.write_text(SETUP.format(new=self.code, source=self.folder, fonts=fonts, saves="-" + self.code), "utf-8-sig")
        body = f"translate {self.code} strings:\n\n" + "".join(
            f"    old {rpy.quoted(a)}\n    new {rpy.quoted(b)}\n\n" for a, b in strings.items())
        texts = {name: "\n".join(blocks) for name, blocks in files.items()}
        if strings:
            texts["_testi.rpy"] = body
        got, again = {}, {}
        for name, text in texts.items():
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, "utf-8-sig", newline="\n")
            a, b = rpy.read_back(dest.read_text("utf-8-sig"))
            got.update(a)
            again.update(b)
        for what, wrong in ((expect, got), (strings, again)):
            errors += [T("text read back differs from what was written: {text!r}", text=str(v)[:40])
                       for k, v in what.items() if wrong.get(k) != v]
        errors += self._engine_check()
        for e in errors[:10]:
            self.log(T("ERROR: ") + e)
        report, path = self.problems(), self.work / "da_controllare.csv"
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(("File", T("Where"), T("Type"), T("Original"), T("Translation"), T("Reason")))
            w.writerows((u.file, u.where, T(CATEGORIES.get(u.cat, "Names")), u.key, t or "", why) for u, t, why in report)
        self.log(T("Lines written and verified: {n}. To check: {bad}.", n=written, bad=len(report)))
        return {"written": written, "files": len(texts), "problems": len(report),
                "errors": errors, "samples": samples, "report": path}

    def _engine_check(self):
        """Fa compilare la traduzione al Ren'Py del gioco: è lui a dire se la accetta. -> errori"""
        exe = game_exe(self.out) if engine_ok(self.out) else None
        if not exe:
            return []
        logs = [self.out / n for n in ("errors.txt", "traceback.txt")]
        for f in logs:
            f.unlink(missing_ok=True)
        saves = tempfile.mkdtemp()             # mai nella cartella dei salvataggi dell'utente
        command = [str(exe)] if os.name == "nt" else ["sh", str(exe)]
        try:
            res = subprocess.run([*command, str(self.out), "compile", "--savedir", saves], cwd=self.out, stdin=subprocess.DEVNULL, capture_output=True,
                                 timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                 env={**os.environ, "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"})
        except (OSError, subprocess.TimeoutExpired) as e:
            self.log(T("Ren'Py could not check the translation: {e}", e=e))
            return []
        finally:
            shutil.rmtree(saves, ignore_errors=True)
        for f in logs:
            if f.exists():
                text = [ln.strip() for ln in f.read_text("utf-8", "replace").lstrip("\ufeff").splitlines() if ln.strip()]
                return [T("Ren'Py refuses the translation: {text}", text=" ".join(text)[:300])]
        compiled = (self.out / "game/tl" / self.code / "_traduzione.rpyc").exists()
        if res.returncode or not compiled:
            self.log(T("Ren'Py could not check the translation: {e}", e=f"exit code {res.returncode}"))
        else:
            self.log(T("Ren'Py loaded the translated game without errors."))
        return []
