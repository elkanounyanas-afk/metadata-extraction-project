# Anass — Extraction avec Python

Mets ici tes scripts Python et tes exports (Excel, JSON, CSV)
import pyodbc
import pandas as pd
from getpass import getpass

# ---------- 1. PARAMÈTRES ----------
SERVEUR = "100.68.241.126,1433"
BASE = "MetadataLab"
UTILISATEUR = "personne1"
MOT_DE_PASSE = getpass("Mot de passe : ")

# ---------- 2. REQUÊTES SQL ----------
REQ_TABLES = """
SELECT TABLE_SCHEMA AS schema_name, TABLE_NAME AS table_name
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_SCHEMA, TABLE_NAME;
"""

REQ_COLONNES = """
SELECT c.TABLE_SCHEMA AS schema_name, c.TABLE_NAME AS table_name,
       c.COLUMN_NAME AS column_name, c.ORDINAL_POSITION AS position,
       c.DATA_TYPE AS data_type, c.CHARACTER_MAXIMUM_LENGTH AS max_length,
       c.NUMERIC_PRECISION AS num_precision, c.NUMERIC_SCALE AS num_scale,
       c.IS_NULLABLE AS is_nullable
FROM INFORMATION_SCHEMA.COLUMNS c
JOIN INFORMATION_SCHEMA.TABLES t
  ON c.TABLE_SCHEMA = t.TABLE_SCHEMA AND c.TABLE_NAME = t.TABLE_NAME
WHERE t.TABLE_TYPE = 'BASE TABLE'
ORDER BY c.TABLE_SCHEMA, c.TABLE_NAME, c.ORDINAL_POSITION;
"""

REQ_PK = """
SELECT k.TABLE_SCHEMA AS schema_name, k.TABLE_NAME AS table_name,
       k.COLUMN_NAME AS column_name, k.CONSTRAINT_NAME AS pk_name
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE k
  ON tc.CONSTRAINT_NAME = k.CONSTRAINT_NAME AND tc.TABLE_SCHEMA = k.TABLE_SCHEMA
WHERE tc.CONSTRAINT_TYPE = 'PRIMARY KEY'
ORDER BY k.TABLE_SCHEMA, k.TABLE_NAME, k.ORDINAL_POSITION;
"""

REQ_FK = """
SELECT fk.name AS fk_name,
       sp.name AS schema_name, tp.name AS table_name, cp.name AS column_name,
       sr.name AS ref_schema, tr.name AS ref_table, cr.name AS ref_column
FROM sys.foreign_keys fk
JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
JOIN sys.tables  tp ON fkc.parent_object_id = tp.object_id 
JOIN sys.schemas sp ON tp.schema_id = sp.schema_id
JOIN sys.columns cp ON fkc.parent_object_id = cp.object_id
                   AND fkc.parent_column_id = cp.column_id
JOIN sys.tables  tr ON fkc.referenced_object_id = tr.object_id
JOIN sys.schemas sr ON tr.schema_id = sr.schema_id
JOIN sys.columns cr ON fkc.referenced_object_id = cr.object_id
                   AND fkc.referenced_column_id = cr.column_id
ORDER BY sp.name, tp.name;
"""

# ---------- 3. FONCTIONS ----------
def se_connecter():
    chaine = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={SERVEUR};DATABASE={BASE};"
        f"UID={UTILISATEUR};PWD={MOT_DE_PASSE};"
        "Encrypt=yes;TrustServerCertificate=yes;"
    )
    return pyodbc.connect(chaine, timeout=10)

def executer(connexion, requete):
    """Exécute une requête et renvoie le résultat sous forme de DataFrame."""
    curseur = connexion.cursor()
    curseur.execute(requete)
    noms_colonnes = [col[0] for col in curseur.description]
    lignes = [list(ligne) for ligne in curseur.fetchall()]
    return pd.DataFrame(lignes, columns=noms_colonnes)

# ---------- 4. PROGRAMME PRINCIPAL ----------
def main():
    try:
        connexion = se_connecter()
        print("✅ Connecté à la base", BASE)
    except pyodbc.Error as e:
        print("❌ Connexion impossible :", e)
        return

    tables = executer(connexion, REQ_TABLES)
    colonnes = executer(connexion, REQ_COLONNES)
    cles_primaires = executer(connexion, REQ_PK)
    cles_etrangeres = executer(connexion, REQ_FK)
    connexion.close()

    # Affichage
    print(f"\n📋 {len(tables)} table(s) :")
    print(tables.to_string(index=False))
    print("\n📋 Colonnes :")
    print(colonnes.to_string(index=False))
    print("\n🔑 Clés primaires :")
    print(cles_primaires.to_string(index=False))
    print("\n🔗 Clés étrangères :")
    print(cles_etrangeres.to_string(index=False))

    # Dictionnaire de données consolidé
    cles_primaires["est_pk"] = "OUI"
    fk_simplifie = cles_etrangeres[["schema_name", "table_name", "column_name",
                                    "ref_table", "ref_column"]]
    dictionnaire = (
        colonnes
        .merge(cles_primaires[["schema_name", "table_name", "column_name", "est_pk"]],
               on=["schema_name", "table_name", "column_name"], how="left")
        .merge(fk_simplifie,
               on=["schema_name", "table_name", "column_name"], how="left")
    )
    dictionnaire["est_pk"] = dictionnaire["est_pk"].fillna("NON")

    # Export
    dictionnaire.to_csv("metadonnees_dictionnaire.csv", index=False, encoding="utf-8-sig")
    with pd.ExcelWriter("metadonnees.xlsx") as writer:
        tables.to_excel(writer, sheet_name="Tables", index=False)
        colonnes.to_excel(writer, sheet_name="Colonnes", index=False)
        cles_primaires.to_excel(writer, sheet_name="Cles_primaires", index=False)
        cles_etrangeres.to_excel(writer, sheet_name="Cles_etrangeres", index=False)
        dictionnaire.to_excel(writer, sheet_name="Dictionnaire", index=False)

    print("\n💾 Fichiers créés : metadonnees.xlsx et metadonnees_dictionnaire.csv")

if __name__ == "__main__":
    main()
