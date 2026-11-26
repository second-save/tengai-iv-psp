# Glossary - Tengai Makyou: The Apocalypse IV (PSP)

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`tools/terms.py [MIN]` lists recurring katakana and 『』 terms with their areas.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: dropped (D2). さん/殿/様 go; "Mr./Master/Lord" only where the tone needs it. Name order: Western.
- Romanisation: Hepburn without macrons for Japanese names (Yuno, Zengo); katakana English names as English (Red
  Bear, Scar Wolf). ドル = dollars, ジパング = Jipang (D3).
- Credits: not decided (default: leave).
- Register: keep the light Japanese flavour of the cast (Zengo's samurai speech, Yuno's broken third person).
- Abbreviations: none to fit; the line is 352 px (~57 chars), 3 lines a box, and merge wraps it.

## Style rules
- Punctuation: ！ -> !, ？ -> ?, ！？ -> ?!, … / ・・・ -> `...`, 「」 and 『』 -> "..." (ASCII only), ー in a shout
  -> repeated letters ("Nooo!"), 　 -> a space or nothing.
- `{w}` marks in event lines (E ids) time the voice and typing: keep every one, put each at the matching point of the
  English sentence (phrase ends). In S and M lines `{w}` starts a new page.
- Voices: Raijin terse and earnest. Yumemi gentle, calls him "big brother" (にいさん). Yuno: third person, short
  broken sentences ("Yuno not need it!"). Zengo: archaic samurai formality (でござる -> "I daresay", "indeed",
  "it would seem"; 拙者 -> "I"/"this humble one"; 殿 dropped). Ace: cocky, joking, "pal". Kids: kid talk.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 雷神 | Raijin | | hero, apprentice monster hunter (らいじん) | |
| 夢見 | Yumemi | | calls Raijin にいさん "big brother" | |
| 夕能 | Yuno | | ゆうのう; speaks of herself as "Yuno" | Yunou / Yuuno |
| 禅剛 | Zengo | | ぜんごう; samurai speech | Zengou |
| エース | Ace | | | |
| レッド・ベア | Red Bear | | Raijin's teacher, famous monster hunter | |
| スカー・ウルフ | Scar Wolf | | | |
| ユリワカ | Yuriwaka | | | |
| デイブ | Dave | | childhood friend from the Village of the Prophecy | |
| ドラクロア | Delacroix | | 迷宮のドラクロア = Delacroix of the Labyrinth | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| アメリカ | America | | | |
| ジパング | Jipang | | | Zipang |
| 予言の村 | Village of the Prophecy | | Raijin's home village | |
| ルイジアナ | Louisiana | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 魔物 | monster | | 魔物ハンター = monster hunter | demon |
| 火の一族 | Fire Clan | | | |
| 審判の十二使徒 | Twelve Apostles of Judgment | | | |
| ドル | dollar / $ | | "$5" or "5 dollars" | |

## Decisions from earlier batches
- (none yet)
