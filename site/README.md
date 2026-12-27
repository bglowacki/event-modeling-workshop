# The start page

`index.html` in the repository's root and the files here are the page at https://bglowacki.github.io/event-modeling-workshop/. GitHub Pages serves both from `main`, as they are.

- **For whom:** developers and architects who use Claude and have never heard of Event Modeling. Many come from a link, on a phone.
- **What it is about:** the plugin, and how one makes a model with it. A small one comes into being there: how a town gives out parking permits. The method gets one sentence and three links, because others explain it better.
- **What they should do:** add the plugin and make a first model.

| File | What it has |
|---|---|
| `../index.html` | All the words. Everything can be read there without a script |
| `site.css` | The looks: the board's own colours and typefaces ([DESIGN.md](../DESIGN.md)), at the size of a page |
| `making.js` | How a model is made: a talk beside a board, and how what is said becomes a note on it |
| `notes.js` | What that and the rest share: arrows between notes, and how a note comes |
| `page.js` | Everything below: the five sentences, the text that draws itself, the visit |
| `permits.md` | The small model, in the form in which the skills keep one |
| `permits.html` | Its board, as the plugin makes it. *Open this board* leads there |
| `fonts/` | Barlow and Barlow Semi Condensed, under the Open Font License |

## What stays as it is

- **What it shows is what the plugin makes.** The parking permits are made up, and the page says so. But the board, the text beside the drawing and Claude's answer about the giving back come out of `permits.md` through the plugin's own script. Run [`scripts/start_page.py`](../scripts/start_page.py) after a change of that model or of the board's page, and with `--picture` when the first screen looks different, for the one that a link shows. Figures and commands are compared with the repository by [`tests/test_site.py`](../tests/test_site.py).
- **What is said becomes what is drawn.** The board stays in its place and in view as a whole. Whatever comes onto it lifts off from the words that say it, in the colour that these have in the sentence, and each step brings only what is said in it. So for a new note there has to be a word, in both talks: the one about something new and the one about code. It all goes at the pace at which one reads, one word after the other; how fast that is, stands in one line of `making.js` (`READ`, `FLY`, `REST`).
- **A colour means what it means on a board:** orange is what happened, blue what somebody asks for, green what one reads, white a screen. That holds for whole sections, too.
- **It asks no other host for anything,** sets no cookie and counts nobody. The visit at its end stays in the browser until the tab is closed.
- **Nobody is left out.** Whoever asks for less motion gets the same steps without the flying. In a window too low for the board and the talk, and without a script, the finished board stands on top and all that is said below it. All of it can be reached with the keyboard.
