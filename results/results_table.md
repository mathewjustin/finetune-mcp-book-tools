| Metric (% of 80 held-out questions) | Base | Fine-tuned | Change | Fine-tuned as 4-bit GGUF in Ollama |
|---|---|---|---|---|
| Made a valid tool call | 97.5% | 100.0% | +2.5 | 100.0% |
| Picked the right tool | 41.2% | 100.0% | +58.8 | 100.0% |
| Arguments exactly right | 11.2% | 85.0% | +73.8 | 82.5% |
| Found the book (via MCP server) | 25.0% | 93.8% | +68.8 | 92.5% |

| Question type (exact arguments %) | Questions | Base | Fine-tuned |
|---|---|---|---|
| messy book title | 5 | 40 | 40 |
| one title word + rough year | 15 | 0 | 67 |
| genre + rough year | 10 | 0 | 80 |
| author + title word | 10 | 0 | 90 |
| misspelled author + rough year | 14 | 0 | 93 |
| author + genre | 9 | 0 | 100 |
| messy author name | 17 | 41 | 100 |

Training: Qwen2.5-0.5B-Instruct, LoRA r=16, 420 examples x 3 epochs, 2.1 min on a Colab T4.
