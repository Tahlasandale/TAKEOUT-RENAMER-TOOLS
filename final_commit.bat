@echo off
cd /d "C:\Users\Bison\Documents\dev\python\takeout"

REM Configurer Git
git config user.name "Jooo"
git config user.email "mixjojo2006@gmail.com"
git config core.autocrlf true

REM Ajouter tous les fichiers (y compris les nouveaux)
git add -A

REM Faire le commit final avec toutes les corrections
git commit -m "Final commit: Suite complète Takeout Renamer Tools

Fonctionnalités principales:
- Menu principal GUI responsive (main_menu.py) 
- Script d'installation automatique PowerShell (install_dependencies.ps1)
- Outil de fusion de dossiers dupliqués (TkFolderMergeTool.py)
- Analyseur de tailles de dossiers (folder_size_viewer.py)
- Restauration métadonnées photos EXIF (image_metadata_restore.py)
- Restauration métadonnées vidéos (video_metadata_restore.py)
- Documentation complète et mise à jour (README.md)

Améliorations techniques:
- Interface responsive et moderne sans popups inutiles
- Installation automatisée de toutes les dépendances Python
- Gestion d'erreurs robuste et messages colorés
- Support FFmpeg via imageio_ffmpeg
- Structure de projet optimisée

Corrections apportées:
- Syntaxe PowerShell corrigée pour les commandes Python
- Interface responsive avec redimensionnement dynamique
- Suppression des popups de confirmation pour une UX fluide
- Documentation restructurée avec présentation hiérarchique cohérente"

REM Pousser vers GitHub
git push -u origin main

echo.
echo ===========================================
echo     COMMIT FINAL RÉUSSI !
echo ===========================================
echo.
echo Repository: https://github.com/Tahlasandale/TAKEOUT-RENAMER-TOOLS
echo.
pause
