#!/usr/bin/env python3
"""
TkFolderMergeTool - GUI application for merging duplicate subfolders
Author: Auto-generated
Python: 3.10+
"""

import os
import shutil
import threading
import queue
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox


class FolderMergeTool:
    """Main application class for the Folder Merge Tool."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("TkFolderMergeTool - Merge Duplicate Subfolders")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # Variables
        self.source_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.folder_name = tk.StringVar()
        self.operation_mode = tk.StringVar(value="copy")
        
        # State
        self.is_running = False
        self.worker_thread = None
        self.progress_queue = queue.Queue()
        
        # Build UI
        self._create_widgets()
        self._start_queue_monitor()
        
    def _create_widgets(self):
        """Create and layout all UI components."""
        
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(5, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Folder Merge Tool", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 15))
        
        # Source folder selection
        ttk.Label(main_frame, text="Source Folder:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.source_path, width=50).grid(
            row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(main_frame, text="Browse...", command=self._browse_source).grid(
            row=1, column=2, padx=5, pady=5)
        
        # Target subfolder name
        ttk.Label(main_frame, text="Subfolder Name:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.folder_name, width=50).grid(
            row=2, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Label(main_frame, text="(e.g., 'images')").grid(row=2, column=2, padx=5, pady=5)
        
        # Output folder selection
        ttk.Label(main_frame, text="Output Folder:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.output_path, width=50).grid(
            row=3, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(main_frame, text="Browse...", command=self._browse_output).grid(
            row=3, column=2, padx=5, pady=5)
        
        # Operation mode
        mode_frame = ttk.Frame(main_frame)
        mode_frame.grid(row=4, column=0, columnspan=3, pady=10, sticky=tk.W)
        ttk.Label(mode_frame, text="Operation Mode:").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="Copy files", variable=self.operation_mode, 
                       value="copy").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="Move files", variable=self.operation_mode, 
                       value="move").pack(side=tk.LEFT, padx=10)
        
        # Log area
        log_frame = ttk.LabelFrame(main_frame, text="Operation Log", padding="5")
        log_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = tk.Text(log_frame, height=15, wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text['yscrollcommand'] = scrollbar.set
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='determinate', length=400)
        self.progress.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=8, column=0, columnspan=3, pady=10)
        
        self.start_btn = ttk.Button(button_frame, text="Start Merge", command=self._start_merge)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.cancel_btn = ttk.Button(button_frame, text="Cancel", command=self._cancel_merge, 
                                     state=tk.DISABLED)
        self.cancel_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Clear Log", command=self._clear_log).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Exit", command=self.root.quit).pack(side=tk.LEFT, padx=5)
        
    def _browse_source(self):
        """Open dialog to select source folder."""
        folder = filedialog.askdirectory(title="Select Source Folder")
        if folder:
            self.source_path.set(folder)
            
    def _browse_output(self):
        """Open dialog to select output folder."""
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_path.set(folder)
            
    def _log(self, message: str):
        """Add a message to the log area."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
    def _clear_log(self):
        """Clear the log text area."""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        
    def _update_status(self, status: str):
        """Update the status label."""
        self.status_label.config(text=status)
        
    def _validate_inputs(self) -> bool:
        """Validate user inputs before starting merge."""
        if not self.source_path.get():
            messagebox.showerror("Error", "Please select a source folder.")
            return False
            
        if not self.folder_name.get():
            messagebox.showerror("Error", "Please enter a subfolder name to search for.")
            return False
            
        if not self.output_path.get():
            messagebox.showerror("Error", "Please select an output folder.")
            return False
            
        if not Path(self.source_path.get()).exists():
            messagebox.showerror("Error", "Source folder does not exist.")
            return False
            
        return True
        
    def _start_merge(self):
        """Start the merge operation in a background thread."""
        if not self._validate_inputs():
            return
            
        if self.is_running:
            messagebox.showwarning("Warning", "An operation is already running.")
            return
            
        # Clear previous progress
        self.progress['value'] = 0
        self._clear_log()
        
        # Update UI state
        self.is_running = True
        self.start_btn.config(state=tk.DISABLED)
        self.cancel_btn.config(state=tk.NORMAL)
        self._update_status("Starting merge operation...")
        
        # Start worker thread
        self.worker_thread = threading.Thread(target=self._merge_worker, daemon=True)
        self.worker_thread.start()
        
    def _cancel_merge(self):
        """Cancel the ongoing merge operation."""
        if self.is_running:
            self.is_running = False
            self._log("❌ Cancellation requested... stopping safely.")
            self._update_status("Cancelling...")
            
    def _merge_worker(self):
        """Background worker that performs the actual merge operation."""
        try:
            source = Path(self.source_path.get())
            folder_name = self.folder_name.get()
            output_base = Path(self.output_path.get())
            is_move = self.operation_mode.get() == "move"
            
            # Find all matching subfolders
            self.progress_queue.put(("status", "Scanning for matching folders..."))
            self.progress_queue.put(("log", f"🔍 Scanning '{source}' for folders named '{folder_name}'..."))
            
            matching_folders = self._find_target_folders(source, folder_name)
            
            if not matching_folders:
                self.progress_queue.put(("log", f"ℹ️  No folders named '{folder_name}' found."))
                self.progress_queue.put(("complete", "No folders found."))
                return
                
            self.progress_queue.put(("log", f"✓ Found {len(matching_folders)} matching folder(s)."))
            
            # Create output folder
            output_folder = output_base / folder_name
            output_folder.mkdir(parents=True, exist_ok=True)
            self.progress_queue.put(("log", f"📁 Output folder: {output_folder}"))
            
            # Process each folder
            total_files = 0
            processed_files = 0
            
            for i, folder in enumerate(matching_folders):
                if not self.is_running:
                    break
                    
                self.progress_queue.put(("status", f"Processing folder {i+1} of {len(matching_folders)}..."))
                self.progress_queue.put(("log", f"\n📂 Processing: {folder}"))
                
                # Process all files in this folder
                for root, dirs, files in os.walk(folder):
                    if not self.is_running:
                        break
                        
                    for file in files:
                        if not self.is_running:
                            break
                            
                        src_file = Path(root) / file
                        # Preserve relative structure
                        rel_path = src_file.relative_to(folder)
                        dst_file = output_folder / rel_path
                        
                        # Create destination directory if needed
                        dst_file.parent.mkdir(parents=True, exist_ok=True)
                        
                        # Handle file conflicts
                        dst_file = self._resolve_conflict(dst_file)
                        
                        try:
                            if is_move:
                                shutil.move(str(src_file), str(dst_file))
                                action = "Moved"
                            else:
                                shutil.copy2(str(src_file), str(dst_file))
                                action = "Copied"
                                
                            processed_files += 1
                            self.progress_queue.put(("log", f"  ✓ {action}: {file}"))
                            
                        except Exception as e:
                            self.progress_queue.put(("log", f"  ⚠️  Error with {file}: {str(e)}"))
                
                # Update progress
                progress = int((i + 1) / len(matching_folders) * 100)
                self.progress_queue.put(("progress", progress))
            
            # Completion
            if self.is_running:
                mode_str = "moved" if is_move else "copied"
                self.progress_queue.put(("log", f"\n✅ Successfully {mode_str} {processed_files} file(s) from {len(matching_folders)} folder(s)."))
                self.progress_queue.put(("complete", f"Merge completed: {processed_files} files {mode_str}."))
            else:
                self.progress_queue.put(("complete", "Operation cancelled."))
                
        except Exception as e:
            self.progress_queue.put(("log", f"\n❌ Error: {str(e)}"))
            self.progress_queue.put(("error", str(e)))
            
    def _find_target_folders(self, root: Path, folder_name: str) -> List[Path]:
        """Recursively find all folders with the given name."""
        matches = []
        try:
            for item in root.rglob(folder_name):
                if item.is_dir():
                    matches.append(item)
        except PermissionError as e:
            self.progress_queue.put(("log", f"⚠️  Permission denied: {e}"))
        return matches
        
    def _resolve_conflict(self, dst_file: Path) -> Path:
        """Resolve filename conflicts by adding numeric suffixes."""
        if not dst_file.exists():
            return dst_file
            
        base = dst_file.stem
        ext = dst_file.suffix
        parent = dst_file.parent
        counter = 1
        
        while True:
            new_name = f"{base}_{counter}{ext}"
            new_path = parent / new_name
            if not new_path.exists():
                return new_path
            counter += 1
            
    def _start_queue_monitor(self):
        """Monitor the progress queue and update UI accordingly."""
        try:
            while True:
                msg_type, data = self.progress_queue.get_nowait()
                
                if msg_type == "log":
                    self._log(data)
                elif msg_type == "status":
                    self._update_status(data)
                elif msg_type == "progress":
                    self.progress['value'] = data
                elif msg_type == "complete":
                    self._update_status(data)
                    self._reset_ui()
                    messagebox.showinfo("Complete", data)
                elif msg_type == "error":
                    self._reset_ui()
                    messagebox.showerror("Error", f"An error occurred: {data}")
                    
        except queue.Empty:
            pass
            
        # Schedule next check
        self.root.after(100, self._start_queue_monitor)
        
    def _reset_ui(self):
        """Reset UI to ready state after operation completes."""
        self.is_running = False
        self.start_btn.config(state=tk.NORMAL)
        self.cancel_btn.config(state=tk.DISABLED)
        self.progress['value'] = 0


def main():
    """Main entry point for the application."""
    root = tk.Tk()
    app = FolderMergeTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()