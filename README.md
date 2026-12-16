# leggendarii_demo

## Simulazione della DLL

Il frontend invia `Kp`, `Ki`, ampiezza e istante dello step e durata a
`POST /simulate`; l'API restituisce ingresso, uscita e riepilogo della
simulazione eseguita da `backend/app/main.py`.

Per avviare l'API dalla cartella `backend/app`:

```sh
uvicorn main:app --host 0.0.0.0 --port 8000
```

Il backend deve essere eseguito su un sistema compatibile con la DLL in
`backend/app/feedback.dll`. Per collegare il frontend ospitato su GitHub Pages,
configurare in `frontend/script.js` l'URL pubblico dell'endpoint `/simulate`.