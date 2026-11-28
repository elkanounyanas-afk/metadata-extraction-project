import pyodbc
from getpass import getpass

SERVEUR = "100.68.241.126,1433"
BASE = "MetadataLab"
UTILISATEUR = "personne1"
MOT_DE_PASSE = getpass("Mot de passe : ")

chaine_connexion = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={SERVEUR};"
    f"DATABASE={BASE};"
    f"UID={UTILISATEUR};"
    f"PWD={MOT_DE_PASSE};"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

try:
    connexion = pyodbc.connect(chaine_connexion, timeout=10)
    curseur = connexion.cursor()
    curseur.execute("SELECT @@VERSION")
    print(curseur.fetchone()[0])
    print("✅ Connexion réussie")
    connexion.close()
except pyodbc.Error as e:
    print("❌ Erreur de connexion :", e)