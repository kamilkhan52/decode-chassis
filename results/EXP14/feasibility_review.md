# Package feasibility review for the fourth search evaluator

The preceding Claude session commissioned a fresh Opus 5.5 hardware review on 2026-12-05. The reviewer saw the evaluator
worktree and an interim 0.78× design [model, EXP14 checkpoint during the run]. This note preserves the findings from
the reviewer’s completion report in the session log. The final 0.903× leader arrived later and is assessed separately.

| Finding | Consequence | Follow-up |
|---|---|---|
| The link-reach check measured radial distance and ignored the lateral offset of outer dies. | One nominally feasible layout exceeded the 25 mm channel reach [model, review reproducer]. | Drop out-of-reach slots, then re-score the finished population. |
| Both ends of the link used the logic-process PHY area. | The DRAM-process digital logic penalty never affected die area or cost [model, `search/device.py`, `e08e069`]. | Apply the envelope's typical penalty to the assumed digital share and report sensitivity to that share. |
| Commodity capacity and pin rate could be chosen independently. | Large packages inherited rates seen on smaller parts [model, `search/evaluator.py`, `e08e069`]. | Enforce rate and capacity combinations on both memory tiers. |
| Package yield and price were independent of die count and substrate area. | A package containing dozens of dies was priced too favourably [estimate, `docs/lit/G_custom_dram_die_novelty.md` and the review]. | Compound per-die attach yield and show substrate price separately as a sensitivity. |
| The organic-package link used the standard's maximum density with a DRAM-process PHY. | The density and power pairing lacks a demonstrated DRAM-process implementation. | Keep the standard's maximum as a ceiling and test the measured-density case. |
| High-density DRAM received a price credit against the D1b reference. | The price omitted any wafer premium for the denser process [estimate, `data/tech_envelope.yaml`]. | Floor the density adjustment at the reference price. |

The reviewer also checked the existing total die-edge bound, the reservation for SerDes and the second memory,
package and chassis power, the held-out pricing scenarios, and the reasons the HBM, NAND and near-bank compute rules
cannot bind in the current design language. The analysis in `experiments/EXP14_search_s2_v41.md` distinguishes that
independent interim review from the final-leader checks performed in this session.
