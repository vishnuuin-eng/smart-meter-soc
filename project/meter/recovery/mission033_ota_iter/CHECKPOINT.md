# Mission033 OTA-only iterative autonomous agents (owner: do iterative, fully)
Temp max 105C. Three parallel loops + learning note. Production HOLD.
## A Trim MC PASS (sim, FF n=11)
Per-die code from hot only, codes -2..+6: ff105 screen312.1 max296 PASS; ff-40 screen343.7 max295.9 PASS. Untrimmed 657.8 FAIL. Limits: FF only, ideal nb_trim fixture/decoder, exact hot measurement assumed, D only.
## B PM fix PASS / flicker estimate
Root cause: mission030 AC decks half SC bias. True bias PM fails tt/ff. +2pF comp (Cl=3pF): PM 35.9-42.4 all corners PASS, UGB 8.75-13.5MHz. D nominal eats margin, MC required. Flicker chopped analytic est 0.30-0.57uVrms, SNDR est >85, NOT proven (sampled noise aliasing excluded).
## C Layout DRC geometry PASS
Contact exact 0.22um, grid 0.005, tap strips: 1334/4255 -> 148 -> 10 density-only violations. Top 333x149um. Density die-level FAIL retained, not LVS/full OTA.
## Learning rules added
R-trim: gain temp-dependent 37.1 hot/28.1 cold uV/code, center span not zero hot.
R-bias: AC/noise decks must match SC bias or PM corner moves.
R-contact: never snap exact-size contacts; integer-nm generator.
Next: Cl=3p+trim combined D MC ff/ss/tt, real trim bias gen, sampled-noise evidence, LVS, density fill at die level.
