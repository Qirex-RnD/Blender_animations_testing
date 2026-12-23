# Text IDs: wrapped-2026

Every piece of text in `videos/wrapped-2026` has an ID: the card number, a letter, and a row number for lists. `5E` is card 5, letter E; `4C3` is the third row of `4C`. Use the IDs to point at text when asking for a change, e.g. "change 5E to MYTHIC CARD".

![Every text in wrapped-2026, tagged with its ID](wrapped-2026.jpg)

For a version you can zoom, download [wrapped-2026.pdf](wrapped-2026.pdf): one card per page at full size, then this list.

| ID | Card | Text |
|---|---|---|
| 0A | every card | 2026 WRAPPED |
| 1A | 1 Intro | VitaminSounds |
| 1B | 1 Intro | 2026 |
| 1C | 1 Intro | WRAPPED |
| 1D | 1 Intro | your year in VitaminSounds is ready |
| 2A | 2 Minutes | This year you listened to |
| 2B | 2 Minutes | 52,846 |
| 2C | 2 Minutes | minutes |
| 2D | 2 Minutes | Top 3% of listeners |
| 2E | 2 Minutes | That's 36 days of nonstop music. |
| 3A | 3 Genres | Your top genre was |
| 3B | 3 Genres | FUNK |
| 3C1 | 3 Genres | 1   Funk |
| 3C2 | 3 Genres | 2   Synthwave |
| 3C3 | 3 Genres | 3   City Pop |
| 3C4 | 3 Genres | 4   Lo-fi Beats |
| 3C5 | 3 Genres | 5   Indie Folk |
| 3D1 | 3 Genres | 31% |
| 3D2 | 3 Genres | 22% |
| 3D3 | 3 Genres | 17% |
| 3D4 | 3 Genres | 12% |
| 3D5 | 3 Genres | 9% |
| 4A | 4 Top songs | Your top songs |
| 4B1 | 4 Top songs | 1 |
| 4B2 | 4 Top songs | 2 |
| 4B3 | 4 Top songs | 3 |
| 4B4 | 4 Top songs | 4 |
| 4B5 | 4 Top songs | 5 |
| 4C1 | 4 Top songs | Funky Platform |
| 4C2 | 4 Top songs | Torii at Midnight |
| 4C3 | 4 Top songs | Slap on the Downbeat |
| 4C4 | 4 Top songs | Neon Tram |
| 4C5 | 4 Top songs | Paper Moons |
| 4D1 | 4 Top songs | The Low-Poly Band |
| 4D2 | 4 Top songs | Night Forest |
| 4D3 | 4 Top songs | Dance Interrupted |
| 4D4 | 4 Top songs | Kiko Mirage |
| 4D5 | 4 Top songs | Juniper & the Echo |
| 4E | 4 Top songs | You played Funky Platform |
| 4F | 4 Top songs | 318 times this year. |
| 5A | 5 Top artist | Your top artist |
| 5B | 5 Top artist | #1 ARTIST |
| 5C | 5 Top artist | TOP 0.5% |
| 5D | 5 Top artist | The Low-Poly Band |
| 5E | 5 Top artist | LEGENDARY CARD |
| 5F1 | 5 Top artist | Minutes listened |
| 5F2 | 5 Top artist | Songs played |
| 5F3 | 5 Top artist | Streak |
| 5G1 | 5 Top artist | 9,312 |
| 5G2 | 5 Top artist | 214 |
| 5G3 | 5 Top artist | 41 days |
| 5H | 5 Top artist | You're in the top 0.5% of their listeners. |
| 6A | 6 Listening age | Your listening age is |
| 6B | 6 Listening age | 64 |
| 6C | 6 Listening age | Thanks to all that |
| 6D | 6 Listening age | '70s funk. |
| 6E | 6 Listening age | Born in 1962, at heart. |
| 7A | 7 Summary | 2026 |
| 7B | 7 Summary | Top Artists |
| 7C1 | 7 Summary | 1  The Low-Poly Band |
| 7C2 | 7 Summary | 2  Night Forest |
| 7C3 | 7 Summary | 3  Dance Interrupted |
| 7C4 | 7 Summary | 4  Kiko Mirage |
| 7C5 | 7 Summary | 5  Juniper & the Echo |
| 7D | 7 Summary | Top Songs |
| 7E1 | 7 Summary | 1  Funky Platform |
| 7E2 | 7 Summary | 2  Torii at Midnight |
| 7E3 | 7 Summary | 3  Slap on the Downbeat |
| 7E4 | 7 Summary | 4  Neon Tram |
| 7E5 | 7 Summary | 5  Paper Moons |
| 7F | 7 Summary | Minutes Listened |
| 7G | 7 Summary | 52,846 |
| 7H | 7 Summary | Top Genre |
| 7I | 7 Summary | Funk |
| 7J | 7 Summary | See you in 2027. |
| 7K | 7 Summary | Thanks for listening. |

Moving text: 2B counts up from 0. 6B rolls through random ages before it lands. The 4C1/4D1 row is highlighted.

Made by `tools/text_ids.py` from the IDs in `videos/wrapped-2026/scene.py`. Run it again after changing any text:

```bash
blender -b --factory-startup --python-exit-code 1 -P tools/text_ids.py -- videos/wrapped-2026
```
