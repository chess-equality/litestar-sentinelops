"""Default main app entry point.

To run:

`litestar --app app:app run --reload`
or
`litestar --app-dir src run --reload`
"""

from litestar import Litestar, get


@get("/")
async def index() -> str:
    return "Hello from Litestar Framework!"


@get("/books/{book_id:int}")
async def get_book(book_id: int) -> dict[str, int]:
    return {"book_id": book_id}


app = Litestar([index, get_book])
