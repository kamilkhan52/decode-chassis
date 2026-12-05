# Independent feasibility brief for the final custom-DRAM survivor

Review the final EXP14 candidate under evaluator `c3b1c4e`. The result is evidence about the
model's assumptions. Evaluate buildability independently and record any mechanism that
changes the feasibility ruling or the four-year comparison.

## Inputs

- Exact candidate program is in the checkpoint, identified by program ID and source hash
  in `results/EXP18/package_audit.json`. Read `results/EXP14/analysis.json` for the original
  search and `analysis_v42.json` for the corrected ranking.
- Reproduce `.venv-oe/bin/python -B tools/exp18_package_audit.py`. Read
  `search/device.py`, `search/evaluator.py`, `model/chassis.py` and the relevant envelope
  rows. Refer to `experiments/EXP18_final_package_audit.md` for public source locators.
- The earlier independent report reviewed an interim leader. The fixed-candidate audit
  was done by the primary research worker.

## Questions for the reviewer

1. Check whether 120 GB/s per die is plausible after control, refresh, framing and skew costs.
   Derive logic/DRAM PHY area and energy separately. Check the square logic-die assumption
   and verify the rectangular sensitivity. Under the same available fraction, a single
   26 × 33 mm exposure field still falls short [model and vendor spec, EXP18]. Check whether
   a substantially larger edge-use fraction is realistic with these PHYs and power rails.
2. Try to falsify the illustrative 48-die allocation. Account for channel reach from bump
   to bump, centreline crossing, escape underneath the inner dies, reference layers and
   network PHY reservation on the same edge. State which constraints you can bound from
   public data and which need board/package layout or PHY characterization. In particular,
   check whether clock/track/valid counts are wire counts and whether the 3-module arithmetic
   uses a reference configuration supported at both ends.
3. At the published 1.25 pJ/bit point, validate the unit boundary, utilization and any
   standby allowance before applying them. Audit power delivery, the large-substrate cost
   and attach yield. Identify the assumption most likely to remove the modeled value
   advantage over GDDR7 after design cost.
4. Check the lower-density sister proposal on exactly its own parameters. Assess which
   evidence would justify a discrete pack-and-escape rule, a DRAM-process restriction,
   or a new read-heavy asymmetric mode. Check the UCIe 4.0 protocol and earlier proposals
   before calling the interface novel.

Return a buildability classification for each candidate with public citations, blockers,
and any evaluator corrections you can specify quantitatively. Apply an evaluator change
only after the existing rankings are preserved.
