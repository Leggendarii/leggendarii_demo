//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
//
// File: main.cpp
//
// Code generated for Simulink model 'main'.
//
// Model version                  : 1.14
// Simulink Coder version         : 26.1 (R2026a) 20-Nov-2025
// C/C++ source code generated on : Wed Dec 16 14:32:00 2026
//
// Target selection: ert.tlc
// Embedded hardware selection: Intel->x86-64 (Windows64)
// Code generation objectives: Unspecified
// Validation result: Not run
//
#include "main.h"
#include "rtwtypes.h"

// Model step function
void main::step()
{
  real_T rtb_Integrator;

  // DiscreteTransferFcn: '<Root>/Discrete Transfer Fcn'
  rtY.Outpt_1 = 0.0099502 * rtDW.DiscreteTransferFcn_states;

  // Sum: '<Root>/Sum' incorporates:
  //   DiscreteTransferFcn: '<Root>/Discrete Transfer Fcn'
  //   Inport: '<Root>/Inpt_1'

  rtb_Integrator = rtU.Inpt_1 - rtY.Outpt_1;

  // Update for DiscreteTransferFcn: '<Root>/Discrete Transfer Fcn' incorporates:
  //   Constant: '<Root>/Constant'
  //   DiscreteIntegrator: '<S36>/Integrator'
  //   Product: '<S41>/PProd Out'
  //   Sum: '<S45>/Sum'

  rtDW.DiscreteTransferFcn_states = (rtb_Integrator * rtInstP.Kp +
    rtDW.Integrator_DSTATE) - -0.9900498 * rtDW.DiscreteTransferFcn_states;

  // Update for DiscreteIntegrator: '<S36>/Integrator' incorporates:
  //   Constant: '<Root>/Constant1'
  //   Product: '<S33>/IProd Out'

  rtDW.Integrator_DSTATE += rtb_Integrator * rtInstP.Ki * 0.01;
}

// Model initialize function
void main::initialize()
{
  // (no initialization code required)
}

// Model terminate function
void main::terminate()
{
  // (no terminate code required)
}

const char_T* main::RT_MODEL::getErrorStatus() const
{
  return (errorStatus);
}

void main::RT_MODEL::setErrorStatus(const char_T* const volatile aErrorStatus)
{
  (errorStatus = aErrorStatus);
}

// Constructor
main::main() :
  rtU(),
  rtY(),
  rtDW(),
  rtM()
{
  // Currently there is no constructor body generated.
}

// Destructor
// Currently there is no destructor body generated.
main::~main() = default;

// Real-Time Model get method
main::RT_MODEL * main::getRTM()
{
  return (&rtM);
}

//
// File trailer for generated code.
//
// [EOF]
//
