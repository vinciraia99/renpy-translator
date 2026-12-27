# Ren'Py Translator

**Italiano** · [English](#english)

Traduce i giochi fatti con **Ren'Py** usando un'AI che gira sul tuo PC. I testi del gioco non escono dal tuo PC, a meno che tu non scelga Google Colab. L'interfaccia è in inglese e in italiano: si cambia in fondo alla barra laterale.

> **Pensato per l'italiano.** Il programma viene sviluppato e provato soprattutto per tradurre **in italiano**. Si può tradurre anche in inglese, spagnolo, francese e tedesco, ma queste lingue sono meno curate e non hanno le stesse correzioni.

È il fratello di [WOLF RPG Translator](https://github.com/vinciraia99/wolf-rpg-translator), con cui condivide l'interfaccia e la parte che parla con l'AI.

| Cartelle e correzioni | Lingua e risultato |
| --- | --- |
| ![Passo Cartelle](docs/1-cartelle.png) | ![Passo Lingua](docs/2-lingua.png) |
| ![Passo Correzioni](docs/4-correzioni.png) | ![Passo Risultato](docs/5-risultato.png) |

### Come funziona

- Lavora su una copia: il gioco originale non viene mai modificato.
- Legge gli script direttamente dagli archivi `.rpa` e dai file `.rpyc`, senza eseguirli.
- Aggiunge una lingua nuova con il sistema di traduzione di Ren'Py: tutto sta nella cartella `game/tl/italian` della copia. Per tornare indietro basta cancellarla.
- Alla fine fa caricare la traduzione al Ren'Py del gioco, che segnala eventuali errori.

Se il gioco è scritto in un'altra lingua ma contiene una traduzione inglese, il programma parte da quella e usa il testo d'origine per capire meglio. Per esempio, il russo dice se chi parla è uomo o donna, l'inglese spesso no.

Per l'italiano il programma:

- fa concordare verbi e aggettivi con il genere di chi parla;
- corregge le parole storpiate dall'AI con il dizionario italiano del sistema;
- usa traduzioni già decise per le voci comuni dei menu ("Load" diventa "Carica");
- cambia font quando quello del gioco non ha le lettere accentate.

### Avvio

**Windows**: installa [Python 3.10 o successivo](https://www.python.org/downloads/), poi fai doppio clic su `Start.bat`.

**Linux**: esegui `./start.sh` in un terminale. Crea un ambiente virtuale in `.venv`, installa le librerie e avvia l'app. Se manca qualcosa mostra il comando per installarlo e prima chiede conferma. Questa parte non è ancora stata provata con i giochi Ren'Py.

La prima volta il programma scarica da solo Ollama portable e il modello AI: circa 5-9 GB per la maggior parte delle schede, con almeno il doppio libero sul disco. Tutto finisce nella cartella `runtime`: per disinstallare basta cancellare la cartella del programma.

### I passi

1. **Cartelle**: scegli il gioco (la cartella che contiene `game`) e dove salvare la copia tradotta.
2. **Lingua**: scegli da quale lingua e in quale tradurre, e dove far lavorare l'AI. Le note sono facoltative: senza, l'AI legge alcune parti del gioco per capire storia, personaggi e parole ricorrenti.
3. **Traduzione**: puoi fermarti e riprendere quando vuoi, anche dopo aver chiuso il programma.
4. **Correzioni**: cerca e modifica i testi. Quelli da controllare sono in arancione.
5. **Risultato**: la traduzione viene scritta, riletta e controllata da Ren'Py. Da qui puoi avviare il gioco.

Il gioco tradotto parte in italiano. Se ha un menu delle lingue, la voce della lingua d'origine (per esempio "English") ora attiva l'italiano; le altre restano come prima.

### Modelli AI

Il programma sceglie il modello adatto alla tua scheda video; puoi cambiarlo nelle opzioni avanzate del passo 2. Sono tutti senza censura, perché i modelli normali rifiutano o addolciscono le scene violente e per adulti.

| Memoria video | Modello | Download |
| --- | --- | --- |
| 4 GB, o nessuna scheda trovata | Gemma 4 E2B | 3,5 GB |
| 6-8 GB | Gemma 4 E4B | 5,3 GB |
| 10-16 GB | Gemma 4 12B | 7,4 GB |
| 20 GB o più | Gemma 4 26B | 16,8 GB |

I modelli più piccoli sbagliano di più. Con Ren'Py finora è stato provato solo il 12B.

Nomi e indirizzi dei modelli stanno nel file `.env`, con la spiegazione di ogni riga: se un modello sparisce lo sostituisci lì. Il file è pubblico di proposito: non scriverci password o chiavi.

### Google Colab (facoltativo)

Se la tua scheda video non basta, nel passo Lingua scegli "Su Google Colab" e accedi con Google. Servono Python 3.12 o successivo e un account Google; i testi del gioco e le note vengono inviati ai server di Google. La macchina viene spenta quando la traduzione finisce, si ferma o va in errore. Nei piani a pagamento consuma unità di calcolo finché è accesa. Questa parte arriva da WOLF RPG Translator e non è ancora stata provata con i giochi Ren'Py.

### Limiti

- Il testo disegnato dentro le immagini resta com'è.
- I testi composti dal gioco pezzo per pezzo, o salvati in variabili senza `_()`, restano nella lingua d'origine.
- I giochi con script cifrati o archivi modificati non si possono leggere.
- Se un gioco ha solo file `.rpy`, avvialo una volta: Ren'Py crea i `.rpyc` che servono al programma.
- La copia tradotta ha salvataggi separati: le partite dell'originale non vi compaiono.
- La traduzione è automatica: rileggi almeno le scene importanti.
- Traduci solo giochi che possiedi e chiedi all'autore prima di distribuire una traduzione.

### Dizionario

Le parole storpiate si trovano con il correttore ortografico di Windows. Su Linux installa `hunspell` e il dizionario italiano, per esempio `hunspell-it`. Se il dizionario manca, il controllo lo fa l'AI ed è meno preciso.

### Riconoscimenti

- [Ren'Py](https://www.renpy.org/)
- [Ollama](https://github.com/ollama/ollama)
- [Google Colab CLI](https://pypi.org/project/google-colab-cli/), installato solo se usi Colab
- Modelli Gemma 4 senza censura di HauhauCS

### Licenza

Il codice è distribuito con la [PolyForm Noncommercial License 1.0.0](LICENSE.md): puoi usarlo, modificarlo e condividerlo per scopi non commerciali. Chi ne distribuisce una copia deve includere la licenza e la riga "Required Notice" in fondo a questa pagina. Ollama e i modelli AI vengono scaricati a parte e hanno le loro licenze.

---

## English

Translates games made with **Ren'Py** using an AI that runs on your own PC. Game text never leaves your PC, unless you choose Google Colab. The interface is available in English and Italian: switch it at the bottom of the sidebar.

> **Built for Italian.** The program is developed and tested mainly for translating **into Italian**. English, Spanish, French and German are available as targets too, but they get less care and do not have the same corrections.

It is the sibling of [WOLF RPG Translator](https://github.com/vinciraia99/wolf-rpg-translator) and shares its interface and the part that talks to the AI.

| Folders and corrections | Language and result |
| --- | --- |
| ![Folders step](docs/1-cartelle.png) | ![Language step](docs/2-lingua.png) |
| ![Corrections step](docs/4-correzioni.png) | ![Result step](docs/5-risultato.png) |

### How it works

- It works on a copy: the original game is never modified.
- It reads scripts straight from `.rpa` archives and `.rpyc` files, without running them.
- It adds a new language through Ren'Py's own translation system: everything is in the copy's `game/tl/italian` folder. Delete it to go back.
- At the end the game's own Ren'Py loads the translation and reports any error.

If the game was written in another language but includes an English translation, the program starts from that and uses the original text as a hint. Russian, for example, shows whether the speaker is a man or a woman, while English often does not.

For Italian the program:

- makes verbs and adjectives agree with the speaker's gender;
- fixes words misspelled by the AI with the system's Italian dictionary;
- uses ready-made translations for common menu entries ("Load" becomes "Carica");
- switches font when the game's own lacks accented letters.

### Getting started

**Windows**: install [Python 3.10 or later](https://www.python.org/downloads/), then double-click `Start.bat`.

**Linux**: run `./start.sh` in a terminal. It creates a virtual environment in `.venv`, installs the libraries and starts the app. If something is missing it shows the command to install it and asks first. This has not been tested with Ren'Py games yet.

The first time, the program downloads portable Ollama and the AI model by itself: about 5-9 GB for most cards, with at least twice that free on disk. Everything goes into the `runtime` folder: to uninstall, delete the program folder.

### Steps

1. **Folders**: choose the game (the folder that contains `game`) and where to save the translated copy.
2. **Language**: choose which languages to translate from and into, and where the AI runs. Notes are optional: without them the AI reads parts of the game to work out story, characters and recurring words.
3. **Translation**: stop and resume whenever you like, even after closing the program.
4. **Corrections**: search and edit the text. Lines to check are in orange.
5. **Result**: the translation is written, read back and checked by Ren'Py. You can launch the game from here.

The translated game starts in the new language. If it has a language menu, the entry of the source language (such as "English") now turns on the new one; the others work as before.

### AI models

The program picks the model that suits your graphics card; you can change it in the advanced options of step 2. They are all uncensored, because normal models refuse or soften violent and adult scenes.

| Graphics memory | Model | Download |
| --- | --- | --- |
| 4 GB, or no card found | Gemma 4 E2B | 3.5 GB |
| 6-8 GB | Gemma 4 E4B | 5.3 GB |
| 10-16 GB | Gemma 4 12B | 7.4 GB |
| 20 GB or more | Gemma 4 26B | 16.8 GB |

Smaller models make more mistakes. With Ren'Py only the 12B has been tested so far.

Model names and addresses are in the `.env` file, with every line explained: if a model disappears, replace it there. The file is public on purpose: never put passwords or keys in it.

### Google Colab (optional)

If your graphics card is not enough, choose "On Google Colab" in the Language step and sign in with Google. It needs Python 3.12 or later and a Google account; game text and notes are sent to Google's servers. The machine is turned off when the translation finishes, stops or fails. On paid plans it uses compute units while it is on. This part comes from WOLF RPG Translator and has not been tested with Ren'Py games yet.

### Limits

- Text drawn inside images stays as it is.
- Text the game builds piece by piece, or keeps in variables without `_()`, stays in the source language.
- Games with encrypted scripts or altered archives cannot be read.
- If a game only has `.rpy` files, launch it once: Ren'Py creates the `.rpyc` files the program needs.
- The translated copy has its own saves: games saved in the original do not show up there.
- The translation is automatic: reread at least the important scenes.
- Only translate games you own, and ask the author before distributing a translation.

### Dictionary

Misspelled words are found with the Windows spell checker. On Linux install `hunspell` and the Italian dictionary, for example `hunspell-it`. Without a dictionary the AI does the check, less accurately.

### Credits

- [Ren'Py](https://www.renpy.org/)
- [Ollama](https://github.com/ollama/ollama)
- [Google Colab CLI](https://pypi.org/project/google-colab-cli/), installed only if you use Colab
- Uncensored Gemma 4 models by HauhauCS

### License

The code is released under the [PolyForm Noncommercial License 1.0.0](LICENSE.md): you can use, change and share it for noncommercial purposes. Anyone distributing a copy must include the license and the "Required Notice" line at the end of this page. Ollama and the AI models are downloaded separately and have their own licenses.

---

Required Notice: Copyright 2026 vinciraia99 (https://github.com/vinciraia99)
