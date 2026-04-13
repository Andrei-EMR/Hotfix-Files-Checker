"""
Hotfix Files Checker - Desktop GUI Application
Compares hotfix entries (date, size, filename) against actual files in a folder.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime, timedelta
import os
import re
from pathlib import Path

# Constants
DATE_FORMAT = "%d %b %Y"  # 02 Feb 2026
NOTEPAD_LINE_PATTERN = re.compile(
    r"^\s*(\d{2}\s+[A-Za-z]{3}\s+\d{4})\s+([\d,]+)\s+(.+?)\s*$"
)
MATCHED_COLOR = "#90EE90"     # Light green
UNMATCHED_COLOR = "#FFB6B6"   # Light red
HEADER_COLOR = "#E0E0E0"      # Light gray


class NotepadEntry:
    """
    Represents a single entry from the notepad text.
    Attributes:
        date_str: Original date string (DD MMM YYYY)
        size_bytes: File size in bytes (integer)
        filename: Original filename
        date: Parsed datetime.date object
    """

    def __init__(self, date_str, size_bytes, filename):
        self.date_str = date_str
        self.size_bytes = size_bytes
        self.filename = filename
        self.date = None

        try:
            self.date = datetime.strptime(date_str, DATE_FORMAT).date()
        except ValueError:
            self.date = None

    @classmethod
    def from_line(cls, line):
        """
        Parse a notepad line in format:
        02 Feb 2026        7,929,877        sample file.txt
        
        Returns:
            NotepadEntry object or raises ValueError if format invalid.
        """
        m = NOTEPAD_LINE_PATTERN.match(line.strip())
        if not m:
            raise ValueError("Line does not match format: DD MMM YYYY  bytes  filename")
        
        date_str = m.group(1).strip()
        size_str = m.group(2).replace(",", "").replace(" ", "").strip()
        filename = m.group(3).strip()
        
        if not size_str.isdigit():
            raise ValueError("Bytes must be numeric (commas/spaces allowed)")
        
        size_bytes = int(size_str)
        return cls(date_str, size_bytes, filename)

    def __repr__(self):
        return f"NotepadEntry(date={self.date_str}, size={self.size_bytes}, file={self.filename})"


class FileInfo:
    """
    Represents file information from actual filesystem.
    Attributes:
        path: Full file path
        filename: Just the filename
        size: File size in bytes
        date: Modified date as datetime.date
    """

    def __init__(self, filepath):
        try:
            stat = os.stat(filepath)
            self.path = filepath
            self.filename = os.path.basename(filepath)
            self.size = stat.st_size
            self.date = datetime.fromtimestamp(stat.st_mtime).date()
        except (OSError, ValueError) as e:
            raise ValueError(f"Cannot read file {filepath}: {e}")

    def __repr__(self):
        return f"FileInfo(file={self.filename}, size={self.size}, date={self.date})"


class ComparatorApp(tk.Tk):
    """
    Main application window.
    """

    def __init__(self):
        super().__init__()
        self.title("Hotfix Files Checker")
        self.geometry("1200x750")
        self.resizable(True, True)

        # State
        self.folder_path = ""
        self.folder_files = {}  # filename -> FileInfo

        # Build UI
        self.build_ui()
        self.update_compare_button()

    def build_ui(self):
        """Construct the GUI layout."""
        
        # === MAIN SPLIT PANED WINDOW ===
        self.main_pane = tk.PanedWindow(self, orient=tk.VERTICAL, sashrelief="raised")
        self.main_pane.pack(fill="both", expand=True, padx=8, pady=6)

        # === INPUT SECTION ===
        input_frame = ttk.LabelFrame(self.main_pane, text="Input", padding=10)
        self.main_pane.add(input_frame, minsize=200)

        # Notepad text input
        text_label = tk.Label(input_frame, text="Paste notepad lines:")
        text_label.pack(anchor="w", pady=(0, 4))
        
        self.text_input = tk.Text(input_frame, height=6, width=140, wrap="word")
        self.text_input.pack(fill="both", expand=True, padx=0, pady=(0, 8))
        self.text_input.bind("<KeyRelease>", lambda e: self.update_compare_button())

        # Control row: folder + tolerances
        control_row = tk.Frame(input_frame)
        control_row.pack(fill="x", pady=4)

        btn_folder = tk.Button(control_row, text="Select Folder", command=self.on_select_folder)
        btn_folder.pack(side="left", padx=4)

        self.lbl_folder = tk.Label(control_row, text="No folder selected", fg="gray")
        self.lbl_folder.pack(side="left", padx=4)

        # Tolerances
        tk.Label(control_row, text="Date tolerance (days):").pack(side="left", padx=(20, 2))
        self.spin_date_tol = tk.Spinbox(control_row, from_=1, to=3, width=3)
        self.spin_date_tol.delete(0, tk.END)
        self.spin_date_tol.insert(0, 1)
        self.spin_date_tol.pack(side="left", padx=(0, 8))
        self.spin_date_tol.bind("<KeyRelease>", lambda e: self.update_compare_button())

        tk.Label(control_row, text="Size tolerance (bytes):").pack(side="left", padx=(0, 2))
        self.spin_size_tol = tk.Spinbox(control_row, from_=10, to=100000, width=5)
        self.spin_size_tol.delete(0, tk.END)
        self.spin_size_tol.insert(0, 10)
        self.spin_size_tol.pack(side="left", padx=(0, 8))
        self.spin_size_tol.bind("<KeyRelease>", lambda e: self.update_compare_button())

        # Compare button
        self.btn_compare = tk.Button(control_row, text="Compare", command=self.on_compare, state="disabled", bg="#4CAF50", fg="white", padx=20)
        self.btn_compare.pack(side="left", padx=4)

        # Reset button
        self.btn_reset = tk.Button(control_row, text="Reset Results", command=self.on_reset, bg="#FF9800", fg="white", padx=10)
        self.btn_reset.pack(side="left", padx=4)

        # Match/mismatch stats label next to reset
        self.stats_label = tk.Label(control_row, text="Results: 0 total; 0 MATCH, 0 MISMATCH", fg="black")
        self.stats_label.pack(side="left", padx=(12, 4))

        # === RESULTS SECTION ===
        results_frame = ttk.LabelFrame(self.main_pane, text="Results", padding=10)
        self.main_pane.add(results_frame, minsize=250)

        # Treeview with resizable columns
        columns = ("filename", "notepad_date", "actual_date", "notepad_size", "actual_size", "status")
        self.tree = ttk.Treeview(results_frame, columns=columns, show="headings", height=25)

        # Define headings
        headings = [
            ("filename", "Filename"),
            ("notepad_date", "Notepad Date"),
            ("actual_date", "Actual Date"),
            ("notepad_size", "Notepad Size"),
            ("actual_size", "Actual Size"),
            ("status", "Status"),
        ]
        for col, text in headings:
            self.tree.heading(col, text=text, anchor="w")
            self.tree.column(col, anchor="w", width=120, stretch=True)  # Allow stretching

        # Style
        style = ttk.Style()
        style.configure("Treeview", rowheight=22, font=("TkDefaultFont", 10))
        style.configure("Treeview.Heading", font=("TkDefaultFont", 10, "bold"))

        # Vertical scrollbar - removed as requested
        # v_scrollbar = ttk.Scrollbar(results_frame, orient="vertical", command=self.tree.yview)
        # self.tree.configure(yscrollcommand=v_scrollbar.set)

        # Horizontal scrollbar at bottom
        h_scrollbar = ttk.Scrollbar(results_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(xscrollcommand=h_scrollbar.set)

        # Pack tree and scrollbars
        self.tree.pack(side="top", fill="both", expand=True)
        h_scrollbar.pack(side="bottom", fill="x")
        # v_scrollbar.pack(side="right", fill="y")  # Removed

        # (No results label in lower pane; stats in top control row as requested)

        # Status bar
        self.status_label = tk.Label(self, text="Ready. Paste notepad lines and select a folder.", bg="#f0f0f0", relief="sunken", anchor="w")
        self.status_label.pack(fill="x", side="bottom", padx=1, pady=1)

    def on_select_folder(self):
        """Handle folder selection."""
        path = filedialog.askdirectory(title="Select Folder with Files")
        if not path:
            return

        self.folder_path = path
        self.lbl_folder.config(text=f"📁 {path}")

        # Scan folder
        try:
            self.folder_files = self.scan_folder(path)
            self.status_label.config(text=f"Loaded {len(self.folder_files)} files from folder.")
        except Exception as e:
            messagebox.showerror("Folder Error", f"Cannot read folder:\n{e}")
            self.folder_files = {}
            self.status_label.config(text="Failed to load folder.")
            return

        self.update_compare_button()

    def scan_folder(self, folder_path):
        """
        Scan folder and collect all file info.
        Returns:
            dict: {filename -> FileInfo}
        """
        files = {}
        try:
            for root, _, filenames in os.walk(folder_path):
                for fn in filenames:
                    full_path = os.path.join(root, fn)
                    try:
                        info = FileInfo(full_path)
                        files[fn] = info
                    except ValueError:
                        # Skip files that can't be read
                        pass
        except Exception as e:
            raise ValueError(f"Error scanning folder: {e}")
        return files

    def parse_notepad_text(self):
        """
        Parse pasted notepad text.
        Returns:
            list: [NotepadEntry, ...] or raises ValueError
        """
        text = self.text_input.get("1.0", tk.END).strip()
        if not text:
            raise ValueError("No text entered in notepad area.")

        entries = []
        for line_no, line in enumerate(text.split("\n"), start=1):
            if not line.strip():
                continue
            try:
                entry = NotepadEntry.from_line(line)
                if entry.date is None:
                    raise ValueError(f"Invalid date in line {line_no}")
                entries.append(entry)
            except ValueError as e:
                raise ValueError(f"Line {line_no}: {e}\n\nExpected format: DD MMM YYYY  bytes  filename")

        if not entries:
            raise ValueError("No valid notepad lines found.")
        return entries

    def update_compare_button(self):
        """Enable Compare button only if inputs are ready."""
        has_text = bool(self.text_input.get("1.0", tk.END).strip())
        has_folder = bool(self.folder_path)
        
        if has_text and has_folder:
            self.btn_compare.config(state="normal")
        else:
            self.btn_compare.config(state="disabled")

    def on_compare(self):
        """Handle Compare button click."""
        try:
            date_tol = int(self.spin_date_tol.get())
            size_tol = int(self.spin_size_tol.get())
        except ValueError:
            messagebox.showerror("Input Error", "Tolerances must be valid integers.")
            return

        if not (1 <= date_tol <= 3):
            messagebox.showerror("Input Error", "Date tolerance must be 1-3 days.")
            return

        if not (10 <= size_tol <= 100000):
            messagebox.showerror("Input Error", "Size tolerance must be 10-100000 bytes.")
            return

        try:
            entries = self.parse_notepad_text()
        except ValueError as e:
            messagebox.showerror("Parse Error", str(e))
            return

        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Compare
        matched_count = 0
        total_lines = len(entries)

        for entry in entries:
            actual_file = self.folder_files.get(entry.filename)
            date_diff = None
            size_diff = None
            is_match = False

            if actual_file:
                date_diff = abs((actual_file.date - entry.date).days)
                size_diff = abs(actual_file.size - entry.size_bytes)
                is_match = (date_diff <= date_tol and size_diff <= size_tol)

            if is_match:
                matched_count += 1
                status = "MATCH"
                row_tag = "match"
                actual_date_str = actual_file.date.strftime(DATE_FORMAT)
                actual_size_str = f"{actual_file.size:,}"
            else:
                status = "MISMATCH"
                row_tag = "mismatch"
                actual_date_str = actual_file.date.strftime(DATE_FORMAT) if actual_file else ""
                actual_size_str = f"{actual_file.size:,}" if actual_file else ""

            item = self.tree.insert("", "end", values=(
                entry.filename,
                entry.date_str,
                actual_date_str,
                f"{entry.size_bytes:,}",
                actual_size_str,
                status
            ), tags=(row_tag,))

        # Apply tag coloring
        self.tree.tag_configure("match", background="#90EE90")  # Light green
        self.tree.tag_configure("mismatch", background="#FFB6C6")  # Light red

        mismatch_count = total_lines - matched_count
        self.stats_label.config(text=f"Results: {total_lines} total lines; {matched_count} MATCH, {mismatch_count} MISMATCH.")
        self.status_label.config(text="Comparison complete.")

    def on_reset(self):
        """Handle Reset button click."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.stats_label.config(text="Results: 0 total; 0 MATCH, 0 MISMATCH")
        self.status_label.config(text="Results cleared. Ready to compare again.")

    def run(self):
        """Start the application."""
        self.mainloop()


def main():
    """Entry point."""
    app = ComparatorApp()
    app.run()


if __name__ == "__main__":
    main()
