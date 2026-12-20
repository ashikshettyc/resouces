"""Run your SQL answer files against the FAKE practice database.

Usage (from the fde-learning folder):
    python practice-db/run.py day1-answers.sql      run every query in a file
    python practice-db/run.py day1-answers.sql Q3   run only the query under Q3
    python practice-db/run.py --schema              list tables and columns
    python practice-db/run.py --reset               rebuild the database from hr_practice.sql
    python practice-db/run.py                       interactive: type a query, press Enter

No install needed: uses Python's built-in SQLite. The database is rebuilt from
hr_practice.sql, so breaking it is harmless; run --reset.
"""
import os, re, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(HERE, "hr_practice.sql")
DB = os.path.join(HERE, "hr_practice.db")


def connect(reset=False):
    if reset and os.path.exists(DB):
        os.remove(DB)
    fresh = not os.path.exists(DB)
    # isolation_level=None: each change saves immediately, unless you start one
    # with BEGIN, in which case COMMIT saves it and ROLLBACK undoes it
    con = sqlite3.connect(DB, isolation_level=None)
    if fresh:
        with open(SEED, encoding="utf-8") as f:
            con.executescript(f.read())
        con.commit()
    return con


def show(con, sql):
    cur = con.execute(sql)
    if cur.description is None:
        print(f"OK ({cur.rowcount} rows changed)" if cur.rowcount >= 0 else "OK")
        return
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    cells = [[("NULL" if v is None else str(v)) for v in r] for r in rows]
    widths = [max([len(c)] + [len(r[i]) for r in cells]) for i, c in enumerate(cols)]
    line = lambda vals: " | ".join(v.ljust(widths[i]) for i, v in enumerate(vals))
    print(line(cols))
    print("-+-".join("-" * x for x in widths))
    for r in cells:
        print(line(r))
    print(f"({len(rows)} row{'s' if len(rows) != 1 else ''})")


def split_statements(text):
    """Split a file into (label, sql) pairs. Labels come from '-- Q1.' style comments."""
    label, buf, out = None, [], []
    for raw in text.splitlines():
        m = re.match(r"\s*--\s*((?:Bonus\s+)?[A-Z]+\d+[a-z]?)\.", raw)
        if m:
            # A new question heading ends the previous query, even without a ;
            leftover = "\n".join(buf).strip()
            if leftover:
                print(f"Note: the query under {label or 'the top'} has no ; at the end. "
                      "Running it anyway, but add the ; to build the habit.")
                out.append((label, leftover))
            buf = []
            label = m.group(1)
        stripped = raw.split("--", 1)[0] if not raw.strip().startswith("--") else ""
        buf.append(stripped)
        if stripped.rstrip().endswith(";"):
            sql = "\n".join(buf).strip()
            if sql.strip(";").strip():
                out.append((label, sql))
            buf = []
    tail = "\n".join(buf).strip()
    if tail:
        out.append((label, tail))
    return out


def schema(con):
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        print(f"\n{t}")
        fks = {r[3]: f"{r[2]}.{r[4]}" for r in con.execute(f'PRAGMA foreign_key_list("{t}")')}
        for _, name, typ, notnull, _, pk in con.execute(f'PRAGMA table_info("{t}")'):
            extra = " PRIMARY KEY" if pk else ""
            extra += f"  -> links to {fks[name]}" if name in fks else ""
            extra += "" if notnull or pk else "  (can be NULL)"
            print(f"  {name:<16} {typ}{extra}")


def main():
    # Windows terminals can't print some characters (emoji) by default; don't crash on them
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    con = connect(reset="--reset" in args)
    if "--reset" in args:
        print("Database rebuilt from hr_practice.sql")
        return
    if "--schema" in args:
        schema(con)
        return
    if args:
        with open(args[0], encoding="utf-8") as f:
            stmts = split_statements(f.read())
        if len(args) > 1:  # run only one question, e.g. Q3 or B1
            want = args[1].upper()
            stmts = [(l, s) for l, s in stmts if l and l.upper().split()[-1] == want]
            if not stmts:
                print(f"No query found under {want}. Check it's written under '-- {want}.' and ends with ;")
        elif not stmts:
            print("No queries found yet. Write one under a question and end it with ;")
        for label, sql in stmts:
            print(f"\n=== {label or 'query'} ===")
            print(sql)
            print()
            try:
                show(con, sql)
            except sqlite3.Error as e:
                print(f"ERROR: {e}")
        return
    print("Type a query ending with ; and press Enter. Press Ctrl+C to quit.")
    buf = ""
    try:
        for line in sys.stdin:
            buf += line
            if buf.strip().endswith(";"):
                try:
                    show(con, buf)
                except sqlite3.Error as e:
                    print(f"ERROR: {e}")
                buf = ""
    except KeyboardInterrupt:
        print("\nBye")


if __name__ == "__main__":
    main()
