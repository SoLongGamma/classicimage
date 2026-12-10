# ClassicImage

**Classics, illustrated.** A mobile-first reader for English-speaking readers that pairs every chapter of a classic with an illustration, so long books stay engaging.

The first (and only) book is *Anna Karenina*: 239 chapters, each with a black-and-white manga illustration drawn from a single character design sheet so faces stay consistent across the whole book.

## Features
- One illustration per chapter, text below; chapters continue seamlessly as you scroll.
- Progress bar, saved reading position, chapter contents sheet.
- **Draw this moment:** tap any paragraph to illustrate that exact moment. Drawings are cached and shown to every reader.
- Add to Home Screen (web app manifest + icons).

## Run
```sh
python3 server.py            # http://localhost:8080
PORT=8082 python3 server.py  # custom port
```
Only the Python standard library is needed. Set `OPENAI_API_KEY` to enable live "Draw this moment" generation (gpt-image-1, limit `DRAW_DAILY_LIMIT` per reader per day, default 5). Without a key, previously drawn scenes are still shown.

## Structure
- `server.py`: static server, chapter API (`/api/book/1399/<n>`), drawing API (`POST /api/draw/1399/<n>/<paragraph>`).
- `cache/1399.json`: parsed chapter text.
- `static/index.html`: the whole reader UI.
- `static/img/`: chapter illustrations (`1399-<n>-manga.jpg`) and reader drawings (`draw/`).
- `assets/cast-manga.jpg`: character design sheet used as the reference for every drawing.

## Credits
Leo Tolstoy, *Anna Karenina* (1877). Translated by Constance Garnett (1901). Public domain text via Project Gutenberg eBook #1399. Illustrations are AI-generated.
