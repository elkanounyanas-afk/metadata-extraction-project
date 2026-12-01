import pyodbc
import pandas as pd
from getpass import getpass

# ---------- 1. PARAMÈTRES ----------
SERVEUR = "100.68.241.126,1433"
BASE = "MetadataLab"
UTILISATEUR = "personne1"
MOT_DE_PASSE = getpass("Mot de passe : ")

# ---------- 2. REQUÊTES SQL (versions simplifiées) ----------
# Fonctions SQL Server utilisées pour éviter des jointures :
#   OBJECT_SCHEMA_NAME(id)   -> nom du schéma d'un objet
#   OBJECT_NAME(id)          -> nom d'un objet (table, vue...)
#   COL_NAME(id_table, id_col) -> nom d'une colonne
#   OBJECT_DEFINITION(id)    -> code SQL d'une vue
#   USER_NAME(id)            -> nom d'un utilisateur ou d'un rôle

# REQ_TABLES : liste toutes les tables de la base (sans les vues).
# Source : INFORMATION_SCHEMA.TABLES. Aucune jointure.
REQ_TABLES = """
SELECT TABLE_SCHEMA AS schema_name, TABLE_NAME AS table_name
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_SCHEMA, TABLE_NAME;
"""

# REQ_COLONNES : colonnes de chaque table (type, longueur, nullable...).
# Jointure : COLUMNS (col) avec TABLES (tab) sur schéma + nom de table,
# pour pouvoir filtrer avec TABLE_TYPE (les vues sont exclues).
REQ_COLONNES = """
SELECT col.TABLE_SCHEMA AS schema_name,
       col.TABLE_NAME AS table_name,
       col.COLUMN_NAME AS column_name,
       col.ORDINAL_POSITION AS position,
       col.DATA_TYPE AS data_type,
       col.CHARACTER_MAXIMUM_LENGTH AS max_length,
       col.NUMERIC_PRECISION AS num_precision,
       col.NUMERIC_SCALE AS num_scale,
       col.IS_NULLABLE AS is_nullable
FROM INFORMATION_SCHEMA.COLUMNS col
JOIN INFORMATION_SCHEMA.TABLES tab
  ON col.TABLE_SCHEMA = tab.TABLE_SCHEMA
 AND col.TABLE_NAME   = tab.TABLE_NAME
WHERE tab.TABLE_TYPE = 'BASE TABLE'
ORDER BY col.TABLE_SCHEMA, col.TABLE_NAME, col.ORDINAL_POSITION;
"""

# REQ_PK : clés primaires et leurs colonnes.
# Jointure : cons (TABLE_CONSTRAINTS = le type de contrainte) avec
# cols (KEY_COLUMN_USAGE = les colonnes) sur le nom de contrainte + schéma.
REQ_PK = """
SELECT cols.TABLE_SCHEMA AS schema_name,
       cols.TABLE_NAME AS table_name,
       cols.COLUMN_NAME AS column_name,
       cols.CONSTRAINT_NAME AS pk_name
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS cons
JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE cols
  ON cons.CONSTRAINT_NAME = cols.CONSTRAINT_NAME
 AND cons.TABLE_SCHEMA    = cols.TABLE_SCHEMA
WHERE cons.CONSTRAINT_TYPE = 'PRIMARY KEY'
ORDER BY cols.TABLE_SCHEMA, cols.TABLE_NAME, cols.ORDINAL_POSITION;
"""

# REQ_FK : clés étrangères (relations entre tables).
# Une seule jointure (fk -> fkc). Les fonctions OBJECT_*/COL_NAME traduisent
# les identifiants numériques en noms lisibles.
# "parent" = table qui porte la FK ; "referenced" = table pointée.
REQ_FK = """
SELECT fk.name AS fk_name,
       OBJECT_SCHEMA_NAME(fkc.parent_object_id) AS schema_name,
       OBJECT_NAME(fkc.parent_object_id) AS table_name,
       COL_NAME(fkc.parent_object_id, fkc.parent_column_id) AS column_name,
       OBJECT_SCHEMA_NAME(fkc.referenced_object_id) AS ref_schema,
       OBJECT_NAME(fkc.referenced_object_id) AS ref_table,
       COL_NAME(fkc.referenced_object_id, fkc.referenced_column_id) AS ref_column
FROM sys.foreign_keys fk
JOIN sys.foreign_key_columns fkc
  ON fk.object_id = fkc.constraint_object_id
ORDER BY schema_name, table_name;
"""

# REQ_INDEX : index de chaque table et leurs colonnes.
# Une seule jointure (indexes -> index_columns).
# OBJECTPROPERTY(..., 'IsUserTable') = 1 ne garde que les tables utilisateur.
REQ_INDEX = """
SELECT OBJECT_SCHEMA_NAME(i.object_id) AS schema_name,
       OBJECT_NAME(i.object_id) AS table_name,
       i.name AS index_name,
       i.type_desc AS index_type,
       i.is_unique,
       i.is_primary_key,
       COL_NAME(ic.object_id, ic.column_id) AS column_name,
       ic.key_ordinal,
       ic.is_included_column
FROM sys.indexes i
JOIN sys.index_columns ic
  ON i.object_id = ic.object_id
 AND i.index_id  = ic.index_id
WHERE i.name IS NOT NULL
  AND OBJECTPROPERTY(i.object_id, 'IsUserTable') = 1
ORDER BY schema_name, table_name, index_name, key_ordinal;
"""

# REQ_PERMISSIONS : droits accordés aux utilisateurs et rôles.
# Une seule jointure (permissions -> principals). Le nom de l'objet est
# construit avec les fonctions OBJECT_* quand le droit porte sur un objet
# (class = 1), sinon il reste vide.
REQ_PERMISSIONS = """
SELECT pr.name AS user_name,
       pr.type_desc AS principal_type,
       pe.permission_name,
       pe.state_desc AS state,
       pe.class_desc AS scope,
       CASE WHEN pe.class = 1
            THEN OBJECT_SCHEMA_NAME(pe.major_id) + '.' + OBJECT_NAME(pe.major_id)
            ELSE '' END AS object_name
FROM sys.database_permissions pe
JOIN sys.database_principals pr
  ON pe.grantee_principal_id = pr.principal_id
ORDER BY user_name, permission_name;
"""

# REQ_ROLES : quel utilisateur appartient à quel rôle. Aucune jointure :
# USER_NAME() traduit directement l'identifiant en nom.
REQ_ROLES = """
SELECT USER_NAME(role_principal_id) AS role_name,
       USER_NAME(member_principal_id) AS member_name
FROM sys.database_role_members
ORDER BY role_name, member_name;
"""

# REQ_VUES : vues de la base et leur définition (code SQL).
# Aucune jointure. is_ms_shipped = 0 exclut les vues système.
REQ_VUES = """
SELECT OBJECT_SCHEMA_NAME(object_id) AS schema_name,
       name AS view_name,
       create_date,
       modify_date,
       OBJECT_DEFINITION(object_id) AS view_definition
FROM sys.views
WHERE is_ms_shipped = 0
ORDER BY schema_name, view_name;
"""

# REQ_COLONNES_VUES : colonnes de chaque vue (même requête que REQ_COLONNES,
# mais avec le filtre 'VIEW').
REQ_COLONNES_VUES = """
SELECT col.TABLE_SCHEMA AS schema_name,
       col.TABLE_NAME AS view_name,
       col.COLUMN_NAME AS column_name,
       col.ORDINAL_POSITION AS position,
       col.DATA_TYPE AS data_type,
       col.CHARACTER_MAXIMUM_LENGTH AS max_length,
       col.NUMERIC_PRECISION AS num_precision,
       col.NUMERIC_SCALE AS num_scale,
       col.IS_NULLABLE AS is_nullable
FROM INFORMATION_SCHEMA.COLUMNS col
JOIN INFORMATION_SCHEMA.TABLES tab
  ON col.TABLE_SCHEMA = tab.TABLE_SCHEMA
 AND col.TABLE_NAME   = tab.TABLE_NAME
WHERE tab.TABLE_TYPE = 'VIEW'
ORDER BY col.TABLE_SCHEMA, col.TABLE_NAME, col.ORDINAL_POSITION;
"""

# ---------- 3. FONCTIONS ----------
def se_connecter():
    """Ouvre la connexion à SQL Server avec pyodbc."""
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
    # Connexion à la base (on s'arrête proprement si elle échoue)
    try:
        connexion = se_connecter()
        print("✅ Connecté à la base", BASE)
    except pyodbc.Error as e:
        print("❌ Connexion impossible :", e)
        return

    # Exécution des requêtes : chaque résultat devient un DataFrame
    tables = executer(connexion, REQ_TABLES)
    colonnes = executer(connexion, REQ_COLONNES)
    cles_primaires = executer(connexion, REQ_PK)
    cles_etrangeres = executer(connexion, REQ_FK)
    index = executer(connexion, REQ_INDEX)
    permissions = executer(connexion, REQ_PERMISSIONS)
    roles = executer(connexion, REQ_ROLES)
    vues = executer(connexion, REQ_VUES)
    colonnes_vues = executer(connexion, REQ_COLONNES_VUES)
    connexion.close()

    # Affichage dans le terminal
    print(f"\n📋 {len(tables)} table(s) :")
    print(tables.to_string(index=False))
    print("\n📋 Colonnes :")
    print(colonnes.to_string(index=False))
    print("\n🔑 Clés primaires :")
    print(cles_primaires.to_string(index=False))
    print(f"\n🔗 {len(cles_etrangeres)} clé(s) étrangère(s) :")
    print(cles_etrangeres.to_string(index=False))
    print("\n📇 Index :")
    print(index.to_string(index=False))
    print("\n🔐 Permissions :")
    print(permissions.to_string(index=False))
    print("\n👥 Rôles :")
    print(roles.to_string(index=False))
    # view_definition n'est pas affiché (code SQL trop long pour le terminal)
    print(f"\n👁️ {len(vues)} vue(s) :")
    print(vues[["schema_name", "view_name", "create_date", "modify_date"]].to_string(index=False))
    print("\n👁️ Colonnes des vues :")
    print(colonnes_vues.to_string(index=False))

    # Dictionnaire de données consolidé :
    # colonnes + info "clé primaire" + info "clé étrangère"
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

    # Export CSV + Excel (un onglet par DataFrame)
    dictionnaire.to_csv("metadonnees_dictionnaire.csv", index=False, encoding="utf-8-sig")
    with pd.ExcelWriter("metadonnees.xlsx") as writer:
        tables.to_excel(writer, sheet_name="Tables", index=False)
        colonnes.to_excel(writer, sheet_name="Colonnes", index=False)
        cles_primaires.to_excel(writer, sheet_name="Cles_primaires", index=False)
        cles_etrangeres.to_excel(writer, sheet_name="Cles_etrangeres", index=False)
        index.to_excel(writer, sheet_name="Index", index=False)
        permissions.to_excel(writer, sheet_name="Permissions", index=False)
        roles.to_excel(writer, sheet_name="Roles", index=False)
        vues.to_excel(writer, sheet_name="Vues", index=False)
        colonnes_vues.to_excel(writer, sheet_name="Colonnes_vues", index=False)
        dictionnaire.to_excel(writer, sheet_name="Dictionnaire", index=False)

    print("\n💾 Fichiers créés : metadonnees.xlsx et metadonnees_dictionnaire.csv")


# Point d'entrée : main() ne se lance que si le fichier est exécuté directement
if __name__ == "__main__":
    main()