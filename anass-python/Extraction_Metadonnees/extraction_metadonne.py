import pyodbc
import pandas as pd
from getpass import getpass
 
# ---------- 1. PARAMÈTRES ----------
SERVEUR = "100.68.241.126,1433"
BASE = "MetadataLab"
UTILISATEUR = "personne1"
MOT_DE_PASSE = getpass("Mot de passe : ")
 
# ---------- 2. REQUÊTES SQL ----------
 
# REQ_TABLES : liste toutes les tables de la base (sans les vues).
# Source : INFORMATION_SCHEMA.TABLES (vue système standard SQL).
# Résultat : une ligne par table avec son schéma et son nom.
REQ_TABLES = """
SELECT TABLE_SCHEMA AS schema_name, TABLE_NAME AS table_name
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_SCHEMA, TABLE_NAME;
"""
 
# REQ_COLONNES : liste toutes les colonnes de chaque table.
# Source : INFORMATION_SCHEMA.COLUMNS (jointe à TABLES pour exclure les vues).
# Résultat : nom, position, type de données, longueur, précision et
# nullabilité de chaque colonne.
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
 
# REQ_PK : liste les clés primaires (PRIMARY KEY) et leurs colonnes.
# Source : TABLE_CONSTRAINTS (les contraintes) jointe à KEY_COLUMN_USAGE
# (les colonnes concernées par chaque contrainte).
# Résultat : table, colonne et nom de la contrainte de clé primaire.
REQ_PK = """
SELECT k.TABLE_SCHEMA AS schema_name, k.TABLE_NAME AS table_name,
       k.COLUMN_NAME AS column_name, k.CONSTRAINT_NAME AS pk_name
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE k
  ON tc.CONSTRAINT_NAME = k.CONSTRAINT_NAME AND tc.TABLE_SCHEMA = k.TABLE_SCHEMA
WHERE tc.CONSTRAINT_TYPE = 'PRIMARY KEY'
ORDER BY k.TABLE_SCHEMA, k.TABLE_NAME, k.ORDINAL_POSITION;
"""
 
# REQ_FK : liste les clés étrangères (FOREIGN KEY), donc les relations
# entre tables.
# Source : vues système SQL Server (sys.foreign_keys, sys.tables, ...).
# Résultat : table et colonne "enfant" (parent) + table et colonne
# référencées (ref_table, ref_column).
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
 
# REQ_INDEX : liste les index de chaque table et leurs colonnes.
# Source : sys.indexes + sys.index_columns (vues système SQL Server).
# Résultat : nom et type de l'index (CLUSTERED, NONCLUSTERED...), s'il est
# unique, s'il correspond à une clé primaire, et les colonnes qui le composent
# (is_included_column = colonne incluse, pas colonne de clé).
REQ_INDEX = """
SELECT s.name AS schema_name, t.name AS table_name, i.name AS index_name,
       i.type_desc AS index_type, i.is_unique, i.is_primary_key,
       c.name AS column_name, ic.key_ordinal, ic.is_included_column
FROM sys.indexes i
JOIN sys.tables t  ON i.object_id = t.object_id
JOIN sys.schemas s ON t.schema_id = s.schema_id
JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
WHERE i.name IS NOT NULL
ORDER BY s.name, t.name, i.name, ic.key_ordinal;
"""
 
# REQ_PERMISSIONS : liste les droits accordés aux utilisateurs et rôles.
# Source : sys.database_permissions + sys.database_principals.
# Résultat : qui (user_name), quel droit (SELECT, INSERT...), son état
# (GRANT = accordé, DENY = refusé) et sur quel objet.
REQ_PERMISSIONS = """
SELECT pr.name AS user_name, pr.type_desc AS principal_type,
       pe.permission_name, pe.state_desc AS state,
       pe.class_desc AS scope,
       ISNULL(s.name + '.' + o.name, '') AS object_name
FROM sys.database_permissions pe
JOIN sys.database_principals pr ON pe.grantee_principal_id = pr.principal_id
LEFT JOIN sys.objects o ON pe.class = 1 AND pe.major_id = o.object_id
LEFT JOIN sys.schemas s ON o.schema_id = s.schema_id
ORDER BY pr.name, pe.permission_name;
"""
 
# REQ_ROLES : indique quel utilisateur appartient à quel rôle
# (ex. db_datareader, db_owner).
# Source : sys.database_role_members + sys.database_principals.
# Résultat : une ligne par couple (rôle, membre). Les droits d'un utilisateur
# viennent de ses permissions directes ET des rôles auxquels il appartient.
REQ_ROLES = """
SELECT r.name AS role_name, m.name AS member_name
FROM sys.database_role_members rm
JOIN sys.database_principals r ON rm.role_principal_id = r.principal_id
JOIN sys.database_principals m ON rm.member_principal_id = m.principal_id
ORDER BY r.name, m.name;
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
    tables = executer(connexion, REQ_TABLES)                # les tables
    colonnes = executer(connexion, REQ_COLONNES)            # les colonnes
    cles_primaires = executer(connexion, REQ_PK)            # les clés primaires
    cles_etrangeres = executer(connexion, REQ_FK)           # les clés étrangères
    index = executer(connexion, REQ_INDEX)                  # les index
    permissions = executer(connexion, REQ_PERMISSIONS)      # les permissions
    roles = executer(connexion, REQ_ROLES)                  # les rôles
    connexion.close()
 
    # Affichage dans le terminal
    print(f"\n📋 {len(tables)} table(s) :")
    print(tables.to_string(index=False))
    print("\n📋 Colonnes :")
    print(colonnes.to_string(index=False))
    print("\n🔑 Clés primaires :")
    print(cles_primaires.to_string(index=False))
    print("\n🔗 Clés étrangères :")
    print(cles_etrangeres.to_string(index=False))
    print("\n📇 Index :")
    print(index.to_string(index=False))
    print("\n🔐 Permissions :")
    print(permissions.to_string(index=False))
    print("\n👥 Rôles :")
    print(roles.to_string(index=False))
 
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
        dictionnaire.to_excel(writer, sheet_name="Dictionnaire", index=False)
 
    print("\n💾 Fichiers créés : metadonnees.xlsx et metadonnees_dictionnaire.csv")
 
 
# Point d'entrée : main() ne se lance que si le fichier est exécuté directement
if __name__ == "__main__":
    main()
 