import assert from "node:assert/strict";
import test from "node:test";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { simulate } from "./simulation.mjs";

globalThis.__dirname = dirname(fileURLToPath(import.meta.url));

test("runs the generated model's discrete response", async () => {
    const result = await simulate({
        kp: 2,
        ki: 5,
        step_amplitude: 1,
        step_time: 0,
        simulation_time: 0.03
    });

    assert.deepEqual(result.time, [0, 0.01, 0.02, 0.03]);
    assert.deepEqual(result.input, [1, 1, 1, 1]);
    assert.equal(result.sample_time, 0.01);
    assert.deepEqual(result.output, [0, 0.0199004, 0.03970427111975999, 0.05940459415626849]);
    assert.equal(result.summary.final_output, result.output.at(-1));
    assert.equal(result.summary.peak_time, 0.03);
});

test("applies the step at the first matching sample", async () => {
    const result = await simulate({
        kp: 2,
        ki: 5,
        step_amplitude: 1,
        step_time: 0.02,
        simulation_time: 0.03
    });

    assert.deepEqual(result.input, [0, 0, 1, 1]);
    assert.deepEqual(result.output, [0, 0, 0, 0.0199004]);
});

test("rejects values outside the simulation limits", async () => {
    await assert.rejects(
        simulate({ kp: 2, ki: 5, step_amplitude: 1, step_time: -1, simulation_time: 1 }),
        /step/
    );
    await assert.rejects(
        simulate({ kp: 2, ki: 5, step_amplitude: 1, step_time: 0, simulation_time: 601 }),
        /600/
    );
    await assert.rejects(
        simulate({ kp: Number.NaN, ki: 5, step_amplitude: 1, step_time: 0, simulation_time: 1 }),
        /finito/
    );
});
