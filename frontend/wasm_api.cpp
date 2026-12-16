#include <cmath>
#include <cstddef>

#define private public
#include "../CodeGen/main.h"
#undef private

namespace {
constexpr double kSampleTime = 0.01;
constexpr double kMaximumSimulationTime = 600.0;
}

extern "C" int simulation_steps(double duration)
{
  if (!std::isfinite(duration) || duration <= 0.0 ||
      duration > kMaximumSimulationTime) {
    return 0;
  }
  return static_cast<int>(std::floor(duration / kSampleTime + 1e-9)) + 1;
}

extern "C" double simulation_sample_time()
{
  return kSampleTime;
}

extern "C" int simulate_model(double kp, double ki, double step_amplitude,
                              double step_time, double duration, double *times,
                              double *inputs, double *outputs, double *summary)
{
  const int count = simulation_steps(duration);
  if (count == 0 || !times || !inputs || !outputs || !summary ||
      !std::isfinite(kp) || !std::isfinite(ki) ||
      !std::isfinite(step_amplitude) || !std::isfinite(step_time) ||
      step_time < 0.0) {
    return 0;
  }

  main model;
  model.rtInstP.Kp = kp;
  model.rtInstP.Ki = ki;
  model.initialize();

  int peak_index = 0;
  for (int index = 0; index < count; ++index) {
    const double current_time = index * kSampleTime;
    const double input = current_time >= step_time - 1e-9
      ? step_amplitude
      : 0.0;
    model.rtU.Inpt_1 = input;
    model.step();

    times[index] = current_time;
    inputs[index] = input;
    outputs[index] = model.rtY.Outpt_1;
    if (outputs[index] > outputs[peak_index]) {
      peak_index = index;
    }
  }

  summary[0] = outputs[count - 1];
  summary[1] = outputs[peak_index];
  summary[2] = times[peak_index];
  model.terminate();
  return count;
}
