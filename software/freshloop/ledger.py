"""Batch ledger: follow every kg of a wholesale lot to the channel it left through.

SQLite, append-only (triggers refuse UPDATE and DELETE). Each row carries the
SHA-256 of the previous row, so an edited copy of the file can be detected.
Corrections are new rows with a negative kg and a note, never edits.
"""
import hashlib
import json
import sqlite3

CHANNELS = ("FRESH", "MARKDOWN", "JUICE", "FREEZEDRY", "PRECUT", "COMPOST", "WASTE")
PROCESSED = ("JUICE", "FREEZEDRY", "PRECUT")
ZERO = "0" * 64

SCHEMA = """
CREATE TABLE IF NOT EXISTS lots (
  lot_id TEXT PRIMARY KEY, received_utc TEXT NOT NULL, sku TEXT NOT NULL,
  supplier TEXT, kg REAL NOT NULL CHECK (kg > 0), cost_per_kg REAL NOT NULL CHECK (cost_per_kg >= 0),
  brix REAL, prev_hash TEXT NOT NULL, row_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS moves (
  seq INTEGER PRIMARY KEY AUTOINCREMENT, lot_id TEXT NOT NULL REFERENCES lots(lot_id),
  ts_utc TEXT NOT NULL, channel TEXT NOT NULL, kg REAL NOT NULL,
  revenue REAL NOT NULL DEFAULT 0, extra_cost REAL NOT NULL DEFAULT 0, note TEXT,
  prev_hash TEXT NOT NULL, row_hash TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS lots_no_update BEFORE UPDATE ON lots BEGIN SELECT RAISE(ABORT, 'append-only'); END;
CREATE TRIGGER IF NOT EXISTS lots_no_delete BEFORE DELETE ON lots BEGIN SELECT RAISE(ABORT, 'append-only'); END;
CREATE TRIGGER IF NOT EXISTS moves_no_update BEFORE UPDATE ON moves BEGIN SELECT RAISE(ABORT, 'append-only'); END;
CREATE TRIGGER IF NOT EXISTS moves_no_delete BEFORE DELETE ON moves BEGIN SELECT RAISE(ABORT, 'append-only'); END;
"""


def _hash(prev, payload):
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256((prev + body).encode("utf-8")).hexdigest()


class Ledger:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        # Reopening a file: the head is the one hash no row points back to.
        row = self.db.execute(
            "WITH h AS (SELECT row_hash, prev_hash FROM lots UNION ALL SELECT row_hash, prev_hash FROM moves) "
            "SELECT row_hash FROM h WHERE row_hash NOT IN (SELECT prev_hash FROM h)").fetchone()
        self._last = row[0] if row else None

    def receive(self, lot_id, received_utc, sku, kg, cost_per_kg, supplier=None, brix=None):
        prev = self._last or ZERO
        payload = {"lot_id": lot_id, "received_utc": received_utc, "sku": sku, "supplier": supplier,
                   "kg": kg, "cost_per_kg": cost_per_kg, "brix": brix}
        h = _hash(prev, payload)
        with self.db:
            self.db.execute("INSERT INTO lots VALUES (?,?,?,?,?,?,?,?,?)",
                            (lot_id, received_utc, sku, supplier, kg, cost_per_kg, brix, prev, h))
        self._last = h
        return h

    def move(self, lot_id, ts_utc, channel, kg, revenue=0.0, extra_cost=0.0, note=None, tolerance_kg=0.05):
        if channel not in CHANNELS:
            raise ValueError(f"unknown channel {channel!r}")
        lot = self.db.execute("SELECT kg FROM lots WHERE lot_id=?", (lot_id,)).fetchone()
        if lot is None:
            raise KeyError(lot_id)
        out = self.db.execute("SELECT COALESCE(SUM(kg),0) FROM moves WHERE lot_id=?", (lot_id,)).fetchone()[0]
        if out + kg > lot[0] + tolerance_kg:
            raise ValueError(f"{lot_id}: {out + kg:.2f} kg out exceeds {lot[0]:.2f} kg received")
        prev = self._last or ZERO
        payload = {"lot_id": lot_id, "ts_utc": ts_utc, "channel": channel, "kg": kg,
                   "revenue": revenue, "extra_cost": extra_cost, "note": note}
        h = _hash(prev, payload)
        with self.db:
            self.db.execute("INSERT INTO moves (lot_id, ts_utc, channel, kg, revenue, extra_cost, note, prev_hash, row_hash)"
                            " VALUES (?,?,?,?,?,?,?,?,?)",
                            (lot_id, ts_utc, channel, kg, revenue, extra_cost, note, prev, h))
        self._last = h
        return h

    def balance(self, lot_id):
        """kg received, kg accounted for, kg still unaccounted (on shelf or lost unweighed)."""
        kg = self.db.execute("SELECT kg FROM lots WHERE lot_id=?", (lot_id,)).fetchone()[0]
        out = self.db.execute("SELECT COALESCE(SUM(kg),0) FROM moves WHERE lot_id=?", (lot_id,)).fetchone()[0]
        return {"received_kg": kg, "out_kg": round(out, 3), "open_kg": round(kg - out, 3)}

    def channel_pnl(self, sku=None):
        """Net result per channel: revenue - raw cost of the kg - extra cost (bottles, energy, labour)."""
        q = ("SELECT m.channel, SUM(m.kg), SUM(m.revenue), SUM(m.kg * l.cost_per_kg), SUM(m.extra_cost) "
             "FROM moves m JOIN lots l USING (lot_id) " + ("WHERE l.sku=? " if sku else "") +
             "GROUP BY m.channel ORDER BY m.channel")
        rows = self.db.execute(q, (sku,) if sku else ()).fetchall()
        out = {}
        for ch, kg, rev, raw, extra in rows:
            net = rev - raw - extra
            out[ch] = {"kg": round(kg, 3), "revenue": round(rev, 2), "raw_cost": round(raw, 2),
                       "extra_cost": round(extra, 2), "net": round(net, 2),
                       "net_per_kg": round(net / kg, 3) if kg else None}
        return out

    def shrink(self, sku=None):
        """Waste share of weighed outflow: WASTE / all moves. COMPOST counts as waste too."""
        q = ("SELECT m.channel, SUM(m.kg) FROM moves m JOIN lots l USING (lot_id) " +
             ("WHERE l.sku=? " if sku else "") + "GROUP BY m.channel")
        by = dict(self.db.execute(q, (sku,) if sku else ()).fetchall())
        total = sum(by.values())
        lost = by.get("WASTE", 0) + by.get("COMPOST", 0)
        return lost / total if total else 0.0

    def verify(self):
        """Recompute the hash chain in insertion order. Returns the number of rows checked."""
        rows = [("lot", r) for r in self.db.execute("SELECT rowid, * FROM lots")]
        rows += [("move", r) for r in self.db.execute("SELECT seq, * FROM moves")]
        # lots and moves share one chain; order by the prev_hash links
        by_prev = {}
        for kind, r in rows:
            by_prev[r[-2]] = (kind, r)
        prev, n = ZERO, 0
        while prev in by_prev:
            kind, r = by_prev.pop(prev)
            if kind == "lot":
                _, lot_id, t, sku, sup, kg, cost, brix, p, h = r
                payload = {"lot_id": lot_id, "received_utc": t, "sku": sku, "supplier": sup,
                           "kg": kg, "cost_per_kg": cost, "brix": brix}
            else:
                _, _seq, lot_id, t, ch, kg, rev, extra, note, p, h = r
                payload = {"lot_id": lot_id, "ts_utc": t, "channel": ch, "kg": kg,
                           "revenue": rev, "extra_cost": extra, "note": note}
            if _hash(prev, payload) != h:
                raise ValueError(f"hash mismatch at {kind} {r[1]}")
            prev, n = h, n + 1
        if by_prev:
            raise ValueError(f"{len(by_prev)} rows not on the chain")
        return n
