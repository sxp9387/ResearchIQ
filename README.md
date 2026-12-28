# ResearchIQ

**An AI-Powered Research Paper Management and Analysis Platform**

ResearchIQ is a full-stack web application designed to help students, researchers, and academic professionals discover, organize, and analyze research papers more efficiently.

The platform combines research paper discovery, collection management, PDF processing, semantic search, and AI-powered analysis into one application.

## Features

### User Authentication
- User registration and login
- JWT-based authentication
- User-specific research papers and collections

### Research Paper Discovery
- Search academic research papers using external research APIs
- View paper titles, authors, abstracts, and publication information
- Save research papers for future reference
- Import available open-access PDFs

### Research Paper Management
- Create and delete custom collections
- Add and remove papers from collections
- Organize saved papers using tags
- Mark papers as favorites or pinned items
- Filter and manage saved research papers

### PDF Upload and Processing
- Upload research papers in PDF format
- Extract text from uploaded documents
- Divide documents into searchable text chunks
- Generate vector embeddings for research content
- Store embeddings using ChromaDB

### Semantic Search
- Search within uploaded research papers using natural-language queries
- Retrieve relevant passages based on semantic similarity
- Display matching research content with source information

### AI Research Assistant
- Ask questions about uploaded research papers
- Generate AI-powered paper summaries
- Compare two research papers
- Retrieve supporting passages from research documents

### PDF Viewer
- Open uploaded research papers within the application
- Read PDF documents without leaving ResearchIQ

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, JavaScript, Vite, CSS |
| Backend | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Vector Database | ChromaDB |
| Text Embeddings | SentenceTransformers |
| PDF Processing | pypdf |
| AI Integration | OpenAI API |
| Authentication | JWT |
| HTTP Requests | Axios |

## Project Structure

```text
ResearchIQ/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── ai_services.py
│   ├── chroma_service.py
│   ├── open_access_service.py
│   ├── research_search_service.py
│   ├── researchiq_tag_routes.py
│   ├── requirements.txt
│   ├── .env.example
│   └── tests/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
└── README.md
```

Runtime directories such as `venv/`, `node_modules/`, `uploads/`, and `chroma_db/` are excluded from this simplified structure.

## Installation and Setup

### Prerequisites

Make sure the following are installed:

- Python 3.10 or newer
- Node.js and npm
- Git
- An OpenAI API key for AI-powered functionality

### 1. Clone the Repository

```bash
git clone https://github.com/sxp9387/ResearchIQ.git
cd ResearchIQ
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python3 -m venv venv
```

Activate it on Linux or WSL:

```bash
source venv/bin/activate
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Copy the example environment file:

```bash
cp .env.example .env
```

Then fill in `backend/.env`:

- `JWT_SECRET_KEY` is required, and the server will not start without it. The file includes a command to generate one.
- `OPENAI_API_KEY` is only needed for the AI Assistant.

Start the backend server:

```bash
python -m uvicorn main:app --reload
```

The backend should be available at:

http://127.0.0.1:8000

FastAPI documentation:

http://127.0.0.1:8000/docs

### 3. Frontend Setup

Open a second terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the local URL displayed by Vite, typically:

http://localhost:5173

The frontend calls `http://127.0.0.1:8000` by default. Set `VITE_API_URL` to use a different backend.

## Running the Tests

From the `backend` directory, with the virtual environment active:

```bash
pip install pytest
pytest tests
```

The tests use a temporary database and a stand-in for ChromaDB, so they need no API key or model download. To check the frontend, run `npm run lint` and `npm run build` in `frontend`.

## How ResearchIQ Works

1. **Create an account:** Register or log in to access your research workspace.
2. **Discover research:** Search for academic papers and review their details.
3. **Organize papers:** Save papers into collections and assign tags.
4. **Upload PDFs:** Add research documents for processing and analysis.
5. **Perform semantic search:** Find relevant information within uploaded papers using natural-language questions.
6. **Use the AI Assistant:** Ask questions, summarize documents, or compare research papers.
7. **Read documents:** Open uploaded PDFs directly from the application.

## System Architecture

```text
              User
               |
               v
        React Frontend
               |
           Axios / HTTP
               |
               v
         FastAPI Backend
               |
      +--------+---------+
      |        |         |
      v        v         v
    SQLite   ChromaDB   OpenAI API
      |        |
      |        v
      |   Text Embeddings
      |        |
      +--------+
               |
          PDF Processing
```

The frontend communicates with FastAPI through REST API endpoints. SQLite manages application data, while ChromaDB stores vector representations of research paper content. The AI Assistant uses retrieved document context to support research-related questions and analysis.

## Security

ResearchIQ uses JWT-based authentication and user-specific access controls.

API keys and secret values should be stored in environment variables rather than committed to GitHub.

The `.env` file, local databases, uploaded documents, and virtual environments should be excluded from version control where appropriate.

## Deployment

ResearchIQ is being prepared for deployment using:

- **Render:** FastAPI backend
- **Vercel:** React frontend

The deployment configuration must account for the memory requirements of the embedding model and persistent storage for SQLite, uploaded PDFs, and ChromaDB.

Local development is currently the primary supported setup.

## Future Improvements

Potential improvements include:

- PDF annotations and highlighting
- Research notes linked to document passages
- Improved semantic search ranking
- Citation management and export
- Advanced research recommendations
- Cloud-based persistent storage
- Improved deployment scalability

## Academic Project

ResearchIQ was developed as a senior design project to explore the integration of full-stack web development, natural-language processing, vector databases, and generative AI.

The project's goal is to reduce the time researchers spend managing and reviewing academic literature by providing an integrated research assistant.

### Team

ResearchIQ was built by a team of four at UT Arlington. We worked together across the backend, frontend and AI features. Shared work was often committed from one teammate's account, so the commit history does not show everyone's contributions.

## License

This project is intended for academic and educational use. No open-source license has been specified.

---

**ResearchIQ — Discover, Organize, and Analyze Research Smarter.**