"""API per simulare il modello Simulink contenuto nella DLL."""

import math
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

try:
    from .wrapping import WrappingDLL
except ImportError:
    from wrapping import WrappingDLL


HERE = Path(__file__).resolve().parent
MAX_SIMULATION_TIME = 600.0
app = FastAPI(title="Grid Stability Toolkit")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class SimulationRequest(BaseModel):
    kp: float = Field(allow_inf_nan=False)
    ki: float = Field(allow_inf_nan=False)
    step_amplitude: float = Field(allow_inf_nan=False)
    step_time: float = Field(ge=0, allow_inf_nan=False)
    simulation_time: float = Field(gt=0, le=MAX_SIMULATION_TIME, allow_inf_nan=False)


def simulate(request: SimulationRequest) -> dict:
    """Esegue una simulazione con i parametri forniti e restituisce le serie."""
    started = time.perf_counter()
    with WrappingDLL(HERE / "mapping.json", build=False) as model:
        sample_time = model.sample_time
        if sample_time is None or sample_time <= 0:
            raise RuntimeError("Il mapping non definisce un tempo di campionamento valido")

        model.set_parameter("Kp", request.kp)
        model.set_parameter("Ki", request.ki)
        model.reset()

        steps = math.floor(request.simulation_time / sample_time + 1e-9) + 1
        times, inputs, outputs = [], [], []
        for index in range(steps):
            current_time = index * sample_time
            input_value = (
                request.step_amplitude
                if current_time >= request.step_time - 1e-9
                else 0.0
            )
            times.append(current_time)
            inputs.append(input_value)
            outputs.append(model(Inpt_1=input_value)["Outpt_1"])

    peak_index = max(range(len(outputs)), key=outputs.__getitem__)
    return {
        "time": times,
        "input": inputs,
        "output": outputs,
        "sample_time": sample_time,
        "summary": {
            "final_output": outputs[-1],
            "peak_output": outputs[peak_index],
            "peak_time": times[peak_index],
            "elapsed_time": time.perf_counter() - started,
        },
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/simulate")
def run_simulation(request: SimulationRequest):
    return simulate(request)
