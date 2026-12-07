# ============================================================
# simulation.py - Simulation logic layer
#
# FINAL VERSION: Tokyo Ghoul-inspired zombie alignments.
# Not every zombie is an enemy. Each zombie has an ALIGNMENT:
#   hostile    - chases and bites humans
#   neutral    - wanders and ignores humans, but gets hungrier every
#                frame; when hunger reaches HUNGER_LIMIT it turns hostile
#   protective - guards humans and fights hostile zombies
# A human who gets bitten turns into a NEUTRAL zombie (not evil yet).
#
# State is read and written ONLY through a StateStore (Midterm #1),
# and the heavy work goes through a finder, serial or parallel
# (HW2 and HW3).
# ============================================================

import random
import math

# ---------- SETTINGS ----------
WIDTH, HEIGHT = 800, 600
NUM_HUMANS = 300
NUM_ZOMBIES = 50
PROTECTIVE_SHARE = 0.25  # share of starting zombies that are protective
NEUTRAL_SHARE = 0.25     # share of starting zombies that are neutral (the rest are hostile)
HUNGER_RATE = 0.1        # how much a neutral zombie's hunger goes up each frame
HUNGER_LIMIT = 100       # a neutral zombie turns hostile at this hunger
FIGHT_CHANCE = 0.4       # chance a human beats a hostile zombie
GUARD_WIN_CHANCE = 0.5   # chance a protective zombie beats a hostile zombie
GUARD_DISTANCE = 30      # a protective zombie stays this close to the human it guards
TIME_LIMIT = 45          # seconds until rescue arrives
FPS = 60
CELL_SIZE = 50           # size of each grid square, in pixels
VISION_RADIUS = 100      # how far a zombie can see
TOUCH_DISTANCE = 13      # human radius 6 + zombie radius 7


# ---------- EVENT PROCESSING: REDUCE STEP (from HW3) ----------
def resolve_conflicts(candidates):
    """REDUCE step (one core).
    candidates[i] is attacker i's proposed fight:
        (target_index, distance, roll, attacker_id), or None.
    If several attackers want the same target, the closest wins
    (a tie goes to the lowest id).
    Returns a list of (attacker_index, target_index, roll) where every
    attacker and every target appears AT MOST ONCE."""
    winners = {}
    for ai, cand in enumerate(candidates):
        if cand is None:
            continue
        ti, dist, roll, aid = cand
        key = (dist, aid)
        if ti not in winners or key < winners[ti][0]:
            winners[ti] = (key, ai, roll)
    return [(ai, ti, roll) for ti, (key, ai, roll) in sorted(winners.items())]


# ---------- HUMAN AGENT ----------
class Human:
    def __init__(self, x, y, dx, dy):
        self.id = None
        self.x, self.y = x, y
        self.dx, self.dy = dx, dy

    @classmethod
    def random(cls):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(0.5, 1.4)
        return cls(random.uniform(0, WIDTH), random.uniform(0, HEIGHT),
                   math.cos(angle) * speed, math.sin(angle) * speed)

    def to_dict(self):
        return {"id": self.id, "kind": "human", "x": self.x, "y": self.y,
                "dx": self.dx, "dy": self.dy, "speed": 0,
                "alignment": "none", "hunger": 0}

    @classmethod
    def from_dict(cls, data):
        h = cls(data["x"], data["y"], data["dx"], data["dy"])
        h.id = data["id"]
        return h

    def update(self):
        self.x += self.dx
        self.y += self.dy
        if self.x < 0 or self.x > WIDTH:
            self.dx = -self.dx
            self.x = min(max(self.x, 0), WIDTH)
        if self.y < 0 or self.y > HEIGHT:
            self.dy = -self.dy
            self.y = min(max(self.y, 0), HEIGHT)


# ---------- ZOMBIE AGENT ----------
class Zombie:
    def __init__(self, x, y, alignment, hunger=0.0):
        self.id = None
        self.x, self.y = x, y
        self.alignment = alignment   # "hostile", "neutral", or "protective"
        self.hunger = hunger
        self.speed = 1.5
        angle = random.uniform(0, 2 * math.pi)
        self.dx = math.cos(angle)    # wandering direction
        self.dy = math.sin(angle)

    def to_dict(self):
        return {"id": self.id, "kind": "zombie", "x": self.x, "y": self.y,
                "dx": self.dx, "dy": self.dy, "speed": self.speed,
                "alignment": self.alignment, "hunger": self.hunger}

    @classmethod
    def from_dict(cls, data):
        z = cls.__new__(cls)  # rebuild without rolling new random numbers
        z.id = data["id"]
        z.x, z.y = data["x"], data["y"]
        z.dx, z.dy = data["dx"], data["dy"]
        z.speed = data["speed"]
        z.alignment = data["alignment"]
        z.hunger = data["hunger"]
        return z

    def move_toward(self, target, stop_at=0):
        dx = target.x - self.x
        dy = target.y - self.y
        dist = math.hypot(dx, dy)
        if dist > stop_at:
            step = min(self.speed, dist - stop_at)
            self.x += dx / dist * step
            self.y += dy / dist * step

    def wander(self):
        self.x += self.dx
        self.y += self.dy
        if self.x < 0 or self.x > WIDTH:
            self.dx = -self.dx
            self.x = min(max(self.x, 0), WIDTH)
        if self.y < 0 or self.y > HEIGHT:
            self.dy = -self.dy
            self.y = min(max(self.y, 0), HEIGHT)


def starting_alignment(i, total):
    """Give the first zombies 'protective', the next 'neutral', the rest 'hostile'."""
    num_protective = round(total * PROTECTIVE_SHARE)
    num_neutral = round(total * NEUTRAL_SHARE)
    if i < num_protective:
        return "protective"
    if i < num_protective + num_neutral:
        return "neutral"
    return "hostile"


# ---------- THE SIMULATION ----------
class Simulation:
    def __init__(self, store, finder):
        # store:  ANY StateStore (in-memory, SQLite, ...)
        # finder: ANY finder (serial or parallel)
        self.store = store
        self.finder = finder

    def new_game(self):
        self.store.clear()
        self.store.set_value("width", WIDTH)
        self.store.set_value("height", HEIGHT)
        self.store.set_value("frames", 0)
        self.store.set_value("seed", random.randrange(1_000_000_000))
        self.store.set_value("turned_hostile", 0)  # neutrals that hunger turned hostile
        for _ in range(NUM_HUMANS):
            h = Human.random()
            h.id = self.store.add_agent(h.to_dict())
        for i in range(NUM_ZOMBIES):
            alignment = starting_alignment(i, NUM_ZOMBIES)
            hunger = random.uniform(0, HUNGER_LIMIT / 2) if alignment == "neutral" else 0
            z = Zombie(random.uniform(0, WIDTH), random.uniform(0, HEIGHT), alignment, hunger)
            z.id = self.store.add_agent(z.to_dict())
        self.store.save()

    def get_humans(self):
        return [Human.from_dict(d) for d in self.store.get_agents("human")]

    def get_zombies(self):
        return [Zombie.from_dict(d) for d in self.store.get_agents("zombie")]

    def counts(self):
        zombies = self.get_zombies()
        c = {"human": len(self.store.get_agents("human")),
             "hostile": 0, "neutral": 0, "protective": 0}
        for z in zombies:
            c[z.alignment] += 1
        return c

    def seconds(self):
        return self.store.get_value("frames", 0) // FPS

    def result(self):
        c = self.counts()
        if c["human"] == 0:
            return "Zombies took over!"
        if c["hostile"] == 0 and c["neutral"] == 0:
            return "Humans survived!"   # no threats left
        if self.seconds() >= TIME_LIMIT:
            return "Rescue arrived!"
        return None

    def step(self):
        if self.result() is not None:
            return  # game over: nothing changes

        # 1) LOAD the current state from storage
        humans = self.get_humans()
        zombies = self.get_zombies()
        frame = self.store.get_value("frames", 0) + 1
        self.store.set_value("frames", frame)
        seed = self.store.get_value("seed", 0)

        # 2) HUMANS move
        for h in humans:
            h.update()

        # 3) HUNGER: neutral zombies get hungrier; at the limit they turn hostile
        for z in zombies:
            if z.alignment == "neutral":
                z.hunger += HUNGER_RATE
                if z.hunger >= HUNGER_LIMIT:
                    z.alignment = "hostile"
                    self.store.set_value("turned_hostile",
                                         self.store.get_value("turned_hostile", 0) + 1)

        hostile = [z for z in zombies if z.alignment == "hostile"]
        protective = [z for z in zombies if z.alignment == "protective"]
        neutral = [z for z in zombies if z.alignment == "neutral"]

        # 4) NEIGHBOR-FINDING (serial or parallel)
        human_pos = [(h.x, h.y) for h in humans]
        hostile_pos = [(z.x, z.y) for z in hostile]
        protective_pos = [(z.x, z.y) for z in protective]

        # Hostile zombies chase the nearest human they can see
        for z, t in zip(hostile, self.finder.find(hostile_pos, human_pos)):
            if t >= 0:
                z.move_toward(humans[t])
            else:
                z.wander()

        # Protective zombies hunt the nearest hostile zombie they can see.
        # If none, they move next to the nearest human and guard them.
        enemy = self.finder.find(protective_pos, hostile_pos)
        guard = self.finder.find(protective_pos, human_pos)
        for z, e, g in zip(protective, enemy, guard):
            if e >= 0:
                z.move_toward(hostile[e])
            elif g >= 0:
                z.move_toward(humans[g], stop_at=GUARD_DISTANCE)
            else:
                z.wander()

        # Neutral zombies just wander
        for z in neutral:
            z.wander()

        # 5) EVENTS: map (serial or parallel) -> reduce -> apply
        # 5a) Guard fights: protective vs hostile. Each zombie is in at most one.
        protective_data = [(z.id, z.x, z.y) for z in protective]
        hostile_data = [(z.id, z.x, z.y) for z in hostile]
        guard_fights = resolve_conflicts(
            self.finder.find_events(protective_data, hostile_data, seed, frame))
        dead = set()   # ids of zombies destroyed this frame
        busy = set()   # hostile ids that already fought this frame
        for pi, hi, roll in guard_fights:
            busy.add(hostile[hi].id)
            if roll < GUARD_WIN_CHANCE:
                dead.add(hostile[hi].id)       # protective wins
            else:
                dead.add(protective[pi].id)    # hostile wins

        # 5b) Bites: hostile zombies that didn't just fight vs humans
        free = [z for z in hostile if z.id not in busy]
        free_data = [(z.id, z.x, z.y) for z in free]
        human_data = [(h.id, h.x, h.y) for h in humans]
        bites = resolve_conflicts(
            self.finder.find_events(free_data, human_data, seed, frame))
        bitten = set()  # ids of humans bitten this frame
        new_zombies = []
        for zi, hi, roll in bites:
            if roll < FIGHT_CHANCE:
                dead.add(free[zi].id)          # human wins
            else:
                h = humans[hi]                 # zombie wins
                bitten.add(h.id)
                new_zombies.append(Zombie(h.x, h.y, "neutral"))  # turns NEUTRAL

        # 6) SAVE the new state back to storage
        for h in humans:
            if h.id in bitten:
                self.store.remove_agent(h.id)
            else:
                self.store.update_agent(h.to_dict())
        for z in zombies:
            if z.id in dead:
                self.store.remove_agent(z.id)
            else:
                self.store.update_agent(z.to_dict())
        for z in new_zombies:
            z.id = self.store.add_agent(z.to_dict())
        self.store.save()
