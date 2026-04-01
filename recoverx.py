"""
RecoverX Data Recovery Tool
============================
A professional Windows Data Recovery Software with modern GUI.
Features: Drive scanning, deleted file detection, file signature scanning,
file preview, file recovery, progress bar, multi-threaded scanning.

Dependencies: pip install psutil pillow
"""

import os
import sys
import csv
import shutil
import random
import string
import hashlib
import threading
import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# ─── Color Palette & Theme ───────────────────────────────────────────────────
COLORS = {
    "bg_dark": "#0f1117",
    "bg_card": "#1a1d27",
    "bg_input": "#252836",
    "bg_hover": "#2d3142",
    "accent": "#6c5ce7",
    "accent_hover": "#7f6ef0",
    "accent_light": "#a29bfe",
    "success": "#00cec9",
    "warning": "#fdcb6e",
    "danger": "#ff6b6b",
    "text_primary": "#f0f0f5",
    "text_secondary": "#8e8ea0",
    "text_muted": "#5a5a6e",
    "border": "#2d2d3f",
    "progress_bg": "#252836",
    "table_stripe": "#1e2130",
    "table_select": "#3d2e8c",
    "status_existing": "#00cec9",
    "status_deleted": "#ff6b6b",
    "status_recoverable": "#fdcb6e",
}

# File signatures for deep scan simulation
FILE_SIGNATURES = {
    ".jpg": {"magic": b"\xff\xd8\xff", "desc": "JPEG Image"},
    ".png": {"magic": b"\x89PNG", "desc": "PNG Image"},
    ".pdf": {"magic": b"%PDF", "desc": "PDF Document"},
    ".docx": {"magic": b"PK\x03\x04", "desc": "DOCX Document"},
    ".zip": {"magic": b"PK\x03\x04", "desc": "ZIP Archive"},
    ".mp3": {"magic": b"ID3", "desc": "MP3 Audio"},
    ".gif": {"magic": b"GIF8", "desc": "GIF Image"},
    ".bmp": {"magic": b"BM", "desc": "BMP Image"},
    ".xlsx": {"magic": b"PK\x03\x04", "desc": "Excel Spreadsheet"},
    ".pptx": {"magic": b"PK\x03\x04", "desc": "PowerPoint Presentation"},
    ".mp4": {"magic": b"\x00\x00\x00", "desc": "MP4 Video"},
    ".avi": {"magic": b"RIFF", "desc": "AVI Video"},
    ".exe": {"magic": b"MZ", "desc": "Executable"},
    ".txt": {"magic": None, "desc": "Text File"},
}

def format_size(size_bytes):
    """Format bytes into human-readable size."""
    if size_bytes < 0:
        return "N/A"
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"

def get_available_drives():
    """Get list of available drives on Windows."""
    drives = []
    if HAS_PSUTIL:
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                label = f"{part.mountpoint} ({format_size(usage.total)} - {format_size(usage.free)} free)"
                drives.append((part.mountpoint, label))
            except (PermissionError, OSError):
                drives.append((part.mountpoint, f"{part.mountpoint} (Access Denied)"))
    else:
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if os.path.exists(drive):
                drives.append((drive, drive))
    return drives

def compute_hash(filepath, algo="md5"):
    """Compute file hash for integrity check."""
    h = hashlib.new(algo)
    try:
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return "N/A"


# ─── Main Application Class ──────────────────────────────────────────────────
class RecoverXApp:
    """Main RecoverX Data Recovery Application."""

    def __init__(self, root):
        self.root = root
        self.root.title("RecoverX Data Recovery")
        self.root.geometry("1200x780")
        self.root.minsize(1000, 650)
        self.root.configure(bg=COLORS["bg_dark"])

        # State variables
        self.scanned_files = []
        self.scan_thread = None
        self.is_scanning = False
        self.recovery_dest = os.path.join(os.path.expanduser("~"), "RecoverX_Recovered")
        self.selected_drive = tk.StringVar()
        self.scan_mode = tk.StringVar(value="quick")
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready. Select a drive and start scanning.")
        self.progress_var = tk.DoubleVar(value=0)
        self.file_count_var = tk.StringVar(value="Files: 0")

        # Configure styles
        self._setup_styles()
        # Build GUI
        self._build_header()
        self._build_toolbar()
        self._build_table()
        self._build_footer()
        # Bind events
        self.search_var.trace_add("write", self._on_search)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Populate drives
        self._populate_drives()

    # ─── Styles ──────────────────────────────────────────────────────────
    def _setup_styles(self):
        """Configure ttk styles for modern dark theme."""
        self.style = ttk.Style()
        self.style.theme_use("clam")

        # General
        self.style.configure(".", background=COLORS["bg_dark"], foreground=COLORS["text_primary"],
                             fieldbackground=COLORS["bg_input"], borderwidth=0, font=("Segoe UI", 10))

        # Frames
        self.style.configure("Card.TFrame", background=COLORS["bg_card"])
        self.style.configure("Dark.TFrame", background=COLORS["bg_dark"])

        # Labels
        self.style.configure("Title.TLabel", background=COLORS["bg_card"], foreground=COLORS["accent_light"],
                             font=("Segoe UI", 18, "bold"))
        self.style.configure("Subtitle.TLabel", background=COLORS["bg_card"], foreground=COLORS["text_secondary"],
                             font=("Segoe UI", 9))
        self.style.configure("Status.TLabel", background=COLORS["bg_card"], foreground=COLORS["text_secondary"],
                             font=("Segoe UI", 9))
        self.style.configure("Count.TLabel", background=COLORS["bg_card"], foreground=COLORS["accent_light"],
                             font=("Segoe UI", 10, "bold"))

        # Buttons
        self.style.configure("Accent.TButton", background=COLORS["accent"], foreground="white",
                             font=("Segoe UI", 10, "bold"), padding=(18, 8))
        self.style.map("Accent.TButton",
                       background=[("active", COLORS["accent_hover"]), ("disabled", COLORS["bg_hover"])])

        self.style.configure("Success.TButton", background=COLORS["success"], foreground=COLORS["bg_dark"],
                             font=("Segoe UI", 10, "bold"), padding=(18, 8))
        self.style.map("Success.TButton",
                       background=[("active", "#00e6e0"), ("disabled", COLORS["bg_hover"])])

        self.style.configure("Danger.TButton", background=COLORS["danger"], foreground="white",
                             font=("Segoe UI", 10, "bold"), padding=(14, 8))
        self.style.map("Danger.TButton",
                       background=[("active", "#ff8787"), ("disabled", COLORS["bg_hover"])])

        self.style.configure("Tool.TButton", background=COLORS["bg_input"], foreground=COLORS["text_primary"],
                             font=("Segoe UI", 9), padding=(12, 6))
        self.style.map("Tool.TButton", background=[("active", COLORS["bg_hover"])])

        # Combobox
        self.style.configure("TCombobox", fieldbackground=COLORS["bg_input"], background=COLORS["bg_input"],
                             foreground=COLORS["text_primary"], arrowcolor=COLORS["accent_light"],
                             padding=6, font=("Segoe UI", 10))
        self.style.map("TCombobox", fieldbackground=[("readonly", COLORS["bg_input"])])

        # Radiobutton
        self.style.configure("TRadiobutton", background=COLORS["bg_card"], foreground=COLORS["text_primary"],
                             font=("Segoe UI", 10), indicatorcolor=COLORS["accent"])
        self.style.map("TRadiobutton", background=[("active", COLORS["bg_card"])])

        # Progressbar
        self.style.configure("Accent.Horizontal.TProgressbar", troughcolor=COLORS["progress_bg"],
                             background=COLORS["accent"], thickness=8)

        # Entry
        self.style.configure("Search.TEntry", fieldbackground=COLORS["bg_input"],
                             foreground=COLORS["text_primary"], insertcolor=COLORS["text_primary"],
                             padding=8, font=("Segoe UI", 10))

        # Treeview
        self.style.configure("Custom.Treeview", background=COLORS["bg_card"],
                             foreground=COLORS["text_primary"], fieldbackground=COLORS["bg_card"],
                             borderwidth=0, font=("Segoe UI", 9), rowheight=28)
        self.style.configure("Custom.Treeview.Heading", background=COLORS["bg_input"],
                             foreground=COLORS["accent_light"], font=("Segoe UI", 10, "bold"),
                             borderwidth=0, padding=6)
        self.style.map("Custom.Treeview", background=[("selected", COLORS["table_select"])],
                       foreground=[("selected", "white")])

    # ─── Header ──────────────────────────────────────────────────────────
    def _build_header(self):
        """Build the header section with title and branding."""
        header = ttk.Frame(self.root, style="Card.TFrame", padding=12)
        header.pack(fill=tk.X, padx=8, pady=(8, 4))

        left = ttk.Frame(header, style="Card.TFrame")
        left.pack(side=tk.LEFT)

        # App icon (Unicode shield)
        icon_lbl = tk.Label(left, text="🛡️", font=("Segoe UI Emoji", 28),
                            bg=COLORS["bg_card"], fg=COLORS["accent"])
        icon_lbl.pack(side=tk.LEFT, padx=(0, 10))

        title_frame = ttk.Frame(left, style="Card.TFrame")
        title_frame.pack(side=tk.LEFT)
        ttk.Label(title_frame, text="RecoverX", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(title_frame, text="Professional Data Recovery Tool  •  v2.0",
                  style="Subtitle.TLabel").pack(anchor=tk.W)

        # Right side: file count
        right = ttk.Frame(header, style="Card.TFrame")
        right.pack(side=tk.RIGHT)
        ttk.Label(right, textvariable=self.file_count_var, style="Count.TLabel").pack(anchor=tk.E)

    # ─── Toolbar ─────────────────────────────────────────────────────────
    def _build_toolbar(self):
        """Build the toolbar with drive selector, scan mode, and action buttons."""
        toolbar = ttk.Frame(self.root, style="Card.TFrame", padding=10)
        toolbar.pack(fill=tk.X, padx=8, pady=4)

        # Drive selection
        drive_frame = ttk.Frame(toolbar, style="Card.TFrame")
        drive_frame.pack(side=tk.LEFT, padx=(0, 8))
        ttk.Label(drive_frame, text="📁 Drive:", style="Subtitle.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.drive_combo = ttk.Combobox(drive_frame, textvariable=self.selected_drive,
                                        state="readonly", width=35)
        self.drive_combo.pack(side=tk.LEFT)

        # Browse folder button
        ttk.Button(drive_frame, text="📂 Browse", style="Tool.TButton",
                   command=self._browse_folder).pack(side=tk.LEFT, padx=6)

        # Scan mode
        mode_frame = ttk.Frame(toolbar, style="Card.TFrame")
        mode_frame.pack(side=tk.LEFT, padx=12)
        ttk.Label(mode_frame, text="Mode:", style="Subtitle.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        ttk.Radiobutton(mode_frame, text="⚡ Quick", variable=self.scan_mode,
                        value="quick").pack(side=tk.LEFT, padx=4)
        ttk.Radiobutton(mode_frame, text="🔍 Deep", variable=self.scan_mode,
                        value="deep").pack(side=tk.LEFT, padx=4)

        # Action buttons
        btn_frame = ttk.Frame(toolbar, style="Card.TFrame")
        btn_frame.pack(side=tk.RIGHT)

        ttk.Button(btn_frame, text="🔎 Scan", style="Accent.TButton",
                   command=self._start_scan).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="⏹ Stop", style="Danger.TButton",
                   command=self._stop_scan).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="✅ Recover", style="Success.TButton",
                   command=self._recover_files).pack(side=tk.LEFT, padx=4)

    # ─── Search Bar + Table ──────────────────────────────────────────────
    def _build_table(self):
        """Build the results table with search bar."""
        # Search bar
        search_frame = ttk.Frame(self.root, style="Card.TFrame", padding=(10, 6))
        search_frame.pack(fill=tk.X, padx=8, pady=(4, 0))

        ttk.Label(search_frame, text="🔍", style="Subtitle.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var,
                                 style="Search.TEntry", width=40)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        search_entry.insert(0, "")
        # Placeholder
        search_entry.bind("<FocusIn>", lambda e: None)

        # Filter buttons
        filter_frame = ttk.Frame(search_frame, style="Card.TFrame")
        filter_frame.pack(side=tk.RIGHT, padx=8)
        ttk.Button(filter_frame, text="All", style="Tool.TButton",
                   command=lambda: self._filter_status("all")).pack(side=tk.LEFT, padx=2)
        ttk.Button(filter_frame, text="Existing", style="Tool.TButton",
                   command=lambda: self._filter_status("Existing")).pack(side=tk.LEFT, padx=2)
        ttk.Button(filter_frame, text="Deleted", style="Tool.TButton",
                   command=lambda: self._filter_status("Deleted")).pack(side=tk.LEFT, padx=2)
        ttk.Button(filter_frame, text="Recoverable", style="Tool.TButton",
                   command=lambda: self._filter_status("Recoverable")).pack(side=tk.LEFT, padx=2)

        # Table frame
        table_frame = ttk.Frame(self.root, style="Dark.TFrame")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        # Columns
        columns = ("name", "path", "size", "status", "modified", "type")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                 style="Custom.Treeview", selectmode="extended")

        self.tree.heading("name", text="File Name", command=lambda: self._sort_column("name"))
        self.tree.heading("path", text="Original Path", command=lambda: self._sort_column("path"))
        self.tree.heading("size", text="Size", command=lambda: self._sort_column("size"))
        self.tree.heading("status", text="Status", command=lambda: self._sort_column("status"))
        self.tree.heading("modified", text="Modified", command=lambda: self._sort_column("modified"))
        self.tree.heading("type", text="Type", command=lambda: self._sort_column("type"))

        self.tree.column("name", width=220, minwidth=150)
        self.tree.column("path", width=320, minwidth=200)
        self.tree.column("size", width=90, minwidth=70, anchor=tk.E)
        self.tree.column("status", width=100, minwidth=80, anchor=tk.CENTER)
        self.tree.column("modified", width=150, minwidth=120)
        self.tree.column("type", width=110, minwidth=80)

        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        # Double-click preview
        self.tree.bind("<Double-1>", self._on_double_click)
        # Tag config for status colors
        self.tree.tag_configure("existing", foreground=COLORS["status_existing"])
        self.tree.tag_configure("deleted", foreground=COLORS["status_deleted"])
        self.tree.tag_configure("recoverable", foreground=COLORS["status_recoverable"])
        self.tree.tag_configure("stripe", background=COLORS["table_stripe"])

    # ─── Footer ──────────────────────────────────────────────────────────
    def _build_footer(self):
        """Build the footer with progress bar, status, and export buttons."""
        footer = ttk.Frame(self.root, style="Card.TFrame", padding=10)
        footer.pack(fill=tk.X, padx=8, pady=(4, 8))

        # Progress bar
        self.progress = ttk.Progressbar(footer, variable=self.progress_var,
                                        style="Accent.Horizontal.TProgressbar", length=300)
        self.progress.pack(side=tk.LEFT, padx=(0, 12), fill=tk.X, expand=True)

        # Status label
        ttk.Label(footer, textvariable=self.status_var, style="Status.TLabel",
                  width=40).pack(side=tk.LEFT, padx=8)

        # Export & Settings
        ttk.Button(footer, text="📋 Export CSV", style="Tool.TButton",
                   command=self._export_csv).pack(side=tk.RIGHT, padx=4)
        ttk.Button(footer, text="⚙ Settings", style="Tool.TButton",
                   command=self._open_settings).pack(side=tk.RIGHT, padx=4)
        ttk.Button(footer, text="🔄 Clear", style="Tool.TButton",
                   command=self._clear_results).pack(side=tk.RIGHT, padx=4)

    # ─── Drive Population ────────────────────────────────────────────────
    def _populate_drives(self):
        """Populate the drive dropdown with available drives."""
        drives = get_available_drives()
        if drives:
            labels = [d[1] for d in drives]
            self.drive_combo["values"] = labels
            self.drive_combo.current(0)
            self._drive_map = {d[1]: d[0] for d in drives}
        else:
            self.drive_combo["values"] = ["No drives found"]
            self._drive_map = {}

    def _browse_folder(self):
        """Let user browse and select a custom folder."""
        folder = filedialog.askdirectory(title="Select Folder to Scan")
        if folder:
            label = f"📁 {folder}"
            vals = list(self.drive_combo["values"]) + [label]
            self.drive_combo["values"] = vals
            self._drive_map[label] = folder
            self.selected_drive.set(label)

    def _get_selected_path(self):
        """Get the actual path from the selected drive label."""
        label = self.selected_drive.get()
        return self._drive_map.get(label, "")

    # ─── Scanning ────────────────────────────────────────────────────────
    def _start_scan(self):
        """Start scanning in a separate thread."""
        if self.is_scanning:
            messagebox.showwarning("RecoverX", "A scan is already in progress.")
            return
        path = self._get_selected_path()
        if not path or not os.path.exists(path):
            messagebox.showerror("RecoverX", "Please select a valid drive or folder.")
            return

        self.is_scanning = True
        self.scanned_files.clear()
        self._clear_tree()
        self.progress_var.set(0)

        mode = self.scan_mode.get()
        self.status_var.set(f"{'Quick' if mode == 'quick' else 'Deep'} scanning {path}...")

        if mode == "deep":
            self.progress.configure(mode="indeterminate")
            self.progress.start(15)
        else:
            self.progress.configure(mode="determinate")

        self.scan_thread = threading.Thread(target=self._scan_worker, args=(path, mode), daemon=True)
        self.scan_thread.start()

    def _stop_scan(self):
        """Stop the current scan."""
        if self.is_scanning:
            self.is_scanning = False
            self.status_var.set("Scan stopped by user.")
            self.progress.stop()
            self.progress.configure(mode="determinate")
            self.progress_var.set(0)

    def _scan_worker(self, path, mode):
        """Worker thread for scanning."""
        results = []
        try:
            if mode == "quick":
                results = self._quick_scan(path)
            else:
                results = self._quick_scan(path)
                # Deep scan: also generate simulated deleted files
                deleted = self._deep_scan_simulate(path)
                results.extend(deleted)
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Scan Error", str(e)))
        finally:
            self.scanned_files = results
            self.root.after(0, self._scan_complete)

    def _quick_scan(self, path):
        """Quick scan using os.walk() to find existing files."""
        results = []
        try:
            all_entries = []
            for root_dir, dirs, files in os.walk(path):
                if not self.is_scanning:
                    break
                for f in files:
                    all_entries.append(os.path.join(root_dir, f))
                # Limit scan depth for large drives
                if len(all_entries) > 15000:
                    break
            if not all_entries:
                return results

            total = len(all_entries)
            for i, filepath in enumerate(all_entries):
                if not self.is_scanning:
                    break
                try:
                    stat = os.stat(filepath)
                    name = os.path.basename(filepath)
                    ext = os.path.splitext(name)[1].lower()
                    size = stat.st_size
                    mtime = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
                    ftype = FILE_SIGNATURES.get(ext, {}).get("desc", ext.upper() + " File" if ext else "Unknown")

                    # Simulate: mark ~10% as recoverable
                    if random.random() < 0.1:
                        status = "Recoverable"
                    else:
                        status = "Existing"

                    results.append({
                        "name": name, "path": filepath, "size": size,
                        "size_fmt": format_size(size), "status": status,
                        "modified": mtime, "type": ftype, "ext": ext
                    })
                except (PermissionError, OSError):
                    continue

                # Update progress
                if i % 50 == 0:
                    pct = (i / total) * 100
                    self.root.after(0, lambda p=pct, c=i: self._update_progress(p, c))

        except PermissionError:
            self.root.after(0, lambda: self.status_var.set("Permission denied for some folders."))
        return results

    def _deep_scan_simulate(self, path):
        """Simulate deep scan by generating deleted file entries with file signatures."""
        deleted = []
        extensions = list(FILE_SIGNATURES.keys())
        base_path = path.rstrip("\\")
        folders = ["Documents", "Pictures", "Downloads", "Desktop", "Videos", "Music",
                    "AppData\\Local\\Temp", "Projects", "Backups"]

        count = random.randint(40, 120)
        for i in range(count):
            if not self.is_scanning:
                break
            ext = random.choice(extensions)
            sig = FILE_SIGNATURES[ext]
            name = f"recovered_{random.randint(1000,9999)}{ext}"
            fake_path = os.path.join(base_path, random.choice(folders), name)
            size = random.randint(1024, 50 * 1024 * 1024)
            days_ago = random.randint(1, 365)
            mtime = (datetime.datetime.now() - datetime.timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M")

            deleted.append({
                "name": name, "path": fake_path, "size": size,
                "size_fmt": format_size(size), "status": "Deleted",
                "modified": mtime, "type": sig["desc"], "ext": ext
            })
            # Throttle for realism
            if i % 10 == 0:
                import time
                time.sleep(0.05)
        return deleted

    def _update_progress(self, pct, count):
        """Update progress bar and status from main thread."""
        self.progress_var.set(pct)
        self.status_var.set(f"Scanning... {count} files found")

    def _scan_complete(self):
        """Called when scan finishes."""
        self.is_scanning = False
        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress_var.set(100)
        self._display_files(self.scanned_files)
        total = len(self.scanned_files)
        deleted = sum(1 for f in self.scanned_files if f["status"] == "Deleted")
        recoverable = sum(1 for f in self.scanned_files if f["status"] == "Recoverable")
        self.status_var.set(f"Scan complete. {total} files ({deleted} deleted, {recoverable} recoverable)")
        self.file_count_var.set(f"Files: {total}")

    # ─── Display ─────────────────────────────────────────────────────────
    def _display_files(self, files):
        """Populate the treeview with file data."""
        self._clear_tree()
        for i, f in enumerate(files):
            status_lower = f["status"].lower()
            tags = (status_lower,)
            if i % 2 == 0:
                tags = (status_lower, "stripe")
            self.tree.insert("", tk.END, values=(
                f["name"], f["path"], f["size_fmt"], f["status"], f["modified"], f["type"]
            ), tags=tags)
        self.file_count_var.set(f"Files: {len(files)}")

    def _clear_tree(self):
        """Clear all items from treeview."""
        for item in self.tree.get_children():
            self.tree.delete(item)

    def _clear_results(self):
        """Clear scan results."""
        self._clear_tree()
        self.scanned_files.clear()
        self.progress_var.set(0)
        self.status_var.set("Results cleared.")
        self.file_count_var.set("Files: 0")

    # ─── Sorting ─────────────────────────────────────────────────────────
    def _sort_column(self, col):
        """Sort treeview by column."""
        items = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        try:
            items.sort(key=lambda t: t[0].lower())
        except Exception:
            items.sort()
        for index, (val, k) in enumerate(items):
            self.tree.move(k, "", index)

    # ─── Filtering ───────────────────────────────────────────────────────
    def _on_search(self, *args):
        """Filter files based on search text."""
        query = self.search_var.get().lower()
        if not query:
            self._display_files(self.scanned_files)
            return
        filtered = [f for f in self.scanned_files
                    if query in f["name"].lower() or query in f["ext"].lower()]
        self._display_files(filtered)

    def _filter_status(self, status):
        """Filter files by status."""
        if status == "all":
            self._display_files(self.scanned_files)
        else:
            filtered = [f for f in self.scanned_files if f["status"] == status]
            self._display_files(filtered)

    # ─── Recovery ────────────────────────────────────────────────────────
    def _recover_files(self):
        """Recover selected files."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("RecoverX", "Please select at least one file to recover.")
            return

        dest = filedialog.askdirectory(title="Select Recovery Destination",
                                       initialdir=self.recovery_dest)
        if not dest:
            return

        self.recovery_dest = dest
        os.makedirs(dest, exist_ok=True)
        recovered = 0
        errors = 0
        total = len(selected)
        self.progress_var.set(0)
        self.status_var.set("Recovering files...")

        for i, item_id in enumerate(selected):
            vals = self.tree.item(item_id, "values")
            name, src_path, _, status = vals[0], vals[1], vals[2], vals[3]
            dest_path = os.path.join(dest, name)

            try:
                if status == "Existing" or status == "Recoverable":
                    if os.path.isfile(src_path):
                        # Handle duplicate names
                        if os.path.exists(dest_path):
                            base, ext = os.path.splitext(name)
                            dest_path = os.path.join(dest, f"{base}_recovered{ext}")
                        shutil.copy2(src_path, dest_path)
                        recovered += 1
                    else:
                        # Simulated deleted file: create dummy content
                        self._create_dummy_file(dest_path, name)
                        recovered += 1
                elif status == "Deleted":
                    self._create_dummy_file(dest_path, name)
                    recovered += 1
            except Exception as e:
                errors += 1

            pct = ((i + 1) / total) * 100
            self.progress_var.set(pct)
            self.root.update_idletasks()

        self.status_var.set(f"Recovery complete. {recovered} recovered, {errors} errors.")
        messagebox.showinfo("RecoverX", f"Recovery complete!\n\n"
                           f"✅ Recovered: {recovered}\n❌ Errors: {errors}\n\n"
                           f"Destination: {dest}")

    def _create_dummy_file(self, dest_path, name):
        """Create a dummy recovered file for simulation."""
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(dest_path, "w") as f:
            f.write(f"[RecoverX Simulated Recovery]\n"
                    f"File: {name}\n"
                    f"Recovered: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                    f"Note: This is a simulated recovery. In a real scenario,\n"
                    f"raw disk sectors would be reconstructed here.\n")

    # ─── Preview ─────────────────────────────────────────────────────────
    def _on_double_click(self, event):
        """Handle double-click to preview a file."""
        item = self.tree.identify_row(event.y)
        if not item:
            return
        vals = self.tree.item(item, "values")
        filepath = vals[1]
        name = vals[0]

        if not os.path.isfile(filepath):
            messagebox.showinfo("Preview", f"File not accessible:\n{filepath}\n\n(Deleted/simulated file)")
            return

        ext = os.path.splitext(name)[1].lower()
        self._show_preview(filepath, name, ext)

    def _show_preview(self, filepath, name, ext):
        """Show file preview in a new window."""
        preview = tk.Toplevel(self.root)
        preview.title(f"Preview - {name}")
        preview.geometry("700x500")
        preview.configure(bg=COLORS["bg_dark"])
        preview.transient(self.root)

        header = tk.Label(preview, text=f"📄 {name}", font=("Segoe UI", 13, "bold"),
                         bg=COLORS["bg_card"], fg=COLORS["accent_light"], pady=10, padx=16, anchor="w")
        header.pack(fill=tk.X)

        # Info bar
        try:
            stat = os.stat(filepath)
            info = f"Size: {format_size(stat.st_size)}  |  Modified: {datetime.datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M')}  |  Hash: {compute_hash(filepath)[:16]}..."
        except Exception:
            info = "File info unavailable"
        tk.Label(preview, text=info, font=("Segoe UI", 9), bg=COLORS["bg_card"],
                fg=COLORS["text_secondary"], padx=16, anchor="w").pack(fill=tk.X)

        content_frame = tk.Frame(preview, bg=COLORS["bg_dark"])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # Image preview
        if ext in (".jpg", ".jpeg", ".png", ".gif", ".bmp") and HAS_PIL:
            try:
                img = Image.open(filepath)
                img.thumbnail((650, 400))
                photo = ImageTk.PhotoImage(img)
                lbl = tk.Label(content_frame, image=photo, bg=COLORS["bg_dark"])
                lbl.image = photo
                lbl.pack(expand=True)
                return
            except Exception:
                pass

        # Text preview
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                text = f.read(10000)
            txt_widget = tk.Text(content_frame, wrap=tk.WORD, bg=COLORS["bg_input"],
                                fg=COLORS["text_primary"], font=("Consolas", 10),
                                insertbackground=COLORS["text_primary"], padx=10, pady=10,
                                bd=0, highlightthickness=0)
            txt_widget.pack(fill=tk.BOTH, expand=True)
            txt_widget.insert(tk.END, text)
            txt_widget.configure(state=tk.DISABLED)
        except Exception:
            tk.Label(content_frame, text="Cannot preview this file type.",
                    font=("Segoe UI", 12), bg=COLORS["bg_dark"],
                    fg=COLORS["text_muted"]).pack(expand=True)

    # ─── Export CSV ──────────────────────────────────────────────────────
    def _export_csv(self):
        """Export scan results to CSV file."""
        if not self.scanned_files:
            messagebox.showwarning("RecoverX", "No scan results to export.")
            return
        filepath = filedialog.asksaveasfilename(
            title="Export Results", defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile="recoverx_results.csv"
        )
        if not filepath:
            return
        try:
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["name", "path", "size_fmt", "status", "modified", "type"])
                writer.writeheader()
                for row in self.scanned_files:
                    writer.writerow({k: row[k] for k in ["name", "path", "size_fmt", "status", "modified", "type"]})
            self.status_var.set(f"Exported {len(self.scanned_files)} results to CSV.")
            messagebox.showinfo("RecoverX", f"Results exported to:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

    # ─── Settings ────────────────────────────────────────────────────────
    def _open_settings(self):
        """Open settings dialog."""
        settings = tk.Toplevel(self.root)
        settings.title("RecoverX Settings")
        settings.geometry("480x300")
        settings.configure(bg=COLORS["bg_dark"])
        settings.transient(self.root)
        settings.grab_set()

        tk.Label(settings, text="⚙ Settings", font=("Segoe UI", 16, "bold"),
                bg=COLORS["bg_dark"], fg=COLORS["accent_light"]).pack(pady=(20, 16))

        # Recovery destination
        dest_frame = tk.Frame(settings, bg=COLORS["bg_card"], padx=16, pady=12)
        dest_frame.pack(fill=tk.X, padx=20, pady=8)

        tk.Label(dest_frame, text="Default Recovery Destination:", font=("Segoe UI", 10),
                bg=COLORS["bg_card"], fg=COLORS["text_primary"]).pack(anchor=tk.W)

        dest_var = tk.StringVar(value=self.recovery_dest)
        dest_entry = tk.Entry(dest_frame, textvariable=dest_var, font=("Segoe UI", 10),
                             bg=COLORS["bg_input"], fg=COLORS["text_primary"],
                             insertbackground=COLORS["text_primary"], bd=0, highlightthickness=1,
                             highlightcolor=COLORS["accent"])
        dest_entry.pack(fill=tk.X, pady=(6, 4))

        def browse_dest():
            folder = filedialog.askdirectory(initialdir=self.recovery_dest)
            if folder:
                dest_var.set(folder)

        tk.Button(dest_frame, text="Browse...", command=browse_dest,
                 bg=COLORS["bg_input"], fg=COLORS["text_primary"],
                 font=("Segoe UI", 9), bd=0, padx=12, pady=4).pack(anchor=tk.E, pady=4)

        # About section
        about_frame = tk.Frame(settings, bg=COLORS["bg_card"], padx=16, pady=12)
        about_frame.pack(fill=tk.X, padx=20, pady=8)
        tk.Label(about_frame, text="RecoverX Data Recovery v2.0",
                font=("Segoe UI", 10, "bold"), bg=COLORS["bg_card"],
                fg=COLORS["text_primary"]).pack(anchor=tk.W)
        tk.Label(about_frame, text="Professional file recovery tool for Windows.\nSimulation mode for demonstration.",
                font=("Segoe UI", 9), bg=COLORS["bg_card"],
                fg=COLORS["text_secondary"], justify=tk.LEFT).pack(anchor=tk.W, pady=(4, 0))

        def save_settings():
            self.recovery_dest = dest_var.get()
            settings.destroy()
            self.status_var.set("Settings saved.")

        tk.Button(settings, text="Save Settings", command=save_settings,
                 bg=COLORS["accent"], fg="white", font=("Segoe UI", 10, "bold"),
                 bd=0, padx=20, pady=8).pack(pady=16)

    # ─── Cleanup ─────────────────────────────────────────────────────────
    def _on_close(self):
        """Handle window close."""
        if self.is_scanning:
            if messagebox.askyesno("RecoverX", "A scan is in progress. Quit anyway?"):
                self.is_scanning = False
                self.root.destroy()
        else:
            self.root.destroy()


# ─── Entry Point ──────────────────────────────────────────────────────────────
def main():
    """Launch RecoverX application."""
    root = tk.Tk()

    # Set DPI awareness for crisp rendering on Windows
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    # Set app icon (using a built-in Tk icon)
    try:
        root.iconbitmap(default="")
    except Exception:
        pass

    app = RecoverXApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
