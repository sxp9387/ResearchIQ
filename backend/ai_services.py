import os
import re
import requests

from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI
from pypdf import PdfReader



# ============================================================
# OPENAI SETUP
# ============================================================

def get_openai_client():
    """
    Create an OpenAI client using the OPENAI_API_KEY
    environment variable.
    """

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not set. "
            "Set the environment variable before using AI features."
        )

    return OpenAI(api_key=api_key)


# ============================================================
# CROSSREF RESEARCH PAPER SEARCH
# ============================================================

def search_crossref(query: str, limit: int = 10):
    """
    Search Crossref for research papers.

    Results are converted into the standard paper
    structure used throughout ResearchIQ.
    """

    if not query or not query.strip():
        return []

    url = "https://api.crossref.org/works"

    params = {
        "query.bibliographic": query.strip(),
        "rows": limit
    }

    headers = {
        "User-Agent": "ResearchIQ/1.0"
    }

    response = requests.get(
        url,
        params=params,
        headers=headers,
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    items = (
        data
        .get("message", {})
        .get("items", [])
    )

    papers = []

    for item in items:

        # --------------------------------
        # TITLE
        # --------------------------------

        titles = item.get("title") or []

        if titles:
            title = titles[0]
        else:
            title = "Untitled Research Paper"

        # --------------------------------
        # AUTHORS
        # --------------------------------

        author_names = []

        for author in item.get("author", []):

            given = author.get(
                "given",
                ""
            ).strip()

            family = author.get(
                "family",
                ""
            ).strip()

            full_name = " ".join(
                part
                for part in [
                    given,
                    family
                ]
                if part
            )

            if full_name:
                author_names.append(
                    full_name
                )

        authors = ", ".join(
            author_names
        )

        if not authors:
            authors = "Unknown author"

        # --------------------------------
        # PUBLICATION YEAR
        # --------------------------------

        year = None

        date_sources = [
            item.get("published-print"),
            item.get("published-online"),
            item.get("published"),
            item.get("issued")
        ]

        for date_source in date_sources:

            if not date_source:
                continue

            date_parts = date_source.get(
                "date-parts",
                []
            )

            if (
                date_parts
                and date_parts[0]
                and len(date_parts[0]) > 0
            ):
                year = date_parts[0][0]
                break

        # --------------------------------
        # ABSTRACT
        # --------------------------------

        abstract = item.get(
            "abstract"
        )

        if abstract:

            # Crossref abstracts sometimes contain
            # XML/JATS/HTML tags.

            abstract = re.sub(
                r"<[^>]+>",
                " ",
                abstract
            )

            abstract = re.sub(
                r"\s+",
                " ",
                abstract
            ).strip()

        # --------------------------------
        # DOI
        # --------------------------------

        doi = item.get(
            "DOI"
        )

        # --------------------------------
        # PAPER URL
        # --------------------------------

        paper_url = item.get(
            "URL"
        )

        if not paper_url and doi:

            paper_url = (
                f"https://doi.org/{doi}"
            )

        # --------------------------------
        # PAPER OBJECT
        # --------------------------------

        paper = {
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "year": year,
            "source": "Crossref",
            "url": paper_url,
            "pdf_path": None
        }

        papers.append(
            paper
        )

    return papers


# ============================================================
# MAIN PAPER SEARCH FUNCTION
# ============================================================

def search_papers(
    query: str,
    limit: int = 10
):
    """
    Main ResearchIQ research-paper search function.

    ResearchIQ currently uses Crossref as the
    external scholarly metadata provider.

    Keeping this wrapper allows the external
    provider to be changed later without changing
    the rest of the application.
    """

    return search_crossref(
        query=query,
        limit=limit
    )


# ============================================================
# PDF TEXT EXTRACTION
# ============================================================

def extract_pdf_text(
    pdf_path: str
):
    """
    Extract text from an uploaded research-paper PDF.
    """

    if not pdf_path:
        raise ValueError(
            "A PDF path is required."
        )

    if not os.path.exists(
        pdf_path
    ):
        raise ValueError(
            f"PDF file was not found: {pdf_path}"
        )

    reader = PdfReader(
        pdf_path
    )

    text_parts = []

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text_parts.append(
                page_text
            )

    text = "\n".join(
        text_parts
    ).strip()

    if not text:
        raise ValueError(
            "No readable text was found in the PDF."
        )

    return text


# ============================================================
# LIMIT CONTEXT SIZE
# ============================================================

def limit_context(
    text: str,
    max_characters: int = 30000
):
    """
    Limit how much PDF text is sent to OpenAI.

    This keeps requests reasonably fast and prevents
    extremely large PDFs from creating oversized prompts.
    """

    if not text:
        return ""

    return text[
        :max_characters
    ]


# ============================================================
# HELPER FUNCTION FOR OPENAI
# ============================================================

def generate_ai_response(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 1000
):
    """
    Send a prompt to OpenAI and return generated text.
    """

    client = get_openai_client()

    response = (
        client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            temperature=0.2,
            max_tokens=max_tokens
        )
    )

    content = (
        response
        .choices[0]
        .message
        .content
    )

    if not content:
        return (
            "No response was generated."
        )

    return content.strip()


# ============================================================
# AI QUESTION ANSWERING
# ============================================================

def answer_research_question(
    question: str,
    context: str,
    paper_title: str = ""
):
    """
    Answer a question about a research paper using
    retrieved sections from that paper.
    """

    if not question or not question.strip():

        raise ValueError(
            "A question is required."
        )

    if not context or not context.strip():

        raise ValueError(
            "Paper context is required."
        )

    system_prompt = """
You are ResearchIQ, an academic research assistant.

Answer questions about research papers using only the
research-paper context supplied by the application.

The passages may be out of order. For questions about the main
contribution, purpose, or overall topic, prioritize evidence from
the abstract, introduction, and conclusion over bibliography entries.
Do not treat a cited work in the references as the paper's own result.

Do not invent facts.

If the context does not contain enough information to
answer the question, clearly say that the available
paper sections do not provide enough information.

When sufficient evidence exists, answer directly and explain the
contribution in plain language. If page numbers are explicitly
included in the supplied context, cite only those page numbers.
Do not fabricate page numbers or references.

Give a clear, concise answer appropriate for a
university student.
""".strip()

    user_prompt = f"""
Research Paper:
{paper_title}

Question:
{question}

Relevant Sections:
{context}

Answer the question using only the research-paper
sections provided above.
""".strip()

    return generate_ai_response(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=1000
    )


# ============================================================
# COMPATIBILITY FUNCTION - ANSWER QUESTION
# ============================================================

def answer_question(
    question: str,
    context: str,
    paper_title: str = ""
):
    """
    Compatibility function used by main.py.

    Calls the main research-question answering function.
    """

    return answer_research_question(
        question=question,
        context=context,
        paper_title=paper_title
    )


# ============================================================
# AI PAPER SUMMARIZATION
# ============================================================

def summarize_research_paper(
    context: str = None,
    paper_title: str = "",
    pdf_path: str = None
):
    """
    Generate an AI summary of a research paper.

    The function supports either:

    1. context supplied directly, or
    2. a PDF path supplied by main.py.
    """

    # If main.py supplies a PDF path instead
    # of context, extract the text automatically.

    if pdf_path:

        context = extract_pdf_text(
            pdf_path
        )

    if not context or not context.strip():

        raise ValueError(
            "Paper content is required for summarization."
        )

    context = limit_context(
        context
    )

    system_prompt = """
You are ResearchIQ, an academic research assistant.

Summarize academic research papers accurately and clearly.

Use only information contained in the supplied
research-paper text.

Do not invent findings, methods, conclusions,
statistics, or claims.

Create a useful academic summary for a university student.

When supported by the paper, explain:

1. Main topic or research problem
2. Purpose of the research
3. Important methods or approaches
4. Major findings or ideas
5. Overall conclusion or significance

If information for one of these areas is not present,
do not invent it.
""".strip()

    user_prompt = f"""
Research Paper:
{paper_title}

Paper Content:
{context}

Create a clear academic summary of this research paper.
""".strip()

    return generate_ai_response(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=1200
    )


# ============================================================
# AI PAPER COMPARISON
# ============================================================

def compare_research_papers(
    paper1_context: str = None,
    paper2_context: str = None,
    paper1_title: str = "Paper 1",
    paper2_title: str = "Paper 2",
    paper_a_title: str = None,
    paper_b_title: str = None,
    paper_a_pdf_path: str = None,
    paper_b_pdf_path: str = None
):
    """
    Compare two research papers.

    Supports both the older argument names and the
    argument names currently used by main.py.
    """

    # --------------------------------
    # HANDLE TITLE NAMES FROM MAIN.PY
    # --------------------------------

    if paper_a_title:
        paper1_title = paper_a_title

    if paper_b_title:
        paper2_title = paper_b_title

    # --------------------------------
    # EXTRACT PDF A
    # --------------------------------

    if paper_a_pdf_path:

        paper1_context = extract_pdf_text(
            paper_a_pdf_path
        )

    # --------------------------------
    # EXTRACT PDF B
    # --------------------------------

    if paper_b_pdf_path:

        paper2_context = extract_pdf_text(
            paper_b_pdf_path
        )

    # --------------------------------
    # VALIDATE CONTENT
    # --------------------------------

    if (
        not paper1_context
        or not paper1_context.strip()
    ):

        raise ValueError(
            "Content for the first paper is required."
        )

    if (
        not paper2_context
        or not paper2_context.strip()
    ):

        raise ValueError(
            "Content for the second paper is required."
        )

    paper1_context = limit_context(
        paper1_context,
        max_characters=20000
    )

    paper2_context = limit_context(
        paper2_context,
        max_characters=20000
    )

    # --------------------------------
    # PROMPTS
    # --------------------------------

    system_prompt = """
You are ResearchIQ, an academic research assistant.

Compare two academic research papers using only the
information supplied by the application.

Do not invent information.

Create a clear academic comparison.

When supported by the supplied papers, discuss:

1. Main topic of each paper
2. Research goals
3. Methods or approaches
4. Important findings or ideas
5. Similarities
6. Differences
7. Overall relationship between the papers

If information needed for a category is unavailable,
clearly indicate that rather than guessing.
""".strip()

    user_prompt = f"""
FIRST RESEARCH PAPER

Title:
{paper1_title}

Content:
{paper1_context}


SECOND RESEARCH PAPER

Title:
{paper2_title}

Content:
{paper2_context}


Compare these two research papers using only the
information provided above.
""".strip()

    return generate_ai_response(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=1500
    )