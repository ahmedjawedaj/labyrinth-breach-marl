# Labyrinth Breach supplementary data

The 90 runs in this supplement contain 9,002 completed games. Each run uses a frozen Sentinel and Runner checkpoint pair. The two scripted matchups contribute a further 302 games in aggregate, outside the 9,002.

## Reproduce the results

From the directory containing the manuscript, with Python, pandas, NumPy, SciPy and Matplotlib installed, run

```sh
python evidence/analysis.py
python evidence/extended.py
python evidence/figures.py
python evidence/panels.py
latexmk -pdf labyrinth_breach_journal.tex
```

The two analysis scripts write five derived CSV files. The plotting scripts regenerate eight PDF figures alongside the TeX file. Two diagrams are drawn in LaTeX. Six earlier plots are preserved in the repository as historical figures in Appendix B. The final command requires IEEEtran and the packages listed in the manuscript. The supplied figures are sufficient to compile the manuscript without Python.

## Inputs

- `training.csv.gz` contains 28,320 training measurements by stage, seed, role, tag and step.
- `first_capture.csv` gives the earliest capture time in seconds and the number of capture events for episodes with at least one tag. Join on the episode key below.

- `episodes.csv` has one row per completed episode. The unique key is arm, seed, layout and episode_id. The three outcomes are full capture, an exit by a live Runner, and survival to timeout. Time is in simulation seconds. A shift is a controller update, even if the net configuration did not change. Event counts come from the coordination rows of the reward audit. The columns ending in _rows and _slow count active observations and the subset with horizontal speed below 0.1, by team.
- `runs.csv` maps each cell to a Unity run, rule snapshot filename, evaluation seed, movement and assistance settings and SHA-256 digests of both evaluated checkpoint.pt files. The legacy slow field is the all-agent low-speed fraction from the recorded KPI JSON, including inactive records. The manuscript reports active rows separately by team.
- `scripted.csv` contains the 12 archived summary rows for geometric and random matchups. Use group unseen and average the five cell means for each controller. Raw scripted trajectories are not included.
- `layouts.csv` contains 13 by 13 row-major template grids exported from MazeGenerator.cs. # denotes a fixed wall, D a movable wall and . an open cell. S, R and E mark template positions for pursuers, evaders and exits. These positions may be reassigned at reset. All five generated layout signatures agree with the Unity build records in docs/topology_validation.md.

## Design and derived files

D means shifting walls with assistance off. A means shifting walls with assistance on. S means fixed walls with assistance on. The assisted coefficient is 0.15. The familiar layout is labelled train even though the episode table contains only evaluation games. Its configured topology seed is 84. The layout is hand-designed. All other layout labels are procedural seeds.

- `cells.csv` contains percentages within each cell, times in seconds and episode counts. The full_time average includes only episodes ending in full capture. cap30 and after30 split total duration into the first 30 seconds and the remaining time. An episode ending before 30 seconds contributes zero to after30.
- `contrasts.csv` gives differences for each policy seed, the average difference and approximate 95% intervals using four degrees of freedom. Transfer is held out minus familiar under D. Assistance is A minus D. The wall comparison is A minus S. Each average over held-out mazes weights the five layouts equally. The intervals apply to these layouts and are unadjusted for multiple comparisons. The shift indicator is a design diagnostic.
- `wall_by_layout.csv` averages A minus S over seeds separately for each maze. These rows reuse the same episodes as the seed contrasts.

- `training_end.csv` summarizes the final 100,000 steps of each stage by role.
- `sensitivity.csv` reports time before and after the first capture, timeout subtypes, duration beyond nine time thresholds and the range of estimates after omitting one seed or one maze.

## Rebuild inputs from a complete local research archive

The optional command `python paper/evidence/analysis.py --extract` from the repository root requires PyYAML, all original run folders, aggregate manifests, metadata, rule snapshots, KPI summaries and episode, reward and agent logs. It overwrites episodes.csv and runs.csv. Then run `python paper/evidence/extended.py --extract` to rebuild the training and first-capture inputs from `results/official_summary/training_curves/official_training_curves_raw.csv` and the replay logs. Neither script trains or evaluates policies. The portable supplement works without the full archive. The original scripted summary is results/lightweight_baselines/aggregate/baseline_eval_summary.csv.

The three extraction roots below correspond to D, A and S in that order.

- results/publication_eval_official
- results/ablations/action_assist_on
- results/ablations/dynamic_wall_off

Older reports pairing D with S combine assistance and wall changes and should not be used for the wall comparison.
