# Ren'Py Translator

Windows and Linux app (Python + tkinter, standard library only; Linux also needs `zstandard` to unpack Ollama) that translates Ren'Py games with a local model on portable Ollama. Sibling of WOLF RPG Translator: `ai.py`, `colab*.py`, `ortografia.py` and most of the AI part of `traduci.py` come from there, so a fix in one may be needed in the other. The project focuses on translating into Italian. The README has Italian first, then English; interface texts are written in English in the code with an Italian table. Update both languages. Code comments and docstrings are in Italian.

## Commands

```powershell
python prova.py                      # self-test with a fake game and a simulated AI, a few seconds
python prova.py gemma4-hauhau:12b    # same with the real AI
py -3 app.pyw                        # run the app with errors visible in the console
```

Run `python prova.py` after every change. `aggiorna.py` takes no options: running it downloads every Ollama build (5 GB).

## Files

- `rpy.py`: reads `.rpa` archives and `.rpyc` scripts, extracts dialogue and strings, writes and reads back `.rpy` translations, lists the letters of a font.
- `traduci.py`: `check_game`/`check_out`, the `Ollama` client, `Project` (copy, analysis, translation, memory, writing). `SETUP` is the script that turns the language on inside the game.
- `ai.py`: downloads and verifies Ollama and the model into `runtime/`; server on port 11536 (WOLF RPG Translator uses 11535).
- `colab.py`, `colab_remoto.py`: Google Colab. `REMOTE_FILES` must list every module `ai.py` imports; `prova.py` checks it.
- `app.pyw`: five-step wizard. Work runs in a thread and talks to the window only through `self.q`.
- `lingua.py`: `T("English text", name=value)` and the Italian table. `ortografia.py`: system dictionary.
- `aggiorna.py`, `.github/workflows/components.yml`: weekly check of the Ollama downloads.

## Rules not to break

- The original game folder is read-only; the program only adds `game/tl/<language>/` and `_traduzione/` to the copy (Ren'Py itself also refreshes its caches and compiled files there).
- Game scripts are pickles: open them only with `rpy.loads`, which never runs their code.
- A `translate` block replaces the whole original block: it must repeat every statement (`nvl clear`, `voice`...), see `rpy.block_code`.
- An untranslated line still gets a block with the source text, otherwise Ren'Py shows the base language.
- The same `old` string twice in one language stops the game: strings are written once, in `_testi.rpy`.
- Every `{tag}` and `[variable]` must come back, closed in the right order (`balanced`): a wrong one crashes the game.
- `runtime/`, `impostazioni.json` and any game content stay out of the repository. `.env` is public on purpose: no secrets.
- The copy must not share saves with the original (`config.save_directory` in `SETUP`), and `_engine_check` uses a temporary `--savedir`: the original would otherwise start in a language it does not have.

## Lessons learned

- `.rpyc` files hold two copies of the script: only slot 2 has the dialogue identifiers.
- Asking for the source language is redirected to the new one (`renpy.change_language` is wrapped in `SETUP`), because games often ask for a language on first launch.
- `_abc()` style names in Python are not text: only the functions in `rpy.SHOWN` are.
- The `compile` command of the game's own Ren'Py reports errors in `errors.txt` or `traceback.txt`; it also runs the game's init code.
- With Ollama use `format: "json"`, not a schema: with a schema the default model falls into endless repetition.
