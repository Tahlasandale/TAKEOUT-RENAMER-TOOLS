# Takeout Renamer Tools

(Développé avec ChatGPT, Gemini, Claude et Windsurf)

## 🚀 Installation Rapide

**Avant de commencer, exécutez le script d'installation automatique :**

```powershell
.\install_dependencies.ps1
```

Ce script PowerShell vérifie et installe automatiquement :
- Python (si manquant)
- Toutes les dépendances nécessaires (Pillow, piexif, humanize)
- FFmpeg via imageio_ffmpeg (optionnel mais recommandé)

**Droits d'administration recommandés pour une installation complète.**

---

## Takeout Renamer
Objectif du projet : créer un ensemble d'outils pour aider à renommer et à trier vite fait ses fichiers Google Takeout.

## Outils Disponibles

### ⚙️ install_dependencies.ps1
**Script d'installation automatique des dépendances**

Script PowerShell intelligent qui vérifie et installe automatiquement toutes les dépendances nécessaires.

**Fonctionnalités principales :**
- Vérification de l'installation de Python et pip
- Installation automatique des paquets Python requis (Pillow, piexif, humanize)
- Installation de FFmpeg via imageio_ffmpeg pour le traitement vidéo
- Gestion des erreurs et rapports détaillés
- Support des installations avec/sans droits d'administration
- Possibilité de forcer la mise à jour des paquets

**Utilisation :** Lancez `.\install_dependencies.ps1` au début pour installer toutes les dépendances automatiquement.

---

### 🚀 main_menu.py
**Lanceur principal des outils Takeout**

Interface graphique centrale pour accéder à tous les outils du projet depuis un menu unifié.

**Fonctionnalités principales :**
- Menu principal avec boutons pour lancer chaque outil
- Accès direct à la documentation (README.md)
- Lancement des outils dans des processus séparés
- Interface claire avec descriptions des fonctionnalités de chaque outil
- Gestion d'erreurs si les outils ne sont pas trouvés

**Utilisation :** Point d'entrée principal du projet - lancez `python main_menu.py` pour accéder à tous les outils.

---

### 📁 TkFolderMergeTool.py
**Outil de fusion de dossiers dupliqués**

Application GUI Tkinter pour fusionner des sous-dossiers dupliqués provenant de différentes sources dans un dossier de destination unique.

**Fonctionnalités principales :**
- Recherche récursive de sous-dossiers portant un nom spécifique dans un dossier source
- Fusion de plusieurs dossiers identiques en préservant la structure relative des fichiers
- Mode "Copier" ou "Déplacer" les fichiers
- Résolution automatique des conflits de noms de fichiers (ajout de suffixes numériques)
- Interface graphique avec barre de progression et journalisation détaillée
- Traitement en arrière-plan avec possibilité d'annulation

**Utilisation typique :** Fusionner des dossiers "Photos" ou "Images" provenant de différentes archives Takeout.

---

### 📊 folder_size_viewer.py
**Visualiseur de taille de dossiers**

Application GUI simple pour analyser la taille et le contenu des dossiers.

**Fonctionnalités principales :**
- Sélection interactive de dossiers via navigateur de fichiers
- Calcul récursif de la taille totale des dossiers
- Comptage des fichiers et sous-dossiers
- Affichage des tailles en format humain (KB, MB, GB) avec la bibliothèque `humanize`
- Option pour inclure/exclure les fichiers cachés (commençant par '.')
- Calcul asynchrone pour les gros volumes de données
- Barre de progression pendant l'analyse

**Utilisation typique :** Évaluer la taille des archives Takeout avant traitement ou analyser l'espace disque utilisé.

---

### 🖼️ image_metadata_restore.py
**Restaureur de métadonnées photos**

Application GUI pour restaurer les métadonnées EXIF des photos depuis les fichiers JSON de Google Takeout.

**Fonctionnalités principales :**
- Lecture des métadonnées depuis les fichiers JSON accompagnant les photos
- Extraction des informations : date/heure de prise, coordonnées GPS, informations appareil photo, description
- Renommage automatique des fichiers selon la date de capture (format YYYY-MM-DD_HHMMSS)
- Incorporation des métadonnées EXIF directement dans les fichiers JPEG
- Support des formats : JPG, JPEG, PNG, HEIC
- Interface graphique avec journalisation détaillée et barre de progression
- Préservation de la structure des dossiers lors de la copie

**Dépendances :** PIL (Pillow), piexif

---

### 🎥 video_metadata_restore.py
**Restaureur de métadonnées vidéos**

Application GUI pour restaurer les métadonnées des vidéos depuis les fichiers JSON de Google Takeout.

**Fonctionnalités principales :**
- Lecture des métadonnées depuis les fichiers JSON accompagnant les vidéos
- Extraction des informations : date/heure de création, coordonnées GPS, titre, description, informations appareil
- Renommage automatique des fichiers selon la date de création (format YYYY-MM-DD_HHMMSS)
- Incorporation des métadonnées directement dans les fichiers vidéo via FFmpeg
- Mise à jour des horodatages système des fichiers
- Support des formats : MP4, MOV, AVI, MKV, M4V, 3GP
- Détection automatique de FFmpeg (incluant la version bundle avec imageio_ffmpeg)
- Interface graphique avec journalisation détaillée et barre de progression

**Dépendances optionnelles :** FFmpeg (auto-détecté), imageio_ffmpeg

---

### 📖 README.md
**Documentation complète du projet**

Fichier de documentation Markdown contenant :
- Description détaillée de chaque outil et ses fonctionnalités
- Instructions d'installation et prérequis
- Guide d'utilisation générale
- Structure du projet
- Formats supportés par chaque outil

**Utilisation :** Ouvrez ce fichier pour consulter la documentation ou utilisez le bouton dans main_menu.py.

---

## Structure du Projet

```
takeout/
├── README.md                           # Documentation du projet
├── install_dependencies.ps1            # Script d'installation automatique
├── main_menu.py                       # Lanceur principal (point d'entrée)
├── TkFolderMergeTool.py              # Outil de fusion de dossiers
├── folder_size_viewer.py             # Visualiseur de tailles
├── image_metadata_restore.py         # Restauration métadonnées photos
├── video_metadata_restore.py         # Restauration métadonnées vidéos
├── non trie/                         # Dossier pour fichiers non triés
├── renomme/                          # Dossier pour fichiers renommés
└── trie/                             # Dossier pour fichiers triés
```

## Prérequis

- **Windows 10/11**
- **PowerShell 5.1+** (inclus avec Windows)
- **Python 3.10+** (installé automatiquement par le script si manquant)

**Toutes les autres dépendances sont installées automatiquement par le script `install_dependencies.ps1`.**

## Utilisation Générale

**Démarrage :** Lancez `python main_menu.py` pour accéder au menu principal.

1. **Analyse préalable** : Utilisez `folder_size_viewer.py` pour évaluer la taille des archives Takeout
2. **Fusion de dossiers** : Utilisez `TkFolderMergeTool.py` pour consolider des dossiers dupliqués
3. **Restauration des métadonnées** :
   - Photos : `image_metadata_restore.py`
   - Vidéos : `video_metadata_restore.py`
4. **Organisation** : Les fichiers traités sont placés dans les dossiers `renomme/` et `trie/`

**Via le menu principal :** Tous les outils sont accessibles depuis l'interface de `main_menu.py`.

## Formats Supportés

### Photos
- JPG, JPEG, PNG, HEIC avec métadonnées EXIF

### Vidéos
- MP4, MOV, AVI, MKV, M4V, 3GP avec métadonnées intégrées

Tous les outils préservent la structure relative des dossiers lors du traitement.
