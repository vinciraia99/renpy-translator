"""Lettura dei giochi Ren'Py (archivi .rpa, script .rpyc) e scrittura delle traduzioni .rpy.

Gli script compilati sono file pickle: aprirli con il pickle normale eseguirebbe codice del gioco. Qui
ogni classe sconosciuta diventa un guscio vuoto (Stub) che conserva solo i dati, quindi non parte niente.
"""
import ast
import io
import pickle
import re
import struct
import sys
import zlib
from collections import OrderedDict, defaultdict
from dataclasses import dataclass
from pathlib import Path

from lingua import T


class RpyError(Exception):
    pass


# ---------------------------------------------------------------- pickle

class Stub:
    """Oggetto di Ren'Py ridotto ai suoi attributi."""
    def __new__(cls, *args, **_):
        self = object.__new__(cls)
        self.__dict__["_args"] = args
        return self

    def __init__(self, *_, **__):
        pass

    def __setstate__(self, state):
        if type(self).__name__ == "PyCode" and isinstance(state, tuple) and len(state) > 3:
            self.__dict__["source"] = state[1]     # (versione, codice, posizione, modo, ...)
            return
        for part in state if isinstance(state, tuple) and len(state) == 2 and isinstance(state[1], dict) else (state,):
            if isinstance(part, dict):
                self.__dict__.update(part)
            elif part is not None:
                self.__dict__["_state"] = part

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return None


class Expr(str):
    """PyExpr: codice Python scritto in un comando del gioco."""
    def __new__(cls, text="", *_):
        return str.__new__(cls, text)

    def __setstate__(self, _):
        pass


class StubList(list):
    def __setstate__(self, _):
        pass


class StubDict(dict):
    def __setstate__(self, _):
        pass


class StubSet(set):
    def __setstate__(self, _):
        pass


SAFE = {("collections", "OrderedDict"): OrderedDict, ("collections", "defaultdict"): defaultdict}
for _name in ("list", "dict", "set", "frozenset", "tuple", "str", "bytes", "bytearray", "int", "float", "bool", "object", "complex"):
    SAFE["builtins", _name] = getattr(__import__("builtins"), _name)
SAFE["builtins", "unicode"] = str
SAFE["builtins", "long"] = int


def _encode(text, encoding="latin1", *_):
    """_codecs.encode: Python lo usa nei pickle per i bytes. Solo la codifica innocua."""
    return text.encode("latin1" if encoding not in ("utf-8", "utf8") else "utf-8")


class Unpickler(pickle.Unpickler):
    def __init__(self, data):
        super().__init__(io.BytesIO(data), encoding="utf-8", errors="surrogateescape")
        self.made = {}

    def find_class(self, module, name):
        module = {"__builtin__": "builtins"}.get(module, module)
        if (module, name) in SAFE:
            return SAFE[module, name]
        if (module, name) in (("copy_reg", "_reconstructor"), ("copyreg", "_reconstructor")):
            return lambda cls, base, state: cls.__new__(cls) if base is object else cls.__new__(cls, state)
        if (module, name) in (("copy_reg", "__newobj__"), ("copyreg", "__newobj__")):
            return lambda cls, *args: cls.__new__(cls, *args)
        if (module, name) == ("_codecs", "encode"):
            return _encode
        base = {"PyExpr": Expr, "RevertableList": StubList, "RevertableDict": StubDict, "RevertableSet": StubSet}.get(name, Stub)
        key = module, name
        if key not in self.made:
            self.made[key] = type(name, (base,), {"__module__": module})
        return self.made[key]


def loads(data):
    # Gli alberi degli script molto annidati superano il limite normale
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old, 20000))
    try:
        return Unpickler(data).load()
    finally:
        sys.setrecursionlimit(old)


def load_script(data):
    """Comandi contenuti in un file .rpyc."""
    if data.startswith(b"RENPY RPC2"):
        at, chunk = 10, None
        while at + 12 <= len(data):
            slot, start, size = struct.unpack_from("<III", data, at)
            at += 12
            if slot == 0:
                break
            # Il blocco 1 è lo script com'è scritto, il 2 ha anche gli identificatori delle battute
            if slot == 2 or slot == 1 and chunk is None:
                chunk = data[start:start + size]
        if chunk is None:
            raise RpyError(T("unknown header"))
    else:
        chunk = data                           # versioni vecchie: tutto il file è compresso
    try:
        got = loads(zlib.decompress(chunk))
        return got[1]
    except (zlib.error, pickle.UnpicklingError, EOFError, ValueError, TypeError, IndexError, KeyError, AttributeError,
            ImportError, RecursionError) as e:
        raise RpyError(T("unreadable script ({e})", e=type(e).__name__)) from None


# --------------------------------------------------------------- archivi

class Archive:
    """File .rpa nelle versioni 2.0 e 3.x."""

    def __init__(self, path):
        self.path = Path(path)
        with open(path, "rb") as f:
            head = f.readline(200).split()
            if len(head) < 2 or not head[0].startswith((b"RPA-2.0", b"RPA-3.")):
                raise RpyError(T("unknown archive format"))
            try:
                offset, key = int(head[1], 16), 0
                # La 3.2 ha un campo in più prima della chiave
                for part in head[3 if head[0] == b"RPA-3.2" else 2:]:
                    key ^= int(part, 16)
                f.seek(offset)
                index = Unpickler(zlib.decompress(f.read())).load()
            except (ValueError, zlib.error, pickle.UnpicklingError, EOFError) as e:
                raise RpyError(T("unreadable archive ({e})", e=type(e).__name__)) from None
        self.index = {}
        for name, parts in index.items():
            self.index[name.replace("\\", "/")] = [
                (p[0] ^ key, p[1] ^ key, self._bytes(p[2]) if len(p) > 2 else b"") for p in parts]

    @staticmethod
    def _bytes(start):
        return start if isinstance(start, bytes) else (start or "").encode("latin1", "surrogateescape")

    def read(self, name):
        out = b""
        with open(self.path, "rb") as f:
            for offset, size, start in self.index[name]:
                f.seek(offset)
                out += start + f.read(size - len(start))
        return out


class Files:
    """Tutti i file del gioco, sciolti o dentro gli archivi; quelli sciolti hanno la precedenza."""

    def __init__(self, folder, log=lambda text: None):
        self.folder, self.where = Path(folder), {}
        for p in sorted(self.folder.rglob("*.rpa"), key=lambda p: p.as_posix().lower(), reverse=True):
            try:
                a = Archive(p)
            except (RpyError, OSError) as e:
                log(T("SKIPPED {rel}: {e}", rel=p.name, e=e))
                continue
            self.where.update(dict.fromkeys(a.index, a))
        for p in self.folder.rglob("*"):
            if p.is_file() and p.suffix != ".rpa":
                self.where[p.relative_to(self.folder).as_posix()] = None

    def __iter__(self):
        return iter(sorted(self.where))

    def read(self, name):
        a = self.where[name]
        return (self.folder / name).read_bytes() if a is None else a.read(name)


# ------------------------------------------------------------ contenuto

@dataclass
class Line:
    """Un blocco di dialogo, che Ren'Py traduce come un'unità sola."""
    id: str
    language: object          # None = lingua di base
    file: str
    line: int
    label: str
    nodes: list

    @property
    def say(self):
        return next((n for n in self.nodes if kind(n) in SAY), None)


@dataclass
class Text:
    """Una stringa dell'interfaccia, una scelta o un nome."""
    text: str
    cat: str
    file: str
    line: int


SAY = ("Say", "TranslateSay")
STRING = r"(?:[uU]?(?:\"\"\"(?:\\.|[^\\])*?\"\"\"|'''(?:\\.|[^\\])*?'''|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*')\s*)+"
# Funzioni che ricevono un testo da mostrare: quello segnato con _() e quelli mostrati comunque
SHOWN = re.compile(r"(?<![\w.])(__?|_p|(?:Dynamic|ADV|NVL)?Character|Text|Notify|Confirm|renpy\.notify|renpy\.input|renpy\.confirm)"
                   rf"\s*\(\s*({STRING})", re.S)
CHARACTER = re.compile(rf"\s*(?:Dynamic|ADV|NVL)?Character\s*\(\s*(?:name\s*=\s*)?(?:_\(\s*)?({STRING})", re.S)
WIDGETS = {"text", "textbutton", "label"}
# Collegamenti fra i comandi e dati che non contengono testo
LINKS = {"next", "after", "location", "name", "filename", "constant", "bytecode", "hash", "_args"}


def kind(node):
    return type(node).__name__


def literal(source):
    """Valore di una stringa Python, None se non è una stringa sola."""
    try:
        value = ast.literal_eval(re.sub(r"(?<![\w\\])[uU](?=[\"'])", "", source.strip()))
    except (ValueError, SyntaxError, MemoryError):
        return None
    return value if isinstance(value, str) else None


def paragraphs(text):
    """Come la funzione _p() di Ren'Py: unisce le righe, tiene le righe vuote come separatore."""
    lines = [ln.strip() for ln in text.split("\n")]
    if lines and not lines[0]:
        lines.pop(0)
    if lines and not lines[-1]:
        lines.pop()
    out, para = [], []
    for ln in lines:
        if ln:
            para.append(ln)
        else:
            out.append(" ".join(para))
            para = []
    return "\n\n".join([*out, " ".join(para)])


def code_strings(source):
    """[(testo, categoria)] mostrati da un pezzo di codice Python."""
    found = []
    for m in SHOWN.finditer(source):
        text = literal(m[2])
        if text:
            found.append((paragraphs(text) if m[1] == "_p" else text, "nome" if m[1].endswith("Character") else "interfaccia"))
    return found


class Script:
    """Battute e stringhe di un file, nell'ordine in cui compaiono."""

    def __init__(self, name, stmts):
        self.name = name
        self.lines, self.texts = [], []
        self.old = {}                          # (lingua, originale) -> traduzione già presente
        self.names = {}                        # variabile del personaggio -> nome mostrato
        self.languages = set()                 # lingue con blocchi di codice propri
        self.label = ""
        self.seen = set()
        for node in stmts:
            self._visit(node)

    def _add(self, text, cat, node):
        if text and text.strip():
            self.texts.append(Text(text, cat, self.name, getattr(node, "linenumber", 0) or 0))

    def _visit(self, node):
        if isinstance(node, (list, tuple)):
            for n in node:
                self._visit(n)
            return
        if isinstance(node, dict):
            self._visit(list(node.values()))
            return
        if isinstance(node, Expr):
            for text, cat in code_strings(node):
                self._add(text, cat, self.now)
            return
        if not isinstance(node, Stub) or id(node) in self.seen:
            return
        self.seen.add(id(node))
        what = kind(node)
        if node.linenumber:
            self.now = node
        if what == "Label" and isinstance(node.name or node._name, str) and not node.hide:
            self.label = node.name or node._name
        elif what == "Translate":
            self._line(node.identifier, node.language, node.block or [], node)
            return
        elif what == "TranslateSay":
            self._line(node.identifier, node.language, [node], node)
            return
        elif what == "TranslateString":
            self.old[node.language, node.old] = node.new
            return
        elif what in ("TranslateBlock", "TranslateEarlyBlock", "TranslatePython"):
            self.languages.add(node.language)
            return
        elif what == "Menu":
            for item in node.items or ():
                if item[2] is not None or item[0]:
                    self._add(item[0], "scelta", node)
                self._visit(item[1:])
            return
        elif what == "Define" and node.code:
            source = node.code.source or ""
            if (m := CHARACTER.match(source)) and (name := literal(m[1])):
                # Il modulo dei messaggi al telefono (yet-another-phone) lascia nomi d'esempio che nessuno vede
                if "Phone_" not in source:
                    self.names[node.varname] = name
                    self._add(name, "nome", node)
                    self._visit(node.code)
                return
        elif what == "PyCode":
            for text, cat in code_strings(node.source or ""):
                self._add(text, cat, self.now)
            return
        elif what in ("Show", "Scene", "Hide", "ShowLayer", "Camera"):
            # show text "Fine": il testo è una parte del nome dell'immagine
            for part in (node.imspec or ((),))[0] or ():
                if isinstance(part, str) and part[:1] in "\"'_(":
                    text = literal(part)
                    for t, cat in [(text, "interfaccia")] if text else code_strings(part):
                        self._add(t, cat, node)
        elif what == "SLDisplayable":
            shown = type(node.displayable).__name__ if isinstance(node.displayable, Stub) else getattr(node.displayable, "__name__", "")
            if shown.lower().strip("_") in WIDGETS and node.positional:
                self._add(literal(node.positional[0] or ""), "interfaccia", node)
        for name, value in list(vars(node).items()):
            if name not in LINKS:
                self._visit(value)

    now = None

    def _line(self, ident, language, block, node):
        self.lines.append(Line(ident, language, self.name, node.linenumber or 0, self.label, list(block)))
        for n in block:
            if kind(n) in SAY and n.who and (name := literal(n.who)):
                self._add(name, "nome", n)     # "Mamma" "Ciao": nome scritto direttamente nella battuta


# -------------------------------------------------------------- scrittura

def say_string(text):
    """Come encode_say_string di Ren'Py."""
    text = text.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')
    return '"' + re.sub(r"(?<= ) ", r"\\ ", text) + '"'


def quoted(text):
    """Come quote_unicode di Ren'Py: stringa Python per i blocchi "strings"."""
    for a, b in (("\\", "\\\\"), ('"', '\\"'), ("\a", "\\a"), ("\b", "\\b"), ("\f", "\\f"), ("\n", "\\n"), ("\r", "\\r"),
                 ("\t", "\\t"), ("\v", "\\v")):
        text = text.replace(a, b)
    return f'"{text}"'


def arguments(info):
    """Codice degli argomenti di una battuta: "(what_size=20)"."""
    if info is None:
        return ""
    values = info.arguments or []
    extra = info.starred_indexes or (), info.doublestarred_indexes or ()
    out = []
    for i, (name, value) in enumerate(values):
        mark = "*" if i in extra[0] else "**" if i in extra[1] else ""
        out.append(f"{name}={value}" if name is not None else mark + value)
    if info.extrapos:
        out.append("*" + info.extrapos)
    if info.extrakw:
        out.append("**" + info.extrakw)
    return "(" + ", ".join(out) + ")"


def say_code(node, text):
    out = [node.who] if node.who else []
    out += list(node.attributes or ())
    if node.temporary_attributes:
        out += ["@", *node.temporary_attributes]
    out.append(say_string(text))
    if node.interact is False:
        out.append("nointeract")
    if kind(node) == "Say" and node.identifier or node.explicit_identifier:
        out += ["id", node.explicit_identifier if isinstance(node.explicit_identifier, str) else node.identifier]
    if node.arguments:
        out.append(arguments(node.arguments))
    if node.with_:
        out += ["with", node.with_]
    return " ".join(out)


def block_code(line, text):
    """Righe del blocco tradotto, None se contiene comandi che non si sanno riscrivere."""
    out = []
    for node in line.nodes:
        if kind(node) in SAY:
            out.append(say_code(node, text))
        elif kind(node) == "UserStatement" and isinstance(node.line, str) and not node.block:
            out.append(node.line.strip())
        else:
            return None
    return out


def read_back(text):
    """Rilegge un file scritto dal programma -> ({identificatore: battuta}, {originale: traduzione})"""
    lines, strings, ident, old = {}, {}, None, None
    for row in text.split("\n"):
        if m := re.match(r"translate \w+ (\w+):$", row):
            ident = m[1]
        elif m := re.match(r"    (old|new) (\".*\")$", row):
            value = ast.literal_eval(m[2])
            if m[1] == "old":
                old = value
            else:
                strings[old] = value
        elif ident not in (None, "strings", "python") and (m := re.search(r'(?<!\\)"((?:\\.|[^"\\])*)"', row[4:])) \
                and not row.lstrip().startswith(("#", "voice ")):
            # Il testo è l'ultima stringa prima degli argomenti: chi parla può essere una stringa anche lui
            found = re.match(r'(?:"(?:\\.|[^"\\])*"|[^"]*?)\s*(?:[\w@ ]*)("(?:\\.|[^"\\])*")', row.strip())
            both = re.match(r'"(?:\\.|[^"\\])*"[\w@ ]* ("(?:\\.|[^"\\])*")', row.strip())
            lines[ident] = re.sub(r"\\(.)", lambda c: "\n" if c[1] == "n" else c[1], (both or found or m)[1].strip('"')
                                  if not (both or found) else (both or found)[1][1:-1])
    return lines, strings


# ------------------------------------------------------------------ font

def font_letters(data):
    """Codici dei caratteri presenti in un font TrueType/OpenType; None se non si riesce a leggere."""
    try:
        if data[:4] == b"ttcf":
            base = struct.unpack_from(">I", data, 12)[0]
        else:
            base = 0
        for i in range(struct.unpack_from(">H", data, base + 4)[0]):
            tag, _, offset, _ = struct.unpack_from(">4sIII", data, base + 12 + 16 * i)
            if tag == b"cmap":
                break
        else:
            return None
        found = set()
        for i in range(struct.unpack_from(">H", data, offset + 2)[0]):
            platform, _, sub = struct.unpack_from(">HHI", data, offset + 4 + 8 * i)
            at = offset + sub
            form = struct.unpack_from(">H", data, at)[0]
            if platform not in (0, 3):
                continue
            if form == 4:
                n = struct.unpack_from(">H", data, at + 6)[0] // 2
                ends = struct.unpack_from(f">{n}H", data, at + 14)
                starts = struct.unpack_from(f">{n}H", data, at + 16 + 2 * n)
                for a, b in zip(starts, ends):
                    found.update(range(a, min(b, 0xFFFE) + 1))
            elif form == 12:
                for k in range(struct.unpack_from(">I", data, at + 12)[0]):
                    a, b, _ = struct.unpack_from(">III", data, at + 16 + 12 * k)
                    found.update(range(a, min(b, 0x2FFFF) + 1))
        return found or None
    except struct.error:
        return None
