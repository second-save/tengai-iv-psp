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
- Write it the way an English game script would say it, not the way the Japanese is built (user, session 5: the
  pilot read as translated):
  - Japanese addresses people by name or title where English says "you": 雷神の師匠 said TO Raijin = "your
    master", not "Raijin's master". Check who is in the scene and who is spoken to.
  - Drop sentence-final tags (でしょ/よね/じゃん) unless it is really a question: one "right?" per box at most.
  - じゃあ/それじゃ/だから at the start are often filler: "Okay,", "So", or nothing; not "Then".
  - … is a pause only where an English speaker would pause; drop the rest. No "......".
  - Restructure freely: merge, split or reorder sentences inside a message, as long as the {w} marks still sit at
    phrase ends and nothing is lost.
  - Read each scene whole first; after writing, reread the English alone and fix anything stiff.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 雷神 | Raijin | | hero, apprentice monster hunter (らいじん) | |
| 夢見 | Yumemi | | calls Raijin にいさん "big brother" | |
| 夕能 | Yuno | | ゆうのう; speaks of herself as "Yuno" | Yunou / Yuuno |
| 禅剛 | Zengo | | ぜんごう; samurai speech; full name 小月院禅剛 = Zengo Shogetsuin (ties to the 西向く士 month rhyme) | Zengou |
| エース | Ace | | | |
| レッド・ベア | Red Bear | | Raijin's teacher, famous monster hunter | |
| スカー・ウルフ | Scar Wolf | | | |
| ユリワカ | Yuriwaka | | | |
| デイブ | Dave | | childhood friend from the Village of the Prophecy | |
| ドラクロア | Delacroix | | 迷宮のドラクロア = Delacroix of the Labyrinth; his "Brain Dungeon" (脳内ダンジョン) | |
| 星夜 / セイヤ | Seiya | | Raijin's second master, polite | |
| サネトモ | Sanetomo | | broke the seal in the prologue | |
| サム | Sam | | kid in New Orleans; Yumemi's big brother (お兄ちゃん) in the flashback | |
| マグー | Magoo | | kid, wrote the letter; dies later | |
| ティム / ビル・ブラウン | Tim / Bill Brown | | Atlanta kid and his father, TV inventor ("Dr. Brown") | |
| サファリ / ブルック | Safari / Brook | | TV reporters, Atlanta | |
| アリス / テレス | Aris / Teles | | peddler brothers (Aristoteles pun) | Alice |
| マダム・ヴィラ | Madame Villa | | | |
| ジョン / スチュワート / シンシア | John / Stewart / Cynthia | | Salt Lake City; Cynthia = picture-book girl | |
| プップクプー | Pip-Pip-Poo | | picture-book devil, ends lines "-poo" | |
| アダム | Adam | | Eden guardian, broken speech ("Me, Adam!") | |
| アリトー | Alito | | prophet who moves into the Las Vegas villa | |
| クリス / ドロシー | Chris / Dorothy | | Salt Lake shop; 赤ピース/青ピース = Red/Blue Piece | |
| チェリー・アープス | Cherry Earps | | Ace without his mask | |
| ジュリア / ルース / ミカ | Julia / Ruth / Mika | | Zengo's wife and kids (DC); Mika lisps | |
| ミスターホワイト | Mister White | | Zengo's disguise; 馬鹿殿様 = "Idiot Lord" | |
| マーチン | Martin | | White House painter, "I have a dream" | |
| 漆黒のオルニス | Ornis the Jet-Black | | Logos's servant | |
| ビリー | Billy | | sheriff | |
| フランソワーズ | Francoise | | quoted by Madame Villa (no accent: unencodable) | |
| カルベ | Karube | | Detroit; reading not confirmed, check his scenes | |
| カスター将軍 | General Custer | | | |
| ミューリエ | Muriel | | Anchorage elder's granddaughter (area 2) | |
| 純銀のブリザード | Sterling Blizzard | | monster ruling Alaska, Ice Palace (アイスパレス) | |
| アン / ジェニー / アリサ / キャンディ | Ann / Jenny / Alisa / Candy | | letter/gift girls ("Dear Mr. Raijin"); Candy = idol singer | Arisa |
| チーフ・ブル | Chief Bull | | Seattle chief; broken speech, catchphrase わたしたちウソつかない "We no tell lies!" | |
| ロウ・ドッグ | Low Dog | | Yuno's childhood friend, now works for the whites ("Dog the Cleaner") | |
| キャンディ | Candy | | idol singer, Dark Cult; キャンディタウン = Candy Town | |
| フレアフォックス | Flare Fox | | night monster near Anchorage, spirit type (swords don't work) | |
| 都来 | Torai | | arms dealer from San Francisco, brash; calls Raijin アニキ "boss". Full name ワン・モア・都来 "One More Torai" (= "one more try"), so Torai is right | |
| デナリ | Denali | | legendary buffalo, sealed in ice (area 2) | |
| アシモト | Mr. Ashimoto | | stingy Jipang merchant, "ござんす" -> old-timey peddler talk | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| アメリカ | America | | | |
| ジパング | Jipang | | | Zipang |
| 予言の村 | Village of the Prophecy | | Raijin's home village | |
| ルイジアナ | Louisiana | | | |
| ニューオリンズ | New Orleans | | the Village of the Prophecy; "NEW ORIGINS" pun | |
| わんぱくハウス | Rascal House | | the kids' home in New Orleans | |
| デトロイト | Detroit | | | |
| アンカレッジ | Anchorage | | Alaskan fishing village, area 2 | |
| アラスカ | Alaska | | | |
| シアトル | Seattle | | Red Folk village in Montana (game geography) | |
| イエローストーン | Yellowstone | | Yuno's home | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 魔物 | monster | | 魔物ハンター = monster hunter | demon |
| 火の一族 | Fire Clan | | | |
| 審判の十二使徒 | Twelve Apostles of Judgment | | | |
| ドル | dollar / $ | | "$5" or "5 dollars" | |
| エデンの火 | Fire of Eden / Fires of Eden | | split into six fires (Alaska, California, Arizona, Texas, Mexico, Minnesota) | |
| 赤き民 | Red Folk | | Red Bear's people; their elders speak in clipped sentences | |
| 封印の書 | Book of Seals | | | |
| 真実の書 | Book of Truth | | | |
| 火の紋章 | Fire Crest | | the birthmark on Raijin's shoulder | |
| ハンターの鉄則 | Hunter's Rule | | "Hunter's Rule Number One" | |
| 暗黒教団 | Dark Cult | | | |
| アーロンの剣 | Sword of Aaron | | item/menu name (BOOT.BIN, 96 px column): "Aaron's Sword" | |
| マナの壷 | Urn of Mana | | | |
| 炎の石版 | Flame Tablet | | | |
| グット丸 | Good Pill | | recovery item; check against the item table (BOOT.BIN) | |
| 合体奥義 | combo art | | | |
| 奥義 | art | | 奥義『雷鳴波』 = the art "Thunder Wave" | |
| 雪割り草 / 雪割り桜 | Snowdrop / Snow Cherry | | Alaskan flowers, items (check item table) | |
| 狩人のスーツ / 狩人のナイフ | Hunter's Suit / Hunter's Knife | | items (check item table) | |
| 魔法銃 | magic gun | | | |
| 北の民 | Northern Folk | | Alaska natives | |
| イーグルの翼 | Eagle Wing | | item, used on the stone stage (石舞台) to reach Yellowstone | |
| ネコ耳ドール | Cat-Ear Doll | | item | |
| 魔法の壷 | magic urn | | Yuriwaka's treasure (area 3) | |
| ヒーライフ | Heal Life | | spell, 300 HP to one ally | |
| ジョスペル / クロック | Dispel / Clock | | spells (area 13) | |
| 怒りの鉄拳 | Fist of Fury | | Ace's comeback move | |
| ビース塔 | Beast Tower | | the blackened Washington Monument | |
| 腰振る腕輪 | Hip Shaker | | Jenny's invention, speed (fits the 96 px item column) | Hip-Shake Bangle |
| カムカムバク | Come Back | | revive item | Come Come Back |
| 天空の怒り | Heaven's Wrath | | art | Wrath of the Heavens |
| 生物平気 | Bio-Weapon | | Jenny's invention, avoids encounters (pun on 生物兵器) | |
| 究極強靭丸 | Ultra Tough Pill | | Jenny's invention, double EXP | |
| 思い出のカギ | Memory Key | | Magoo's keepsake | |
| 暗黒体操 | Dark Exercises | | TV Castle; "un, deux, trois" kept French | |

## Decisions from earlier batches
- b001-b005 (area 1, translated by the controller as the pilot): お兄ちゃん said to Raijin by small kids -> "mister";
  real brands kept (Imuraya, Akiyama Foods); menu names in NPC hints ("Settings" -> "SYS", Triangle button) must
  match the menu translation when BOOT.BIN is done.
