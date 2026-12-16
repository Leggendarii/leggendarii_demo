# leggendarii_demo

## Simulazione nel browser

La pagina esegue nel browser il modello C++ generato da Simulink in `CodeGen/`,
compilato in WebAssembly. Inserisci `Kp`, `Ki`, ampiezza e istante dello step e
durata, quindi premi **Simula**. Il modello usa un tempo di campionamento di
0,01 s e accetta durate fino a 600 s. Non serve un backend né vengono fatte
chiamate di rete.

Per compilare il modello servono Emscripten e Node.js. Dalla radice del
repository esegui:

```sh
./scripts/build-wasm.sh
node --test frontend/simulation.test.mjs
python -m http.server 8000 --directory frontend
```

Poi apri `http://localhost:8000` oppure pubblica la cartella `frontend` su
GitHub Pages. Il workflow di deploy compila il WebAssembly e verifica la
simulazione prima di pubblicare il sito.
