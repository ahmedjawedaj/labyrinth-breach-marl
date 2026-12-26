"""Reproduce the article from the supplied episodes and run metadata.

python analysis.py --extract rebuilds both inputs from the local Unity logs.
python analysis.py uses the portable inputs. Requires pandas and scipy.
"""
from pathlib import Path
import json
import sys

import pandas as pd
from scipy.stats import t

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "results"
ARMS = {"D": "publication_eval_official", "A": "ablations/action_assist_on",
        "S": "ablations/dynamic_wall_off"}
KEY = ["arm", "seed", "layout"]
OUTCOMES = {"SentinelWinAllRunnersCaptured": "capture",
            "RunnerWinExitReached": "exit", "RunnerWinTimeout": "timeout"}


def extract():
    import yaml
    episodes, runs = [], []
    for arm, folder in ARMS.items():
        base = ROOT / folder
        matrix = pd.read_csv(base / "aggregate/publication_eval_summary.csv")
        for r in matrix.itertuples():
            run = base / f"policy_seed_{r.policy_seed}" / r.run_id
            meta = run / "metadata"
            m = json.loads((meta / "evaluation_metadata.json").read_text())
            df = pd.read_csv(run / "logs/episode_log.csv")
            audit = pd.read_csv(run / "logs/reward_audit.csv")
            events = audit[audit.category == "coordination"].pivot(
                index="episode_id", columns="event_name", values="total")
            df = df.join(events, rsuffix="_audit", on="episode_id", validate="one_to_one")
            rule, = df.rule_config_path.unique()
            rule = Path(rule).name
            config = yaml.safe_load((meta / "config_snapshots/configs/env_configs" / rule).read_text())
            layout, = df.maze_layout_id.unique()
            top, = df.maze_topology_seed.unique()
            ident = dict(arm=arm, seed=r.policy_seed, layout=layout.replace("procedural_seed_", "").replace("training_layout_v1","train"))
            kpi = json.loads((run / "kpi/eval_kpi_summary.json").read_text())
            # Retain counts so the inactivity sensitivity analysis can be reproduced.
            steps = pd.read_csv(run / "logs/agent_step_log.csv",
                                usecols=["episode_id","vel_x","vel_z","alive","team"])
            live = steps[steps.alive & steps.episode_id.isin(df.episode_id)].copy()
            live["slow"] = live.vel_x**2 + live.vel_z**2 < .1**2
            for role in ["Sentinel","Runner"]:
                group = live.loc[live.team==role].groupby("episode_id").slow
                df[role+"_rows"] = df.episode_id.map(group.size())
                df[role+"_slow"] = df.episode_id.map(group.sum())
            runs.append(dict(**ident, run=r.run_id, topology_seed=top, rule=rule,
                             assist=config["action_assist"]["sentinel_pursuit_strength"],
                             moving=config["dynamic_walls"]["enabled"],
                             deterministic=m["deterministic"], evaluation_seed=m["seed"],
                             slow=kpi["wall_collision_recovery_time_proxy"]["value"],
                             **{c["label"]: c["sha256"] for c in m["checkpoints"]}))
            episodes.append(df[["episode_id","duration_seconds","wall_shift_count","capture_count",
                                "Sentinel_rows","Sentinel_slow","Runner_rows","Runner_slow",
                                "pincer_event_count","exit_denial_event_count","corridor_block_event_count"]]
                            .assign(**ident, outcome=df.outcome.map(OUTCOMES)))
    pd.concat(episodes).to_csv(HERE / "episodes.csv", index=False)
    pd.DataFrame(runs).to_csv(HERE / "runs.csv", index=False)


def summarize():
    df = pd.read_csv(HERE / "episodes.csv")
    runs = pd.read_csv(HERE / "runs.csv")
    df = df.join(pd.get_dummies(df.outcome, dtype=int))
    df["shift"] = df.wall_shift_count.gt(0)
    df["full_time"] = df.duration_seconds.where(df.capture.eq(1))
    for name in ("pincer","exit_denial","corridor_block"):
        df[name] = df[name + "_event_count"].gt(0)
    df["cap30"] = df.duration_seconds.clip(upper=30)
    df["after30"] = df.duration_seconds - df.cap30
    rates = ["capture","exit","timeout","shift","pincer","exit_denial","corridor_block","slow"]
    metrics = rates + ["duration_seconds","full_time","cap30","after30"]
    cells = df.groupby(KEY)[[m for m in metrics if m!="slow"]].mean()
    cells["slow"] = runs.set_index(KEY).slow
    cells["n"] = df.groupby(KEY).size()
    cells[rates] *= 100
    for role in ["Sentinel","Runner"]:
        g = df.groupby(KEY)
        cells[role+"_slow"] = 100*g[role+"_slow"].sum()/g[role+"_rows"].sum()
        metrics.append(role+"_slow")
    cells.to_csv(HERE / "cells.csv")
    seen = cells.xs("train", level="layout")
    held = cells.drop("train",level="layout").groupby(level=["arm","seed"]).mean()
    print("Rates in percent. Durations in seconds.")
    print(pd.concat({"train":seen,"held":held}).groupby(level=[0,1])[metrics].mean().round(4).to_string())
    print(cells.loc["D"].capture.unstack().round(2))
    contrasts = {"transfer":held.loc["D"]-seen.loc["D"],
                 "assistance":held.loc["A"]-held.loc["D"],
                 "wall_schedule":held.loc["A"]-held.loc["S"]}
    rows = []
    for name, diffs in contrasts.items():
        for metric in metrics:
            d = diffs[metric]
            width = t.ppf(.975,len(d)-1)*d.sem()
            rows.append(dict(contrast=name, metric=metric, estimate=d.mean(),
                             low=d.mean()-width, high=d.mean()+width, **d.rename(index=str).to_dict()))
    estimates = pd.DataFrame(rows)
    estimates.to_csv(HERE / "contrasts.csv", index=False)
    print(estimates.round(3).to_string(index=False))
    print(df.groupby(["arm",df.layout.eq("train"),"outcome"]).size().unstack())
    print(runs.groupby(["arm","assist","moving","deterministic"]).size())
    print(runs.groupby("seed")[["Sentinel","Runner"]].nunique())
    by_layout = cells.groupby(level=["arm","layout"])[metrics].mean()
    (by_layout.loc["A"]-by_layout.loc["S"]).to_csv(HERE/"wall_by_layout.csv")
    games = df[df.layout!="train"]
    print("Held-out median duration (s)", games.groupby("arm").duration_seconds.median())
    print("Held-out games beyond 60 s", games[games.duration_seconds>60].groupby("arm").size())
    print("Held-out games with shift", games.groupby("arm")["shift"].sum())
    controls = pd.read_csv(HERE/"scripted.csv")
    scripted = controls[controls.group=="unseen"].groupby("baseline_policy")
    print(scripted.episodes.sum())
    print(scripted[["sentinel_win_rate","escape_rate","mean_time_to_full_capture_seconds"]].mean())
    print("Missing input values",df.isna().drop(columns="full_time").sum().sum())


if __name__ == "__main__":
    if "--extract" in sys.argv:
        extract()
    summarize()
