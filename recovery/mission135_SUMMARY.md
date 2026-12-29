# Mission135 summary — BG right / LDO near AFE floorplan check

No push, production HOLD, AFE not closed, 0 fully qualified.
Owner idea checked with real Mission134 block sizes: literal swap
(channels | LDO/CLK/POR/BIAS | BG) keeps envelope 2475.4x807.6 um
= 1.999 mm2, fill 85.9%, cuts LDO->AFE trunk 2195->1180 um far
channel (-46%), CLK/BIAS routes -1.02 mm, but VREF BG->COMP grows
1495->1954 um (+31%) crossing the middle stack, CLK sits between
quiet blocks, LDO heat moves beside N channel. Recommended
B135_ISO: 35 um guard channels, CLK west-aligned shield void to
BG (90.5 um), BIAS west/POR east, 20 um VREF channel; envelope
2525.4x819.6 = 2.070 mm2, fill 82.9%, fits core. Adopt B135_ISO
iff LDO out (2.493 V) is confirmed as AFE rail; AFE decks run
3.3 V so far — if LDO feeds elsewhere keep A134. CLK east-of-BG
rejected (2577.9 um > 2540 core), CLK north-of-BG rejected
(2.220 mm2). Report: mission135_bg_right/REPORT.md.
Staged local only (121-135 unpushed).
