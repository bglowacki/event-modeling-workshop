# The start page

`index.html` in the repository's root and the files here are the page at https://bglowacki.github.io/event-modeling-workshop/. GitHub Pages serves both from `main`, as they are.

- **For whom:** developers and architects who use Claude and have never heard of Event Modeling. Many come from a link, on a phone.
- **What it is about:** the plugin, and how one makes a model with it. The food delivery is only the material. The method gets one sentence and three links, because others explain it better.
- **What they should do:** add the plugin and make a first model.

| File | What it has |
|---|---|
| `../index.html` | All the words. Everything can be read there without a script |
| `site.css` | The looks: the board's own colours and typefaces ([DESIGN.md](../DESIGN.md)), at the size of a page |
| `making.js` | How a model is made: seven steps, a check and the whole, moved by the scrolling |
| `draw.js` | Draws notes, letters and lines in three dimensions, with WebGL 2 and no library |
| `board.js` | The example's notes, places and arrows, read off its real board. Written by a script |
| `page.js` | Everything below: the five sentences, the text that draws itself, the visit |
| `fonts/` | Barlow and Barlow Semi Condensed, under the Open Font License |

## What stays as it is

- **Nothing on it is made up,** except where it says so. The board, the still pictures and Claude's answer about the cancelling come from [`scripts/start_page.py`](../scripts/start_page.py). Run it after a change of the example or of how the board's page draws, and with `--pictures` when the movement looks different, for the pictures of it. Figures, commands and finds are compared with the repository by [`tests/test_site.py`](../tests/test_site.py).
- **A colour means what it means on a board:** orange is what happened, blue what somebody asks for, green what one reads, white a screen. That holds for whole sections, too.
- **It asks no other host for anything,** sets no cookie and counts nobody. The visit at its end stays in the browser until the tab is closed.
- **Nobody is left out:** without movement, without WebGL or in a very low window the seven steps are pictures below one another, and all of it can be reached with the keyboard.
