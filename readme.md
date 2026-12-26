# Yojana Mitra: Government Scheme Finder

A chat app that helps people find Indian government schemes they may be eligible for. Ask in English or Hindi. It uses RAG (Retrieval-Augmented Generation): it first finds relevant schemes in a local database, then asks an AI model to answer using only those.

## Features
- Chat with answers that appear as they are written, with source scheme names
- Profile form (age, gender, occupation, residence, category, income)
- Quick questions in the sidebar
- Browse schemes by category or name

## Tech stack
| Part | Tool |
|---|---|
| Interface | Streamlit |
| Pipeline | LangChain |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (runs on your computer) |
| Vector database | ChromaDB |
| Answer model | `openai/gpt-oss-120b` on Groq |

## Project structure
```
gov_scheme/
├── app.py                  # Interface
├── requirements.txt        # Packages
├── .env                    # Your API key (you create this)
├── .streamlit/config.toml  # Colour theme
├── data/schemes.json       # Scheme data
├── utils/rag_pipeline.py   # RAG logic
└── vectorstore/            # Created automatically
```

## Setup (Windows)
You need Python (this project was set up with 3.12), an internet connection and a free Groq account.

**1. Open the project folder** in VS Code, then open a terminal (PowerShell).

**2. Create a virtual environment**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
If scripts are disabled, run this first, then activate again:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

**3. Install packages** (large download; wait until the prompt returns)
```powershell
python -m pip install -r requirements.txt
```

**4. Add your API key.** Create a key at https://console.groq.com/keys. Then create a file named `.env` (not `.env.txt`) in the project folder:
```
GROQ_API_KEY=your_key_here
```

**5. Run**
```powershell
python -m streamlit run app.py
```
Open http://localhost:8501. If Streamlit asks for an email, press Enter. The first run downloads the embedding model and builds the database. Press `Ctrl+C` in the terminal to stop.

## Pipeline flow
**Preparing the data (first run or rebuild)**
```
schemes.json
   ↓  turn each scheme into a text document
   ↓  split into chunks (1000 characters, 100 overlap)
   ↓  convert chunks to embeddings (numbers that capture meaning)
ChromaDB (saved in vectorstore/)
```
**Answering a question**
```
User question (chat, quick question or profile form)
   ↓  embed the question
   ↓  find the 4 closest chunks in ChromaDB
   ↓  put the chunks and question into the prompt
   ↓  Groq model writes the answer
Answer shown with source scheme names
```

## Updating schemes
Edit `data/schemes.json`, restart the app and click **Rebuild database**. Every scheme needs these fields:
`name, ministry, category, description, eligibility, benefits, documents_required, how_to_apply, target_group, income_limit, age_limit, state`

## Common problems
| Problem | Fix |
|---|---|
| `No module named ...` | Activate `venv`, then install the requirements again |
| `GROQ_API_KEY is missing` | Check the `.env` name and location, then restart |
| Invalid API key (401) | Create a new key and update `.env` |
| Rate limit (429) | Wait and retry; the free plan has limits |
| Port already in use | `python -m streamlit run app.py --server.port 8502` |
| Database errors | Stop the app, delete `vectorstore/`, run again |

## Limitations
- Each question is answered on its own; earlier messages are not remembered.
- Answers can be wrong or outdated. Confirm eligibility on the official scheme website.
- Questions are sent to Groq, so do not type Aadhaar, bank or other sensitive details.
- The embedding model works best in English, so Hindi searches may be less accurate.