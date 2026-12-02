# USMLE Exam Look

An Anki add-on that makes your flashcards look like the USMLE exam screen. Pick the decks you want, and when you review them you get the blue header with the item count and timer, a white page with plain Arial text, and the exam's row of buttons along the bottom.

![A flashcard shown in the exam layout](docs/question.png)

I wanted test day to feel familiar. If the cards I see every day already look like the exam, the real screen at the testing center shouldn't feel new.

Your card's text goes where the question would be on the exam. There are no fake answer choices, and the card itself doesn't change.

## What you'll see

- The header shows "Exam Section 1 Item: 12 of 40", a Mark box, and a Time Remaining countdown. A block is 40 cards and 60 minutes unless you change it, and the next block starts with a fresh clock.
- If you have "Show remaining card count" turned on in Anki's preferences, your new, learning and review counts show next to the item number, in the same blue, red and green Anki uses.
- Mark puts a flag on the card (red unless you pick another color), so you can pull up your marked cards later in the Browser by searching `flag:1`.
- Card text is black Arial on white, like the exam, even if you normally use night mode. Cloze answers show in plain black bold. If you want them highlighted in yellow, the way the exam marks the correct choice when you review a block, turn that on in the settings.
- The bottom bar has Previous, Next, Lab Values, Calculator, Review, Help and Pause. Next shows the answer. Lab Values opens the standard USMLE reference ranges in a side panel. Pause stops the clock and hides the card until you resume. Review opens Anki's More menu (bury, suspend, edit and so on). Previous doesn't do anything, because Anki can't go back to the last card.
- Once the answer is showing, Again, Hard, Good and Easy sit in the middle of the bottom bar with their next intervals.
- Your keyboard shortcuts work the same as before. Space shows the answer and 1 to 4 grade the card.

![The back of the card, with the answer highlighted and the grade buttons in the bottom bar](docs/answer.png)

![The Lab Values panel open next to a card](docs/lab-values.png)

## Install

You need Anki 2.1.50 or newer. I use it on Anki 25.09 on a Mac. It should work on Windows and Linux too, but I haven't tried them.

1. Download `usmle_exam_look.ankiaddon` from the [latest release](https://github.com/ank-agar/anki-usmle-exam-look/releases/latest).
2. In Anki, go to Tools > Add-ons, click Install from file, and choose the file you downloaded. Double-clicking the file also works.
3. Restart Anki.

## Choose your decks

Nothing changes until you choose decks. Go to Tools > USMLE Exam Look: Settings, check the decks you want, and click Save. Checking a deck also covers every deck inside it, so if all your medicine cards live under one parent deck, check that one.

In the same window you can change the number of cards per block, the block time, the header text, which flag Mark sets, and the text size. Changes show up on the next card.

The header says "Practice Exam" by default. If you want it to match the real exam exactly, change the header title to "National Board of Medical Examiners®".

## Good to know

- Every study session starts over at Exam Section 1, Item 1.
- Only the review screen changes. The Browser, card previews, and decks you didn't pick look the same as before.
- Grading still goes through Anki's own buttons, so your scheduling is the same as without the add-on. Mark only changes the card's flag.
- It works with AnKing cards and with note types that force a dark background in night mode. Text that your note type colors on purpose, such as a hint or a highlighted term, keeps its color.
- To turn it off for a while, uncheck Enabled in the settings. To remove it, go to Tools > Add-ons, select USMLE Exam Look, and click Delete.

## For developers

The add-on is plain Python plus a few CSS and JavaScript files in `web/`. `./build.sh` packages it into `dist/usmle_exam_look.ankiaddon`. For live editing, `./install.sh` links this folder into Anki's add-ons folder on a Mac.

`tests/run_test.sh` opens Anki with a separate, empty data folder, builds a few sample cards (including AnKing-style night-mode styling), steps through the review screen, and saves screenshots and computed styles to `temp/test-out/`. It never touches your own collection. Close Anki before you run it, since Anki only lets one copy run at a time. `tests/make_screenshots.sh` makes the images in `docs/`. Both scripts assume the Mac version of Anki.

## Disclaimer

This is a study tool I made for myself. It isn't affiliated with or endorsed by the NBME, the FSMB, or the USMLE program. USMLE is a registered trademark of the FSMB and NBME.

## License

MIT. See [LICENSE](LICENSE).
