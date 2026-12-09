# Teaching a 0.5B model to use an MCP server

Can a tiny model, **Qwen2.5-0.5B-Instruct**, learn to turn vague, typo-filled questions like

> *"that tolkein book from the late 70s"*

into a correct tool call on an MCP server?

```json
{"name": "search_books", "arguments": {"author": "J.R.R. Tolkien", "year_from": 1977, "year_to": 1979}}
```

I fine-tuned it with LoRA on a Colab T4 GPU (training took **2.1 minutes**), then compared it with the base model on 80 questions it never saw during training. Every predicted call was actually run on the MCP server.

![Before vs after chart](results/results_chart.png)

## Results

| Metric (% of 80 held-out questions) | Base | Fine-tuned | Fine-tuned, 4-bit GGUF in Ollama |
|---|---|---|---|
| Made a valid tool call | 97.5% | 100% | 100% |
| Picked the right tool | 41.2% | 100% | 100% |
| Arguments exactly right | 11.2% | 85.0% | 82.5% |
| Found the book (call run on the MCP server) | 25.0% | 93.8% | 92.5% |

The base model already knows the tool-call *format*. What it lacks is the *conventions*: it picks the wrong tool more than half the time, and it rarely writes arguments the way the server needs them (`"dan brown"` instead of `"Dan Brown"`, no year range for "late 50s"). Fine-tuning teaches exactly that. Quantizing to a 400 MB 4-bit GGUF for CPU barely changes the scores.

Accuracy by question type (exact arguments):

| Question type | Questions | Base | Fine-tuned |
|---|---|---|---|
| messy author name | 17 | 41% | 100% |
| author + genre | 9 | 0% | 100% |
| misspelled author + rough year | 14 | 0% | 93% |
| author + title word | 10 | 0% | 90% |
| genre + rough year | 10 | 0% | 80% |
| one title word + rough year | 15 | 0% | 67% |
| messy book title | 5 | 40% | 40% |

### Side-by-side examples

| What the user typed | Correct tool call | Base model | Fine-tuned |
|---|---|---|---|
| show me literary fiction late 50s | `search_books({"year_from": 1957, "year_to": 1959, "genre": "fiction"})` | ❌ `get_book_details({"title": "literary fiction"})` | ✅ `search_books({"year_from": 1957, "year_to": 1959, "genre": "fiction"})` |
| what did arthur conan doyle write late 1880s? | `search_books({"author": "Arthur Conan Doyle", "year_from": 1887, "year_to": 1889})` | ❌ `get_book_details({"title": "Arthur Conan Doyle"})` | ✅ `search_books({"author": "Arthur Conan Doyle", "year_from": 1887, "year_to": 1889})` |
| tell me about the author dan brown | `get_author_info({"author": "Dan Brown"})` | ❌ `get_author_info({"author": "dan brown"})` | ✅ `get_author_info({"author": "Dan Brown"})` |
| hey jrr tolkien book with silmarillion in the name | `search_books({"author": "J.R.R. Tolkien", "title_keywords": "silmarillion"})` | ❌ `search_books({"author": "J.R.R. Tolkien", "title_keywords": "silmarillion", "year_from": 1985, "year_to": 1995})` | ✅ `search_books({"author": "J.R.R. Tolkien", "title_keywords": "silmarillion"})` |
| orient something, sometime after 1932 | `search_books({"title_keywords": "orient", "year_from": 1933})` | ❌ `get_author_info({"author": "Albert Einstein"})` | ✅ `search_books({"title_keywords": "orient", "year_from": 1933})` |
| ok so who wrote rstaurant at the end of the universe? | `get_book_details({"title": "The Restaurant at the End of the Universe"})` | ❌ `get_author_info({"author": "R.K. Narayan"})` | ❌ `get_book_details({"title": "Restaurant at the End of the Universe"})` |

## How it works

1. **MCP server** ([`book_server.py`](book_server.py)): a small book catalog built with the official MCP Python SDK (v2), with three tools: `search_books`, `get_book_details` and `get_author_info`. It is strict on purpose: `"orwell"` finds nothing, `"George Orwell"` works.
2. **Synthetic dataset**: 500 vague questions (misspelled authors, "around 1990", "the late 60s", one remembered title word, nicknames like "hp4") with the correct tool call for each. 420 are used for training, and 80 are held out for testing.
3. **LoRA fine-tune** with [Unsloth](https://github.com/unslothai/unsloth): rank 16, all attention and MLP layers (about 1.75% of the weights), 3 epochs, trained only on the assistant's answer.
4. **Evaluation**: each answer is parsed, compared with the expected call, and executed against the MCP server.
5. **Export** to a 4-bit GGUF (q4_k_m) that runs on a laptop CPU with Ollama.

## Run it yourself

**In Colab:** open [`finetune_mcp_book_tools.ipynb`](finetune_mcp_book_tools.ipynb) in Colab (File → Upload notebook, or open it from GitHub), choose Runtime → Change runtime type → T4 GPU, then Runtime → Run all. It takes about 25 minutes, and at the end it downloads `book_model_for_ollama.zip` (the GGUF is ~400 MB, so it is not in this repo).

**On your laptop (CPU):** unzip `book_model_for_ollama.zip`, then inside that folder:

```bash
ollama create book-tools -f Modelfile
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # or: pip install "mcp>=2.3,<3" requests
python ask_books.py "that orwell book from the late 40s"
```

`ask_books.py` sends the exact prompt format the model was trained on (`prompt_template.txt`, written by the notebook) to Ollama in raw mode, parses the `<tool_call>`, and runs it on `book_server.py`.

## Caveats

- The questions are synthetic (generated from templates), and the test questions are about the same 60 books as training, phrased differently. Real user queries would be messier.
- 80 test questions is small, so treat the numbers as rough (a single question is 1.25 points).
- A harder follow-up: hold out whole *authors* from training to test whether the model generalises or memorises names.

## Files

| File | What it is |
|---|---|
| `finetune_mcp_book_tools.ipynb` | The full notebook, with the outputs from my run |
| `book_server.py` | The MCP server (also runs standalone over stdio: `python book_server.py`) |
| `ask_books.py` | Ask the GGUF model in Ollama and run its tool call on the server |
| `Modelfile` | Ollama recipe for the GGUF |
| `results/` | Chart, results table and side-by-side examples from the run |
