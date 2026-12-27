"""Testi dell'interfaccia: nel codice sono in inglese, qui c'è la versione italiana.

T("...") restituisce il testo nella lingua scelta; prova.py controlla che non ne manchi nessuno.
"""
NAMES = {"en": "English", "it": "Italiano"}
lang = "en"


def T(text, /, **values):
    if lang == "it":
        text = IT.get(text, text)
    return text.format(**values) if values else text


IT = {
    "Names": "Nomi",
    "Folders": "Cartelle",
    "Language": "Lingua",
    "Translation": "Traduzione",
    "Corrections": "Correzioni",
    "Result": "Risultato",
    "Back": "Indietro",
    "Next": "Avanti",
    "Start translating": "Inizia la traduzione",
    "Create translated game": "Crea il gioco tradotto",
    "Translate another game": "Traduci un altro gioco",
    "Some text is missing: you can resume, or continue anyway":
        "Mancano dei testi: puoi riprendere, oppure andare avanti lo stesso",
    "Choose the folders": "Scegli le cartelle",
    "The original game is never modified: the program works on a copy.":
        "Il gioco originale non viene mai modificato: lavoro su una copia.",
    "Where to save the translated game": "Dove salvare il gioco tradotto",
    "Browse...": "Sfoglia...",
    "Empty folder for the translated game": "Cartella vuota per il gioco tradotto",
    " - translated": " - tradotto",
    "Choose the language": "Scegli la lingua",
    "Game language": "Lingua del gioco",
    "Translate into": "Traduci in",
    "Notes about the game (optional)": "Note sul gioco (facoltative)",
    "Characters, their gender, the tone of the story. If you leave this empty, the AI works it out from the game.":
        "Personaggi, il loro genere, il tono della storia. Se lasci vuoto, l'AI lo ricava dal gioco.",
    "{model}, for a graphics card with {gb:.0f} GB": "{model}, per una scheda video da {gb:.0f} GB",
    "{model}: no graphics card recognized, it will be slow": "{model}: nessuna scheda video riconosciuta, sarà lento",
    "This model is larger than the memory of your graphics card: it will be slow.":
        "Questo modello è più grande della memoria della tua scheda video: sarà lento.",
    "Chosen by the program": "Scelto dal programma",
    "No AI model in the .env file.": "Nel file .env non c'è nessun modello AI.",
    "Understanding the story": "Cerco di capire la storia",
    "Recognizing the characters": "Riconosco i personaggi",
    "Choosing the recurring words": "Scelgo le parole ricorrenti",
    "No notes about the game: the AI understood this. {text}":
        "Nessuna nota sul gioco: l'AI ha capito questo. {text}",
    "Characters: {names}.": "Personaggi: {names}.",
    "not in the dictionary: {words}": "non è nel dizionario: {words}",
    "Recurring words: {terms}.": "Parole ricorrenti: {terms}.",
    "Spelling corrected: {a!r} → {b!r}": "Ortografia corretta: {a!r} → {b!r}",
    "Show advanced options": "Mostra opzioni avanzate",
    "AI model": "Modello AI",
    "Glossary, one term per line: original = translation": "Glossario, un termine per riga: originale = traduzione",
    "You can stop at any time: text already translated stays saved.":
        "Puoi fermarti quando vuoi: i testi già tradotti restano salvati.",
    "AI ready": "AI pronta",
    "Game copy": "Copia del gioco",
    "Reading text": "Lettura dei testi",
    "Stop": "Ferma",
    "Details": "Dettagli",
    "Translation history": "Cronologia delle traduzioni",
    "Go to latest": "Vai all'ultima",
    "Stopping after the current batch...": "Mi fermo appena finito il gruppo in corso...",
    "Preparing the game copy...": "Preparo la copia del gioco...",
    "Reading the game text...": "Leggo i testi del gioco...",
    "Translation complete. Press Next to review it.": "Traduzione completata. Premi Avanti per controllarla.",
    "Select a line to edit it. If everything looks good, go ahead and create the game.":
        "Seleziona una riga per modificarla. Se va tutto bene, crea direttamente il gioco.",
    "Search": "Cerca",
    "Only lines to check": "Solo da controllare",
    "Save correction": "Salva correzione",
    "Original": "Originale",
    "Correction saved.": "Correzione salvata.",
    "lines written and verified": "testi scritti e riletti",
    "files updated": "file aggiornati",
    "to check": "da controllare",
    "Read back from the translated game": "Riletto dal gioco tradotto",
    "Before": "Prima",
    "After": "Dopo",
    "Launch game": "Avvia il gioco",
    "Open folder": "Apri la cartella",
    "List of lines to check": "Elenco da controllare",
    "Game translated!": "Gioco tradotto!",
    "Completed with warnings": "Completato con avvisi",
    "No text was written.": "Nessun testo è stato scritto.",
    "Stopped. You can resume at any time.": "Fermato. Puoi riprendere quando vuoi.",
    "An error occurred.": "Si è verificato un errore.",
    "Error": "Errore",
    "Resume": "Riprendi",
    "Work in progress": "Lavoro in corso",
    "Close the program? Text already translated stays saved.": "Chiudere? I testi già tradotti restano salvati.",
    "The AI is downloaded the first time only: about {gb:.0f} GB, into the program folder.":
        "Solo la prima volta scaricherò l'AI: circa {gb:.0f} GB, nella cartella del programma.",
    "  {done:.1f} of {total:.1f} GB": "  {done:.1f} di {total:.1f} GB",
    "about {n:.1f} hours": "circa {n:.1f} ore",
    "about {n:.0f} minutes": "circa {n:.0f} minuti",
    "about a minute": "circa un minuto",
    "{done} of {total} lines - {when} left": "{done} di {total} testi - {when} alla fine",
    " Showing {n}: use the search to find the others.": " Ne mostro {n}: usa la ricerca per trovare gli altri.",
    "{n} lines, {bad} to check (in orange).": "{n} testi, {bad} da controllare (in arancione).",
    "To check: {why}": "Da controllare: {why}",
    "ERROR: ": "ERRORE: ",
    ",": ".",
    "Dialogue": "Dialoghi",
    "Choices": "Scelte",
    "Automatic": "Automatica",
    "Japanese": "Giapponese",
    "English": "Inglese",
    "Italian": "Italiano",
    "Spanish": "Spagnolo",
    "French": "Francese",
    "German": "Tedesco",
    "The game folder does not exist.": "La cartella del gioco non esiste.",
    "The output folder must be separate from the game folder.":
        "La cartella di output deve essere separata da quella del gioco.",
    "Translation already started: it will resume where you left off.":
        "Traduzione già iniziata: riprenderò da dove eri rimasto.",
    "The copy was interrupted last time: it will be completed.": "Copia interrotta la volta scorsa: la completerò.",
    "The output folder is not empty: choose a new one.": "La cartella di output non è vuota: scegline una nuova.",
    "A translated copy will be created here. The original is not touched.":
        "Qui creerò una copia tradotta. L'originale non viene toccato.",
    "Resuming the work already started in this folder.": "Riprendo il lavoro già iniziato in questa cartella.",
    "Copying the game to the output folder (the original is not touched)...":
        "Copio il gioco nella cartella di output (l'originale non viene toccato)...",
    "invalid translation: original kept": "traduzione non valida: lasciato l'originale",
    "not translated yet": "non ancora tradotto",
    "Where": "Dove",
    "Type": "Tipo",
    "Reason": "Motivo",
    "This folder already contains the translation of another game: {saved}":
        "Questa cartella contiene già la traduzione di un altro gioco: {saved}",
    "SKIPPED {rel}: {e}": "SALTATO {rel}: {e}",
    "To translate: {n} different lines.": "Da tradurre: {n} testi diversi.",
    "Failed: {text!r}": "Non riuscito: {text!r}",
    "text read back differs from what was written: {text!r}": "testo riletto diverso da quello scritto: {text!r}",
    "Lines written and verified: {n}. To check: {bad}.": "Testi scritti e riletti: {n}. Da controllare: {bad}.",
    "Starting the AI": "Avvio l'AI",
    "Downloading portable Ollama": "Scarico Ollama portable",
    "Extracting Ollama": "Estraggo Ollama",
    "Downloading the AI model": "Scarico il modello AI",
    "Preparing the AI model": "Preparo il modello AI",
    "Ollama did not start: see runtime/ollama.log for details.":
        "Ollama non si è avviato: i dettagli sono in runtime/ollama.log.",
    "Could not import the model: ": "Importazione del modello non riuscita: ",
    "Downloading model {model}": "Scarico il modello {model}",
    "The downloaded file is damaged ({name}): try again.": "Il file scaricato è danneggiato ({name}): riprova.",
    "Download failed: {e}. Try again: it resumes where it stopped.":
        "Download non riuscito: {e}. Riprova: riparte da dove era arrivato.",
    "Not enough space on {disk}: {need:.0f} GB free are needed, {free:.0f} available.":
        "Spazio insufficiente su {disk}: servono {need:.0f} GB liberi, ce ne sono {free:.0f}.",
    "unknown header": "intestazione sconosciuta",
    "Source language: {lang}. Files read: {files}. Lines: {lines} ({kinds}).":
        "Lingua d'origine: {lang}. File letti: {files}. Testi: {lines} ({kinds}).",
    "Choose which language to translate from and into, and where the AI runs.":
        "Scegli da quale lingua e in quale tradurre, e dove far lavorare l'AI.",
    "Where the AI runs": "Dove lavora l'AI",
    "On this PC (recommended)": "Su questo PC (consigliato)",
    "On Google Colab": "Su Google Colab",
    "Sign out of Google": "Esci da Google",
    "Game text is sent to Google's servers. A Google account is needed: sign-in opens in the browser. On paid plans the machine uses compute units while it is on; free GPUs may not be available.":
        "I testi del gioco vengono inviati ai server di Google. Serve un account Google: l'accesso si apre nel browser. Nei piani a pagamento la macchina consuma unità di calcolo finché è accesa; le GPU gratuite potrebbero non essere disponibili.",
    "Game text never leaves your PC.": "I testi del gioco non escono dal tuo PC.",
    "Turning off the Colab machine...": "Spengo la macchina di Colab...",
    "Colab machine turned off.": "Macchina di Colab spenta.",
    "Google sign-in was not completed. Try again.": "Accesso a Google non completato. Riprova.",
    "Colab refused the machine: too many active sessions, or a temporary usage limit. Try again later.":
        "Colab ha rifiutato la macchina: troppe sessioni attive o un limite d'uso temporaneo. Riprova più tardi.",
    "Colab has no free GPU of this type right now. Try again later or choose another one.":
        "Colab ora non ha GPU libere di questo tipo. Riprova più tardi o scegline un'altra.",
    "Your Colab plan does not include this GPU. Choose T4.":
        "Il tuo piano Colab non comprende questa GPU. Scegli T4.",
    "Colab refused access. Open colab.research.google.com once, accept the terms, then try again.":
        "Colab ha rifiutato l'accesso. Apri una volta colab.research.google.com, accetta i termini e riprova.",
    "Colab closed the session. Text already translated is saved: press Resume to continue.":
        "Colab ha chiuso la sessione. I testi già tradotti sono salvati: premi Riprendi per continuare.",
    "Waiting for Google sign-in in the browser": "Aspetto l'accesso a Google nel browser",
    "Requesting a GPU from Colab": "Chiedo una GPU a Colab",
    "WARNING: could not confirm that the Colab machine is off. Check it at colab.research.google.com, under Runtime > Manage sessions.":
        "ATTENZIONE: non ho la conferma che la macchina di Colab sia spenta. Controlla su colab.research.google.com, in Runtime > Gestisci sessioni.",
    "Google Colab needs Python 3.12 or later on this PC.":
        "Google Colab richiede Python 3.12 o successivo su questo PC.",
    "Installing the Colab tools": "Installo gli strumenti di Colab",
    "Could not install the Colab tools: ": "Installazione degli strumenti di Colab non riuscita: ",
    "The Colab connection stopped: see runtime/colab/colab.log for details.":
        "Il collegamento a Colab si è interrotto: i dettagli sono in runtime/colab/colab.log.",
    "Google sign-in could not be saved: you will be asked again next time.":
        "Non ho potuto salvare l'accesso a Google: ti verrà richiesto la prossima volta.",
    "The AI model cannot be downloaded: {e}. It may have been removed: choose another one in the .env file.":
        "Non riesco a scaricare il modello AI: {e}. Forse è stato rimosso: scegline un altro nel file .env.",
    "The site does not declare the model size: write it in its SIZE line in the .env file.":
        "Il sito non dichiara la dimensione del modello: scrivila nella sua riga SIZE nel file .env.",
    "The file is no longer available ({e}): {url}. If it is the AI model, choose another one in the .env file.":
        "Il file non è più disponibile ({e}): {url}. Se è il modello AI, scegline un altro nel file .env.",
    "Loading the AI model into memory": "Carico il modello AI in memoria",
    "Signed in to Google": "Accesso a Google riuscito",
    "GPU ready: {name}": "GPU pronta: {name}",
    "Preparing the Colab machine": "Preparo la macchina di Colab",
    "AI model loaded: {n:.0%} on the graphics card": "Modello AI caricato: {n:.0%} sulla scheda video",
    "Translating the first lines...": "Traduco le prime righe...",
    "Preparing the AI": "Preparo l'AI",
    "Everything is already translated in this output folder: the AI was not started.":
        "In questa cartella di output è già tutto tradotto: l'AI non è stata avviata.",
    "Sign in with Google": "Accedi con Google",
    "Not signed in": "Accesso non effettuato",
    "Cancel": "Annulla",
    "Ren'Py\nTranslator": "Traduttore\nRen'Py",
    "Ren'Py Translator": "Traduttore Ren'Py",
    "Game to translate (the folder that contains \"game\")": "Gioco da tradurre (la cartella che contiene \"game\")",
    "Game folder": "Cartella del gioco",
    "Saved, but the game codes (such as {b} or [name]) are not the same as in the original.":
        "Salvata, ma i codici del gioco (come {b} o [name]) non sono gli stessi dell'originale.",
    "Problems found: ": "Problemi trovati: ",
    "Menus and on-screen text": "Menu e testi a schermo",
    "Ren'Py's own messages": "Messaggi di Ren'Py",
    "Russian": "Russo",
    "Chinese": "Cinese",
    "Korean": "Coreano",
    "Ren'Py game recognized.": "Gioco Ren'Py riconosciuto.",
    "Ren'Py game recognized, but its program or the \"renpy\" folder is missing: it can be translated, not launched.":
        "Gioco Ren'Py riconosciuto, ma manca il programma o la cartella \"renpy\": si può tradurre, non avviare.",
    "No \"game\" folder with Ren'Py files found: is this a Ren'Py game?":
        "Non trovo una cartella \"game\" con file di Ren'Py: è un gioco Ren'Py?",
    "This game has only .rpy scripts: launch it once, so that Ren'Py compiles them, then try again.":
        "Questo gioco ha solo script .rpy: avvialo una volta, così Ren'Py li compila, poi riprova.",
    "not compiled: launch the game once and try again": "non compilato: avvia una volta il gioco e riprova",
    "No dialogue found: the game may be protected or made with a very old Ren'Py.":
        "Nessun dialogo trovato: il gioco potrebbe essere protetto o fatto con un Ren'Py molto vecchio.",
    "The game was written in {base}: that text helps the AI with genders and tone.":
        "Il gioco è stato scritto in {base}: quel testo aiuta l'AI con i generi e il tono.",
    "a text tag such as {{b}} is not closed: the original is used":
        "un codice di testo come {{b}} non è chiuso: resta l'originale",
    "unusual dialogue block": "blocco di dialogo insolito",
    "The folder {name} already exists and was not created by this program.":
        "La cartella {name} esiste già e non è stata creata da questo programma.",
    "Fonts without all the accented letters, replaced with Ren'Py's own: {names}.":
        "Font senza tutte le lettere accentate, sostituiti con quello di Ren'Py: {names}.",
    "Ren'Py could not check the translation: {e}": "Ren'Py non ha potuto controllare la traduzione: {e}",
    "Ren'Py refuses the translation: {text}": "Ren'Py rifiuta la traduzione: {text}",
    "Ren'Py loaded the translated game without errors.": "Ren'Py ha caricato il gioco tradotto senza errori.",
    "unknown archive format": "formato di archivio sconosciuto",
    "unreadable archive ({e})": "archivio non leggibile ({e})",
    "unreadable script ({e})": "script non leggibile ({e})",
}
