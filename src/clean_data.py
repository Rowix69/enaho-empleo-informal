from pathlib import Path
import numpy as np
import pandas as pd

RAW_300 = Path("data/raw/Enaho01A-2025-300.csv")
RAW_500 = Path("data/raw/Enaho01a-2025-500.csv")
OUT_PARQUET = Path("data/processed/enaho_empleo_educacion_2025.parquet")

KEYS = ["CONGLOME", "VIVIENDA", "HOGAR", "CODPERSO"]
COLS_300 = KEYS + ["P301A"]
COLS_500 = KEYS + [
    "UBIGEO", "DOMINIO", "OCU500",
    "P507", "P510A1", "P511A", "P558A5",
    "I524A1", "I538A1", "FAC500A"
]

DEPARTAMENTOS = {
    "01": "Amazonas", "02": "Áncash", "03": "Apurímac", "04": "Arequipa",
    "05": "Ayacucho", "06": "Cajamarca", "07": "Callao", "08": "Cusco",
    "09": "Huancavelica", "10": "Huánuco", "11": "Ica", "12": "Junín",
    "13": "La Libertad", "14": "Lambayeque", "15": "Lima", "16": "Loreto",
    "17": "Madre de Dios", "18": "Moquegua", "19": "Pasco", "20": "Piura",
    "21": "Puno", "22": "San Martín", "23": "Tacna", "24": "Tumbes",
    "25": "Ucayali"
}


def load_selected_columns(filepath: Path, target_cols: list[str]) -> pd.DataFrame:
    df = pd.read_csv(
        filepath,
        sep=None,
        engine="python",
        encoding="latin-1",
        dtype=str,
        usecols=lambda c: c.strip().upper() in target_cols
    )
    df.columns = df.columns.str.strip().str.upper()
    for col in df.columns:
        df[col] = df[col].str.strip()
    return df


def to_numeric_inei(series: pd.Series) -> pd.Series:
    cleaned = series.replace("", np.nan).str.replace(",", ".", regex=False)
    return pd.to_numeric(cleaned, errors="coerce")


def classify_informality(df: pd.DataFrame) -> pd.Series:
    """Replica la metodología oficial OIT / INEI para empleo informal en ENAHO."""
    p507 = df["P507"]
    p510a1 = df["P510A1"] if "P510A1" in df.columns else pd.Series("", index=df.index)
    p511a = df["P511A"] if "P511A" in df.columns else pd.Series("", index=df.index)
    p558a5 = df["P558A5"] if "P558A5" in df.columns else pd.Series("", index=df.index)

    # 1. Empleadores (1) e Independientes (2): formales solo si tienen RUC/SUNAT (1 o 2)
    es_indep_formal = p507.isin(["1", "2"]) & p510a1.isin(["1", "2"])

    # 2. Asalariados (3 Empleado, 4 Obrero, 6 Hogar, 7 Otro): formales si tienen contrato (no 7) y pensión (no 5)
    tiene_contrato = p511a.isin(["1", "2", "3", "4", "5", "6"])
    tiene_pension = p558a5 != "5"
    es_asalariado_formal = p507.isin(["3", "4", "6", "7"]) & tiene_contrato & tiene_pension

    # 3. Trabajador familiar no remunerado (5) y cualquier otro caso sin respaldo -> Informal
    es_formal = es_indep_formal | es_asalariado_formal
    return np.where(es_formal, "Formal", "Informal")


def main() -> None:
    print("1. Leyendo módulos 300 y 500 de ENAHO 2025...")
    df300 = load_selected_columns(RAW_300, COLS_300)
    df500 = load_selected_columns(RAW_500, COLS_500)

    # Filtrar solo Población Económicamente Activa Ocupada (OCU500 == '1')
    df500 = df500[df500["OCU500"] == "1"].copy()

    print("2. Cruzando Empleo (Mod 500) con Educación (Mod 300)...")
    df = pd.merge(df500, df300, on=KEYS, how="left", validate="one_to_one")

    # Factor de expansión e ingresos mensuales (dependiente + independiente)
    df["factor_expansion"] = to_numeric_inei(df["FAC500A"])
    ing_dep = to_numeric_inei(df["I524A1"]).fillna(0.0)
    ing_ind = to_numeric_inei(df["I538A1"]).fillna(0.0)
    ingreso_anual = ing_dep + ing_ind
    df["ingreso_mensual"] = np.where(ingreso_anual > 0, ingreso_anual / 12.0, np.nan)

    # Condición de empleo (Formal vs Informal según metodología INEI/OIT)
    df["condicion_empleo"] = classify_informality(df)

    # Categoría ocupacional legible (P507)
    df["categoria_ocupacional"] = np.select(
        [
            df["P507"] == "1",
            df["P507"] == "2",
            df["P507"].isin(["3", "4"]),
            df["P507"] == "5",
            df["P507"].isin(["6", "7"]),
        ],
        [
            "Empleador",
            "Independiente",
            "Asalariado (Empleado/Obrero)",
            "Familiar No Remunerado",
            "Trabajador del Hogar / Otro",
        ],
        default="Sin dato"
    )

    # Macroregiones (DOMINIO)
    df["macroregion"] = np.select(
        [
            df["DOMINIO"].isin(["1", "2", "3"]),
            df["DOMINIO"].isin(["4", "5", "6"]),
            df["DOMINIO"] == "7",
            df["DOMINIO"] == "8",
        ],
        ["Costa", "Sierra", "Selva", "Lima Metropolitana"],
        default="Otros"
    )

    # Departamento desde UBIGEO
    df["departamento"] = df["UBIGEO"].str[:2].map(DEPARTAMENTOS).fillna("Desconocido")

    # Nivel educativo (P301A) + orden para Power BI
    p301 = to_numeric_inei(df["P301A"])
    condiciones_edu = [
        p301.isin([1, 2, 3, 4]),
        p301.isin([5, 6]),
        p301.isin([7, 8]),
        p301.isin([9, 10]),
        p301 == 11,
    ]
    etiquetas_edu = [
        "Primaria o menor",
        "Secundaria",
        "Superior No Universitaria",
        "Superior Universitaria",
        "Posgrado",
    ]
    orden_edu = [1, 2, 3, 4, 5]

    df["nivel_educativo"] = np.select(condiciones_edu, etiquetas_edu, default="Sin dato")
    df["nivel_educativo_orden"] = np.select(condiciones_edu, orden_edu, default=99)

    final_cols = KEYS + [
        "UBIGEO", "departamento", "macroregion",
        "nivel_educativo", "nivel_educativo_orden",
        "categoria_ocupacional", "condicion_empleo",
        "ingreso_mensual", "factor_expansion"
    ]
    df_clean = df[final_cols].dropna(subset=["factor_expansion"]).copy()

    OUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_parquet(OUT_PARQUET, index=False, engine="pyarrow")

    # Auditoría con validación ponderada nacional
    total_pea = df_clean["factor_expansion"].sum()
    informal_pea = df_clean.loc[df_clean["condicion_empleo"] == "Informal", "factor_expansion"].sum()
    tasa_nacional = (informal_pea / total_pea) * 100

    print("\n=== AUDITORÍA DE LIMPIEZA ENAHO 2025 ===")
    print(f"Muestra ocupados: {len(df_clean):,} | PEA Ocupada expandida: {total_pea:,.0f} trabajadores")
    print(f"Tasa de informalidad nacional ponderada: {tasa_nacional:.2f}%")
    print("\nDistribución muestral:")
    print(df_clean["condicion_empleo"].value_counts())


if __name__ == "__main__":
    main()