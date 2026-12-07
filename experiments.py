# ============================================================
# experiments.py - Experiments for the specialized concentration
#
# Run with:  python experiments.py
# Runs the simulation with no window, 10 times per setting (seeds
# 0 to 9), and answers two questions:
#   1) How does the share of PROTECTIVE zombies change survival?
#   2) How does the HUNGER speed of neutral zombies change survival?
# Every run is saved as a row in a SQLite database (experiments.db),
# and the summary tables are printed for results.md.
# ============================================================

import random
import sqlite3
import simulation
from simulation import Simulation
from storage import InMemoryStore
from neighbors import SerialFinder

SEEDS = range(10)
PROTECTIVE_SHARES = [0.0, 0.10, 0.25, 0.50]
HUNGER_RATES = {"slow": 0.05, "medium": 0.10, "fast": 0.25}
DEFAULT_SHARE = simulation.PROTECTIVE_SHARE
DEFAULT_HUNGER = simulation.HUNGER_RATE


def run_once(share, hunger, seed):
    """One full game with no window. Returns what happened."""
    simulation.PROTECTIVE_SHARE = share
    simulation.HUNGER_RATE = hunger
    random.seed(seed)
    sim = Simulation(InMemoryStore(), SerialFinder())
    sim.new_game()
    while sim.result() is None:
        sim.step()
    c = sim.counts()
    return {"humans_left": c["human"],
            "survived": 1 if c["human"] > 0 else 0,
            "seconds": sim.seconds(),
            "turned_hostile": sim.store.get_value("turned_hostile", 0)}


def main():
    db = sqlite3.connect("experiments.db")
    db.execute("DROP TABLE IF EXISTS runs")
    db.execute("""CREATE TABLE runs (
        experiment TEXT, setting TEXT, seed INTEGER,
        humans_left INTEGER, survived INTEGER,
        seconds INTEGER, turned_hostile INTEGER)""")

    def run_setting(experiment, setting, share, hunger):
        for seed in SEEDS:
            r = run_once(share, hunger, seed)
            db.execute("INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (experiment, setting, seed, r["humans_left"],
                        r["survived"], r["seconds"], r["turned_hostile"]))
        db.commit()
        print(f"done: {experiment} = {setting}")

    for share in PROTECTIVE_SHARES:
        run_setting("protective", f"{int(share * 100)}%", share, DEFAULT_HUNGER)
    for name, rate in HUNGER_RATES.items():
        run_setting("hunger", name, DEFAULT_SHARE, rate)

    # Summaries come straight from the database with SQL
    query = """
        SELECT setting,
               SUM(survived) || '/' || COUNT(*),
               ROUND(AVG(humans_left), 1),
               MIN(humans_left), MAX(humans_left),
               ROUND(AVG(turned_hostile), 1)
        FROM runs WHERE experiment = ?
        GROUP BY setting ORDER BY MIN(rowid)"""
    header = ("| Setting | Humans survived (runs) | Avg humans left | "
              "Fewest | Most | Avg neutrals turned hostile |\n|---|---|---|---|---|---|")
    titles = {"protective": "Experiment 1: share of protective zombies "
                            "(neutral 25%, medium hunger)",
              "hunger": "Experiment 2: hunger speed of neutral zombies "
                        "(protective 25%, neutral 25%)"}
    for experiment in ["protective", "hunger"]:
        print(f"\n### {titles[experiment]}")
        print(header)
        for row in db.execute(query, (experiment,)):
            print("| " + " | ".join(str(v) for v in row) + " |")
    print("\nStart: 300 humans, 50 zombies. 10 runs per setting (seeds 0-9).")
    db.close()


if __name__ == "__main__":
    main()
