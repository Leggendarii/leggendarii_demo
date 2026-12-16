const API_URL = "https://demo-api-33k5.onrender.com/simulate";
const form = document.getElementById("simulation-form");
const statusMessage = document.getElementById("status");
const simulateButton = document.getElementById("simulate-button");
const results = document.getElementById("results");
const plot = document.getElementById("plot");

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    statusMessage.textContent = "";
    results.hidden = true;
    simulateButton.disabled = true;
    simulateButton.textContent = "Simulazione in corso…";

    const formData = new FormData(form);
    const payload = Object.fromEntries(
        ["kp", "ki", "step_amplitude", "step_time", "simulation_time"]
            .map((key) => [key, Number(formData.get(key))])
    );

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) {
            const detail = typeof data.detail === "string" ? data.detail : "Parametri non validi.";
            throw new Error(detail);
        }

        renderResults(data);
        statusMessage.textContent = `Simulazione completata · campionamento ${formatNumber(data.sample_time)} s`;
    } catch (error) {
        statusMessage.textContent = `Impossibile completare la simulazione: ${error.message}`;
        statusMessage.classList.add("error");
    } finally {
        simulateButton.disabled = false;
        simulateButton.textContent = "Simula";
    }
});

function renderResults(data) {
    statusMessage.classList.remove("error");
    document.getElementById("final-output").textContent = formatNumber(data.summary.final_output);
    document.getElementById("peak-output").textContent = formatNumber(data.summary.peak_output);
    document.getElementById("peak-time").textContent = `${formatNumber(data.summary.peak_time)} s`;
    drawPlot(data.time, data.input, data.output);
    results.hidden = false;
}

function formatNumber(value) {
    return Number(value).toLocaleString("it-IT", { maximumFractionDigits: 4 });
}

function drawPlot(times, inputs, outputs) {
    const width = 900;
    const height = 440;
    const margin = { top: 24, right: 24, bottom: 56, left: 76 };
    const chartWidth = width - margin.left - margin.right;
    const chartHeight = height - margin.top - margin.bottom;
    const endTime = times[times.length - 1] || 1;
    const values = inputs.concat(outputs);
    let minValue = values.reduce((minimum, value) => Math.min(minimum, value), Infinity);
    let maxValue = values.reduce((maximum, value) => Math.max(maximum, value), -Infinity);
    if (minValue === maxValue) {
        minValue -= 1;
        maxValue += 1;
    }
    const padding = (maxValue - minValue) * 0.08;
    minValue -= padding;
    maxValue += padding;

    const x = (time) => margin.left + (time / endTime) * chartWidth;
    const y = (value) => margin.top + ((maxValue - value) / (maxValue - minValue)) * chartHeight;
    const tickCount = 5;
    const grid = Array.from({ length: tickCount + 1 }, (_, index) => {
        const fraction = index / tickCount;
        const value = maxValue - fraction * (maxValue - minValue);
        const position = margin.top + fraction * chartHeight;
        return `<line class="grid-line" x1="${margin.left}" y1="${position}" x2="${width - margin.right}" y2="${position}"></line>
            <text class="axis-label" x="${margin.left - 10}" y="${position + 4}" text-anchor="end">${formatNumber(value)}</text>`;
    }).join("");
    const inputPath = makePath(times, inputs, x, y);
    const outputPath = makePath(times, outputs, x, y);

    plot.innerHTML = `${grid}
        <line class="axis-line" x1="${margin.left}" y1="${margin.top}" x2="${margin.left}" y2="${height - margin.bottom}"></line>
        <line class="axis-line" x1="${margin.left}" y1="${height - margin.bottom}" x2="${width - margin.right}" y2="${height - margin.bottom}"></line>
        <path class="input-line" d="${inputPath}"></path>
        <path class="output-line" d="${outputPath}"></path>
        <text class="axis-title" x="${margin.left + chartWidth / 2}" y="${height - 12}" text-anchor="middle">Tempo (s)</text>
        <text class="axis-title" x="18" y="${margin.top + chartHeight / 2}" text-anchor="middle" transform="rotate(-90 18 ${margin.top + chartHeight / 2})">Ampiezza</text>
        <text class="axis-label" x="${margin.left}" y="${height - margin.bottom + 22}" text-anchor="middle">0</text>
        <text class="axis-label" x="${width - margin.right}" y="${height - margin.bottom + 22}" text-anchor="middle">${formatNumber(endTime)}</text>`;
}

function makePath(times, values, x, y) {
    return values.map((value, index) =>
        `${index === 0 ? "M" : "L"}${x(times[index]).toFixed(2)},${y(value).toFixed(2)}`
    ).join(" ");
}
