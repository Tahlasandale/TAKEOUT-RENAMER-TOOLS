#!/usr/bin/env python3
"""
VideoMetaRestorerGUI - Google Takeout Video Metadata Restorer
A single-file Tkinter application to restore video metadata from Google Takeout exports.
"""

import os
import json
import shutil
import threading
import queue
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Tuple
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import imageio_ffmpeg
except ImportError:
    imageio_ffmpeg = None


class VideoMetaRestorerGUI:
    """Main application class for Video Metadata Restorer."""
    
    SUPPORTED_FORMATS = {'.mp4', '.mov', '.avi', '.mkv', '.m4v', '.3gp'}
    
    def __init__(self, root):
        self.root = root
        self.root.title("VideoMetaRestorerGUI - Google Takeout Processor")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Variables
        self.input_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.is_processing = False
        self.cancel_requested = False
        self.task_queue = queue.Queue()
        
        # FFmpeg path
        self.ffmpeg_path = None
        if imageio_ffmpeg:
            try:
                self.ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                pass
        
        # Statistics
        self.stats = {
            'total': 0,
            'processed': 0,
            'renamed': 0,
            'failed': 0,
            'skipped': 0
        }
        
        self.setup_ui()
        self.check_ffmpeg()
        
    def setup_ui(self):
        """Create and configure UI elements."""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="🐍 Video Metadata Restorer", 
                                font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Input folder selection
        ttk.Label(main_frame, text="Input Folder:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.input_folder, width=50).grid(
            row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(main_frame, text="Browse...", command=self.select_input_folder).grid(
            row=1, column=2, pady=5)
        
        # Output folder selection
        ttk.Label(main_frame, text="Output Folder:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.output_folder, width=50).grid(
            row=2, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(main_frame, text="Browse...", command=self.select_output_folder).grid(
            row=2, column=2, pady=5)
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=3, pady=15)
        
        self.start_button = ttk.Button(button_frame, text="▶ Start Processing", 
                                       command=self.start_processing, width=20)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.cancel_button = ttk.Button(button_frame, text="⏹ Cancel", 
                                        command=self.cancel_processing, 
                                        state=tk.DISABLED, width=15)
        self.cancel_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="✕ Exit", command=self.exit_app, width=15).pack(
            side=tk.LEFT, padx=5)
        
        # Progress bar
        progress_frame = ttk.LabelFrame(main_frame, text="Progress", padding="10")
        progress_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N), pady=10)
        progress_frame.columnconfigure(0, weight=1)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, 
                                           maximum=100, mode='determinate')
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.status_label = ttk.Label(progress_frame, text="Ready to process", 
                                      foreground="blue")
        self.status_label.grid(row=1, column=0, sticky=tk.W)
        
        # Log area
        log_frame = ttk.LabelFrame(main_frame, text="Processing Log", padding="10")
        log_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = tk.Text(log_frame, height=15, wrap=tk.WORD, 
                               font=('Consolas', 9), bg='#f5f5f5')
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # Configure text tags for colored output
        self.log_text.tag_config("info", foreground="black")
        self.log_text.tag_config("success", foreground="green")
        self.log_text.tag_config("warning", foreground="orange")
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("header", foreground="blue", font=('Consolas', 9, 'bold'))
        
    def log(self, message: str, level: str = "info"):
        """Add message to log with timestamp and color coding."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {message}\n"
        self.log_text.insert(tk.END, formatted_msg, level)
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def select_input_folder(self):
        """Open dialog to select input folder."""
        folder = filedialog.askdirectory(title="Select Google Takeout Input Folder")
        if folder:
            self.input_folder.set(folder)
            self.log(f"Input folder selected: {folder}", "info")
            
    def select_output_folder(self):
        """Open dialog to select output folder."""
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_folder.set(folder)
            self.log(f"Output folder selected: {folder}", "info")
            
    def check_ffmpeg(self):
        """Check if ffmpeg is available."""
        if self.ffmpeg_path:
            try:
                subprocess.run([self.ffmpeg_path, '-version'], capture_output=True, check=True)
                self.ffmpeg_available = True
                self.log("✓ FFmpeg detected - metadata embedding enabled", "success")
            except (subprocess.CalledProcessError, FileNotFoundError):
                self.ffmpeg_available = False
                self.log("⚠ FFmpeg not found - will only update file timestamps", "warning")
        else:
            # Try system ffmpeg
            try:
                subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
                self.ffmpeg_path = 'ffmpeg'
                self.ffmpeg_available = True
                self.log("✓ FFmpeg detected - metadata embedding enabled", "success")
            except (subprocess.CalledProcessError, FileNotFoundError):
                self.ffmpeg_available = False
                self.log("⚠ FFmpeg not found - will only update file timestamps", "warning")
            
    def start_processing(self):
        """Start the video processing in a background thread."""
        if not self.input_folder.get():
            messagebox.showwarning("Input Required", "Please select an input folder.")
            return
        if not self.output_folder.get():
            messagebox.showwarning("Output Required", "Please select an output folder.")
            return
            
        if not os.path.exists(self.input_folder.get()):
            messagebox.showerror("Error", "Input folder does not exist.")
            return
            
        # Reset statistics
        self.stats = {k: 0 for k in self.stats}
        self.cancel_requested = False
        self.is_processing = True
        
        # Update UI state
        self.start_button.config(state=tk.DISABLED)
        self.cancel_button.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log("=" * 60, "header")
        self.log("Starting Video Metadata Restoration Process", "header")
        self.log("=" * 60, "header")
        
        # Start processing thread
        thread = threading.Thread(target=self.process_videos, daemon=True)
        thread.start()
        
    def cancel_processing(self):
        """Request cancellation of processing."""
        self.cancel_requested = True
        self.log("Cancellation requested... finishing current file", "warning")
        self.cancel_button.config(state=tk.DISABLED)
        
    def process_videos(self):
        """Main processing function running in background thread."""
        try:
            input_path = Path(self.input_folder.get())
            output_path = Path(self.output_folder.get())
            
            # Create output directory
            output_path.mkdir(parents=True, exist_ok=True)
            
            # Scan for videos and JSON files
            self.update_status("Scanning for videos...")
            video_files = self.scan_videos(input_path)
            self.stats['total'] = len(video_files)
            
            self.log(f"Found {len(video_files)} video files to process", "info")
            
            if len(video_files) == 0:
                self.log("No supported video files found in input folder", "warning")
                self.processing_complete()
                return
            
            # Process each video
            for idx, (video_path, json_path) in enumerate(video_files, 1):
                if self.cancel_requested:
                    self.log("Processing cancelled by user", "warning")
                    break
                    
                progress = (idx / len(video_files)) * 100
                self.progress_var.set(progress)
                self.update_status(f"Processing {idx}/{len(video_files)}: {video_path.name}")
                
                try:
                    self.process_single_video(video_path, json_path, input_path, output_path)
                    self.stats['processed'] += 1
                except Exception as e:
                    self.log(f"✗ Failed to process {video_path.name}: {str(e)}", "error")
                    self.stats['failed'] += 1
                    
            self.processing_complete()
            
        except Exception as e:
            self.log(f"Critical error: {str(e)}", "error")
            self.processing_complete()
            
    def scan_videos(self, root_path: Path) -> list:
        """Recursively scan for video files and match with JSON metadata."""
        video_files = []
        
        for item in root_path.rglob('*'):
            if item.is_file() and item.suffix.lower() in self.SUPPORTED_FORMATS:
                # Look for corresponding JSON file
                json_path = item.with_suffix(item.suffix + '.json')
                if not json_path.exists():
                    # Try alternative naming (sometimes Takeout uses different patterns)
                    json_path = item.parent / f"{item.stem}.json"
                    
                if json_path.exists():
                    video_files.append((item, json_path))
                else:
                    video_files.append((item, None))
                    
        return video_files
        
    def process_single_video(self, video_path: Path, json_path: Optional[Path], 
                            src_root: Path, dst_root: Path):
        """Process a single video file: extract metadata, rename, and copy."""
        
        # Read metadata from JSON if available
        metadata = {}
        if json_path and json_path.exists():
            metadata = self.read_takeout_json(json_path)
            
        # Generate new filename
        new_name = self.generate_filename(metadata, video_path)
        
        # Calculate relative path to preserve directory structure
        try:
            rel_path = video_path.parent.relative_to(src_root)
        except ValueError:
            rel_path = Path('.')
            
        # Create destination directory
        dest_dir = dst_root / rel_path
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        # Ensure unique filename
        dest_path = self.ensure_unique_filename(dest_dir, new_name)
        
        # Copy video file
        self.log(f"  Copying: {video_path.name} → {dest_path.name}", "info")
        shutil.copy2(video_path, dest_path)
        
        # Update metadata
        if metadata:
            self.update_video_metadata(dest_path, metadata)
            self.stats['renamed'] += 1
            self.log(f"  ✓ Metadata restored for {dest_path.name}", "success")
        else:
            self.stats['skipped'] += 1
            self.log(f"  ⚠ No metadata found for {video_path.name}", "warning")
            
    def read_takeout_json(self, json_path: Path) -> dict:
        """Extract metadata from Google Takeout JSON file."""
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            metadata = {}
            
            # Extract timestamp
            if 'creationTime' in data:
                timestamp = data['creationTime'].get('timestamp')
                if timestamp:
                    metadata['timestamp'] = int(timestamp)
            elif 'photoTakenTime' in data:
                timestamp = data['photoTakenTime'].get('timestamp')
                if timestamp:
                    metadata['timestamp'] = int(timestamp)
                    
            # Extract GPS coordinates
            if 'geoData' in data:
                geo = data['geoData']
                if 'latitude' in geo and 'longitude' in geo:
                    metadata['latitude'] = geo['latitude']
                    metadata['longitude'] = geo['longitude']
                    
            # Extract title/description
            if 'title' in data:
                metadata['title'] = data['title']
            if 'description' in data:
                metadata['description'] = data['description']
                
            # Extract device info
            if 'deviceType' in data:
                metadata['device'] = data['deviceType']
                
            return metadata
            
        except Exception as e:
            self.log(f"  Warning: Could not parse JSON {json_path.name}: {str(e)}", "warning")
            return {}
            
    def generate_filename(self, metadata: dict, original_path: Path) -> str:
        """Generate standardized filename based on metadata timestamp."""
        
        if 'timestamp' in metadata:
            dt = datetime.fromtimestamp(metadata['timestamp'])
            date_str = dt.strftime("%Y-%m-%d_%H%M%S")
            original_stem = original_path.stem
            # Remove common Takeout suffixes
            for suffix in ['.mp4', '.mov', '.json', '(1)', '(2)']:
                original_stem = original_stem.replace(suffix, '')
            original_stem = original_stem.strip('_-. ')
            
            if original_stem:
                new_name = f"{date_str}_{original_stem}{original_path.suffix}"
            else:
                new_name = f"{date_str}{original_path.suffix}"
        else:
            # Fallback to original name if no timestamp
            new_name = original_path.name
            
        return new_name
        
    def ensure_unique_filename(self, directory: Path, filename: str) -> Path:
        """Ensure filename is unique by adding suffix if necessary."""
        dest_path = directory / filename
        
        if not dest_path.exists():
            return dest_path
            
        # Add numeric suffix
        stem = Path(filename).stem
        ext = Path(filename).suffix
        counter = 1
        
        while dest_path.exists():
            new_filename = f"{stem}_{counter}{ext}"
            dest_path = directory / new_filename
            counter += 1
            
        return dest_path
        
    def update_video_metadata(self, video_path: Path, metadata: dict):
        """Update video file metadata using ffmpeg or file system timestamps."""
        
        # Update file system timestamps
        if 'timestamp' in metadata:
            timestamp = metadata['timestamp']
            os.utime(video_path, (timestamp, timestamp))
            
        # Embed metadata using ffmpeg if available
        if self.ffmpeg_available and metadata:
            try:
                temp_path = video_path.with_suffix('.tmp' + video_path.suffix)
                
                ffmpeg_cmd = [
                    self.ffmpeg_path, '-i', str(video_path),
                    '-c', 'copy',
                    '-map_metadata', '0',
                ]
                
                # Add metadata flags
                if 'timestamp' in metadata:
                    dt = datetime.fromtimestamp(metadata['timestamp'])
                    ffmpeg_cmd.extend(['-metadata', f'creation_time={dt.isoformat()}'])
                    
                if 'title' in metadata:
                    ffmpeg_cmd.extend(['-metadata', f'title={metadata["title"]}'])
                    
                if 'description' in metadata:
                    ffmpeg_cmd.extend(['-metadata', f'comment={metadata["description"]}'])
                    
                if 'latitude' in metadata and 'longitude' in metadata:
                    location = f"{metadata['latitude']},{metadata['longitude']}"
                    ffmpeg_cmd.extend(['-metadata', f'location={location}'])
                    
                ffmpeg_cmd.extend(['-y', str(temp_path)])
                
                # Run ffmpeg
                result = subprocess.run(ffmpeg_cmd, capture_output=True, timeout=30)
                
                if result.returncode == 0 and temp_path.exists():
                    shutil.move(temp_path, video_path)
                else:
                    if temp_path.exists():
                        temp_path.unlink()
                        
            except Exception as e:
                self.log(f"  Warning: FFmpeg metadata embedding failed: {str(e)}", "warning")
                if temp_path.exists():
                    temp_path.unlink()
                    
    def update_status(self, message: str):
        """Update status label."""
        self.status_label.config(text=message)
        self.root.update_idletasks()
        
    def processing_complete(self):
        """Handle completion of processing."""
        self.is_processing = False
        self.progress_var.set(100)
        
        # Log summary
        self.log("=" * 60, "header")
        self.log("Processing Complete!", "header")
        self.log("=" * 60, "header")
        self.log(f"Total videos found: {self.stats['total']}", "info")
        self.log(f"Successfully processed: {self.stats['processed']}", "success")
        self.log(f"With metadata restored: {self.stats['renamed']}", "success")
        self.log(f"Without metadata: {self.stats['skipped']}", "warning")
        self.log(f"Failed: {self.stats['failed']}", "error")
        
        self.update_status("Processing complete!")
        
        # Reset UI
        self.start_button.config(state=tk.NORMAL)
        self.cancel_button.config(state=tk.DISABLED)
        
        if self.stats['processed'] > 0:
            messagebox.showinfo("Success", 
                f"Processing complete!\n\n"
                f"Processed: {self.stats['processed']} videos\n"
                f"With metadata: {self.stats['renamed']}\n"
                f"Failed: {self.stats['failed']}")
                
    def exit_app(self):
        """Exit application with confirmation if processing."""
        if self.is_processing:
            if messagebox.askyesno("Confirm Exit", 
                                  "Processing is in progress. Are you sure you want to exit?"):
                self.cancel_requested = True
                self.root.quit()
        else:
            self.root.quit()


def main():
    """Main entry point."""
    root = tk.Tk()
    app = VideoMetaRestorerGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()