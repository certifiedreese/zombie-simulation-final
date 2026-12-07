# Final Results – Tokyo Ghoul Zombie Alignments

## Tests (`python test_alignments.py`)
Ran 8 tests: all passed (OK).
1. A neutral zombie turns hostile when its hunger reaches the limit.
2. A neutral zombie ignores a human standing right next to it.
3. A protective zombie never bites a human.
4. A guard fight (protective vs hostile) removes exactly one zombie.
5. A bitten human turns into a NEUTRAL zombie (not hostile).
6. No agent is ever duplicated, and the total never goes up.
7. Serial (1 core) and parallel (2 cores) give exactly the same results.
8. In-memory storage and the SQLite database give exactly the same results.

## Experiments (`python experiments.py`)
Start: 300 humans, 50 zombies, on an 800x600 map, 45-second time limit.
Each setting ran 10 times (seeds 0-9). Every run is saved as a row in
`experiments.db`, and the tables below come from SQL queries on it.
"Humans survived" means at least one human was alive at the end.

### Experiment 1: share of protective zombies (neutral 25%, medium hunger)
| Setting | Humans survived (runs) | Avg humans left | Fewest | Most | Avg neutrals turned hostile |
|---|---|---|---|---|---|
| 0% | 6/10 | 10.9 | 0 | 61 | 189.1 |
| 10% | 8/10 | 25.5 | 0 | 68 | 172.0 |
| 25% | 9/10 | 67.3 | 0 | 170 | 137.7 |
| 50% | 10/10 | 190.3 | 137 | 237 | 74.5 |

### Experiment 2: hunger speed of neutral zombies (protective 25%, neutral 25%)
| Setting | Humans survived (runs) | Avg humans left | Fewest | Most | Avg neutrals turned hostile |
|---|---|---|---|---|---|
| slow (0.05/frame) | 10/10 | 180.1 | 126 | 208 | 53.5 |
| medium (0.10/frame) | 9/10 | 67.3 | 0 | 170 | 137.7 |
| fast (0.25/frame) | 0/10 | 0.0 | 0 | 0 | 271.0 |

## Summary
- **More protective zombies, more survivors.** Going from 0% to 50% protective
  raised the average humans left from 10.9 to 190.3, and humans survived
  every run at 50%.
- **Hunger speed matters even more.** With slow hunger, humans survived all
  10 runs; with fast hunger, they survived none. Fast hunger turns neutral
  zombies hostile before protective zombies can stop them.
- **Hunger drives the outbreak.** "Neutrals turned hostile" counts every
  neutral zombie (including bitten humans) that hunger turned hostile. It
  falls as protective zombies rise (189 to 75) and rises with faster hunger
  (54 to 271), matching the survival results.
- **Results vary a lot between runs** at low protective shares (0 to 61
  humans left at 0%), which is why each setting was run 10 times.

## Compared with my predictions (from PROPOSAL in HW3)
- "More protective zombies will lead to more humans surviving, but only up to
  a point." Confirmed for the first part. I didn't test above 50%, so I can't
  confirm the "up to a point" part.
- "Faster hunger will make humans survive less often." Confirmed, strongly
  (10/10 survived at slow, 0/10 at fast).
- The size experiment (5,000 and 10,000 humans) from the proposal was not run
  for the final; it is listed under future work.

## Limitations
- In Experiment 1, the neutral share stays at 25%, so more protective zombies
  also means fewer hostile zombies at the start. Part of the effect comes from
  fewer starting enemies, not only from guarding.
- 10 runs per setting is a small sample.
- All settings use one map size and one starting population.
