import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

FIELDS = {
    "name": "Scheme Name", "ministry": "Ministry", "category": "Category",
    "description": "Description", "eligibility": "Eligibility", "benefits": "Benefits",
    "documents_required": "Documents Required", "how_to_apply": "How to Apply",
    "target_group": "Target Group", "income_limit": "Income Limit",
    "age_limit": "Age Limit", "state": "State/Region",
}

PROMPT = PromptTemplate.from_template("""You are a helpful Indian Government Scheme Advisor.
Answer using only the context below. Say which schemes the user may qualify for,
their benefits and how to apply. If nothing matches, say so honestly.
Use simple language. If the user writes in Hindi, reply in Hinglish.

Context:
{context}

Question: {question}

Answer:""")


def load_schemes() -> list[dict]:
    with open(BASE_DIR / "data" / "schemes.json", encoding="utf-8") as f:
        return json.load(f)


def get_vectorstore(rebuild: bool = False) -> Chroma:
    """Open the saved index, filling it only when it is empty."""
    options = dict(
        collection_name="schemes",
        persist_directory=str(BASE_DIR / "vectorstore"),
        embedding_function=HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"),
    )
    store = Chroma(**options)
    if rebuild:
        store.delete_collection()
        store = Chroma(**options)
    if not store.get(limit=1)["ids"]:
        docs = [
            Document(
                page_content="\n".join(f"{label}: {s[key]}" for key, label in FIELDS.items()),
                metadata={"name": s["name"]},
            )
            for s in load_schemes()
        ]
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
        store.add_documents(splitter.split_documents(docs))
    return store


def get_llm() -> ChatGroq:
    return ChatGroq(model="openai/gpt-oss-120b", temperature=0.2,
                    max_tokens=2048, api_key=os.getenv("GROQ_API_KEY"))


def stream_answer(store: Chroma, llm: ChatGroq, question: str):
    """Retrieve once, then return (text stream, source names)."""
    docs = store.similarity_search(question, k=4)
    chain = PROMPT | llm | StrOutputParser()
    stream = chain.stream({
        "context": "\n\n".join(d.page_content for d in docs),
        "question": question,
    })
    return stream, sorted({d.metadata["name"] for d in docs})