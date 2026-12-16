# leggendarii_demo

## Simulazione nel browser

La pagina esegue la simulazione direttamente nel browser: non richiede un
backend, installazioni o chiamate di rete. Inserisci `Kp`, `Ki`, ampiezza e
istante dello step e durata, quindi premi **Simula**. Il modello usa un tempo
di campionamento di 0,01 s e accetta durate fino a 600 s.

Avvia un server statico dalla radice del repository:

```sh
python -m http.server 8000 --directory frontend
```

Poi apri `http://localhost:8000` oppure pubblica la cartella `frontend` su
GitHub Pages. La simulazione implementa il modello discreto generato da
Simulink, con gli stessi parametri iniziali e coefficienti. Il backend Python
e la DLL in `backend/app` restano disponibili per eventuali usi separati, ma
non sono più necessari per la pagina web.
