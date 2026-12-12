from pathlib import Path
import re
import duckdb
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 30)
pd.set_option("display.width", 1000)

SQL_PATH = Path("src/queries.sql")


def parse_queries(sql_text: str) -> list[tuple[str, str]]:
    pattern = r"-- === QUERY:\s*(.+?)\s*==="
    parts = re.split(pattern, sql_text)
    queries = []
    for i in range(1, len(parts), 2):
        name = parts[i].strip()
        sql = parts[i + 1].strip()
        if sql:
            queries.append((name, sql))
    return queries


def main() -> None:
    sql_text = SQL_PATH.read_text(encoding="utf-8")
    queries = parse_queries(sql_text)

    con = duckdb.connect(database=":memory:")

    for name, query in queries:
        print(f"\n{'=' * 75}")
        print(f"RESULTADO: {name.upper()}")
        print(f"{'=' * 75}")
        df_res = con.execute(query).df()
        print(df_res.to_string(index=False))

    con.close()


if __name__ == "__main__":
    main()