# TraceLens - Digital Forensics AI Assistant

TraceLens is a small desktop RAG application for exploring browser, authentication, network, process, file, and system evidence. It imports common text evidence formats, stores records in a persistent ChromaDB collection, retrieves the most relevant artifacts, and uses the OpenAI Responses API to create evidence-grounded investigative summaries.

## Resume features demonstrated

- Processes 3,000+ forensic records (use **Generate 3,200-record demo case**).
- Uses LangChain and ChromaDB for persistent semantic retrieval.
- Searches browser, log, and system evidence together.
- Produces investigative summaries with record-level citations.
- Includes retrieval relevance scoring and a local evidence-only fallback.

## Quick start (Windows)

1. Install Python 3.11 or newer.
2. Double-click `setup.bat` once.
3. Double-click `run.bat`.
4. In TraceLens, generate the demo case, select it, and click **Index selected files**.
5. Search for `What happened around the suspicious PowerShell download?`.

To enable OpenAI embeddings and AI summaries, copy `.env.example` to `.env` and add your OpenAI API key. Without a key, TraceLens uses a deterministic local hash embedding and evidence-only summary, so the full demo remains usable.

## Supported inputs

- `.csv` and `.jsonl`: one record per row/line
- `.json`: an array of records or `{ "records": [...] }`
- `.log` and `.txt`: one non-empty line per record

Recognized fields include `timestamp`, `source`, `event_type`, `user`, `host`, `message`, `path`, `url`, `ip`, and `severity`. Unknown fields are retained inside the searchable evidence text.

## Architecture

`parser.py` normalizes evidence into `EvidenceRecord` objects. `store.py` adds them to a persistent LangChain `Chroma` vector store using OpenAI embeddings. `assistant.py` builds a numbered evidence context and calls `client.responses.create(...)`; its prompt requires citations such as `[E000123]` and forbids unsupported conclusions. `app.py` runs the desktop UI and keeps long operations off the UI thread.

## Ethical use

Use only with systems and evidence you are authorized to examine. TraceLens treats imported content as untrusted evidence, never executes it, and clearly separates observed facts from inference.

## Tests

```powershell
python -m unittest discover -s tests -v
```
