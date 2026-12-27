"""Crea un piccolo gioco Ren'Py finto e prova l'intero percorso.

python prova.py                        con traduzioni finte, pochi secondi
python prova.py gemma4-hauhau:12b      anche traduzione vera con Ollama
"""
import ast
import io
import json
import pickle
import re
import struct
import sys
import tempfile
import types
import zlib
from pathlib import Path

import ai
import colab
import lingua
import ortografia
import rpy
import traduci

REAL_SPELLING = ortografia.misspelled


# ------------------------------------------------- script compilati finti

def fake(module, name, base=object):
    """Classe con il nome di una vera di Ren'Py, così il pickle la cita come farebbe il motore."""
    parts = module.split(".")
    for i in range(1, len(parts) + 1):
        sys.modules.setdefault(".".join(parts[:i]), types.ModuleType(".".join(parts[:i])))
    cls = type(name, (base,), {"__module__": module, "__qualname__": name})
    setattr(sys.modules[module], name, cls)
    return cls


class PyCodeBase:
    def __getstate__(self):
        return 1, self.source, ("x.rpy", 1), "exec", 2


NODES = {n: fake("renpy.ast", n) for n in ("Label", "Say", "Translate", "TranslateString", "TranslateBlock", "UserStatement", "Menu",
                                           "Define", "Show", "Screen", "Init")}
PyCode = fake("renpy.ast", "PyCode", PyCodeBase)
PyExpr = fake("renpy.ast", "PyExpr", str)
SL = {n: fake("renpy.sl2.slast", n) for n in ("SLScreen", "SLDisplayable")}
Text = fake("renpy.text.text", "Text")


def node(kind, /, **values):
    n = (NODES | SL)[kind]()
    n.__dict__.update({"filename": "script.rpy", "linenumber": 7, **values})
    return n


def code(source):
    c = PyCode()
    c.source = source
    return c


def say(what, who=None, **more):
    return node("Say", **{"who": who, "what": what, "attributes": None, "temporary_attributes": None, "interact": True,
                          "arguments": None, "with_": None, **more})


def line(ident, *nodes, lang=None):
    return node("Translate", identifier=ident, language=lang, block=list(nodes))


def compiled(stmts, old=False):
    body = zlib.compress(pickle.dumps(({"version": 1}, stmts), 2))
    if old:
        return body
    raw = zlib.compress(pickle.dumps(({}, []), 2))         # blocco 1: senza identificatori
    at = 10 + 36
    return (b"RENPY RPC2" + struct.pack("<III", 1, at, len(raw)) + struct.pack("<III", 2, at + len(raw), len(body))
            + bytes(12) + raw + body)


def archive(files, key=0x42424242):
    out, index = io.BytesIO(), {}
    out.write(b" " * 34)
    for name, data in files.items():
        index[name] = [(out.tell() ^ key, (len(data)) ^ key, data[:3].decode("latin1"))]
        out.write(data[3:])
    at = out.tell()
    out.write(zlib.compress(pickle.dumps(index, 2)))
    out.seek(0)
    out.write(b"RPA-3.0 %016x %08x\n" % (at, key))
    return out.getvalue()


def make(root, russian=False):
    """Gioco in inglese oppure in russo con la traduzione inglese."""
    en = {"start_1": "I am tired of waiting.", "start_2": "Take the {b}metal bat{/b}, [player]!\nQuickly!", "start_3": "GO AWAY NOW",
          "start_4": "Wha{w=.5}t is it?", "start_5": "Hi."}
    ru = {"start_1": "Я устала ждать.", "start_2": "Возьми {b}биту{/b}, [player]!\nБыстро!", "start_3": "УХОДИ СЕЙЧАС",
          "start_4": "Чт{w=.5}о это?", "start_5": "Привет."}
    for n, (a, b) in enumerate((("one", "один"), ("two", "два"), ("three", "три")), 6):       # una parola che torna spesso
        en[f"start_{n}"], ru[f"start_{n}"] = f"Metal bat number {a}.", f"Бита номер {b}."
    words = {"Go home": "Идти домой", "Stay here": "Остаться", "Anna": "Анна", "The end": "Конец", "Load": "Загрузить", "Secret garden": "Тайный сад"}
    t = ru if russian else en
    w = words if russian else {k: k for k in words}
    script = [
        line("doc", say("Commento prima di ogni etichetta")),
        node("Define", varname="a", code=code(f"Character(_({w['Anna']!r}), color='#fff')")),
        node("Define", varname="n_nvl", code=code("Character('Nighten', kind=nvl, callback=Phone_SendSound)")),
        node("Label", name="start", hide=False, block=[
            line("start_1", say(t["start_1"], "a", attributes=("happy",), temporary_attributes=("smile",))),
            line("start_2", node("UserStatement", line="nvl clear", block=[]), say(t["start_2"], with_="dissolve")),
            node("Menu", items=[(w["Go home"], "True", [line("start_3", say(t["start_3"], '"Bob"'))]), (w["Stay here"], "True", [])]),
            line("start_4", say(t["start_4"], "a", interact=False)), line("start_5", say(t["start_5"], "extend")),
            *(line(f"start_{n}", say(t[f"start_{n}"])) for n in (6, 7, 8)),
            node("Show", imspec=(("text", f"_({w['The end']!r})"), None, None, [], None, None, [])),
        ]),
    ]
    screen = [node("Init", block=[node("Screen", screen=node("SLScreen", children=[
        node("SLDisplayable", displayable=Text, positional=[PyExpr(repr(w["Load"]))], keyword=[], children=[]),
        node("SLDisplayable", displayable=Text, positional=[PyExpr("'[page]'")], keyword=[], children=[]),
        node("SLDisplayable", displayable=Text, positional=[PyExpr("name")], keyword=[("tip", PyExpr(f"_({w['Secret garden']!r})"))], children=[]),
        node("SLDisplayable", displayable=Text, positional=[PyExpr("'English'")], keyword=[], children=[]),
    ]))])]
    files = {"script.rpyc": compiled(script), "screens.rpyc": compiled(screen, old=True), "font/a.ttf": b"non e' un font"}
    if russian:
        files["tl/english/script.rpyc"] = compiled(
            [line(k, say(v, "a"), lang="english") for k, v in en.items()]
            + [node("TranslateString", language="english", old=b, new=a) for a, b in words.items()])
        files["tl/english/images/logo.png"] = b"immagine inglese"
    (root / "game").mkdir(parents=True)
    (root / "game/archive.rpa").write_bytes(archive(files))
    (root / "game/script.rpy").write_text("# sorgente", "utf-8")
    (root / "renpy/common").mkdir(parents=True)
    (root / "renpy/common/00gui.rpyc").write_bytes(compiled([node("Define", varname="x", code=code('_("Are you sure?")')),
                                                             node("Define", varname="y", code=code('_("Something else happened.")'))]))
    return en, ru


# ------------------------------------------------------------- AI finta

class Fake:
    """Finto Ollama: risponde in modo prevedibile, sbagliando apposta la prima volta."""
    def __init__(self):
        self.asked = []

    def chat(self, model, system, user, temp, limit, penalty):
        if "Translate:\n" not in user:         # domande sul gioco, fatte prima di tradurre
            if '"briefing"' in system:
                return json.dumps({"briefing": "Una storia di prova."})
            if '"characters"' in system:
                return json.dumps({"characters": [{"id": c["id"], "name": "Nome", "gender": "female"}
                                                  for c in json.loads(user.split("Characters:\n")[1])]})
            if '"wrong"' in system:
                return json.dumps({"wrong": [w for w in user.split("\n") if w in ("mazsa", "seminigrato", "svenhire")]})
            if '"fixes"' in system:
                right = {"mazsa": "mazza", "seminigrato": "seminterrato"}
                return json.dumps({"fixes": [{"id": i["id"], "right": [i["word"], right.get(i["word"], i["word"])]} for i in json.loads(user)]})
            return json.dumps({"terms": [{"source": "metal bat", "translation": "mazsa"}, {"source": "assente", "translation": "x"}]})
        items = json.loads(user.split("Translate:\n")[1])["items"]
        self.asked += [(system, i) for i in items]
        if len(self.asked) == len(items):
            return "{rotto"
        return json.dumps({"items": [{"id": i["id"], "text": 'Perché "così", papà? ' + " ".join(re.findall(r"<[xv]\d+>", i["text"]))} for i in items]})


# ---------------------------------------------------------------- prove

def check_reader():
    """Il lettore non esegue codice, capisce i formati e riscrive le battute come Ren'Py."""
    class Evil:
        def __reduce__(self):
            return print, ("codice eseguito!",)
    got = rpy.loads(pickle.dumps([Evil()], 2))
    assert isinstance(got[0], rpy.Stub), got
    for bad in (b"", b"x" * 40, b"RENPY RPC2" + bytes(12)):
        try:
            rpy.load_script(bad)
            raise AssertionError("script rovinato accettato")
        except rpy.RpyError:
            pass
    assert rpy.code_strings("a = _('Uno') + __(\"D\\\"ue\") + x_('no') + obj.Text('no')") == [("Uno", "interfaccia"), ('D"ue', "interfaccia")]
    assert rpy.code_strings('_p("""\n  Una riga\n  sola.\n\n  Altra.\n  """)') == [("Una riga sola.\n\nAltra.", "interfaccia")]
    assert rpy.say_string('Dice "ciao"\ne  va \\ via') == '"Dice \\"ciao\\"\\ne \\ va \\\\ via"'
    assert rpy.font_letters(b"non e' un font") is None


def check_text():
    """Codici di Ren'Py protetti, chiusi al posto giusto e mai inventati."""
    assert traduci.protect("{i}Hi [name!t], {b}you{/b}{/i}{w}") == ("{i}", "Hi <v0>, <x1>you", "{/b}{/i}{w}", ["[name!t]", "{b}"])
    assert traduci.balanced("{b}a{/b} {w} {color=#fff}b{/color}") and not traduci.balanced("{/b}a{b}") and traduci.balanced("{{b} [[x]")
    p = traduci.Project(".", "x")
    p.source = "Inglese"
    part = traduci.protect("a {b}word{/b} here")
    assert p._check("una <x0>parola<x1> qui", part) == "una {b}parola{/b} qui"
    assert p._check("una <x1>parola<x0> qui", part) is None                            # chiuso prima di essere aperto
    assert p._check("chiudi", traduci.protect("[[close]")) == "[[chiudi]"
    for bad in ("una <x0>parola qui", "una <x0>par[ola<x1>", "una <x0>слово<x1>", "una <x0>正常<x1>"):
        assert p._check(bad, part) is None, bad
    assert traduci.repause("Wha{w}t", "Cosa") == "Cos{w}a" and traduci.PAUSE.sub("", "Hi{w} yo{w=.5}u") == "Hi{w} you"
    assert traduci.is_text("I...", "dialogo") and traduci.is_text("Q.Save", "interfaccia") and not traduci.is_text("H", "interfaccia") and not traduci.is_text("gui/a.png", "interfaccia")
    assert traduci.guess(["Привет", "мир", "ok"]) == "Russo" and traduci.guess(["日本", "です", "学校"]) == "Giapponese"
    assert set(traduci.CODE.findall("{#file_time}%A, %d %B, 100% sure %(x)s")) == {"{#file_time}", "%A", "%d", "%B", "%(x)s"}
    # Ollama che interrompe il modello incantato: la frase si salta, la traduzione continua
    o = traduci.Ollama()

    def aborted(*_, **__):
        raise RuntimeError('Ollama: {"error":"prediction aborted, token repeat limit reached"}')
    o._open = aborted
    assert o.chat("x", "", "", .1) == ""


def check_game(tmp, russian, client=None, model="x"):
    game, out = tmp / f"gioco{russian}", tmp / f"tradotto{russian}"
    en, ru = make(game, russian)
    before = {p: p.read_bytes() for p in game.rglob("*") if p.is_file()}
    assert traduci.game_root(game / "game") == game and traduci.check_game(game)[0] and not traduci.check_game(tmp / "niente")[0]
    log = []
    p = traduci.Project(game, out, log.append)
    p.prepare()
    n = p.analyze()
    assert p.source == "Inglese" and p.folder == ("english" if russian else None), (p.source, p.folder)
    assert n["dialogo"] == 8 and n["scelta"] == 2 and n["motore"] == 2, n
    units = {u.key: u for u in p.units}
    assert set(en.values()) | {"The end", "Load", "Secret garden", "Go home", "Anna", "Bob"} <= set(units), set(units)
    assert "[page]" not in units and "Nighten" not in units
    assert units["I am tired of waiting."].name == units["Hi."].name == "Anna" and units["GO AWAY NOW"].name == "Bob"
    fake = client or Fake()
    assert p.todo()
    p.translate(fake, model, glossary={"Bob": "Roberto"})
    assert not p.todo() and p.memory["names"]["Bob"] == "Roberto"
    texts = p.memory["texts"]
    assert texts["Load"] == "Carica" and texts["Are you sure?"] == "Sei sicuro?" and texts["English"] == "Italiano"      # voci già decise
    if not client:
        assert p.memory["context"] and p.memory["terms"] == {"metal bat": "mazza"}
        asked = {i["text"]: (i, system) for system, i in fake.asked}
        assert "female" in asked["Hi."][0]["speaker"] and "Una storia di prova." in asked["Hi."][1]
        assert asked["Hi."][0].get("original") == ("Привет." if russian else None)
        assert "Load" not in asked and "What is it?" in asked
    assert texts["GO AWAY NOW"].isupper() and "{w=.5}" in texts[en["start_4"]] and "[player]" in texts[en["start_2"]]
    res = p.apply()
    assert res["written"] and not res["errors"] and not (res["problems"] and not client), res
    root = out / "game/tl/italian"
    lines, strings = rpy.read_back((root / "script.rpy").read_text("utf-8-sig"))[0], rpy.read_back((root / "_testi.rpy").read_text("utf-8-sig"))[1]
    assert set(lines) == set(en) and lines["start_1"] == texts[en["start_1"]]
    old = (lambda a: {"Go home": "Идти домой", "Anna": "Анна"}[a]) if russian else str
    assert strings[old("Go home")] == texts["Go home"] and strings[old("Anna")] == p.memory["names"]["Anna"]
    body = (root / "script.rpy").read_text("utf-8")
    assert "    nvl clear\n    \"" in body and "    a happy @ smile \"" in body and "\" with dissolve\n" in body and "\" nointeract\n" in body
    assert '    "Bob" "' in body and "\n    extend \"" in body
    setup = (root / "_traduzione.rpy").read_text("utf-8-sig")
    ast.parse("if 1:\n" + setup.split("hide:\n", 1)[1])
    assert "config.save_directory += '-italian'" in setup
    assert f"'italian', {'english' if russian else None!r}" in setup
    assert (root / "images/logo.png").exists() == russian
    assert before == {q: q.read_bytes() for q in before}, "originale modificato"
    p.apply()                                  # la seconda scrittura sostituisce la prima
    # Una riga impossibile non ferma le altre e resta nella lingua d'origine
    broken = traduci.Project(game, tmp / f"rotto{russian}", lambda _: None)
    broken.prepare()
    broken.analyze()
    broken.translate(type("Muto", (), {"chat": lambda *_: "{}"})(), "x")
    assert en["start_1"] in broken.failed
    res = broken.apply()
    assert not res["errors"] and res["problems"]
    assert rpy.read_back((broken.out / "game/tl/italian/script.rpy").read_text("utf-8-sig"))[0]["start_1"] == en["start_1"]
    # Altra lingua, memoria a parte; ripresa
    es = traduci.Project(game, out, lambda _: None, "Spagnolo")
    es.prepare()
    es.analyze()
    assert es.pending() and es.code == "spanish"
    q = traduci.Project(game, out, lambda _: None)
    q.prepare()
    q.analyze()
    assert not q.pending()
    if client:
        for a, b in texts.items():
            print("   ", repr(a), "->", repr(b))


def check_proof():
    """Le parole storpiate si correggono una per una: maiuscole, codici e parole giuste restano."""
    p = traduci.Project(".", "x", lambda _: None)
    p.client, p.model, p.source = Fake(), "x", "Inglese"
    p.checked, p.stuck = set(), set()
    assert p._proof([("a", "Nel Seminigrato {b}seminigrato{/b}, svenhire."), ("Mr. Seminigrato", None)]) == [
        ("a", "Nel Seminterrato {b}seminterrato{/b}, svenhire."), ("Mr. Seminigrato", None)]
    assert p.stuck == {"svenhire"}


def check_spelling():
    """Il dizionario del sistema, se c'è, distingue le parole storpiate da quelle giuste."""
    assert not REAL_SPELLING(["Germania"], "Italian")
    found = REAL_SPELLING(["seminigrato", "seminterrato", "nasconderlo"], "Italian")
    assert found in (None, {"seminigrato"}), found
    assert REAL_SPELLING(["x"], "Klingon") is None


def check_models():
    """Ogni scheda video riceve un modello che ci sta."""
    models = {"piccolo": {"vram": 4}, "medio": {"vram": 6}, "grande": {"vram": 10}, "a mano": {"vram": 0}}
    for vram, name in ((0, "piccolo"), (3.9, "piccolo"), (4, "piccolo"), (5.9, "medio"), (8, "medio"), (9.8, "grande"), (24, "grande")):
        assert ai.best_model(vram, models) == name, (vram, name)
    assert ai.best_model(4) in ai.MODELS and ai.MODELS[ai.best_model(4)]["vram"] == 4
    for name, m in ai.MODELS.items():
        assert not m["url"] or m["size"] and len(m["sha256"]) == 64, name
    assert ai.video_memory() >= 0


def imports(name):
    """Moduli del progetto importati da un file."""
    tree = ast.walk(ast.parse((traduci.BASE / name).read_text("utf-8")))
    found = {a.name for n in tree if isinstance(n, ast.Import) for a in n.names}
    return {f"{m}.py" for m in found if (traduci.BASE / f"{m}.py").exists()}


def check_colab():
    """Sulla macchina di Colab devono arrivare tutti i file che ai.py importa."""
    source = (traduci.BASE / "colab_remoto.py").read_text("utf-8")
    sent = set(ast.literal_eval(re.search(r"REMOTE_FILES = (\(.*?\))", source, re.S)[1]))
    need, new = set(), {"ai.py"}
    while new:
        need |= new
        new = set().union(*map(imports, new)) - need
    assert need <= sent, f"file mancanti su Colab: {need - sent}"


def check_texts():
    """Ogni testo dell'interfaccia deve avere la versione italiana, con gli stessi segnaposto."""
    used = {*traduci.CATEGORIES.values(), *traduci.LANGS.values(), *traduci.SOURCES.values(), *colab.ERRORS.values(), "Names"}
    for name in ("app.pyw", "traduci.py", "ai.py", "colab.py", "rpy.py"):
        for n in ast.walk(ast.parse((traduci.BASE / name).read_text("utf-8"))):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "T" and isinstance(n.args[0], ast.Constant):
                used.add(n.args[0].value)
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "STEPS":
                used |= set(ast.literal_eval(n.value))
    assert used == set(lingua.IT), f"testi senza versione italiana o inutilizzati: {used ^ set(lingua.IT)}"
    fields = lambda t: sorted(re.findall(r"{[^}]*}", t))
    assert all(fields(a) == fields(b) for a, b in lingua.IT.items()), "segnaposto diversi"


if __name__ == "__main__":
    check_texts()
    check_models()
    check_colab()
    check_spelling()
    check_reader()
    check_text()
    ortografia.misspelled = lambda *_: None    # senza dizionario decide l'AI
    check_proof()
    with tempfile.TemporaryDirectory() as tmp:
        print("--- gioco in inglese")
        check_game(Path(tmp), False)
        print("--- gioco in russo con traduzione inglese")
        check_game(Path(tmp), True)
    if len(sys.argv) > 1:
        print("--- traduzione vera")
        ortografia.misspelled = REAL_SPELLING
        runtime = ai.Runtime()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                check_game(Path(tmp), True, runtime.ensure(sys.argv[1], lambda *_: None), sys.argv[1])
        finally:
            runtime.close()
    print("Tutto a posto")
