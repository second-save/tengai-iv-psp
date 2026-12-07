Tengai Makyou: Daiyon no Mokushiroku - The Apocalypse IV (PSP) - English translation
TEST BUILDS for the black screen / hang when a movie starts on a real PSP (e.g. Low Dog's transformation)

These are v1.0.4 with parts of the subtitle system left out, to find which part causes the hang. They are not
releases: please go back to the normal patch once you've tested.

  TengaiMakyou4_EN_v1.0.4_test_novoice.xdelta   no voice subtitles (movie subtitles kept)
  TengaiMakyou4_EN_v1.0.4_test_nomovie.xdelta   no movie subtitles (voice subtitles kept)
  TengaiMakyou4_EN_v1.0.4_test_nohooks.xdelta   neither (all text is still in English)

HOW TO TEST
1. Patch the Japanese image with one of them (same base image and command as the normal patch, see below).
2. Load your save from just before the movie that hangs and let it play.
3. Report, for each test build you tried: did the movie play, or did it go black / hang?
   Please also say which PSP model and firmware/CFW you use.
Your saves work with every build.

Base image (ULJM-05106): Tengai_Makyou_The_Apocalypse_IV_JPN_PSP-Caravan.iso
  size 1,319,403,520 bytes, CRC32 66b4fe2f, SHA-1 c2b88df62da4df3c5c507fbfd5235493801ce577

  xdelta3 -d -B 1319403520 -s Tengai_Makyou_The_Apocalypse_IV_JPN_PSP-Caravan.iso TengaiMakyou4_EN_v1.0.4_test_nohooks.xdelta "Tengai Makyou 4 (test).iso"

Patched image SHA-1:
  test_novoice  3b5f62cb33d0d0e4b6b81248392f0c3b04d9e606
  test_nomovie  5167833340fa53b952412883c98d6a2ac85de6d3
  test_nohooks  b08f3e7d4fe5f78af7ec36a63a2cb68e2e4a08dc
