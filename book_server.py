"""book_server.py: a tiny MCP server that answers questions about books.

It holds a small built-in catalog, so it needs no internet and no API keys.
It is strict on purpose: authors must be written exactly as the catalog has
them (e.g. "George Orwell", not "orwell"), just like many real APIs. That makes
it a good test of whether a model fills in tool arguments correctly.

Run it on its own with:  python book_server.py   (stdio transport, works with any MCP client)
"""
import json
from typing import Literal, Optional

from mcp.server.mcpserver import MCPServer

mcp = MCPServer("books")

Genre = Literal["fiction", "fantasy", "science fiction", "mystery", "romance", "horror", "non-fiction"]

# (title, author, year, genre)
BOOKS = [
    ("Nineteen Eighty-Four", "George Orwell", 1949, "science fiction"),
    ("Animal Farm", "George Orwell", 1945, "fiction"),
    ("Homage to Catalonia", "George Orwell", 1938, "non-fiction"),
    ("The Hobbit", "J.R.R. Tolkien", 1937, "fantasy"),
    ("The Fellowship of the Ring", "J.R.R. Tolkien", 1954, "fantasy"),
    ("The Silmarillion", "J.R.R. Tolkien", 1977, "fantasy"),
    ("Harry Potter and the Philosopher's Stone", "J.K. Rowling", 1997, "fantasy"),
    ("Harry Potter and the Goblet of Fire", "J.K. Rowling", 2000, "fantasy"),
    ("Harry Potter and the Deathly Hallows", "J.K. Rowling", 2007, "fantasy"),
    ("Pride and Prejudice", "Jane Austen", 1813, "romance"),
    ("Emma", "Jane Austen", 1815, "romance"),
    ("Sense and Sensibility", "Jane Austen", 1811, "romance"),
    ("Murder on the Orient Express", "Agatha Christie", 1934, "mystery"),
    ("Death on the Nile", "Agatha Christie", 1937, "mystery"),
    ("And Then There Were None", "Agatha Christie", 1939, "mystery"),
    ("Dune", "Frank Herbert", 1965, "science fiction"),
    ("Children of Dune", "Frank Herbert", 1976, "science fiction"),
    ("Foundation", "Isaac Asimov", 1951, "science fiction"),
    ("I, Robot", "Isaac Asimov", 1950, "science fiction"),
    ("The Gods Themselves", "Isaac Asimov", 1972, "science fiction"),
    ("The Shining", "Stephen King", 1977, "horror"),
    ("It", "Stephen King", 1986, "horror"),
    ("Misery", "Stephen King", 1987, "horror"),
    ("Carrie", "Stephen King", 1974, "horror"),
    ("To Kill a Mockingbird", "Harper Lee", 1960, "fiction"),
    ("Go Set a Watchman", "Harper Lee", 2015, "fiction"),
    ("The Great Gatsby", "F. Scott Fitzgerald", 1925, "fiction"),
    ("Tender Is the Night", "F. Scott Fitzgerald", 1934, "fiction"),
    ("The Old Man and the Sea", "Ernest Hemingway", 1952, "fiction"),
    ("A Farewell to Arms", "Ernest Hemingway", 1929, "fiction"),
    ("For Whom the Bell Tolls", "Ernest Hemingway", 1940, "fiction"),
    ("One Hundred Years of Solitude", "Gabriel Garcia Marquez", 1967, "fiction"),
    ("Love in the Time of Cholera", "Gabriel Garcia Marquez", 1985, "romance"),
    ("The God of Small Things", "Arundhati Roy", 1997, "fiction"),
    ("The Ministry of Utmost Happiness", "Arundhati Roy", 2017, "fiction"),
    ("Midnight's Children", "Salman Rushdie", 1981, "fiction"),
    ("The Satanic Verses", "Salman Rushdie", 1988, "fiction"),
    ("The White Tiger", "Aravind Adiga", 2008, "fiction"),
    ("Malgudi Days", "R.K. Narayan", 1943, "fiction"),
    ("The Guide", "R.K. Narayan", 1958, "fiction"),
    ("Five Point Someone", "Chetan Bhagat", 2004, "fiction"),
    ("2 States", "Chetan Bhagat", 2009, "romance"),
    ("The Alchemist", "Paulo Coelho", 1988, "fiction"),
    ("Brida", "Paulo Coelho", 1990, "fiction"),
    ("Sapiens", "Yuval Noah Harari", 2011, "non-fiction"),
    ("Homo Deus", "Yuval Noah Harari", 2015, "non-fiction"),
    ("A Brief History of Time", "Stephen Hawking", 1988, "non-fiction"),
    ("The Universe in a Nutshell", "Stephen Hawking", 2001, "non-fiction"),
    ("Neuromancer", "William Gibson", 1984, "science fiction"),
    ("The Hitchhiker's Guide to the Galaxy", "Douglas Adams", 1979, "science fiction"),
    ("The Restaurant at the End of the Universe", "Douglas Adams", 1980, "science fiction"),
    ("The Da Vinci Code", "Dan Brown", 2003, "mystery"),
    ("Angels and Demons", "Dan Brown", 2000, "mystery"),
    ("Inferno", "Dan Brown", 2013, "mystery"),
    ("Gone Girl", "Gillian Flynn", 2012, "mystery"),
    ("Sharp Objects", "Gillian Flynn", 2006, "mystery"),
    ("Frankenstein", "Mary Shelley", 1818, "horror"),
    ("Dracula", "Bram Stoker", 1897, "horror"),
    ("The Hound of the Baskervilles", "Arthur Conan Doyle", 1902, "mystery"),
    ("A Study in Scarlet", "Arthur Conan Doyle", 1887, "mystery"),
]
AUTHORS = sorted({b[1] for b in BOOKS})


def _book(b):
    return {"title": b[0], "author": b[1], "year": b[2], "genre": b[3]}


@mcp.tool()
def search_books(
    author: Optional[str] = None,
    title_keywords: Optional[str] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    genre: Optional[Genre] = None,
) -> str:
    """Search the book catalog. Only pass the filters the user actually mentioned.
    author: the author's full name exactly as published, e.g. 'George Orwell', 'J.R.R. Tolkien'.
    title_keywords: one lowercase word from the title, e.g. 'dune'.
    year_from / year_to: publication year range (inclusive). 'around 1990' means 1985 to 1995;
    'the 90s' means 1990 to 1999; 'early 90s' 1990-1993, 'mid 90s' 1994-1996, 'late 90s' 1997-1999;
    'in 1990' means 1990 to 1990; 'before 1990' means year_to 1989; 'after 1990' means year_from 1991."""
    hits = []
    for b in BOOKS:
        if author is not None and b[1].lower() != author.lower():
            continue
        if title_keywords is not None and title_keywords.lower() not in b[0].lower():
            continue
        if year_from is not None and b[2] < year_from:
            continue
        if year_to is not None and b[2] > year_to:
            continue
        if genre is not None and b[3] != genre:
            continue
        hits.append(_book(b))
    return json.dumps(hits)


@mcp.tool()
def get_book_details(title: str) -> str:
    """Get full details for one book. title must be the exact, full, correctly capitalised title,
    e.g. 'The Hobbit' or 'Harry Potter and the Goblet of Fire'."""
    for b in BOOKS:
        if b[0] == title:
            others = [o[0] for o in BOOKS if o[1] == b[1] and o[0] != b[0]]
            return json.dumps({**_book(b), "other_books_by_author": others})
    raise ValueError(f"No book titled {title!r}. Use search_books to find the exact title.")


@mcp.tool()
def get_author_info(author: str) -> str:
    """Get information about an author and list their books. author must be the full name exactly
    as published, e.g. 'Agatha Christie', 'R.K. Narayan'."""
    books = [_book(b) for b in BOOKS if b[1] == author]
    if not books:
        raise ValueError(f"Unknown author {author!r}.")
    years = [b["year"] for b in books]
    return json.dumps({"author": author, "active_years": f"{min(years)}-{max(years)}", "books": books})


if __name__ == "__main__":
    mcp.run()
