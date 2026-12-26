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
| 2A | 2 Hours performed | You performed |
| 2B | 2 Hours performed | 34 |
| 2C | 2 Hours performed | hours of music |
| 2D | 2 Hours performed | at 10 Farmer's Markets! |
| 3A | 3 Collaborators | TOP THREE |
| 3B | 3 Collaborators | COLLABORATORS |
| 3C1 | 3 Collaborators | 1 |
| 3C2 | 3 Collaborators | 2 |
| 3C3 | 3 Collaborators | 3 |
| 3D1 | 3 Collaborators | Alejandra |
| 3D2 | 3 Collaborators | Felipe |
| 3D3 | 3 Collaborators | Assorted friends / and neighbors |
| 3E1 | 3 Collaborators | my lovely girlfriend |
| 3E2 | 3 Collaborators | badass bass boi |
| 4A | 4 Audience reactions | Top five / audience reactions |
| 4B1 | 4 Audience reactions | 1 |
| 4B2 | 4 Audience reactions | 2 |
| 4B3 | 4 Audience reactions | 3 |
| 4B4 | 4 Audience reactions | 4 |
| 4B5 | 4 Audience reactions | 5 |
| 4C1 | 4 Audience reactions | Dancing toddlers |
| 4C2 | 4 Audience reactions | Dancing parents with / babies and toddlers |
| 4C3 | 4 Audience reactions | Dancing geriatrics |
| 4C4 | 4 Audience reactions | Vendors vibin' |
| 4C5 | 4 Audience reactions | “You guys know the right kind / of music for Farmer's Markets” |
| 5A | 5 Top venues | Your top venues |
| 5B | 5 Top venues | #1 VENUE |
| 5C | 5 Top venues | Union Market |
| 5D | 5 Top venues | LEGENDARY CARD |
| 5E2 | 5 Top venues | #2 |
| 5E3 | 5 Top venues | #3 |
| 5E4 | 5 Top venues | #4 |
| 5F2 | 5 Top venues | Monroe Street Market |
| 5F3 | 5 Top venues | H Street Market |
| 5F4 | 5 Top venues | The living room |
| 6A | 6 Number one song | Number one song / of 2026 is... |
| 6B | 6 Number one song | ? |
| 6C | 6 Number one song | (it was all / improvised) |
| 7A | 7 Summary | 2026 |
| 7B | 7 Summary | Top Collaborators |
| 7C1 | 7 Summary | 1  Alejandra |
| 7C2 | 7 Summary | 2  Felipe |
| 7C3 | 7 Summary | 3  Assorted friends /      and neighbors |
| 7D | 7 Summary | Top Venues |
| 7E1 | 7 Summary | 1  Union Market |
| 7E2 | 7 Summary | 2  Monroe Street Market |
| 7E3 | 7 Summary | 3  H Street Market |
| 7E4 | 7 Summary | 4  The living room |
| 7F | 7 Summary | Hours Performed |
| 7G | 7 Summary | 34 |
| 7H | 7 Summary | Farmer's Markets |
| 7I | 7 Summary | 10 |
| 7J | 7 Summary | Thanks for listening. |
| 8A | 8 Coming in 2027 | 2027 is loading... |
| 8B | 8 Coming in 2027 | 100% |
| 8C1 | 8 Coming in 2027 | New recordings |
| 8C2 | 8 Coming in 2027 | More gigs |
| 8C3 | 8 Coming in 2027 | New web presence |
| 8D1 | 8 Coming in 2027 | To be published online, with / platform and other details TBD |
| 8D2 | 8 Coming in 2027 | More markets, more living rooms / and new venues altogether |
| 8D3 | 8 Coming in 2027 | Find us on Mixcloud |
| 8E | 8 Coming in 2027 | Scan to listen |
| 8F | 8 Coming in 2027 | mixcloud.com/ / VitaminSounds |
| 8G | 8 Coming in 2027 | See you in 2027. |

Moving text: 2B counts up from 0. 6B jolts with the drumroll, then 6C replaces it. The 4B1/4C1 row is highlighted. 8B counts up to 100%; each 8C/8D row is ticked off as the bar passes it.

Made by `tools/text_ids.py` from the IDs in `videos/wrapped-2026/scene.py`. Run it again after changing any text:

```bash
blender -b --factory-startup --python-exit-code 1 -P tools/text_ids.py -- videos/wrapped-2026
```
