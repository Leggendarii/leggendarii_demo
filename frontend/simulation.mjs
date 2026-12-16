const MAX_SIMULATION_TIME = 600;
let modulePromise;

async function loadModel() {
    if (!modulePromise) {
        modulePromise = import("./simulation-wasm.js").then(async ({ default: createModule }) => {
            if (typeof process !== "undefined" && process.versions?.node) {
                const { readFile } = await import("node:fs/promises");
                return createModule({
                    wasmBinary: await readFile(new URL("./simulation-wasm.wasm", import.meta.url))
                });
            }
            return createModule();
        });
    }
    return modulePromise;
}

export async function simulate({ kp, ki, step_amplitude, step_time, simulation_time }) {
    const parameters = { kp, ki, step_amplitude, step_time, simulation_time };
    for (const [name, value] of Object.entries(parameters)) {
        if (!Number.isFinite(value)) {
            throw new Error(`Il parametro ${name} deve essere un numero finito.`);
        }
    }
    if (step_time < 0) {
        throw new Error("L’istante dello step deve essere maggiore o uguale a 0.");
    }
    if (simulation_time <= 0 || simulation_time > MAX_SIMULATION_TIME) {
        throw new Error(`Il tempo di simulazione deve essere maggiore di 0 e non superare ${MAX_SIMULATION_TIME} s.`);
    }

    const model = await loadModel();
    const steps = model._simulation_steps(simulation_time);
    if (steps < 1) {
        throw new Error("Il modello non ha restituito un numero valido di campioni.");
    }

    const bytes = steps * Float64Array.BYTES_PER_ELEMENT;
    const timePointer = model._malloc(bytes);
    const inputPointer = model._malloc(bytes);
    const outputPointer = model._malloc(bytes);
    const summaryPointer = model._malloc(3 * Float64Array.BYTES_PER_ELEMENT);
    if (!timePointer || !inputPointer || !outputPointer || !summaryPointer) {
        for (const pointer of [timePointer, inputPointer, outputPointer, summaryPointer]) {
            if (pointer) model._free(pointer);
        }
        throw new Error("Memoria insufficiente per eseguire la simulazione.");
    }

    try {
        const started = performance.now();
        const result = model._simulate_model(
            kp,
            ki,
            step_amplitude,
            step_time,
            simulation_time,
            timePointer,
            inputPointer,
            outputPointer,
            summaryPointer
        );
        if (result !== steps) {
            throw new Error("Il modello non è riuscito a completare la simulazione.");
        }

        const copySamples = (pointer, length = steps) => {
            const start = pointer / Float64Array.BYTES_PER_ELEMENT;
            return Array.from(model.HEAPF64.subarray(start, start + length));
        };
        const summary = copySamples(summaryPointer, 3);
        return {
            time: copySamples(timePointer),
            input: copySamples(inputPointer),
            output: copySamples(outputPointer),
            sample_time: model._simulation_sample_time(),
            summary: {
                final_output: summary[0],
                peak_output: summary[1],
                peak_time: summary[2],
                elapsed_time: (performance.now() - started) / 1000
            }
        };
    } finally {
        model._free(timePointer);
        model._free(inputPointer);
        model._free(outputPointer);
        model._free(summaryPointer);
    }
}
