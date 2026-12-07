import hashlib
import json
import time
import requests

from pathlib import Path
from datetime import datetime, timezone
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin
from markdownify import markdownify

OUTPUT_DIR = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "documentation"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


SOURCES = {
    "fastapi": [
        "https://fastapi.tiangolo.com/async/",
        "https://fastapi.tiangolo.com/tutorial/handling-errors/",
        "https://fastapi.tiangolo.com/deployment/concepts/",
        "https://fastapi.tiangolo.com/deployment/server-workers/",
        "https://fastapi.tiangolo.com/tutorial/background-tasks/"
    ],

    "pytorch": [
    "https://docs.pytorch.org/docs/stable/notes/cuda",
    "https://docs.pytorch.org/docs/stable/notes/faq",
    "https://docs.pytorch.org/docs/stable/notes/multiprocessing",
    "https://docs.pytorch.org/docs/stable/notes/autograd",
    "https://docs.pytorch.org/docs/stable/generated/torch.no_grad"
],

    "postgresql": [
        "https://www.postgresql.org/docs/current/runtime-config-connection.html",
        "https://www.postgresql.org/docs/current/indexes.html",
        "https://www.postgresql.org/docs/current/using-explain.html",
        "https://www.postgresql.org/docs/current/explicit-locking.html",
        "https://www.postgresql.org/docs/current/monitoring-stats.html"
    ],

    "docker": [
        "https://docs.docker.com/engine/containers/resource_constraints/",
        "https://docs.docker.com/engine/network/",
        "https://docs.docker.com/engine/storage/volumes/",
        "https://docs.docker.com/engine/logging/",
        "https://docs.docker.com/build/building/best-practices/"
    ],

    "aws_lambda": [
        "https://docs.aws.amazon.com/lambda/latest/dg/troubleshooting-configuration.html",
        "https://docs.aws.amazon.com/lambda/latest/dg/troubleshooting-deployment.html",
        "https://docs.aws.amazon.com/lambda/latest/dg/troubleshooting-invocation.html",
        "https://docs.aws.amazon.com/lambda/latest/dg/troubleshooting-networking.html",
        "https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html"
    ]
}

def fetch_html(url, max_redirects=5):

    for _ in range(max_redirects + 1):

        response = requests.get(
            url,
            timeout=30,
            headers={
                "User-Agent": "TraceMind-Portfolio-Research/1.0"
            }
        )

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Detect HTML meta refresh redirects
        redirect = soup.find(
            "meta",
            attrs={"http-equiv": re.compile("^refresh$", re.I)}
        )

        if redirect:
            content = redirect.get("content", "")

            match = re.search(
                r"url\s*=\s*(.+)", content, re.I
            )

            if match:
                target = match.group(1).strip(" '\"")
                url = urljoin(response.url, target)

                print(f"[REDIRECT] {url}")
                continue

        return response

    raise RuntimeError("Maximum HTML redirects exceeded")


def extract_clean_content(main_content):

    # Remove navigation and irrelevant UI elements
    unwanted_selectors = [
        "script",
        "style",
        "nav",
        "footer",
        "aside",
        "button",
        "noscript",
        ".headerlink",
        ".md-clipboard",
        ".copybtn",
        ".viewcode-link",
        ".linenos",
        ".linenodiv",
        ".toctree-wrapper",
        ".prev-next-area"
    ]

    for tag in main_content.select(
        ", ".join(unwanted_selectors)
    ):
        tag.decompose()

    # Preserve original code formatting
    for pre in main_content.find_all("pre"):
        code = pre.get_text(separator="", strip=False)
        pre.clear()
        pre.append(code)

    # Convert structured HTML to Markdown
    content = markdownify(
        str(main_content),
        heading_style="ATX",
        bullets="-",
        strip=["img"]
    )

    # Remove excessive blank lines
    content = re.sub(
        r"\n{3,}", "\n\n", content
    )

    return content.strip()

def fetch_document(url, source):

    # response = requests.get(
    #     url,
    #     timeout=30,
    #     headers={
    #         "User-Agent": "TraceMind-Portfolio-Research/1.0"
    #     }
    # )
    #
    # response.raise_for_status()
    response = fetch_html(url)

    # soup = BeautifulSoup(response.text, "html.parser")
    # if source == "pytorch":
    #     print("Resolved URL:", response.url)
    #     print("Content-Type:", response.headers.get("Content-Type"))
    #     print("Response:", response.text[:500])

    soup = BeautifulSoup(response.text, "html.parser")

    title = (
        soup.title.get_text(strip=True)
        if soup.title else url
    )

    # Locate the main documentation content
    main_content = (
            soup.select_one("article")
            or soup.select_one("#main-content")
            or soup.select_one("[role='main']")
            or soup.select_one(".bd-article")
            or soup.select_one(".rst-content")
            or soup.select_one("main")
            or soup.body
    )

    if main_content is None:
        raise ValueError("Main content not found")
    content = extract_clean_content(main_content)
    # # Remove unnecessary HTML elements
    # for tag in main_content.select(
    #     "script, style, nav, footer, aside, button, noscript"
    # ):
    #     tag.decompose()
    #
    # content = main_content.get_text(
    #     separator="\n",
    #     strip=True
    # )

    if len(content) < 200:
        raise ValueError("Insufficient extracted content")

    document_id = hashlib.sha256(
        url.encode("utf-8")
    ).hexdigest()[:16]

    return {
        "document_id": document_id,
        "title": title,
        "source": source,
        "source_type": "technical_documentation",
        "url": url,
        "resolved_url": response.url,
        "content": content,
        "content_hash": hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest(),
        "collected_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


def collect_documents():

    documents = []
    failed_urls = []

    for source, urls in SOURCES.items():

        for url in urls:

            try:
                document = fetch_document(url, source)
                documents.append(document)

                print(f"[SUCCESS] {document['title']}")

            except Exception as error:

                failed_urls.append({
                    "url": url,
                    "error": str(error)
                })

                print(f"[FAILED] {url}: {error}")

            # Avoid excessive requests
            time.sleep(2)

    output_path = OUTPUT_DIR / "documents.jsonl"

    with open(output_path, "w", encoding="utf-8") as file:

        for document in documents:
            file.write(
                json.dumps(document, ensure_ascii=False)
                + "\n"
            )

    with open(
        OUTPUT_DIR / "failed_urls.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(failed_urls, file, indent=4)

    print("\nCollection completed")
    print(f"Successful documents: {len(documents)}")
    print(f"Failed URLs: {len(failed_urls)}")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    collect_documents()
