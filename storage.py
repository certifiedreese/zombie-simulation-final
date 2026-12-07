# ============================================================
# storage.py - State storage layer (from Midterm #1)
#
# StateStore is the INTERFACE: the list of rules every storage
# option must follow. The simulation only talks to these methods,
# so it never knows HOW or WHERE the state is actually stored.
#
# Final version: every agent also has an "alignment" (hostile,
# neutral, protective, or none for humans) and a "hunger" number.
# ============================================================

from abc import ABC, abstractmethod
import sqlite3


class StateStore(ABC):
    """Rules every storage option must follow."""

    # Agents are stored as plain dictionaries, for example:
    # {"id": 1, "kind": "zombie", "x": 100, "y": 200, "dx": 1.0, "dy": -0.5,
    #  "speed": 1.5, "alignment": "neutral", "hunger": 40.0}

    @abstractmethod
    def add_agent(self, data):
        """Store a new agent and return its new id."""

    @abstractmethod
    def update_agent(self, data):
        """Save an agent's changed data (like a new position)."""

    @abstractmethod
    def remove_agent(self, agent_id):
        """Delete an agent."""

    @abstractmethod
    def get_agents(self, kind):
        """Return a list of all agents of one kind ("human" or "zombie")."""

    @abstractmethod
    def set_value(self, key, value):
        """Save a named value (environment or runtime, like "frames")."""

    @abstractmethod
    def get_value(self, key, default=None):
        """Read a named value, or return default if it isn't saved yet."""

    @abstractmethod
    def clear(self):
        """Delete everything, for starting a new game."""

    @abstractmethod
    def save(self):
        """Make all changes since the last save permanent."""


# ============================================================
# Storage option 1: IN-MEMORY (Python dictionaries in RAM)
# ============================================================
class InMemoryStore(StateStore):

    def __init__(self):
        self.agents = {}   # agent id -> agent dictionary
        self.values = {}   # name -> value
        self.next_id = 1

    def add_agent(self, data):
        agent_id = self.next_id
        self.next_id += 1
        data = dict(data)
        data["id"] = agent_id
        self.agents[agent_id] = data
        return agent_id

    def update_agent(self, data):
        self.agents[data["id"]] = dict(data)

    def remove_agent(self, agent_id):
        self.agents.pop(agent_id, None)

    def get_agents(self, kind):
        return [dict(a) for a in self.agents.values() if a["kind"] == kind]

    def set_value(self, key, value):
        self.values[key] = value

    def get_value(self, key, default=None):
        return self.values.get(key, default)

    def clear(self):
        self.agents.clear()
        self.values.clear()
        self.next_id = 1

    def save(self):
        pass  # RAM is already "saved"


# ============================================================
# Storage option 2: SQLITE DATABASE (SQL tables in a file)
# ============================================================
COLUMNS = ["id", "kind", "x", "y", "dx", "dy", "speed", "alignment", "hunger"]


class SQLiteStore(StateStore):

    def __init__(self, filename="zombie_state.db"):
        self.conn = sqlite3.connect(filename)
        self.conn.execute("PRAGMA synchronous = OFF")
        # Start fresh, so an old table from an earlier version can't break it
        self.conn.execute("DROP TABLE IF EXISTS agents")
        self.conn.execute("""
            CREATE TABLE agents (
                id        INTEGER PRIMARY KEY,
                kind      TEXT,
                x         REAL,
                y         REAL,
                dx        REAL,
                dy        REAL,
                speed     REAL,
                alignment TEXT,
                hunger    REAL
            )""")
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS runtime (
                key   TEXT PRIMARY KEY,
                value NUMERIC
            )""")
        self.conn.commit()

    def add_agent(self, data):
        cur = self.conn.execute(
            "INSERT INTO agents (kind, x, y, dx, dy, speed, alignment, hunger) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (data["kind"], data["x"], data["y"], data["dx"], data["dy"],
             data["speed"], data["alignment"], data["hunger"]))
        return cur.lastrowid

    def update_agent(self, data):
        self.conn.execute(
            "UPDATE agents SET x = ?, y = ?, dx = ?, dy = ?, speed = ?, "
            "alignment = ?, hunger = ? WHERE id = ?",
            (data["x"], data["y"], data["dx"], data["dy"], data["speed"],
             data["alignment"], data["hunger"], data["id"]))

    def remove_agent(self, agent_id):
        self.conn.execute("DELETE FROM agents WHERE id = ?", (agent_id,))

    def get_agents(self, kind):
        rows = self.conn.execute(
            "SELECT " + ", ".join(COLUMNS) + " FROM agents WHERE kind = ? ORDER BY id",
            (kind,)).fetchall()
        return [dict(zip(COLUMNS, r)) for r in rows]

    def set_value(self, key, value):
        self.conn.execute(
            "INSERT OR REPLACE INTO runtime (key, value) VALUES (?, ?)", (key, value))

    def get_value(self, key, default=None):
        row = self.conn.execute(
            "SELECT value FROM runtime WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default

    def clear(self):
        self.conn.execute("DELETE FROM agents")
        self.conn.execute("DELETE FROM runtime")

    def save(self):
        self.conn.commit()
