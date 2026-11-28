# 📊 Extraction de Métadonnées des Bases de Données

**Projet de Sécurité de Base de Données**

Extraction de métadonnées des bases de données à l'aide de : Python, SQL brut, Talend.
- **Cartographie** : Obtenir une vue d'ensemble rapide de l'architecture des données
- **Gouvernance** : Documenter et auditer les actifs de données d'une organisation

---

## 📁 Structure du projet

```
├── personne1-sql/          # Requêtes SQL brut (SSMS)
├── personne2-python/       # Scripts Python (pyodbc + pandas)
├── personne3-talend/       # Jobs Talend Open Studio
├── personne4-rapport/      # Cartographie, gouvernance, rapport final
└── docs/                   # Documentation commune
```

## 👥 Répartition des tâches

| Personne | Responsabilité | Dossier |
|----------|---------------|---------|
| **Personne 1** | Étude de la BD et SQL brut | `personne1-sql/` |
| **Personne 2** | Extraction avec Python | `personne2-python/` |
| **Personne 3** | Extraction avec Talend | `personne3-talend/` |
| **Personne 4** | Cartographie, gouvernance et rapport final | `personne4-rapport/` |

## 🔧 Base de données cible

- **SGBD** : Microsoft SQL Server
- **Base** : `MetadataLab`
- **Connexion** : via Tailscale (réseau privé)

## 🚀 Comment contribuer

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

- **Ne modifie pas** les fichiers dans le dossier d'une autre personne
- **Ne commit jamais** de mots de passe ou identifiants (utilise `.env` ou `getpass`)
- Mets des **messages de commit clairs** en français
