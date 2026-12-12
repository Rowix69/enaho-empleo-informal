import pandas as pd

df500 = pd.read_csv(
    "data/raw/Enaho01a-2025-500.csv",
    nrows=5,
    sep=None,
    engine="python",
    encoding="latin-1",
    dtype=str
)
cols = [c.strip().upper() for c in df500.columns]

print("Total columnas Mod 500:", len(cols))
print("Relacionadas a OCU / INF:", [c for c in cols if "INF" in c or "OCU" in c])
print("Relacionadas a RUC / Planilla (510-513):", [c for c in cols if c.startswith(("P510", "P511", "P512", "P513"))])
print("Relacionadas a Ingresos (I524 / I538 / D524):", [c for c in cols if c.startswith(("I524", "I538", "D524", "D538"))])