# 🛡️ RecoverX Data Recovery Tool v2.0

A professional Windows Data Recovery Software built with Python and Tkinter, featuring a modern dark-themed GUI similar to Recuva or EaseUS.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔍 **Quick Scan** | Fast scan using `os.walk()` to find existing files |
| 🔬 **Deep Scan** | Simulated deleted file detection via file signatures (JPG, PNG, PDF, DOCX, etc.) |
| 📁 **Drive Selection** | Dropdown to select any available drive or custom folder |
| 📋 **Sortable Results** | Table with Name, Path, Size, Status, Modified Date, Type |
| ✅ **File Recovery** | Recover selected files to a chosen destination |
| 👁️ **File Preview** | Double-click to preview images and text files |
| 🔎 **Filter & Search** | Filter by name, extension, or status |
| 📊 **Export CSV** | Save scan results as CSV |
| ⚙️ **Settings** | Configure default recovery destination |
| 🧵 **Multi-threaded** | Non-blocking scanning keeps the GUI responsive |
| 📊 **Progress Bar** | Visual scanning progress indicator |

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install psutil pillow
```

### 2. Run the Application
```bash
python recoverx.py
```

---

## 🎯 How to Use

1. **Select a Drive** — Choose a drive from the dropdown or click **Browse** to select a folder
2. **Choose Scan Mode** — Quick (fast, existing files) or Deep (includes simulated deleted files)
3. **Click Scan** — Watch the progress bar as files are discovered
4. **Browse Results** — Sort columns, search by name, filter by status
5. **Preview Files** — Double-click any file to see a preview
6. **Select & Recover** — Select files, click **Recover**, choose destination
7. **Export** — Save the full results as CSV

---

## 📦 Build as .exe (Optional)

Install PyInstaller:
```bash
pip install pyinstaller
```

Build the executable:
```bash
pyinstaller --onefile --windowed --name RecoverX --icon=NONE recoverx.py
```

The `.exe` will be in the `dist/` folder.

---

## 🛠️ Tech Stack

- **Python 3.x**
- **Tkinter + ttk** — Modern dark-themed GUI
- **psutil** — Drive detection and disk info
- **Pillow (PIL)** — Image preview support
- **threading** — Non-blocking scan operations
- **shutil** — File copy/recovery operations

---

## 📁 Code Structure

```
RecoverX/
├── recoverx.py      # Main application (single-file)
├── README.md        # Documentation
└── build.bat        # PyInstaller build script
```

### Key Classes & Functions

| Component | Description |
|---|---|
| `RecoverXApp` | Main GUI application class |
| `_quick_scan()` | Scans files using `os.walk()` |
| `_deep_scan_simulate()` | Simulated deleted file detection |
| `_display_files()` | Populates the results table |
| `_recover_files()` | Copies selected files to destination |
| `_show_preview()` | Image/text preview window |
| `_export_csv()` | Exports results to CSV |
| `get_available_drives()` | Detects available drives via psutil |
| `format_size()` | Human-readable file sizes |
| `compute_hash()` | MD5 hash for file integrity |

---

## ⚠️ Note

This tool operates in **simulation mode** for demonstration:
- **Quick Scan** finds real existing files and marks ~10% as "Recoverable"
- **Deep Scan** generates simulated "Deleted" entries with realistic file signatures
- **Recovery** of real files uses `shutil.copy2()`; deleted files create placeholder content

For actual data recovery, raw disk access and sector-level scanning would be required.

---

## 📃 License

MIT License — Free for personal and educational use.
