"""Esempio d'uso della DLL: step sull'ingresso a t = 1 s e simulazione di 10 s.

Servono solo questa cartella (DLL, mapping.json, wrapping.py) e, per il
grafico, matplotlib. Si rigenerano con `py build.py` nella cartella principale.
"""

from pathlib import Path

import matplotlib.pyplot as plt

from wrapping import WrappingDLL

import time

AQUI = Path(__file__).resolve().parent

T_FINALE = 10.0
T_STEP = 1.0
KP = 2.0
KI = 5.0

start = time.perf_counter()
# build=False: usa la DLL così com'è, senza sorgenti né compilatore.
with WrappingDLL(AQUI / "mapping.json", build=False) as model:
    ts = model.sample_time  # fissato nel codice generato (0.01 s)
    model.set_parameter("Kp", KP)
    model.set_parameter("Ki", KI)

    # Da fare all'inizio di ogni simulazione: stati a zero, parametri mantenuti.
    model.reset()

    t, u, y, stati = [], [], [], []
    for k in range(int(round(T_FINALE / ts))):
        tk = k * ts
        uk = 1.0 if tk >= T_STEP - 1e-9 else 0.0
        t.append(tk)
        u.append(uk)
        y.append(model(Inpt_1=uk)["Outpt_1"])
        stati.append(model.get_state())

    elapsed = time.perf_counter() - start

    print(f"y finale = {y[-1]:.5f}, picco = {max(y):.5f} a t = {t[y.index(max(y))]:.2f} s")
    print(f"Tempo di esecuzione: {elapsed:.2f} s")
    print("stato finale:", model.get_state())

    # Senza reset una nuova chiamata prosegue dallo stato finale della run.
    print("passo successivo senza reset:", model(Inpt_1=1.0))
    model.reset()
    print("dopo reset:", model.get_state())

fig, (ax_y, ax_dtf, ax_int) = plt.subplots(3, 1, sharex=True, figsize=(9, 8))
ax_y.plot(t, u, "--", label="Inpt_1")
ax_y.plot(t, y, label="Outpt_1")
ax_y.legend()
ax_dtf.plot(t, [s["DiscreteTransferFcn_states"] for s in stati], color="tab:green")
ax_dtf.set_ylabel("DiscreteTransferFcn_states")
ax_int.plot(t, [s["Integrator_DSTATE"] for s in stati], color="tab:red")
ax_int.set_ylabel("Integrator_DSTATE")
ax_int.set_xlabel("Tempo [s]")
for ax in (ax_y, ax_dtf, ax_int):
    ax.grid(True)
fig.suptitle(f"Step a t = {T_STEP} s, Kp = {KP}, Ki = {KI}, Ts = {ts} s")
fig.tight_layout()
fig.savefig(AQUI / "simulazione.png", dpi=120)
plt.show()
