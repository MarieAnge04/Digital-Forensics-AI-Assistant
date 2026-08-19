from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from dotenv import load_dotenv

from .assistant import investigate
from .demo import generate_demo_case
from .parser import parse_file
from .store import EvidenceStore


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


class TraceLensApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TraceLens | Digital Forensics AI Assistant")
        self.geometry("1180x760")
        self.minsize(940, 640)
        self.configure(bg="#08111f")
        self.files: list[str] = []
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.store: EvidenceStore | None = None
        self._style()
        self._build()
        self.after(100, self._poll)

    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#08111f")
        style.configure("Card.TFrame", background="#111d2e")
        style.configure("TLabel", background="#08111f", foreground="#d8e5f2", font=("Segoe UI", 10))
        style.configure("Title.TLabel", foreground="#f4f8fc", font=("Segoe UI Semibold", 22))
        style.configure("Muted.TLabel", foreground="#8fa5ba", font=("Segoe UI", 9))
        style.configure("Accent.TButton", background="#22c7a9", foreground="#041411", padding=(14, 9), font=("Segoe UI Semibold", 10))
        style.map("Accent.TButton", background=[("active", "#42d8bd"), ("disabled", "#365a59")])
        style.configure("TButton", background="#24364c", foreground="#e7eef5", padding=(11, 8))
        style.configure("TEntry", fieldbackground="#0c1727", foreground="#eef6ff", insertcolor="#eef6ff", padding=8)
        style.configure("Treeview", background="#0c1727", fieldbackground="#0c1727", foreground="#d8e5f2", rowheight=28)
        style.configure("Treeview.Heading", background="#17263a", foreground="#a9bed1")

    def _build(self):
        header = ttk.Frame(self, padding=(24, 20, 24, 12))
        header.pack(fill="x")
        ttk.Label(header, text="TraceLens", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="EVIDENCE-GROUNDED FORENSIC SEARCH", style="Muted.TLabel").pack(side="left", padx=16, pady=(9, 0))
        self.key_status = ttk.Label(header, text="OpenAI mode" if os.getenv("OPENAI_API_KEY") else "Local retrieval mode", style="Muted.TLabel")
        self.key_status.pack(side="right", pady=(9, 0))

        body = ttk.Panedwindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        left = ttk.Frame(body, style="Card.TFrame", padding=18)
        right = ttk.Frame(body, style="Card.TFrame", padding=18)
        body.add(left, weight=1); body.add(right, weight=3)

        ttk.Label(left, text="CASE EVIDENCE", style="Muted.TLabel", background="#111d2e").pack(anchor="w")
        ttk.Button(left, text="Add evidence files", command=self._choose_files).pack(fill="x", pady=(12, 7))
        ttk.Button(left, text="Generate 3,200-record demo case", command=self._demo).pack(fill="x", pady=7)
        self.file_list = tk.Listbox(left, bg="#0c1727", fg="#cbd9e6", selectbackground="#1d6c70", borderwidth=0, highlightthickness=0, font=("Consolas", 9))
        self.file_list.pack(fill="both", expand=True, pady=10)
        self.index_button = ttk.Button(left, text="Index selected files", style="Accent.TButton", command=self._index)
        self.index_button.pack(fill="x", pady=(4, 7))
        ttk.Button(left, text="Clear case index", command=self._clear).pack(fill="x")

        ttk.Label(right, text="INVESTIGATIVE QUERY", style="Muted.TLabel", background="#111d2e").pack(anchor="w")
        query_row = ttk.Frame(right, style="Card.TFrame")
        query_row.pack(fill="x", pady=(12, 12))
        self.query = ttk.Entry(query_row)
        self.query.pack(side="left", fill="x", expand=True)
        self.query.insert(0, "What happened around the suspicious PowerShell download?")
        self.query.bind("<Return>", lambda _: self._search())
        self.search_button = ttk.Button(query_row, text="Investigate", style="Accent.TButton", command=self._search)
        self.search_button.pack(side="left", padx=(10, 0))

        self.output = tk.Text(right, wrap="word", bg="#0c1727", fg="#dce9f5", insertbackground="white", borderwidth=0, padx=18, pady=16, font=("Segoe UI", 10), spacing1=3, spacing3=5)
        self.output.pack(fill="both", expand=True)
        self.output.insert("1.0", "Import and index evidence, then ask an investigative question.\n\nTraceLens will retrieve relevant artifacts and cite every finding by evidence ID.")
        self.output.configure(state="disabled")

        footer = ttk.Frame(self, padding=(24, 0, 24, 14))
        footer.pack(fill="x")
        self.status = ttk.Label(footer, text="Ready • No case indexed", style="Muted.TLabel")
        self.status.pack(side="left")
        self.progress = ttk.Progressbar(footer, mode="indeterminate", length=180)
        self.progress.pack(side="right")

    def _choose_files(self):
        selected = filedialog.askopenfilenames(title="Select forensic evidence", filetypes=[("Evidence files", "*.csv *.json *.jsonl *.log *.txt"), ("All files", "*.*")])
        for filename in selected:
            if filename not in self.files:
                self.files.append(filename); self.file_list.insert("end", Path(filename).name)

    def _demo(self):
        path = generate_demo_case(ROOT / "data" / "demo_case")
        if str(path) not in self.files:
            self.files.append(str(path)); self.file_list.insert("end", path.name)
        self.status.configure(text="Demo case ready • 3,200 records")

    def _run(self, job):
        self.progress.start(12); self.index_button.configure(state="disabled"); self.search_button.configure(state="disabled")
        threading.Thread(target=job, daemon=True).start()

    def _get_store(self):
        if self.store is None:
            self.store = EvidenceStore(ROOT / "data" / "chroma")
        return self.store

    def _index(self):
        if not self.files:
            messagebox.showinfo("No evidence", "Add evidence files or generate the demo case first."); return
        def job():
            try:
                records = [record for filename in self.files for record in parse_file(filename)]
                total = self._get_store().add(records)
                self.events.put(("done", f"Indexed {total:,} records • {self._get_store().count():,} total in case"))
            except Exception as exc: self.events.put(("error", str(exc)))
        self.status.configure(text="Parsing and embedding evidence…"); self._run(job)

    def _search(self):
        question = self.query.get().strip()
        if not question: return
        def job():
            try:
                results = self._get_store().search(question, k=10)
                self.events.put(("answer", (investigate(question, results), len(results))))
            except Exception as exc: self.events.put(("error", str(exc)))
        self.status.configure(text="Retrieving and analyzing evidence…"); self._run(job)

    def _clear(self):
        if self.store and messagebox.askyesno("Clear index", "Delete the current case index?"):
            self.store.reset(); self.store = None; self.status.configure(text="Ready • No case indexed")

    def _poll(self):
        try:
            kind, payload = self.events.get_nowait()
            self.progress.stop(); self.index_button.configure(state="normal"); self.search_button.configure(state="normal")
            if kind == "error":
                self.status.configure(text="Operation failed"); messagebox.showerror("TraceLens", str(payload))
            elif kind == "done": self.status.configure(text=str(payload))
            else:
                answer, count = payload
                self.output.configure(state="normal"); self.output.delete("1.0", "end"); self.output.insert("1.0", answer); self.output.configure(state="disabled")
                self.status.configure(text=f"Analysis complete • {count} evidence records retrieved")
        except queue.Empty: pass
        self.after(100, self._poll)


def main():
    TraceLensApp().mainloop()


if __name__ == "__main__":
    main()
