import assert from "node:assert/strict";
import test from "node:test";
import { simulate } from "./simulation.mjs";

test("reproduces the generated model's discrete response", () => {
    const result = simulate({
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

test("rejects values outside the simulation limits", () => {
    assert.throws(
        () => simulate({ kp: 2, ki: 5, step_amplitude: 1, step_time: -1, simulation_time: 1 }),
        /step/
    );
    assert.throws(
        () => simulate({ kp: 2, ki: 5, step_amplitude: 1, step_time: 0, simulation_time: 601 }),
        /600/
    );
    assert.throws(
        () => simulate({ kp: Number.NaN, ki: 5, step_amplitude: 1, step_time: 0, simulation_time: 1 }),
        /finito/
    );
});
