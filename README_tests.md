# 🦷 TbibTech — Guide d'installation & utilisation des tests

## ⚡ Installation rapide (2 minutes)

```bash
# 1. Installe les dépendances Python
pip install selenium playwright pytest pytest-html faker requests

# 2. Installe le navigateur Chromium (pour Playwright, optionnel)
playwright install chromium

# 3. Vérifie que ChromeDriver est installé
# Windows : https://chromedriver.chromium.org/downloads
# Linux/Mac :
apt install chromium-chromedriver      # Ubuntu/Debian
brew install chromedriver              # macOS
```

---

## 🚀 Lancer les tests

### Option A — Script direct (terminal)
```bash
python test_tbibtech.py
```

### Option B — Pytest avec rapport HTML automatique
```bash
pytest test_tbibtech.py --html=rapport_test.html --self-contained-html -v
```

---

## 📊 Ce que les tests vérifient

| Module | Nb tests | Description |
|--------|----------|-------------|
| 📡 Disponibilité | 3 | Temps réponse HTTP, chargement page, titre |
| 🔍 Validation champs | 9 | Nom obligatoire, téléphone, email, tous champs |
| 📸 Visuel/Responsive | 3 | Desktop, Tablet, Mobile |
| ⚡ Performance | 2 | 10 RDV en parallèle, taux de succès |

---

## 📁 Fichiers générés après les tests

| Fichier | Description |
|---------|-------------|
| `rapport_test.html` | Rapport visuel complet (ouvrir dans navigateur) |
| `perf_results.json` | Données brutes des 10 RDV de performance |
| `screenshots/` | Captures d'écran prises pendant les tests |

---

## 🔧 Personnalisation

Dans `test_tbibtech.py`, modifie ces variables en haut du fichier :

```python
TARGET_RDV        = 10    # Nombre de RDV à tester
PERFORMANCE_WINDOW = 60   # Fenêtre de temps en secondes
```

---

## ⚠️ Notes importantes

- Les tests de performance envoient de **vraies requêtes** au serveur
- Pense à **nettoyer la base de données** après les tests
- Pour tester sans soumettre réellement, mets `submit=False` dans `fill_form()`
- Le ChromeDriver doit correspondre à ta version de Chrome

---

*Suite de tests générée automatiquement pour https://baldiweb.xyz*
