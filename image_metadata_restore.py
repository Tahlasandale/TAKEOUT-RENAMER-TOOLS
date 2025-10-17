#!/usr/bin/env python3
"""
PhotoMetaRestorerGUI - Google Takeout Photo Metadata Restorer
Single-file Tkinter application to restore EXIF metadata from JSON sidecar files
"""

import os
import json
import shutil
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional, Tuple, List
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from queue import Queue

try:
    from PIL import Image
    import piexif
except ImportError:
    print("Required libraries not found. Please install:")
    print("pip install pillow piexif")
    exit(1)


class PhotoMetaRestorer:
    """Core logic for metadata restoration and photo processing"""
    
    SUPPORTED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.heic'}
    
    def __init__(self, log_callback=None, progress_callback=None):
        self.log_callback = log_callback
        self.progress_callback = progress_callback
        self.cancel_requested = False
        
    def log(self, message: str):
        """Send log message to callback"""
        if self.log_callback:
            self.log_callback(message)
    
    def update_progress(self, current: int, total: int):
        """Update progress bar"""
        if self.progress_callback:
            self.progress_callback(current, total)
    
    def is_supported_image(self, file_path: Path) -> bool:
        """Check if file is a supported image format"""
        return file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS
    
    def read_takeout_json(self, json_path: Path) -> Optional[Dict]:
        """Extract metadata from Google Takeout JSON file"""
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            metadata = {}
            
            # Extract timestamp
            if 'photoTakenTime' in data:
                timestamp = data['photoTakenTime'].get('timestamp')
                if timestamp:
                    metadata['datetime'] = datetime.fromtimestamp(int(timestamp))
            
            # Extract GPS coordinates
            if 'geoData' in data:
                geo = data['geoData']
                if 'latitude' in geo and 'longitude' in geo:
                    metadata['gps'] = {
                        'latitude': geo['latitude'],
                        'longitude': geo['longitude'],
                        'altitude': geo.get('altitude', 0)
                    }
            
            # Extract camera info
            if 'deviceInfo' in data:
                device = data['deviceInfo']
                metadata['camera'] = {
                    'make': device.get('manufacturer', ''),
                    'model': device.get('model', '')
                }
            
            # Extract description
            if 'description' in data:
                metadata['description'] = data['description']
            
            return metadata if metadata else None
            
        except Exception as e:
            self.log(f"⚠️  Error reading JSON {json_path.name}: {str(e)}")
            return None
    
    def generate_new_filename(self, metadata: Dict, original_name: str) -> str:
        """Generate new filename based on capture time"""
        if 'datetime' in metadata:
            dt = metadata['datetime']
            timestamp = dt.strftime('%Y-%m-%d_%H%M%S')
            base_name = Path(original_name).stem
            extension = Path(original_name).suffix
            return f"{timestamp}_{base_name}{extension}"
        return original_name
    
    def ensure_unique_name(self, output_dir: Path, filename: str) -> str:
        """Ensure filename is unique by adding suffix if needed"""
        target = output_dir / filename
        if not target.exists():
            return filename
        
        base = Path(filename).stem
        ext = Path(filename).suffix
        counter = 1
        
        while True:
            new_name = f"{base}_{counter}{ext}"
            if not (output_dir / new_name).exists():
                return new_name
            counter += 1
    
    def embed_exif_metadata(self, image_path: Path, metadata: Dict) -> bool:
        """Write EXIF metadata into image file"""
        try:
            # Only process JPEG files for EXIF writing
            if image_path.suffix.lower() not in {'.jpg', '.jpeg'}:
                return False
            
            img = Image.open(image_path)
            
            # Load existing EXIF or create new
            try:
                exif_dict = piexif.load(image_path)
            except:
                exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}}
            
            # Set datetime
            if 'datetime' in metadata:
                dt_str = metadata['datetime'].strftime('%Y:%m:%d %H:%M:%S')
                exif_dict['Exif'][piexif.ExifIFD.DateTimeOriginal] = dt_str.encode()
                exif_dict['Exif'][piexif.ExifIFD.DateTimeDigitized] = dt_str.encode()
                exif_dict['0th'][piexif.ImageIFD.DateTime] = dt_str.encode()
            
            # Set GPS data
            if 'gps' in metadata:
                gps = metadata['gps']
                lat = gps['latitude']
                lon = gps['longitude']
                
                # Convert to EXIF GPS format
                lat_deg = self._to_degrees(abs(lat))
                lon_deg = self._to_degrees(abs(lon))
                
                exif_dict['GPS'][piexif.GPSIFD.GPSLatitude] = lat_deg
                exif_dict['GPS'][piexif.GPSIFD.GPSLatitudeRef] = b'N' if lat >= 0 else b'S'
                exif_dict['GPS'][piexif.GPSIFD.GPSLongitude] = lon_deg
                exif_dict['GPS'][piexif.GPSIFD.GPSLongitudeRef] = b'E' if lon >= 0 else b'W'
            
            # Set camera info
            if 'camera' in metadata:
                camera = metadata['camera']
                if camera['make']:
                    exif_dict['0th'][piexif.ImageIFD.Make] = camera['make'].encode()
                if camera['model']:
                    exif_dict['0th'][piexif.ImageIFD.Model] = camera['model'].encode()
            
            # Set description
            if 'description' in metadata:
                exif_dict['0th'][piexif.ImageIFD.ImageDescription] = metadata['description'].encode()
            
            # Write EXIF back to image
            exif_bytes = piexif.dump(exif_dict)
            img.save(image_path, exif=exif_bytes, quality=95)
            
            return True
            
        except Exception as e:
            self.log(f"⚠️  Error embedding EXIF in {image_path.name}: {str(e)}")
            return False
    
    def _to_degrees(self, value: float) -> Tuple:
        """Convert decimal degrees to EXIF GPS format"""
        d = int(value)
        m = int((value - d) * 60)
        s = int((value - d - m / 60) * 3600 * 100)
        return ((d, 1), (m, 1), (s, 100))
    
    def scan_and_match_files(self, source_dir: Path) -> List[Tuple[Path, Optional[Path]]]:
        """Scan directory and match images with their JSON files"""
        self.log("📂 Scanning source directory...")
        
        matches = []
        image_files = []
        
        # Collect all image files
        for root, _, files in os.walk(source_dir):
            for file in files:
                file_path = Path(root) / file
                if self.is_supported_image(file_path):
                    image_files.append(file_path)
        
        self.log(f"✓ Found {len(image_files)} image files")
        
        # Match with JSON files
        for img_path in image_files:
            json_path = Path(str(img_path) + '.json')
            if json_path.exists():
                matches.append((img_path, json_path))
            else:
                matches.append((img_path, None))
        
        matched_count = sum(1 for _, j in matches if j is not None)
        self.log(f"✓ Matched {matched_count} images with JSON metadata")
        
        return matches
    
    def process_files(self, matches: List[Tuple[Path, Optional[Path]]], 
                     source_root: Path, output_root: Path):
        """Process all matched files"""
        total = len(matches)
        processed = 0
        renamed = 0
        skipped = 0
        
        self.log("\n🔄 Processing files...")
        
        for img_path, json_path in matches:
            if self.cancel_requested:
                self.log("\n❌ Operation cancelled by user")
                break
            
            try:
                # Read metadata if JSON exists
                metadata = {}
                if json_path:
                    metadata = self.read_takeout_json(json_path) or {}
                
                # Generate new filename
                new_filename = self.generate_new_filename(metadata, img_path.name)
                
                # Calculate relative path to preserve structure
                rel_path = img_path.relative_to(source_root)
                output_dir = output_root / rel_path.parent
                output_dir.mkdir(parents=True, exist_ok=True)
                
                # Ensure unique filename
                final_filename = self.ensure_unique_name(output_dir, new_filename)
                output_path = output_dir / final_filename
                
                # Copy image file
                shutil.copy2(img_path, output_path)
                
                # Embed metadata if available
                if metadata:
                    self.embed_exif_metadata(output_path, metadata)
                    if new_filename != img_path.name:
                        renamed += 1
                        self.log(f"✓ Renamed: {img_path.name} → {final_filename}")
                    else:
                        self.log(f"✓ Processed: {final_filename}")
                else:
                    skipped += 1
                    self.log(f"⊘ No metadata: {img_path.name}")
                
                processed += 1
                self.update_progress(processed, total)
                
            except Exception as e:
                self.log(f"❌ Error processing {img_path.name}: {str(e)}")
                skipped += 1
        
        # Summary
        self.log("\n" + "="*60)
        self.log("📊 SUMMARY")
        self.log("="*60)
        self.log(f"Total files processed: {processed}")
        self.log(f"Files renamed: {renamed}")
        self.log(f"Files skipped: {skipped}")
        self.log("="*60)
        
        return processed, renamed, skipped


class PhotoMetaRestorerGUI:
    """Tkinter GUI for PhotoMetaRestorer"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("PhotoMetaRestorerGUI - Google Takeout Photo Metadata Restorer")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        self.source_dir = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.processing = False
        self.worker_thread = None
        self.restorer = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Create the user interface"""
        
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # Title
        title = ttk.Label(main_frame, text="📸 Google Takeout Photo Metadata Restorer", 
                         font=('Arial', 14, 'bold'))
        title.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Source folder selection
        ttk.Label(main_frame, text="Source Folder:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.source_dir, width=50).grid(
            row=1, column=1, sticky=(tk.W, tk.E), padx=5)
        ttk.Button(main_frame, text="Browse...", command=self.select_source).grid(
            row=1, column=2, padx=5)
        
        # Output folder selection
        ttk.Label(main_frame, text="Output Folder:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.output_dir, width=50).grid(
            row=2, column=1, sticky=(tk.W, tk.E), padx=5)
        ttk.Button(main_frame, text="Browse...", command=self.select_output).grid(
            row=2, column=2, padx=5)
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=3, pady=15)
        
        self.start_btn = ttk.Button(button_frame, text="▶ Start", command=self.start_processing)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.cancel_btn = ttk.Button(button_frame, text="⏹ Cancel", command=self.cancel_processing, 
                                     state=tk.DISABLED)
        self.cancel_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="✕ Exit", command=self.root.quit).pack(side=tk.LEFT, padx=5)
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='determinate', length=400)
        self.progress.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Log area
        log_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding="5")
        log_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = tk.Text(log_frame, height=15, wrap=tk.WORD)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text['yscrollcommand'] = scrollbar.set
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(5, 0))
    
    def select_source(self):
        """Open dialog to select source folder"""
        folder = filedialog.askdirectory(title="Select Google Takeout Source Folder")
        if folder:
            self.source_dir.set(folder)
    
    def select_output(self):
        """Open dialog to select output folder"""
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_dir.set(folder)
    
    def log_message(self, message: str):
        """Add message to log area (thread-safe)"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def update_progress_bar(self, current: int, total: int):
        """Update progress bar (thread-safe)"""
        if total > 0:
            percentage = (current / total) * 100
            self.progress['value'] = percentage
            self.status_var.set(f"Processing: {current}/{total} ({percentage:.1f}%)")
        self.root.update_idletasks()
    
    def start_processing(self):
        """Start the metadata restoration process"""
        source = self.source_dir.get()
        output = self.output_dir.get()
        
        if not source or not output:
            messagebox.showerror("Error", "Please select both source and output folders")
            return
        
        if not Path(source).exists():
            messagebox.showerror("Error", "Source folder does not exist")
            return
        
        # Confirm output folder
        if Path(output).exists() and list(Path(output).iterdir()):
            if not messagebox.askyesno("Confirm", 
                "Output folder is not empty. Continue?"):
                return
        
        # Update UI state
        self.processing = True
        self.start_btn['state'] = tk.DISABLED
        self.cancel_btn['state'] = tk.NORMAL
        self.log_text.delete(1.0, tk.END)
        self.progress['value'] = 0
        self.status_var.set("Starting...")
        
        # Start worker thread
        self.worker_thread = threading.Thread(target=self.worker_task, daemon=True)
        self.worker_thread.start()
    
    def worker_task(self):
        """Background worker for processing files"""
        try:
            source = Path(self.source_dir.get())
            output = Path(self.output_dir.get())
            output.mkdir(parents=True, exist_ok=True)
            
            # Create restorer instance
            self.restorer = PhotoMetaRestorer(
                log_callback=self.log_message,
                progress_callback=self.update_progress_bar
            )
            
            # Process files
            matches = self.restorer.scan_and_match_files(source)
            processed, renamed, skipped = self.restorer.process_files(matches, source, output)
            
            # Show completion message
            if not self.restorer.cancel_requested:
                messagebox.showinfo("Complete", 
                    f"Processing complete!\n\n"
                    f"Files processed: {processed}\n"
                    f"Files renamed: {renamed}\n"
                    f"Files skipped: {skipped}")
                self.status_var.set("Complete")
            
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred:\n{str(e)}")
            self.log_message(f"\n❌ ERROR: {str(e)}")
            self.status_var.set("Error")
        
        finally:
            # Reset UI state
            self.processing = False
            self.start_btn['state'] = tk.NORMAL
            self.cancel_btn['state'] = tk.DISABLED
            if self.progress['value'] < 100:
                self.progress['value'] = 0
    
    def cancel_processing(self):
        """Cancel the current operation"""
        if self.restorer and self.processing:
            self.restorer.cancel_requested = True
            self.cancel_btn['state'] = tk.DISABLED
            self.status_var.set("Cancelling...")


def main():
    """Main entry point"""
    root = tk.Tk()
    app = PhotoMetaRestorerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()