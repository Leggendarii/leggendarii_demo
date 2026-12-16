# Dal modello Simulink a un sito web

Questa guida descrive come trasformare un modello Simulink in una simulazione
eseguibile nel browser, usando questo progetto come esempio e come base per
applicazioni diverse. Il calcolo avviene sul dispositivo dell'utente: non
servono un backend o MATLAB sul server.

Il percorso completo è:

```text
Modello Simulink → codice C++ generato → wrapper C++ → WebAssembly
                 → interfaccia JavaScript → pagina HTML/CSS → GitHub Pages
```

Il browser deve comunque scaricare la pagina e i file WebAssembly; dopo il
caricamento la simulazione non invia parametri a un server.

## Cosa fa questa demo

Il modello generato, contenuto in `CodeGen/`, simula una risposta a gradino
con un controllore PI. La pagina permette di impostare `Kp`, `Ki`, ampiezza e
istante del gradino e durata della simulazione; mostra ingresso, uscita,
valore finale e picco. Il passo è **0,01 s** e la durata massima è **600 s**.

Il file del modello Simulink originale (`.slx`) non è presente nel repository:
è disponibile soltanto il C++ generato. Per rigenerarlo o creare una nuova
applicazione occorre avere il proprio modello e le licenze MATLAB/Simulink e
di generazione del codice appropriate. Il codice generato incluso riporta
una **licenza accademica**: verificarne le limitazioni prima di riutilizzarlo.

## Struttura del progetto

| Percorso | Ruolo |
| --- | --- |
| `CodeGen/` | Sorgenti e header C++ generati dal modello. |
| `frontend/wasm_api.cpp` | Collega il modello generato a un'interfaccia C esportabile in WebAssembly. |
| `scripts/build-wasm.sh` | Compila il C++ con Emscripten. |
| `frontend/simulation.mjs` | Carica WebAssembly, valida gli input e converte i risultati per JavaScript. |
| `frontend/index.html` | Campi, pulsante, riepilogo e contenitore del grafico. |
| `frontend/script.js` | Gestisce il form e disegna i risultati in SVG. |
| `frontend/style.css` | Aspetto della pagina. |
| `frontend/simulation.test.mjs` | Test della simulazione eseguiti con Node.js. |
| `.github/workflows/deploy.yml` | Compila, testa e pubblica il frontend su GitHub Pages. |

## Step 1 — Generare il codice C++ da Simulink

1. Prepara e verifica il modello in Simulink. Definisci gli ingressi e le
   uscite necessari al sito, i parametri modificabili, le unità di misura e
   le condizioni iniziali. Conserva il `.slx` e le eventuali dipendenze in un
   luogo accessibile per le successive rigenerazioni.
2. Nelle impostazioni di generazione del codice del modello seleziona la
   generazione **C++** e una configurazione compatibile con il codice che vuoi
   integrare. Questa demo usa il target `ert.tlc`: la disponibilità delle
   opzioni dipende dai prodotti e dalle licenze installati.
3. Per seguire il ciclo di simulazione di questa demo, usa un modello
   discreto con un passo noto. Annota il tempo di campionamento effettivo e
   verifica come vengono gestite eventuali frequenze multiple. Modelli
   continui, multirate o che richiedono uno scheduler possono richiedere
   integrazione aggiuntiva: non basta necessariamente chiamare `step()` in un
   ciclo.
4. Genera il codice dal modello e raccogli **tutti** i file sorgente e gli
   header necessari, incluse eventuali dipendenze generate. Copiali in
   `CodeGen/` e rimuovi i vecchi file generati che non appartengono più al
   nuovo modello. Non modificare a mano il codice generato: le modifiche
   andrebbero perse alla generazione successiva.
5. Leggi l'header generato: individua nome della classe, metodi di
   inizializzazione, passo e terminazione, struttura degli ingressi, uscite e
   modalità di accesso ai parametri. Nella demo sono rispettivamente `main`,
   `initialize()`, `step()`, `terminate()`, `rtU`, `rtY` e `rtInstP`; nomi e
   interfacce possono essere diversi nel tuo modello.
6. Verifica che il codice e le sue dipendenze siano compilabili per
   WebAssembly, senza funzioni legate a hardware o sistema operativo non
   disponibili nel browser. Il codice qui incluso è stato generato con
   impostazioni hardware Windows x86-64: non assumere che tipi o dipendenze
   di un altro modello siano automaticamente compatibili con il target web.

## Step 2 — Preparare il wrapper C++

Modifica `frontend/wasm_api.cpp`: è il ponte tra il modello generato e il
browser. In questo progetto espone funzioni con `extern "C"`, chiamabili da
JavaScript dopo la compilazione:

- `simulation_steps(duration)` valida la durata e restituisce il numero di
  campioni; `simulation_sample_time()` restituisce il passo.
- `simulate_model(...)` riceve parametri e puntatori ai buffer dei risultati,
  crea e inizializza una nuova istanza, imposta l'ingresso, chiama `step()`,
  legge l'uscita e termina il modello. Restituisce il numero di campioni,
  oppure `0` in caso di input non validi.

Per un nuovo modello:

1. Aggiorna l'`#include`, il nome della classe e gli accessi a ingressi,
   uscite e parametri secondo l'header generato.
2. Imposta `kSampleTime` sul passo **effettivo del modello**. Nella demo ogni
   chiamata a `step()` avanza di 0,01 s: cambiare soltanto la costante nel
   wrapper non cambia il passo incorporato nel codice generato.
3. Sostituisci la generazione del gradino con gli ingressi richiesti. La demo
   applica il gradino al primo campione il cui tempo raggiunge l'istante
   richiesto; registra i campioni da zero fino all'ultimo multiplo del passo
   non superiore alla durata.
4. Adatta buffer e riepilogo alle uscite desiderate. Aggiorna anche la
   validazione degli input e il limite `kMaximumSimulationTime`, tenendo conto
   di memoria e tempo necessari per il numero di campioni.
5. Mantieni coerenti inizializzazione, ordine di lettura delle uscite e
   aggiornamento degli stati con la semantica del modello generato. Confronta
   i risultati con Simulink.

**Attenzione ai parametri:** nella demo `rtInstP` è privato. Il wrapper usa
`#define private public` prima di includere l'header generato per poter
impostare `Kp` e `Ki`: è una soluzione fragile, dipendente dalla struttura
del codice generato. Per un nuovo modello preferisci, quando disponibile,
configurare la generazione affinché esponga un'interfaccia pubblica per i
parametri modificabili. Verifica sempre che i parametri siano effettivamente
regolabili e non incorporati come costanti nel codice.

## Step 3 — Compilare il modello in WebAssembly

Servono [Emscripten](https://emscripten.org/docs/getting_started/downloads.html)
con `em++` disponibile nel terminale, Node.js con supporto a `node --test` e
Python 3 per il server locale. MATLAB non è necessario per compilare il
codice già generato. Su Ubuntu, ad esempio, il workflow installa il pacchetto
`emscripten`; se usi l'SDK ufficiale, attiva il suo ambiente come indicato
dalla documentazione.

Dalla radice del repository:

```sh
./scripts/build-wasm.sh
```

Lo script compila `CodeGen/main.cpp` e `frontend/wasm_api.cpp` con `em++` e
genera `frontend/simulation-wasm.js` e `frontend/simulation-wasm.wasm`.
Il primo è il modulo JavaScript di Emscripten, il secondo contiene il codice
WebAssembly. Sono file generati, esclusi da Git: ricompilali dopo le modifiche.

Per un nuovo modello modifica `scripts/build-wasm.sh` includendo tutti i
`.cpp` necessari e gli eventuali percorsi degli header. Se cambi le funzioni
del wrapper, aggiorna `EXPORTED_FUNCTIONS`, mantenendo anche `_malloc` e
`_free` se JavaScript continua a usarle. L'underscore nei nomi esportati è
richiesto dalla convenzione usata nello script e dalle chiamate JavaScript.

## Step 4 — Collegare WebAssembly a JavaScript

In `frontend/simulation.mjs`, `simulate(...)`:

1. controlla i parametri e carica il modulo WebAssembly;
2. chiede al wrapper il numero di campioni e alloca i buffer con `_malloc`;
3. chiama `_simulate_model`, copia i `double` da `HEAPF64` in array
   JavaScript e restituisce tempi, ingressi, uscite e riepilogo;
4. libera la memoria con `_free`, anche se si verifica un errore.

Per cambiare applicazione, aggiorna insieme la firma della funzione C++ e la
chiamata JavaScript: ordine e tipi dei parametri, numero e dimensione dei
buffer, lettura del riepilogo e controlli devono coincidere. I buffer della
demo contengono `double`/`Float64Array`: altri tipi o più segnali richiedono
dimensioni e viste di memoria appropriate. Mantieni coerente anche il limite
di durata tra C++, JavaScript e form.

## Step 5 — Costruire l'interfaccia

1. In `frontend/index.html` sostituisci titoli, campi, valori iniziali,
   vincoli e unità con quelli della nuova applicazione. I `name` dei campi
   devono corrispondere ai nomi letti dal codice JavaScript.
2. In `frontend/script.js` aggiorna la raccolta dei valori dal form, la
   chiamata a `simulate()` e la visualizzazione del risultato. La demo disegna
   ingresso e uscita in un grafico SVG; per più segnali modifica anche
   grafico, legenda e riepilogo.
3. Personalizza `frontend/style.css`, mantenendo leggibili messaggi di errore,
   etichette e risultati anche su schermi piccoli.
4. Gestisci input non validi ed errori di caricamento o simulazione in modo
   visibile all'utente. Non considerare attendibili i soli vincoli HTML:
   controlla i valori anche nel codice di simulazione.

## Step 6 — Provare e confrontare i risultati

Dalla radice, dopo la compilazione:

```sh
node --test frontend/simulation.test.mjs
python3 -m http.server 8000 --directory frontend
```

Apri <http://localhost:8000> e premi **Simula**. Usa un server HTTP invece di
aprire direttamente `index.html`: i moduli JavaScript e WebAssembly devono
essere caricati dal browser. Per fermare il server premi `Ctrl+C`.

Quando cambi modello, aggiorna `frontend/simulation.test.mjs`: i valori attuali
sono specifici della demo. Confronta tempi e segnali con una simulazione
Simulink equivalente, usando stessi parametri, ingressi, passo e condizioni
iniziali. Verifica almeno un caso nominale, i limiti degli input, il momento
di applicazione degli ingressi e l'esecuzione di più simulazioni consecutive.
Una compilazione riuscita, da sola, non dimostra l'equivalenza con Simulink.

## Step 7 — Pubblicare su GitHub Pages

1. Carica nel repository i sorgenti del modello e del sito, il wrapper e lo
   script di build. Non è necessario includere i due file WebAssembly
   generati: il workflow li ricrea.
2. Nelle impostazioni del repository, sotto **Settings → Pages**, seleziona
   **GitHub Actions** come sorgente di pubblicazione.
3. Il workflow `.github/workflows/deploy.yml` parte a ogni push sul branch
   `main`: installa Emscripten, compila, esegue i test e pubblica `frontend/`.
   Per un repository con un branch principale diverso, aggiorna il trigger.
4. Controlla l'esito nella scheda **Actions** e apri l'indirizzo Pages
   indicato dal deployment. Se la build o i test falliscono, la pubblicazione
   non prosegue.

Il sito è statico: pubblica solo ciò che è appropriato rendere pubblico,
inclusi codice generato e dati incorporati nel modulo.

## Problemi frequenti

- **`em++: command not found`**: installa Emscripten o attiva l'ambiente
  dell'SDK nel terminale, quindi ripeti la build.
- **Modulo `simulation-wasm.js` o `.wasm` non trovato**: esegui la build e
  servi l'intera cartella `frontend` tramite HTTP.
- **Errore di compilazione dopo il cambio modello**: controlla nomi di classe
  e membri nell'header, sorgenti e dipendenze nella build, compatibilità con
  WebAssembly e funzioni esportate.
- **Risultati diversi da Simulink**: confronta parametri, unità, condizioni
  iniziali, passo, istanti degli ingressi e ordine delle operazioni; controlla
  anche che eventuali scheduler o frequenze multiple siano gestiti.
- **Pages non si aggiorna**: controlla branch del push, impostazione Pages e
  log del workflow in **Actions**.
