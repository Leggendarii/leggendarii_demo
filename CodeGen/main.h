//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
//
// File: main.h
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
#ifndef MAIN_H_
#define MAIN_H_
#include <cmath>
#include "rtwtypes.h"
#include "main_types.h"

// Class declaration for model main
class main final
{
  // public data and function members
 public:
  // Block states (default storage) for system '<Root>'
  struct DW {
    real_T DiscreteTransferFcn_states; // '<Root>/Discrete Transfer Fcn'
    real_T Integrator_DSTATE;          // '<S36>/Integrator'
  };

  // instance parameters, for system '<Root>'
  struct InstP {
    real_T Ki;                         // Variable: Ki
                                          //  Referenced by: '<Root>/Constant1'

    real_T Kp;                         // Variable: Kp
                                          //  Referenced by: '<Root>/Constant'

  };

  // External inputs (root inport signals with default storage)
  struct ExtU {
    real_T Inpt_1;                     // '<Root>/Inpt_1'
  };

  // External outputs (root outports fed by signals with default storage)
  struct ExtY {
    real_T Outpt_1;                    // '<Root>/Outpt_1'
  };

  // Real-time Model Data Structure
  struct RT_MODEL {
    const char_T * volatile errorStatus;
    const char_T* getErrorStatus() const;
    void setErrorStatus(const char_T* const volatile aErrorStatus);
  };

  // Copy Constructor
  main(main const&) = delete;

  // Assignment Operator
  main& operator= (main const&) & = delete;

  // Move Constructor
  main(main &&) = delete;

  // Move Assignment Operator
  main& operator= (main &&) = delete;

  // Real-Time Model get method
  main::RT_MODEL * getRTM();

  // External inputs
  ExtU rtU;

  // External outputs
  ExtY rtY;

  // model initialize function
  static void initialize();

  // model step function
  void step();

  // model terminate function
  static void terminate();

  // Constructor
  main();

  // Destructor
  ~main();

  // private data and function members
 private:
  // Block states
  DW rtDW;

  // instance parameters
  InstP rtInstP{
    // Variable: Ki
    //  Referenced by: '<Root>/Constant1'

    5.0,

    // Variable: Kp
    //  Referenced by: '<Root>/Constant'

    2.0
  };

  // Real-Time Model
  RT_MODEL rtM;
};

//-
//  The generated code includes comments that allow you to trace directly
//  back to the appropriate location in the model.  The basic format
//  is <system>/block_name, where system is the system number (uniquely
//  assigned by Simulink) and block_name is the name of the block.
//
//  Use the MATLAB hilite_system command to trace the generated code back
//  to the model.  For example,
//
//  hilite_system('<S3>')    - opens system 3
//  hilite_system('<S3>/Kp') - opens and selects block Kp which resides in S3
//
//  Here is the system hierarchy for this model
//
//  '<Root>' : 'main'
//  '<S1>'   : 'main/Discrete Varying PID'
//  '<S2>'   : 'main/Discrete Varying PID/Anti-windup'
//  '<S3>'   : 'main/Discrete Varying PID/D Gain'
//  '<S4>'   : 'main/Discrete Varying PID/External Derivative'
//  '<S5>'   : 'main/Discrete Varying PID/Filter'
//  '<S6>'   : 'main/Discrete Varying PID/Filter ICs'
//  '<S7>'   : 'main/Discrete Varying PID/I Gain'
//  '<S8>'   : 'main/Discrete Varying PID/Ideal P Gain'
//  '<S9>'   : 'main/Discrete Varying PID/Ideal P Gain Fdbk'
//  '<S10>'  : 'main/Discrete Varying PID/Integrator'
//  '<S11>'  : 'main/Discrete Varying PID/Integrator ICs'
//  '<S12>'  : 'main/Discrete Varying PID/N Copy'
//  '<S13>'  : 'main/Discrete Varying PID/N Gain'
//  '<S14>'  : 'main/Discrete Varying PID/P Copy'
//  '<S15>'  : 'main/Discrete Varying PID/Parallel P Gain'
//  '<S16>'  : 'main/Discrete Varying PID/Reset Signal'
//  '<S17>'  : 'main/Discrete Varying PID/Saturation'
//  '<S18>'  : 'main/Discrete Varying PID/Saturation Fdbk'
//  '<S19>'  : 'main/Discrete Varying PID/Sum'
//  '<S20>'  : 'main/Discrete Varying PID/Sum Fdbk'
//  '<S21>'  : 'main/Discrete Varying PID/Tracking Mode'
//  '<S22>'  : 'main/Discrete Varying PID/Tracking Mode Sum'
//  '<S23>'  : 'main/Discrete Varying PID/Tsamp - Integral'
//  '<S24>'  : 'main/Discrete Varying PID/Tsamp - Ngain'
//  '<S25>'  : 'main/Discrete Varying PID/postSat Signal'
//  '<S26>'  : 'main/Discrete Varying PID/preInt Signal'
//  '<S27>'  : 'main/Discrete Varying PID/preSat Signal'
//  '<S28>'  : 'main/Discrete Varying PID/Anti-windup/Passthrough'
//  '<S29>'  : 'main/Discrete Varying PID/D Gain/Disabled'
//  '<S30>'  : 'main/Discrete Varying PID/External Derivative/Disabled'
//  '<S31>'  : 'main/Discrete Varying PID/Filter/Disabled'
//  '<S32>'  : 'main/Discrete Varying PID/Filter ICs/Disabled'
//  '<S33>'  : 'main/Discrete Varying PID/I Gain/External Parameters'
//  '<S34>'  : 'main/Discrete Varying PID/Ideal P Gain/Passthrough'
//  '<S35>'  : 'main/Discrete Varying PID/Ideal P Gain Fdbk/Disabled'
//  '<S36>'  : 'main/Discrete Varying PID/Integrator/Discrete'
//  '<S37>'  : 'main/Discrete Varying PID/Integrator ICs/Internal IC'
//  '<S38>'  : 'main/Discrete Varying PID/N Copy/Disabled wSignal Specification'
//  '<S39>'  : 'main/Discrete Varying PID/N Gain/Disabled'
//  '<S40>'  : 'main/Discrete Varying PID/P Copy/Disabled'
//  '<S41>'  : 'main/Discrete Varying PID/Parallel P Gain/External Parameters'
//  '<S42>'  : 'main/Discrete Varying PID/Reset Signal/Disabled'
//  '<S43>'  : 'main/Discrete Varying PID/Saturation/Passthrough'
//  '<S44>'  : 'main/Discrete Varying PID/Saturation Fdbk/Disabled'
//  '<S45>'  : 'main/Discrete Varying PID/Sum/Sum_PI'
//  '<S46>'  : 'main/Discrete Varying PID/Sum Fdbk/Disabled'
//  '<S47>'  : 'main/Discrete Varying PID/Tracking Mode/Disabled'
//  '<S48>'  : 'main/Discrete Varying PID/Tracking Mode Sum/Passthrough'
//  '<S49>'  : 'main/Discrete Varying PID/Tsamp - Integral/TsSignalSpecification'
//  '<S50>'  : 'main/Discrete Varying PID/Tsamp - Ngain/Passthrough'
//  '<S51>'  : 'main/Discrete Varying PID/postSat Signal/Forward_Path'
//  '<S52>'  : 'main/Discrete Varying PID/preInt Signal/Internal PreInt'
//  '<S53>'  : 'main/Discrete Varying PID/preSat Signal/Forward_Path'

#endif                                 // MAIN_H_

//
// File trailer for generated code.
//
// [EOF]
//
