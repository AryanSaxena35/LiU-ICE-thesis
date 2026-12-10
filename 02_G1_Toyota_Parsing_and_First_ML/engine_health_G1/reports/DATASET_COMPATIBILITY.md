# Dataset and real-car sensor compatibility

This is a **source-specific multi-model system**, not a universal model trained by mixing lab and real-car telemetry.

| Physical signal | Toyota carOBD | VED Part1 | LiU-ICE test bench | Cross-dataset caveat |
|---|---|---|---|---|
| Engine RPM | `ENGINE_RPM ()` | `Engine RPM[RPM]` | `engine_speed` | Verify units and timing before any transfer |
| Vehicle speed | `VEHICLE_SPEED ()` | `Vehicle Speed[km/h]` | Not available | Raw Toyota speed unit not explicit in header |
| Engine load | `ENGINE_LOAD ()` | `Absolute Load[%]` | Not equivalent | Engine load and absolute load are not necessarily the same PID |
| Mass airflow | Not available | `MAF[g/sec]` | `air_mass_flow` | Laboratory versus automotive sensor domain |
| Intake manifold pressure | `INTAKE_MANIFOLD_PRESSURE ()` | Not available | `intake_manifold_pressure` | Bench sensor units/calibration must be independently verified |
| Throttle position | `THROTTLE ()` | Not available | `throttle_position` | Different physical interfaces and scales |
| Coolant temperature | `COOLANT_TEMPERATURE ()` | Not available | Not available | Toyota only |

Only engine speed and vehicle speed are plausible Toyota-VED direct common signals, and their practical interchangeability still requires unit/timebase validation. That is insufficient to justify transferring the full 11-sensor Toyota model to VED or vice versa.

The inference service therefore selects a model strictly by declared dataset, validates the original sensor schema, and explicitly rejects unknown vehicle IDs or incompatible inputs. The LiU-ICE model is labelled *lab benchmark only* and is **never selected for real-car input**.
