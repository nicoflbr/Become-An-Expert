# Pictures, videos, sound

A medium earns its place when it shows something words cannot: a structure, a movement, a sound. Decoration costs attention.

| Medium | Use it for | Per module |
|---|---|---|
| Mermaid diagram | simple flows, quick to change | as needed |
| Picture | the one idea of the module, comparisons, cheat sheet | one to look at first, one as cheat sheet |
| Video, 45 to 100 s | something that moves or happens in an order, or an idea that needs a story | only where it helps, often one in three modules |
| Speech | languages, listening, learning without a screen | languages: every dialogue |

First ask what this computer can do:

```
python "<this skill's folder>/scripts/media.py" tools <language>
```

Use the full path, the same folder as `course.py`.

Missing something? The script falls back by itself: no voice gives captions only, no ffmpeg gives a page that plays in the browser. Mention once what an installation would add, and install nothing without a yes.

## Pictures

Write HTML of 1600 x 900 to `media/source/`, starting from `templates/picture.html`, then `media.py picture <page.html> <out.png>`. Use one style for the whole course.

- The title is a statement ("Both ways must work"), not a topic ("Routing").
- One idea, few words, text at least 24 px. Colour has a meaning and is never the only sign.
- `data-box` on a box makes the script report text that leaves it.
- What is looked at first must not give an exercise away. Cheat sheets go under `course:reveal`.

## Videos

A story is an HTML page of 1280 x 720 with `<html lang="...">` and scenes in order:

```html
<section data-say="What the voice says. Short sentences."> positioned elements, CSS animations </section>
```

`media.py video <story.html> <out.mp4>` speaks the text, adds captions and times each scene by its speech. CSS animations start with their scene, use `animation-fill-mode: both` and `animation-delay`. The example course has a complete story.

- Six to ten scenes: an everyday situation, a problem, the turn, back to the topic, a question at the end.
- Pictures carry the story: people, things and movement, not slides with text. Keep the lowest 110 px free for captions.
- Say in the video or beside it **where the comparison stops being true**.

## Speech

`media.py speech <text.txt> <out.wav> <language>`. It uses the voice of the operating system. It is clear, but no model for pronunciation: for a language course, link recordings of native speakers as well. No voice for a language means no file, a wrong voice teaches wrong sounds.

## Check every file

1. The script reports text outside its box or picture: fix it.
2. **Look at every picture**, and for videos at the `.check.png` beside it: overlaps, wrong arrows, misspelled labels. Delete the check picture afterwards.
3. Every statement in it needs a row in `evidence.md`. A wrong picture is remembered longer than a wrong sentence.
4. Embed it in the module page with a text alternative: `![What it shows](<../media/m01.png>)`, in Obsidian `![[m01.png]]`. Link videos the same way.

Use only pictures you made or whose licence allows it, with the source named. Do not copy figures from books or websites.
