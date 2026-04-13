# Hotfix Files Checker - Complete Application

A professional Python 3 desktop GUI application that compares hotfix entries against actual files in a folder.

## Features

✅ **Hotfix Text Input** - Paste one or more lines from hotfix notes in format: `DD MMM YYYY  bytes  filename`  
✅ **Folder Selection** - Browse and select a folder containing actual files  
✅ **Flexible Comparison** - Adjustable tolerances (1-3 days, 10-500 bytes)  
✅ **Color-Coded Results** - Green rows for matched files, red for unmatched  
✅ **Error Handling** - Graceful handling of format errors, missing files, permissions  
✅ **Executable Ready** - Convertible to double-clickable .exe using PyInstaller  
✅ **Standard Library Only** - No external dependencies beyond tkinter (included with Python)  

## Requirements

- Python 3.11 or higher
- Windows OS
- No additional packages (tkinter is built-in)

## How to Run

### Windows Command Prompt (CMD) or PowerShell

```bash
python hotfix_files_checker.py
```

Or double-click the file if `.py` is associated with Python.

### Steps to Use

1. **Paste Hotfix Data**: In the "Paste notepad lines" text box, paste one or more lines copied from hotfix notes.
   - Expected format per line: `02 Feb 2026         7,929,877         sample file.txt`
   - Date format: `DD MMM YYYY`
   - Bytes may contain commas
   - Filename may contain spaces

2. **Select Folder**: Click "Select Folder" button to choose a folder containing actual files.

3. **Set Tolerances** (optional):
   - Date tolerance (days): 1-3 (default: 1)
   - Size tolerance (bytes): 10-500 (default: 10)

4. **Click Compare**: Click the green "Compare" button to start comparison.

5. **View Results**: Results appear in the table below:
   - ✅ Green row = file matches all criteria
   - ❌ Red row = file does not match

## Matching Logic

A file is considered **MATCHED** if ALL conditions are true:
- Filename matches exactly
- File size is within ± size tolerance (bytes)
- File modified date is within ± date tolerance (days)

## Example Hotfix Input

```
02 Feb 2026         7,929,877         sample_file.txt
15 Mar 2026         102,345          report.docx
10 Jan 2026         5,678,900        archive.zip
```

## How to Build a Single-File .exe

### Prerequisites

Install PyInstaller:
```bash
pip install pyinstaller
```

### Build Command

Run this command in the same directory as `hotfix_files_checker.py`:

```bash
pyinstaller --onefile --windowed --name "Hotfix Files Checker" --icon NONE hotfix_files_checker.py
```

### Explanation

- `--onefile` : Creates a single .exe file (no separate folders)
- `--windowed` : Removes console window (GUI-only)
- `--name` : Sets the application name in the .exe
- `--icon NONE` : Uses default Windows icon (optional: replace NONE with your .ico file)

### Output

The .exe will be created in:
```
dist/Hotfix Files Checker.exe
```

### Run the .exe

Double-click the .exe file. It will run with no console window.

## Distribution

To share with others:

1. Build the .exe using the command above
2. Distribute only the `dist/Notepad File Comparator.exe` file
3. Users can run it directly without Python installed
4. File size: ~40-50 MB (includes Python runtime)

For smaller distribution:
- Use `--onedir` instead of `--onefile` (creates folder with app + dependencies)
- User extracts folder and runs .exe

## Troubleshooting

### "Invalid format" error
- Ensure each line has exactly 3 whitespace-separated fields:
  1. Date (DD MMM YYYY)
  2. Bytes (digits, may have commas)
  3. Filename
- Example: `02 Feb 2026         7,929,877         sample file.txt`

### Files not found
- Verify folder path is correct
- Check file permissions
- Files in subfolders are also scanned

### Python not found
- Install Python 3.11+ from python.org
- During installation, check "Add Python to PATH"

## Technical Details

- **Language**: Python 3.11+
- **GUI Framework**: Tkinter (standard library)
- **File Size Detection**: OS stat (accurate, respects filesystem)
- **Date Comparison**: File modified timestamp vs. notepad date
- **Encoding**: UTF-8 (handles special characters)

## Code Structure

- `NotepadEntry`: Parses and stores notepad line data
- `FileInfo`: Reads file metadata from filesystem
- `ComparatorApp`: Main GUI application (Tkinter.Tk)

All code is contained in a single `.py` file for easy distribution.

## License

Free to use and distribute as-is.
