#  Extraction de Métadonnées des Bases de Données

**Projet de Sécurité de Base de Données**

Extraction de métadonnées des bases de données à l'aide de : Python, SQL brut, Talend.
- **Cartographie** : Obtenir une vue d'ensemble rapide de l'architecture des données
- **Gouvernance** : Documenter et auditer les actifs de données d'une organisation

---

##  Structure du projet

```
├── bilal-sql/              # Requêtes SQL brut (SSMS)
├── anass-python/           # Scripts Python (pyodbc + pandas)
├── yassine-talend/         # Jobs Talend Open Studio
├── aymen-rapport/          # Cartographie, gouvernance, rapport final
└── docs/                   # Documentation commune
```

##  Répartition des tâches

| Membre | Responsabilité | Dossier |
|--------|---------------|---------|
| **Bilal** | Étude de la BD et SQL brut | `bilal-sql/` |
| **Anass** | Extraction avec Python | `anass-python/` |
| **Yassine** | Extraction avec Talend | `yassine-talend/` |
| **Aymen** | Cartographie, gouvernance et rapport final | `aymen-rapport/` |

##  Base de données cible

- **SGBD** : Microsoft SQL Server
- **Base** : `MetadataLab`
- **Connexion** : via Tailscale (réseau privé)

##  Comment contribuer

1. Clone le repo :
   ```bash
   git clone https://github.com/<TON_USERNAME>/metadata-extraction-project.git
   ```
2. Travaille dans **ton dossier** uniquement
3. Commit et push :
   ```bash
   git add .
   git commit -m "Description de ce que tu as fait"
   git push
   ```

## ⚠️ Règles

- **Ne modifie pas** les fichiers dans le dossier d'un autre membre
- **Ne commit jamais** de mots de passe ou identifiants (utilise `.env` ou `getpass`)
- Mets des **messages de commit clairs** en français
