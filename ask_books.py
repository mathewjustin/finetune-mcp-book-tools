"""ask_books.py: ask the fine-tuned model a vague book question.

The model (running in Ollama) picks an MCP tool and its arguments,
then we execute that call against book_server.py and print the answer.
Usage:  python ask_books.py "that orwell book from the late 40s"
"""
import asyncio, json, logging, pathlib, re, sys

import requests
from mcp.client import Client

from book_server import mcp as book_mcp

logging.getLogger("mcp").setLevel(logging.CRITICAL)   # hide server tracebacks for bad calls

HERE = pathlib.Path(__file__).parent
PROMPT_TEMPLATE = (HERE / "prompt_template.txt").read_text(encoding="utf-8")


def ask_model(query, model="book-tools"):
    r = requests.post("http://localhost:11434/api/generate", json={
        "model": model, "raw": True, "stream": False,
        "prompt": PROMPT_TEMPLATE.replace("<<<QUERY>>>", query),
        "options": {"temperature": 0, "num_predict": 128}})
    r.raise_for_status()
    return r.json()["response"].strip()


def parse_tool_call(text):
    m = re.search(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", text, re.S)
    raw = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    try:
        obj = json.loads(raw)
        return {"name": obj["name"], "arguments": obj.get("arguments", {})}
    except Exception:
        return None


async def main(query):
    output = ask_model(query)
    print("Model wrote:  ", output)
    call = parse_tool_call(output)
    if call is None:
        print("That is not a valid tool call.")
        return
    async with Client(book_mcp) as client:
        result = await client.call_tool(call["name"], call["arguments"])
    text = result.content[0].text if result.content else ""
    print("Server error: " if result.is_error else "Server reply: ", text)


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or input("Ask about a book: ")))
