const SAMPLE_TIME = 0.01;
const MAX_SIMULATION_TIME = 600;
const OUTPUT_GAIN = 0.0099502;
const STATE_FEEDBACK = 0.9900498;

export function simulate({ kp, ki, step_amplitude, step_time, simulation_time }) {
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

    const started = performance.now();
    const steps = Math.floor(simulation_time / SAMPLE_TIME + 1e-9) + 1;
    const time = [];
    const input = [];
    const output = [];
    let transferState = 0;
    let integratorState = 0;

    for (let index = 0; index < steps; index += 1) {
        const currentTime = index * SAMPLE_TIME;
        const inputValue = currentTime >= step_time - 1e-9 ? step_amplitude : 0;
        const outputValue = OUTPUT_GAIN * transferState;
        const error = inputValue - outputValue;

        time.push(currentTime);
        input.push(inputValue);
        output.push(outputValue);

        transferState = error * kp + integratorState + STATE_FEEDBACK * transferState;
        integratorState += error * ki * SAMPLE_TIME;
    }

    let peakIndex = 0;
    for (let index = 1; index < output.length; index += 1) {
        if (output[index] > output[peakIndex]) {
            peakIndex = index;
        }
    }

    return {
        time,
        input,
        output,
        sample_time: SAMPLE_TIME,
        summary: {
            final_output: output[output.length - 1],
            peak_output: output[peakIndex],
            peak_time: time[peakIndex],
            elapsed_time: (performance.now() - started) / 1000
        }
    };
}
