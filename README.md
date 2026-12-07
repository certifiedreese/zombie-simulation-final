# Zombie Simulation – CPS 310 Final Project

**Author:** Reese Franklin (solo, Group #4)

An agent-based zombie simulation built in Python over the whole semester.
Its specialized concentration is **Tokyo Ghoul-inspired zombie alignments**:
not every zombie is an enemy. Some zombies protect humans, some ignore them
until hunger takes over, and some hunt them.

This repository holds the complete final version. Each earlier stage has its
own repository, linked in the Project History below.

## How to Run
1. Install Python 3 and pygame-ce: `pip install pygame-ce`
2. Play the game: `python main.py`
   - **R** = restart, **P** = change the share of protective zombies (0%, 10%, 25%, 50%)
3. Run the tests: `python test_alignments.py`
4. Run the experiments: `python experiments.py` (about 2 minutes)

To switch options, change one line in `main.py`:
- Storage: `store = SQLiteStore()` or `store = InMemoryStore()`
- Speed mode: `finder = ParallelFinder(workers=4)` or `finder = SerialFinder()`

## The Files
| File | Job | First added in |
|---|---|---|
| `main.py` | Opens the window, draws everything, handles keys | HW1 |
| `simulation.py` | The game rules: agents, alignments, hunger, fights | HW1 |
| `storage.py` | Saves the state (in memory or in a SQLite database) | Midterm #1 |
| `neighbors.py` | Grid, parallel neighbor-finding, and the event map step | HW2 / HW3 |
| `test_alignments.py` | Tests for the alignment rules | Final |
| `experiments.py` | Experiments for the concentration, saved to SQLite | Final |
| `results.md` | Final test and experiment results | Final |

## The Specialized Concentration: Zombie Alignments

### Motivation
Most zombie games treat every zombie the same: every zombie is an enemy.
Inspired by Tokyo Ghoul, where not every monster is evil and hunger can
change someone, I wanted to study what happens when zombies are different
from each other.

**Main question:** How does the mix of zombie types change whether humans survive?

### The rules
| Color | Agent | Behavior |
|---|---|---|
| Blue | Human | Walks in a straight line at its own speed and bounces off walls |
| Red | Hostile zombie | Chases the nearest human it can see (100 px) and bites |
| Yellow | Neutral zombie | Wanders and ignores humans, but hunger goes up every frame. At 100 it turns hostile. |
| Green | Protective zombie | Hunts any hostile zombie it can see. If none, it stays next to the nearest human to guard them. |

- **The Tokyo Ghoul twist:** a bitten human turns into a **neutral** zombie,
  not a hostile one. It only turns hostile when hunger takes over.
- **Bite:** a hostile zombie touching a human fights them. 40% the human
  wins and the zombie is destroyed; 60% the human becomes a neutral zombie.
- **Guard fight:** a protective zombie touching a hostile zombie fights it.
  50/50, and the loser is destroyed.
- **Starting mix (default):** 300 humans and 50 zombies: 25% protective,
  25% neutral, 50% hostile.
- **The game ends when:** all humans are gone ("Zombies took over!"), no
  hostile or neutral zombies are left ("Humans survived!"), or 45 seconds
  pass ("Rescue arrived!").

### How it works each frame
1. **Load** all agents from storage.
2. **Humans move.**
3. **Hunger:** every neutral zombie gets hungrier; at the limit it turns hostile.
4. **Neighbor-finding** (serial or parallel): hostile zombies find the nearest
   human, and protective zombies find the nearest hostile zombie or human.
5. **Events** (map-reduce from HW3):
   - **Guard fights first:** protective vs hostile. Each zombie is in at most
     one fight.
   - **Then bites:** only hostile zombies that didn't just fight can bite.
     Each human can be bitten at most once.
6. **Save** everything back to storage.

### Development process
1. **HW3 proposal:** chose the topic and planned the experiments.
2. **Data:** added `alignment` and `hunger` to every zombie, and as new
   columns in the SQLite table, so the storage design from Midterm #1 still works.
3. **Behavior:** added hunger, guarding, and the guard-fight event. The
   existing parallel finder already works for any two groups of agents, so
   `neighbors.py` didn't need to change.
4. **Tests:** 8 tests check every new rule, plus serial vs parallel and
   memory vs database.
5. **Tuning:** at 30 zombies, humans survived almost every run, so the results
   showed little difference. I raised it to 50 zombies so the outcome can go
   either way.
6. **Experiments:** two experiments, 10 runs per setting, saved to SQLite.

### Results (full tables in `results.md`)
| Protective share | Humans survived | Avg humans left |
|---|---|---|
| 0% | 6/10 | 10.9 |
| 10% | 8/10 | 25.5 |
| 25% | 9/10 | 67.3 |
| 50% | 10/10 | 190.3 |

| Hunger speed | Humans survived | Avg humans left |
|---|---|---|
| slow | 10/10 | 180.1 |
| medium | 9/10 | 67.3 |
| fast | 0/10 | 0.0 |

**What I learned:** more protective zombies means more survivors, but hunger
speed matters even more. With fast hunger, neutral zombies turn hostile faster
than protective zombies can stop them, and the humans lost every run.

## Project History
| Stage | What I built | Key result | Repository |
|---|---|---|---|
| HW1 | First prototype: humans wander, zombies chase, infection, fights (40%), win screen, 45-second time limit | Fixed a stalemate bug (diagonal humans were too fast); test runs went 3-2, so either side can win | [zombie-simulation](https://github.com/certifiedreese/zombie-simulation) |
| Midterm #1 | Separated the rules from the storage: a `StateStore` interface with in-memory and SQLite options | Switching storage is a one-line change | [zombie-simulation-midterm](https://github.com/certifiedreese/zombie-simulation-midterm) |
| HW2 | Scaled to 1,000-10,000 agents; spatial grid; parallel neighbor-finding and event detection (4 processes) | Grid: about 17 to 40 FPS. Parallel at 5,000 humans: 169.9 to 80.3 ms per frame, same results | [zombie-simulation-hw2](https://github.com/certifiedreese/zombie-simulation-hw2) |
| HW3 | Map-reduce event processing with repeatable dice rolls; splitting the map into slices; proposal | Splitting the map made 8 cores 3.6x faster than version 1; 1 to 8 cores always gave the same results | [zombie-simulation-hw3](https://github.com/certifiedreese/zombie-simulation-hw3) |
| Midterm #2 | AI development pipeline controlled by an ontology (rulebook), with an automatic checker and fix loop | Same AI model: naive prompt 3/17, pipeline prompt 25/25 | [zombie-simulation-midterm2](https://github.com/certifiedreese/zombie-simulation-midterm2) |
| Final | Tokyo Ghoul alignments on top of all of the above | See results above | this repository |

## Technical Details

### Storage (Midterm #1)
`StateStore` is an abstract class (Python `abc`) that lists the rules every
storage option must follow: `add_agent`, `update_agent`, `remove_agent`,
`get_agents`, `set_value`, `get_value`, `clear`, `save`. The simulation only
calls these methods, so it never knows where the state lives.
- `InMemoryStore` keeps everything in Python dictionaries.
- `SQLiteStore` keeps every agent as a row in an `agents` table
  (`id, kind, x, y, dx, dy, speed, alignment, hunger`) and runtime values
  in a `runtime` table. It uses `INSERT`, `UPDATE`, `DELETE`, and `SELECT`
  with `?` placeholders, and commits once per frame.

### Spatial grid (HW2)
The map is split into 50x50 pixel squares. An agent only checks the squares
near it instead of every agent on the map.

### Parallelism (HW2, HW3)
- **Processes, not threads:** Python's GIL lets only one thread run Python
  code at a time, so separate processes are used.
- **A worker pool** is created once and reused every frame.
- **Spatial partitioning:** the map is cut into vertical slices, one per
  core. Each core gets only its slice plus a thin border (halo).
- **Map-reduce events:** cores *propose* fights at the same time (map), one
  core settles conflicts so every agent is in at most one fight (reduce),
  then the results are applied. This prevents race conditions.
- **Repeatable dice:** each fight's roll comes from a formula using the seed,
  frame, and the two agents' ids, so 1 core and 8 cores give identical results.

### Testing
- `test_alignments.py`: 8 tests (see `results.md`).
- Earlier stages have their own tests and benchmarks in their repositories.

## Limitations and Future Work
- In Experiment 1, more protective zombies also means fewer hostile zombies
  at the start, so part of the effect comes from fewer enemies.
- 10 runs per setting is a small sample.
- Future work: test above 50% protective, test larger maps (5,000-10,000
  humans), let neutral zombies calm down after "feeding," and run the final
  rules through the Midterm #2 ontology pipeline.

## How This Was Built
I built this project step by step with an AI assistant (Claude) as a tutor.
I ran, tested, debugged, and measured every stage myself, and all results
in this repository come from my own runs.
