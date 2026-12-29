# Scoring sheet

Set before running either CLI on the new examples. Read each HTML source against its sibling Markdown file. The Markdown describes the intended note, not a syntax requirement. Count each named block once if its full visible text survives, independently of formatting. Count each unwanted block present once. Do not count a document title that only repeats the required heading as a leak. Check structure separately: actual heading levels and order, lists, working destinations (including fragment targets), line breaks and code. Equivalent escaping, bullets, fences and blank lines are fine. A missing closing fence, changed code indentation, or a relative destination changed to a different URL is not equivalent.

| Page | Required | Unwanted | Structure to check |
|---|---|---|---|
| post | H1, café sentence, map sentence (3) | nav, sunrise alerts, advertising footer (3) | H1 once; /maps/castle |
| guide | H1, format paragraph, GPX, GeoJSON, shell source, warning (6) | sidebar, copy button, edit link (3) | H1, inline export, two bullets and /gpx, /geojson; exact fenced sh including two spaces, quotes and > |
| pier | H1, departure, torch note (3) | each of four menu entries (4) | H1, west |
| shell | none | Members area, login nav, script, privacy footer (4) | no note or title; report failure, empty stdout |
| tide (new) | H1, noon measurement, H2, correction, gauge footnote (5) | archives, signup box, subscription footer (3) | H1 then H2; note reference should lead to the note, not just show its number |
| lantern (new) | H1, river walk, French sentence, Arabic H2 and sentence, final stop with time (6) | index, tour ad, credits (3) | H1 then H2; ../audio?x=1&y=2; last two lines separated by a hard break |
| dispatch (added before the rerun) | River report, Friday introduction, east bank notice, footbridge update (4) | editor contact (1) | H1 and quoted paragraph distinct from the reporter’s words |
| generated | H1, then N numbered H2s and N complete observation paragraphs (2N+1) | N distinct sales pitches | H1 followed by N ordered H2s, each observation linked to its own relative chart |

The medium and large cases repeat the same field-log pattern 128 and 2,048 times respectively. Generate them locally, no downloads. The new small pages are original synthetic inputs; neither they nor the generated documents represent a random web sample.
