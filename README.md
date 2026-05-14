# esercitazione_magazzino_delega — Sistema Magazzino con Pattern Proxy/Skeleton via TCP e Multithreading

## Descrizione dell'esercizio

L'esercizio richiede di implementare un sistema distribuito di gestione magazzino usando il pattern **Proxy/Skeleton** implementato **per delega** (non per ereditarietà) su connessioni **TCP** con **threading** lato sia client che server.

Il magazzino gestisce due tipi di articoli (`laptop` e `smartphone`), ciascuno con una coda separata di dimensione massima 5. L'accesso alle code è **thread-safe** tramite `Condition` di Python (produttore/consumatore). Ogni articolo depositato o prelevato ha un ID intero associato; i prelievi vengono registrati su file `.txt`.

Il sistema segue questo schema:
- Il **client** avvia più thread (`ThreadClient`) che chiamano i metodi `deposita` o `preleva` tramite il **Proxy**
- Il **Proxy** serializza ogni chiamata in una stringa (`"deposita-articolo-id"` o `"preleva-articolo"`) e la invia via TCP al server
- Lo **Skeleton** sul lato server accetta le connessioni TCP e per ognuna avvia un **ThreadSkeleton** che deserializza il messaggio e **delega** la chiamata al **RealMagazzino**
- Il **RealMagazzino** esegue l'operazione in modo thread-safe usando le `Condition`

---

## Architettura e workflow

```
client.py
  │
  │  avvia N=5 ThreadClient (deposita o preleva)
  │
ThreadClient (×5)
  │  chiama proxy.deposita(articolo, id) o proxy.preleva(articolo)
  ▼
MagazzinoProxy
  │  apre connessione TCP → server
  │  invia stringa "deposita-{articolo}-{id}" o "preleva-{articolo}"
  │  attende risposta
  ▼
  ────── TCP ──────▶  MagazzinoSkeleton.runSkeleton()
                              │  accept() connessione
                              │  avvia ThreadSkeleton per ogni connessione
                              ▼
                       ThreadSkeleton
                              │  legge messaggio dal socket
                              │  parsa la stringa ("deposita" / "preleva")
                              │  chiama skeleton.deposita() o skeleton.preleva()
                              │  (DELEGA → skeleton.delegate = RealMagazzino)
                              ▼
                       RealMagazzino
                              │  esegue operazione thread-safe con Condition
                              │  (blocca se coda piena/vuota finché si sblocca)
                              │  scrive ID su laptop.txt o smartphone.txt (solo preleva)
                              │  restituisce bool (deposita) o int ID (preleva)
                              ▼
                       ThreadSkeleton
                              │  invia la risposta sul socket
                              │  chiude la connessione
                              ▼
MagazzinoProxy ◀─────────────────────
  │  riceve risposta ("True"/"False" o ID)
  │  stampa esito
  │  restituisce valore al ThreadClient chiamante
  ▼
ThreadClient
  │  passa alla prossima operazione (3 totali per thread)
  │  sleep casuale tra 2 e 4 secondi tra un'operazione e l'altra
```

---

## File del progetto

### `IMagazzino.py`

Interfaccia astratta (ABC) che definisce il contratto comune tra `MagazzinoProxy`, `MagazzinoSkeleton` e `RealMagazzino`. Dichiara due metodi astratti:

- `deposita(self, articolo, id) -> bool`: deposita un articolo con ID dato; restituisce `True` se successo, `False` altrimenti
- `preleva(self, articolo) -> int`: preleva un articolo dal magazzino; restituisce l'ID prelevato oppure `-1` in caso di errore

Tutti e tre i componenti (Proxy, Skeleton, RealMagazzino) implementano questa interfaccia, rendendo il pattern omogeneo e intercambiabile.

---

### `RealMagazzino.py`

Implementazione concreta del magazzino. Gestisce due code separate per `laptop` e `smartphone` con sincronizzazione produttore/consumatore.

**Costruttore `__init__(size_coda=5)`:**
- Crea due liste vuote `coda_laptop` e `coda_smartphone`
- Per ogni coda crea un `Lock` separato e due `Condition` (una per i produttori, una per i consumatori) che condividono lo stesso lock
- Azzerano il contenuto dei file `laptop.txt` e `smartphone.txt` all'avvio (apertura in modalità `'a'` + `truncate(0)`)

**`deposita(articolo, id)`:**
- Instrada la chiamata alla funzione generica `deposito_articolo` con i parametri della coda corretta (`laptop` o `smartphone`)
- Restituisce `True` se successo, `False` se l'articolo è sconosciuto

**`preleva(articolo)`:**
- Instrada alla funzione generica `prelievo_articolo`
- Restituisce l'ID prelevato o `-1` se l'articolo è sconosciuto

**`deposito_articolo(coda, cv_prod, cv_cons, articolo, id)`:**
- Acquisisce `cv_prod` (che porta il lock)
- Attende in loop con `cv_prod.wait()` finché `len(coda) < size_coda` (coda non piena)
- Aggiunge l'ID in coda con `coda.append(id)`
- Notifica i consumatori con `cv_cons.notify_all()`

**`prelievo_articolo(coda, cv_prod, cv_cons, articolo)`:**
- Acquisisce `cv_cons`
- Attende in loop con `cv_cons.wait()` finché `len(coda) > 0` (coda non vuota)
- Preleva il primo elemento con `coda.pop(0)` (FIFO)
- Scrive l'ID prelevato nel file `{articolo}.txt`
- Notifica i produttori con `cv_prod.notify_all()`
- Restituisce l'ID prelevato

---

### `MagazzinoProxy.py`

Lato client del pattern Proxy/Skeleton. Implementa `IMagazzino` serializzando le chiamate in stringhe da inviare via TCP.

**Costruttore `__init__(ip, port)`:** memorizza IP e porta del server.

**`deposita(articolo, id)`:**
- Apre una nuova connessione TCP verso il server
- Serializza la chiamata come stringa `"deposita-{articolo}-{id}"`
- Invia la stringa codificata in UTF-8
- Attende la risposta (stringa `"True"` o `"False"`)
- Chiude il socket
- Restituisce `True` se la risposta è `"True"`, `False` altrimenti

**`preleva(articolo)`:**
- Apre una nuova connessione TCP
- Serializza come `"preleva-{articolo}"`
- Attende la risposta (stringa contenente un intero: l'ID prelevato o `-1`)
- Chiude il socket
- Restituisce la risposta convertita in `int`

**Nota:** ogni chiamata apre e chiude una connessione TCP distinta (connection per call). Questo è un trade-off semplice ma non ottimale per alta frequenza.

---

### `MagazzinoSkeleton.py`

Lato server del pattern Proxy/Skeleton. Implementa `IMagazzino` **per delega**: mantiene un riferimento a `RealMagazzino` e gli delega tutte le chiamate ricevute dalla rete.

**Costruttore `__init__(ip, port, delegate: RealMagazzino)`:** memorizza IP, porta e l'oggetto `delegate` (il `RealMagazzino`).

**`deposita` e `preleva`:** semplici deleghe a `self.delegate.deposita(...)` e `self.delegate.preleva(...)`.

**`runSkeleton()`:**
- Crea un socket TCP, fa il bind su `(ip, port)`, e mette in ascolto con `listen(5)`
- Nota: `port=0` significa che il sistema operativo assegna una porta libera automaticamente; la porta effettiva viene stampata con `sock.getsockname()[1]`
- Loop infinito: `accept()` → crea un `ThreadSkeleton(conn, nome, self)` → `t.start()`
- In caso di `KeyboardInterrupt`: chiude il socket e stampa messaggio

---

### `ThreadSkeleton.py`

Thread che gestisce una singola connessione TCP in ingresso allo Skeleton.

**Costruttore `__init__(conn, thd_name, skeleton)`:** salva il socket di connessione e il riferimento allo Skeleton.

**`run()`:**
1. Legge il messaggio dal socket con `recv`
2. Parsa la stringa: `parts = message.split("-")`, `operazione = parts[0]`
3. Se `operazione == "deposita"`: chiama `skeleton.deposita(parts[1], int(parts[2]))` dove `parts[1]` è l'articolo e `parts[2]` è l'ID
4. Se `operazione == "preleva"`: chiama `skeleton.preleva(parts[1])` dove `parts[1]` è l'articolo
5. Invia il risultato come stringa UTF-8 sul socket
6. Chiude la connessione

---

### `ThreadClient.py`

Thread usato dal client per eseguire operazioni in parallelo.

**Costruttore `__init__(thd_name, proxy, servizio, num_reqs=3)`:**
- `proxy`: istanza di `MagazzinoProxy`
- `servizio`: stringa `"deposita"` o `"preleva"` che determina quale operazione eseguire
- `num_reqs`: numero di operazioni da eseguire (default 3)

**`run()`:**
- Se `servizio == "deposita"`: per `num_reqs` volte genera un ID casuale (1–100) e un articolo casuale tra `["smartphone", "laptop"]`, aspetta 2–4 secondi e chiama `proxy.deposita(articolo, id)`
- Se `servizio == "preleva"`: per `num_reqs` volte sceglie un articolo casuale, aspetta 2–4 secondi e chiama `proxy.preleva(articolo)`

---

### `server.py`

Punto di ingresso del server. Crea le istanze di `RealMagazzino` e `MagazzinoSkeleton` e avvia il loop di ascolto.

```python
IP = 'localhost'
PORT = 0  # il SO assegna una porta libera automaticamente
magazzino = RealMagazzino(5)
skeleton = MagazzinoSkeleton(IP, PORT, magazzino)
skeleton.runSkeleton()
```

Quando avviato stampa la porta assegnata, es. `[SKELETON] Server attivo sul port: 54321`.

---

### `client.py`

Punto di ingresso del client. Legge porta e tipo di servizio da riga di comando.

```python
PORT = int(argv[1])   # porta stampata dal server
proxy = MagazzinoProxy(IP, PORT)
for i in range(NUM_THREADS):   # NUM_THREADS = 5
    t = ThreadClient(f"THREAD-CLIENT-{i}", proxy, argv[2])  # argv[2] = "deposita" o "preleva"
    t.start()
```

---

### `laptop.txt` e `smartphone.txt`

File di log generati automaticamente durante l'esecuzione. Il `RealMagazzino` li azzera ad ogni avvio e vi aggiunge l'ID di ogni articolo prelevato (uno per riga). Servono come registro persistente delle operazioni di prelievo.

---

## Requisiti

- Python 3 (moduli usati: `socket`, `threading`, `abc`, `random`, `time` — tutti nella libreria standard)

---

## Esecuzione

Apri **due terminali** nella cartella `esercitazione_magazzino_delega/`.

**Terminale 1 — Avvia il server:**
```bash
python3 server.py
```
Output atteso:
```
[SKELETON] Server attivo sul port: 54321
```
Annota la porta stampata.

**Terminale 2 — Avvia il client (deposita):**
```bash
python3 client.py 54321 deposita
```

**Oppure avvia il client (preleva):**
```bash
python3 client.py 54321 preleva
```

Puoi avviare contemporaneamente più istanze del client con servizi diversi per testare la sincronizzazione produttore/consumatore. Se avvii solo client che prelevano (senza depositi), i thread rimarranno bloccati in attesa sulla `Condition` finché non arrivano articoli.

---

## Concetti chiave

| Concetto | Dove si applica |
|---|---|
| Pattern Proxy/Skeleton per delega | `MagazzinoProxy` e `MagazzinoSkeleton` implementano `IMagazzino`, lo Skeleton delega a `RealMagazzino` |
| Serializzazione manuale su TCP | Stringhe nel formato `"operazione-articolo-id"` inviate come bytes UTF-8 |
| Produttore/consumatore con `Condition` | `RealMagazzino`: attesa su `cv_prod.wait()` / `cv_cons.wait()` con `notify_all()` |
| Thread per gestire concorrenza | `ThreadSkeleton` per ogni connessione in ingresso, `ThreadClient` per ogni operazione lato client |
| Porta dinamica (`PORT=0`) | Il SO assegna una porta libera; si legge con `sock.getsockname()[1]` |
| Log su file | `RealMagazzino` scrive l'ID di ogni articolo prelevato su `laptop.txt` o `smartphone.txt` |
