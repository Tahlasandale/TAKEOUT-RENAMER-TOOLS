#Requires -Version 5.1

<#
.SYNOPSIS
    Script d'installation automatique des dépendances pour Takeout Tools

.DESCRIPTION
    Ce script vérifie et installe automatiquement toutes les dépendances
    nécessaires pour faire fonctionner la suite Takeout Tools.

.REQUIREMENTS
    - Windows PowerShell 5.1+
    - Droits d'administration pour certaines installations
#>

param(
    [switch]$Force,
    [switch]$SkipFFmpeg
)

# Configuration
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# Fonction pour écrire des messages colorés
function Write-ColoredMessage {
    param(
        [string]$Message,
        [string]$Color = "White"
    )
    Write-Host $Message -ForegroundColor $Color
}

function Write-Header {
    param([string]$Title)
    Write-Host "`n$Title" -ForegroundColor Cyan
    Write-Host ("=" * $Title.Length) -ForegroundColor Cyan
}

function Test-Command {
    param([string]$Command)
    try {
        $null = Get-Command $Command -ErrorAction Stop
        return $true
    }
    catch {
        return $false
    }
}

function Install-PythonPackage {
    param(
        [string]$PackageName,
        [string]$Description = "",
        [switch]$Optional
    )

    Write-ColoredMessage "Vérification de $PackageName..." -Color Yellow

    try {
        $result = & python -c 'import $PackageName; print("OK")' 2>$null
        if ($result -eq "OK") {
            Write-ColoredMessage "✓ $PackageName est déjà installé" -Color Green
            return $true
        }
    }
    catch {
        # Le package n'est pas installé
    }

    Write-ColoredMessage "Installation de $PackageName..." -Color Yellow

    try {
        if ($Description) {
            Write-ColoredMessage "  → $Description" -Color Gray
        }

        $installResult = & python -m pip install $PackageName --quiet --disable-pip-version-check
        if ($LASTEXITCODE -eq 0) {
            # Vérifier que l'installation a réussi
            $verifyResult = & python -c 'import $PackageName; print("OK")' 2>$null
            if ($verifyResult -eq "OK") {
                Write-ColoredMessage "✓ $PackageName installé avec succès" -Color Green
                return $true
            }
            else {
                throw "Vérification échouée après installation"
            }
        }
        else {
            throw "Échec de l'installation (code: $LASTEXITCODE)"
        }
    }
    catch {
        if ($Optional) {
            Write-ColoredMessage "⚠ Échec de l'installation de $PackageName (optionnel)" -Color Yellow
            return $false
        }
        else {
            Write-ColoredMessage "✗ Échec de l'installation de $PackageName : $($_.Exception.Message)" -Color Red
            throw
        }
    }
}

function Install-TakeoutDependencies {
    Write-Header "Takeout Tools - Installation des Dépendances"

    Write-ColoredMessage "Ce script va vérifier et installer les dépendances nécessaires." -Color White
    Write-ColoredMessage "Droits d'administration recommandés pour certaines installations.`n" -Color Gray

    # Vérifier Python
    Write-Header "1. Vérification de Python"
    if (-not (Test-Command "python")) {
        Write-ColoredMessage "✗ Python n'est pas installé ou n'est pas dans le PATH" -Color Red
        Write-ColoredMessage "Veuillez installer Python depuis https://python.org" -Color Yellow
        Write-ColoredMessage "Assurez-vous d'ajouter Python au PATH lors de l'installation." -Color Yellow
        exit 1
    }

    # Vérifier la version de Python
    try {
        $pythonVersion = & python --version 2>$null
        Write-ColoredMessage "✓ $pythonVersion détecté" -Color Green
    }
    catch {
        Write-ColoredMessage "✗ Impossible de déterminer la version de Python" -Color Red
        exit 1
    }

    # Vérifier pip
    Write-Header "2. Vérification de pip"
    if (-not (Test-Command "pip")) {
        Write-ColoredMessage "✗ pip n'est pas disponible" -Color Red
        Write-ColoredMessage "Tentative d'utilisation de python -m pip..." -Color Yellow

        try {
            $pipVersion = & python -m pip --version 2>$null
            Write-ColoredMessage "✓ pip disponible via python -m pip" -Color Green
            $usePythonMPip = $true
        }
        catch {
            Write-ColoredMessage "✗ pip n'est pas disponible" -Color Red
            Write-ColoredMessage "Veuillez réinstaller Python avec pip inclus." -Color Yellow
            exit 1
        }
    }
    else {
        try {
            $pipVersion = & pip --version 2>$null
            Write-ColoredMessage "✓ $pipVersion détecté" -Color Green
        }
        catch {
            Write-ColoredMessage "✗ pip détecté mais ne fonctionne pas" -Color Red
            exit 1
        }
    }

    # Mettre à jour pip si demandé
    if ($Force) {
        Write-Header "3. Mise à jour de pip"
        Write-ColoredMessage "Mise à jour forcée de pip..." -Color Yellow

        try {
            if ($usePythonMPip) {
                & python -m pip install --upgrade pip --quiet --disable-pip-version-check
            }
            else {
                & pip install --upgrade pip --quiet --disable-pip-version-check
            }

            if ($LASTEXITCODE -eq 0) {
                Write-ColoredMessage "✓ pip mis à jour" -Color Green
            }
            else {
                Write-ColoredMessage "⚠ Échec de la mise à jour de pip (continuer...)" -Color Yellow
            }
        }
        catch {
            Write-ColoredMessage "⚠ Erreur lors de la mise à jour de pip (continuer...)" -Color Yellow
        }
    }

    # Installation des dépendances
    Write-Header "4. Installation des dépendances Python"

    # Dépendances obligatoires
    $installedPackages = @()

    # Pillow (PIL) - obligatoire pour les images
    if (Install-PythonPackage -PackageName "Pillow" -Description "Bibliothèque de traitement d'images pour restaurer les métadonnées EXIF") {
        $installedPackages += "Pillow"
    }

    # piexif - obligatoire pour les métadonnées EXIF
    if (Install-PythonPackage -PackageName "piexif" -Description "Bibliothèque pour lire/écrire les métadonnées EXIF") {
        $installedPackages += "piexif"
    }

    # Dépendances optionnelles
    Write-Header "5. Installation des dépendances optionnelles"

    # humanize - optionnel pour l'affichage des tailles
    if (Install-PythonPackage -PackageName "humanize" -Description "Améliore l'affichage des tailles de fichiers (optionnel)" -Optional) {
        $installedPackages += "humanize"
    }

    # imageio-ffmpeg - pour FFmpeg
    if (-not $SkipFFmpeg) {
        Write-ColoredMessage "Vérification de FFmpeg..." -Color Yellow

        # Vérifier si FFmpeg est déjà dans le PATH
        $ffmpegAvailable = Test-Command "ffmpeg"

        if (-not $ffmpegAvailable) {
            Write-ColoredMessage "FFmpeg n'est pas dans le PATH système." -Color Yellow
            Write-ColoredMessage "Installation via imageio_ffmpeg..." -Color Yellow

            if (Install-PythonPackage -PackageName "imageio-ffmpeg" -Description "Fournit FFmpeg pour le traitement vidéo (optionnel)" -Optional) {
                $installedPackages += "imageio-ffmpeg"

                # Tester FFmpeg via imageio_ffmpeg
                try {
                    $ffmpegTest = & python -c 'import imageio_ffmpeg; print("FFmpeg path:", imageio_ffmpeg.get_ffmpeg_exe())' 2>$null
                    Write-ColoredMessage "✓ FFmpeg disponible via imageio_ffmpeg" -Color Green
                }
                catch {
                    Write-ColoredMessage "⚠ FFmpeg via imageio_ffmpeg ne fonctionne pas" -Color Yellow
                }
            }
        }
        else {
            Write-ColoredMessage "✓ FFmpeg déjà disponible dans le PATH" -Color Green
        }
    }

    # Résumé
    Write-Header "Installation Terminée"

    if ($installedPackages.Count -gt 0) {
        Write-ColoredMessage "Paquets installés avec succès :" -Color Green
        foreach ($package in $installedPackages) {
            Write-ColoredMessage "  • $package" -Color Green
        }
    }
    else {
        Write-ColoredMessage "Toutes les dépendances étaient déjà installées." -Color Green
    }

    Write-ColoredMessage "`n🎉 Installation terminée !" -Color Green
    Write-ColoredMessage "Vous pouvez maintenant lancer vos outils Takeout :" -Color White
    Write-ColoredMessage "  python main_menu.py" -Color Cyan

    if (-not $SkipFFmpeg) {
        Write-ColoredMessage "`n💡 Note: FFmpeg améliore le traitement des vidéos." -Color Gray
        Write-ColoredMessage "   Si vous voulez FFmpeg dans le PATH système, téléchargez-le depuis :" -Color Gray
        Write-ColoredMessage "   https://ffmpeg.org/download.html" -Color Gray
    }
}

# Point d'entrée
try {
    Install-TakeoutDependencies
}
catch {
    Write-ColoredMessage "`n❌ Erreur fatale: $($_.Exception.Message)" -Color Red
    Write-ColoredMessage "L'installation a échoué. Vérifiez les messages d'erreur ci-dessus." -Color Red
    exit 1
}
