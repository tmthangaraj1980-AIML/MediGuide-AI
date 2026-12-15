---
title: MediGuide AI
emoji: 🩺
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
pinned: false
license: mit
short_description: Article-grounded Medical RAG Assistant with LangGraph
---

# MediGuide AI

### Article-Grounded Medical RAG Assistant with LangGraph

MediGuide AI is an educational medical article reader
that uses Retrieval-Augmented Generation (RAG) to answer
questions based on selected MedlinePlus articles.

## Key Features

- Article-specific semantic retrieval
- Sentence Transformers text embeddings
- FAISS vector similarity search
- LangGraph workflow orchestration
- Groq LLM with optional fallback models
- Relevance-based response generation and abstention
- Source-grounded responses
- FastAPI REST API
- Responsive HTML, CSS and JavaScript frontend

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.11 |
| Backend | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Embeddings | Sentence Transformers |
| Vector Search | FAISS |
| Deep Learning | PyTorch CPU |
| Workflow | LangGraph |
| LLM | Groq, optional Gemini |
| Deployment | Hugging Face Spaces (app.py entry point); Dockerfile also included |

## Architecture

```mermaid
flowchart TD
    A[User Question] --> B[FastAPI]
    B --> C[LangGraph Retrieval]
    C --> D[Sentence Transformers and FAISS]
    D --> E[Relevance Check]
    E -->|Relevant| F[LLM Generation]
    E -->|Insufficient Evidence| G[Abstain]
    F --> H[Answer and Source]
    G --> H
    H --> I[Frontend]
```

## Dataset

The application uses a collection of 100 MedlinePlus
medical articles.

The dataset is stored in data/articles.json.
Preserve this file during installation and deployment.

The FAISS index is generated from the article dataset.

## Local Installation - Ubuntu / WSL

Tested with Python 3.11.18 and CPU-only PyTorch.

Install uv from its official documentation:
https://docs.astral.sh/uv/getting-started/installation/

```bash
uv python install 3.11
uv venv --python 3.11 ~/mediguide-venv
source ~/mediguide-venv/bin/activate

uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -r requirements.txt
uv pip check
```

## Environment Configuration

If an environment file does not already exist:

```bash
cp -n .env.example .env
```

Configure GROQ_API_KEY in the .env file.
Optional fallback credentials can be configured
according to .env.example.

Never commit API keys or the .env file.

## Build the RAG Index

```bash
python -m scripts.build_rag_index
```

Rebuild only when the dataset, chunking configuration,
embedding model or index compatibility changes.

## Run the Application

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 7860
```

Application: http://127.0.0.1:7860

API documentation: http://127.0.0.1:7860/docs

## Hugging Face Spaces Deployment

1. Create a Hugging Face Space with the Gradio SDK.
2. Push the project source, including data/articles.json and app.py.
3. Add GROQ_API_KEY as a Space secret and GROQ_MODEL as a Space variable.
4. Configure optional fallback credentials if required.
5. On first start, app.py builds the FAISS index and serves the
   FastAPI application on port 7860.
6. Verify the public application after startup.

A Dockerfile (Python 3.11, CPU-only PyTorch, port 7860) is also
included for any Docker-based host.

## LangGraph Workflow

- retrieve: Retrieve top-5 chunks from the selected article.
- check: Evaluate retrieval relevance.
- generate: Generate a grounded LLM response.
- abstain: Respond when relevant evidence is insufficient.

The relevance gate does not guarantee factual accuracy
or completeness.

## API Endpoints

| Method | Endpoint |
|---|---|
| GET | /api/health |
| GET | /api/articles |
| GET | /api/articles/{id} |
| POST | /api/chat |

Example chat request:

```json
{
  "article_id": "...",
  "question": "What are the common symptoms?"
}
```

## Limitations and Medical Disclaimer

MediGuide AI is an educational prototype, not a medical
diagnostic or treatment recommendation system.

Responses are limited to retrieved article content.
Independent medical verification is not implemented.
Users should consult qualified healthcare professionals
for medical decisions.

Do not submit personal or confidential patient information.

## Developer

Thangaraj T

M.E. Computer Science and Engineering - AI & ML

- GitHub: https://github.com/tmthangaraj1980-AIML
- LinkedIn: https://www.linkedin.com/in/thangaraj-t-340169158/
- Portfolio: https://tmthangaraj1980-aiml.github.io/AI-ML-Portfolio/

