# Mission036 area-aware OTA topology — spec gates (predeclared)
Temp -40..+105C only. VDD 3.3 tt, 3.0 ss105, 3.6 ff-40. Input CM 1.65V, Cl=3pF total incl comp.
Hard: gain>=60dB, PM>=28deg, UGB>=5MHz, output DC 1.2..2.1V, IDD minimize.
Preferred: gain>=80dB, PM>=35deg, UGB>=8MHz.
System (not all re-simulated here): D<=500uV MC trimmed, SNDR>=85dB chopped sampled evidence pending,
offset sigma<=0.70mV or trim coverage, flicker fnoicor=1 chopped, PSRR/CMRR/slew/startup/excursion gates before physical.
Area: gate area + comp cap + cell estimate; chopper/trim/bias counted separately, never hidden.
Pick smallest meeting hard gates with margin; a topology failing headroom/CM/noise contributor logic is rejected even if AC passes.
Production HOLD; schematic precision before physical (owner 2026-12-24, floorplan D signalflow picked).
