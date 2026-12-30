# Mission146 summary — SRAM audit

12 SRAM macros tight (12um col gaps, 40um row gap, halo 10um/side); channels are PDN/pin-escape corridors, row gap already holds 279 logic cells. 0/504 DRT violations in/near SRAM; 498 >160um away, NE logic cluster. Truly recoverable after routing ~0.03-0.07mm2 [E] via gap shrink + PDN redo, not full 0.137mm2; mirror not LEF-legal, rotation worse. Finish DRT first. No push, production HOLD.
