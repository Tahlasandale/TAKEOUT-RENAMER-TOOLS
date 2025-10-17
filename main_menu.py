#!/usr/bin/env python3
"""
Takeout Tools Launcher - Menu principal
Lanceur GUI pour accéder aux outils de traitement Google Takeout
"""

import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import sys
import os
import webbrowser
from pathlib import Path


class TakeoutToolsLauncher:
    """Lanceur principal pour les outils Takeout."""

    def __init__(self, root):
        self.root = root
        self.root.title("Takeout Tools Launcher")
        self.root.geometry("700x600")
        self.root.minsize(600, 500)  # Taille minimale
        self.root.resizable(True, True)  # Rendre redimensionnable

        # Chemin du projet
        self.project_path = Path(__file__).parent

        self.setup_ui()

    def setup_ui(self):
        """Configure l'interface utilisateur."""
        # Configuration responsive de la fenêtre principale
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # Frame principal avec padding adaptatif
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configuration responsive du frame principal
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)  # La section outils peut s'étendre

        # Titre
        title_label = ttk.Label(main_frame,
                               text="🛠️ Takeout Tools Launcher",
                               font=('Arial', 18, 'bold'))
        title_label.grid(row=0, column=0, pady=(0, 10), sticky=tk.W)

        # Sous-titre
        subtitle_label = ttk.Label(main_frame,
                                  text="Outils pour traiter et organiser vos archives Google Takeout",
                                  font=('Arial', 10))
        subtitle_label.grid(row=1, column=0, pady=(0, 30), sticky=tk.W)

        # Section outils
        tools_label = ttk.Label(main_frame, text="📂 Outils Disponibles",
                               font=('Arial', 12, 'bold'))
        tools_label.grid(row=2, column=0, pady=(0, 15), sticky=tk.W)

        # Frame pour les boutons d'outils avec expansion verticale
        tools_frame = ttk.LabelFrame(main_frame, text="Outils de Traitement", padding="15")
        tools_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 20))

        # Configuration responsive du frame outils
        tools_frame.columnconfigure(0, weight=1)

        # Boutons pour chaque outil et documentation
        tools_data = [
            ("📁 Fusion de Dossiers", "TkFolderMergeTool.py",
             "Fusionner des dossiers dupliqués provenant\ndifférentes archives Takeout"),

            ("📊 Analyseur de Tailles", "folder_size_viewer.py",
             "Analyser la taille et le contenu des dossiers\nTakeout avant traitement"),

            ("🖼️ Restauration Photos", "image_metadata_restore.py",
             "Restaurer les métadonnées EXIF des photos\ndepuis les fichiers JSON Takeout"),

            ("🎥 Restauration Vidéos", "video_metadata_restore.py",
             "Restaurer les métadonnées des vidéos\ndepuis les fichiers JSON Takeout"),

            ("📖 Documentation", "README.md",
             "Consulter la documentation complète\ndu projet et de chaque outil")
        ]

        for i, (label, filename, description) in enumerate(tools_data):
            btn_frame = ttk.Frame(tools_frame)
            btn_frame.grid(row=i, column=0, pady=5, sticky=(tk.W, tk.E))

            # Configuration responsive du frame bouton
            btn_frame.columnconfigure(0, weight=1)

            if filename.endswith('.md'):
                # Bouton spécial pour le README
                btn = ttk.Button(btn_frame, text=f"{label}\n{description}",
                               command=self.open_readme)
            else:
                # Boutons normaux pour les outils
                btn = ttk.Button(btn_frame, text=f"{label}\n{description}",
                               command=lambda f=filename: self.launch_tool(f))
            btn.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))

        # Boutons de contrôle (alignés en bas)
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=4, column=0, pady=(20, 0), sticky=(tk.W, tk.E))

        # Configuration pour espacer les boutons
        control_frame.columnconfigure(0, weight=1)

        ttk.Button(control_frame, text="ℹ️ À propos", command=self.show_about).grid(row=0, column=0, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="✕ Quitter", command=self.root.quit).grid(row=0, column=1, sticky=tk.E, padx=5)

    def launch_tool(self, tool_filename):
        """Lance un outil spécifique."""
        tool_path = self.project_path / tool_filename

        if not tool_path.exists():
            messagebox.showerror("Erreur",
                               f"L'outil '{tool_filename}' n'a pas été trouvé.\n"
                               f"Chemin attendu : {tool_path}")
            return

        try:
            # Lance l'outil dans un processus séparé
            subprocess.Popen([sys.executable, str(tool_path)])
            # Plus de popup de confirmation - seulement en cas d'erreur
        except Exception as e:
            messagebox.showerror("Erreur",
                               f"Impossible de lancer l'outil '{tool_filename}' :\n{str(e)}")

    def open_readme(self):
        """Ouvre le fichier README."""
        readme_path = self.project_path / "README.md"

        if not readme_path.exists():
            messagebox.showerror("Erreur",
                               f"Le fichier README.md n'a pas été trouvé.\n"
                               f"Chemin attendu : {readme_path}")
            return

        try:
            # Essaie d'ouvrir avec l'éditeur par défaut
            if os.name == 'nt':  # Windows
                os.startfile(str(readme_path))
            else:  # Linux/Mac
                subprocess.run(['xdg-open', str(readme_path)])
        except Exception as e:
            # Fallback : ouvre dans le navigateur web
            try:
                webbrowser.open(str(readme_path))
            except:
                messagebox.showerror("Erreur",
                                   f"Impossible d'ouvrir le README :\n{str(e)}\n\n"
                                   f"Le fichier se trouve dans : {readme_path}")

    def show_about(self):
        """Affiche les informations sur l'application."""
        about_text = f"""
Takeout Tools Launcher v1.0

Lanceur principal pour les outils de traitement
des archives Google Takeout.

Outils disponibles :
• Fusion de dossiers dupliqués
• Analyseur de taille de dossiers
• Restauration de métadonnées photos
• Restauration de métadonnées vidéos

Projet : {self.project_path}

Créé pour faciliter le traitement des exports Google Takeout.
        """

        messagebox.showinfo("À propos", about_text.strip())


def main():
    """Point d'entrée principal."""
    root = tk.Tk()
    app = TakeoutToolsLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()
