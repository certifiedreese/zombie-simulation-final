# ============================================================
# test_alignments.py - Tests for the zombie alignments
#
# Run with:  python test_alignments.py
# Each test sets up a small situation and checks the rule works.
# ============================================================

import random
import unittest
import simulation
from simulation import Simulation, Human, Zombie, HUNGER_LIMIT
from storage import InMemoryStore, SQLiteStore
from neighbors import SerialFinder, ParallelFinder


def setup(humans, zombies):
    """Make a world with exactly these agents.
    humans: list of (x, y). zombies: list of (x, y, alignment, hunger)."""
    sim = Simulation(InMemoryStore(), SerialFinder())
    store = sim.store
    store.clear()
    store.set_value("frames", 0)
    store.set_value("seed", 1)
    for (x, y) in humans:
        store.add_agent(Human(x, y, 0, 0).to_dict())          # humans stand still
    for (x, y, alignment, hunger) in zombies:
        store.add_agent(Zombie(x, y, alignment, hunger).to_dict())
    return sim


class TestAlignments(unittest.TestCase):

    def test_neutral_turns_hostile_when_hungry(self):
        sim = setup([(700, 500)], [(100, 100, "neutral", HUNGER_LIMIT - 0.01)])
        sim.step()
        self.assertEqual(sim.get_zombies()[0].alignment, "hostile")

    def test_neutral_ignores_humans(self):
        # A neutral zombie right next to a human does not bite
        sim = setup([(105, 100)], [(100, 100, "neutral", 0)])
        sim.step()
        self.assertEqual(sim.counts()["human"], 1)

    def test_protective_never_bites(self):
        sim = setup([(105, 100)], [(100, 100, "protective", 0)])
        for _ in range(10):
            sim.step()
        self.assertEqual(sim.counts()["human"], 1)
        self.assertEqual(len(sim.get_zombies()), 1)

    def test_guard_fight_removes_exactly_one(self):
        # Protective touches hostile: exactly one of them is destroyed
        sim = setup([(700, 500)], [(100, 100, "protective", 0),
                                   (105, 100, "hostile", 0)])
        sim.step()
        self.assertEqual(len(sim.get_zombies()), 1)
        self.assertEqual(sim.counts()["human"], 1)

    def test_bitten_human_turns_neutral(self):
        old = simulation.FIGHT_CHANCE
        simulation.FIGHT_CHANCE = 0.0  # force the zombie to win
        try:
            sim = setup([(105, 100), (700, 500)], [(100, 100, "hostile", 0)])
            sim.step()
            c = sim.counts()
            self.assertEqual(c["human"], 1)
            self.assertEqual(c["neutral"], 1)
            self.assertEqual(c["hostile"], 1)
        finally:
            simulation.FIGHT_CHANCE = old

    def test_no_agent_duplicated(self):
        random.seed(3)
        sim = Simulation(InMemoryStore(), SerialFinder())
        sim.new_game()
        total = len(sim.get_humans()) + len(sim.get_zombies())
        for _ in range(60):
            sim.step()
            ids = [h.id for h in sim.get_humans()] + [z.id for z in sim.get_zombies()]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertLessEqual(len(ids), total)

    def test_serial_and_parallel_match(self):
        results = []
        for finder in [SerialFinder(), ParallelFinder(workers=2)]:
            random.seed(7)
            sim = Simulation(InMemoryStore(), finder)
            sim.new_game()
            for _ in range(60):
                sim.step()
            results.append((sorted((h.x, h.y) for h in sim.get_humans()),
                            sorted((z.x, z.y, z.alignment) for z in sim.get_zombies())))
            finder.close()
        self.assertEqual(results[0], results[1])

    def test_memory_and_database_match(self):
        results = []
        for store in [InMemoryStore(), SQLiteStore("test_state.db")]:
            random.seed(11)
            sim = Simulation(store, SerialFinder())
            sim.new_game()
            for _ in range(30):
                sim.step()
            results.append(sim.counts())
        self.assertEqual(results[0], results[1])


if __name__ == "__main__":
    unittest.main()
