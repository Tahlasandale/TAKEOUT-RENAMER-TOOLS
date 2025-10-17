@echo off
cd /d "C:\Users\Bison\Documents\dev\python\takeout"

REM Configurer Git
git config user.name "Jooo"
git config user.email "mixjojo2006@gmail.com"
git config core.autocrlf true

REM Ajouter le remote
git remote add origin https://github.com/Tahlasandale/TAKEOUT-RENAMER-TOOLS

REM Ajouter tous les fichiers
git add -A

REM Faire le commit
git commit -m "Initial commit: Suite d'outils Takeout Renamer

- Menu principal GUI (main_menu.py) pour accéder à tous les outils
- Script d'installation automatique des dépendances (install_dependencies.ps1)
- Outil de fusion de dossiers dupliqués (TkFolderMergeTool.py)
- Analyseur de tailles de dossiers (folder_size_viewer.py)
- Restauration de métadonnées photos (image_metadata_restore.py)
- Restauration de métadonnées vidéos (video_metadata_restore.py)
- Documentation complète (README.md)

Fonctionnalités principales:
- Installation automatisée de toutes les dépendances Python
- Interface responsive et moderne
- Traitement par lots des fichiers Google Takeout
- Restauration des métadonnées EXIF et vidéos
- Fusion intelligente de dossiers dupliqués
- Analyse de taille de dossiers avant traitement"

REM Pousser vers GitHub
git push -u origin main

echo Commit terminé!
pause
