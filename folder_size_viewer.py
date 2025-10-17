import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import os
from pathlib import Path
import threading
import queue
import time

try:
    import humanize
    HAS_HUMANIZE = True
except ImportError:
    HAS_HUMANIZE = False

def format_size(size_bytes):
    if HAS_HUMANIZE:
        return humanize.naturalsize(size_bytes)
    else:
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} PB"

def count_items(path, include_hidden=False):
    total_dirs = 0
    total_files = 0
    try:
        for root, dirs, files in os.walk(path):
            if not include_hidden:
                dirs[:] = [d for d in dirs if not d.startswith('.')]
                files = [f for f in files if not f.startswith('.')]
            total_dirs += len(dirs)
            total_files += len(files)
    except (OSError, PermissionError):
        pass
    return total_dirs, total_files

class FolderSizeViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("Folder Size Viewer")
        self.folder_path = tk.StringVar()
        ttk.Label(root, text="Select Folder:").grid(row=0, column=0, padx=10, pady=10)
        ttk.Entry(root, textvariable=self.folder_path, width=50).grid(row=0, column=1, padx=10, pady=10)
        ttk.Button(root, text="Browse", command=self.browse_folder).grid(row=0, column=2, padx=10, pady=10)
        self.include_hidden = tk.BooleanVar()
        ttk.Checkbutton(root, text="Include hidden files/folders", variable=self.include_hidden).grid(row=1, column=0, columnspan=3, pady=10)
        ttk.Button(root, text="Calculate Size", command=self.start_calculation).grid(row=2, column=0, columnspan=3, pady=10)
        self.progress = ttk.Progressbar(root, orient="horizontal", mode="determinate")
        self.progress.grid(row=3, column=0, columnspan=3, padx=10, pady=10, sticky="ew")
        self.status = ttk.Label(root, text="Ready")
        self.status.grid(row=4, column=0, columnspan=3, pady=10)
        self.result = ttk.Label(root, text="")
        self.result.grid(row=5, column=0, columnspan=3, pady=10)
        self.progress_queue = queue.Queue()
        self.root.after(100, self.check_queue)

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_path.set(folder)

    def start_calculation(self):
        folder = self.folder_path.get()
        if not folder or not Path(folder).exists():
            messagebox.showerror("Error", "Please select a valid folder.")
            return
        self.progress['value'] = 0
        self.status['text'] = "Starting..."
        self.result['text'] = ""
        thread = threading.Thread(target=self.calculate_in_thread, args=(folder,))
        thread.start()

    def calculate_in_thread(self, folder):
        start_time = time.time()
        include_hidden = self.include_hidden.get()
        try:
            total_dirs, total_files = count_items(folder, include_hidden)
            total_size, file_count, folder_count = self.calculate_folder_size_with_progress(folder, total_dirs, include_hidden)
            end_time = time.time()
            self.progress_queue.put(('done', (total_size, file_count, folder_count, end_time - start_time)))
        except Exception as e:
            self.progress_queue.put(('error', str(e)))

    def calculate_folder_size_with_progress(self, path, total_dirs, include_hidden):
        total_size = 0
        file_count = 0
        folder_count = 0
        dirs_processed = 0
        try:
            for root, dirs, files in os.walk(path):
                if not include_hidden:
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                    files = [f for f in files if not f.startswith('.')]
                folder_count += len(dirs)
                for file in files:
                    try:
                        filepath = Path(root) / file
                        if filepath.exists():
                            total_size += filepath.stat().st_size
                            file_count += 1
                    except (OSError, PermissionError):
                        pass
                dirs_processed += 1
                progress = (dirs_processed / total_dirs) * 100 if total_dirs > 0 else 100
                self.progress_queue.put(('progress', progress))
                self.progress_queue.put(('status', f"Processing: {root}"))
        except (OSError, PermissionError):
            self.progress_queue.put(('error', f"Cannot access {path}"))
        return total_size, file_count, folder_count

    def check_queue(self):
        try:
            while True:
                msg = self.progress_queue.get_nowait()
                if msg[0] == 'progress':
                    self.progress['value'] = msg[1]
                elif msg[0] == 'status':
                    self.status['text'] = msg[1]
                elif msg[0] == 'done':
                    total_size, file_count, folder_count, duration = msg[1]
                    self.result['text'] = f"Size: {format_size(total_size)}\nFiles: {file_count}\nFolders: {folder_count}\nTime: {duration:.2f}s"
                elif msg[0] == 'error':
                    messagebox.showerror("Error", msg[1])
        except queue.Empty:
            pass
        self.root.after(100, self.check_queue)

def main():
    root = tk.Tk()
    app = FolderSizeViewer(root)
    root.mainloop()

if __name__ == "__main__":
    main()
