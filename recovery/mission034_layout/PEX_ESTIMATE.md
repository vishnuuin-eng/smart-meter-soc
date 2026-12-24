# PEX wire-capacitance estimate — mission034 core (see pex_est.py header)

| net | M2 len/area | M3 len/area | M4 len/area | vias | C_M2 fF | C_M3 fF | C_M4 fF | C_wire fF |
|---|---|---|---|---|---|---|---|---|
| na | 348.8/174.4 | 621.7/373.0 | 75.9/45.5 | 154 | 34.6 | 71.5 | 9.7 | 115.8 |
| nt | 199.4/99.7 | 634.4/380.6 | 126.5/75.9 | 88 | 19.8 | 73.0 | 16.2 | 108.9 |
| nb | 280.8/140.4 | 629.9/377.9 | 53.2/31.9 | 94 | 27.8 | 72.5 | 6.8 | 107.1 |
| vss | 168.0/84.0 | 627.8/376.7 | 102.5/184.5 | 74 | 16.6 | 72.2 | 14.0 | 102.9 |
| vdd | 159.6/79.8 | 622.4/373.4 | 54.5/98.1 | 70 | 15.8 | 71.6 | 7.5 | 94.9 |
| no | 277.6/138.8 | 474.6/284.8 | 51.9/31.1 | 70 | 27.5 | 54.6 | 6.6 | 88.8 |
| out | 122.8/61.4 | 448.6/269.2 | 77.2/46.3 | 58 | 12.2 | 51.6 | 9.9 | 73.7 |
| nd2a | 131.6/65.8 | 313.8/188.3 | 121.3/72.8 | 29 | 13.0 | 36.1 | 15.5 | 64.7 |
| pb_fold | 144.1/72.0 | 318.4/191.0 | 98.6/59.2 | 45 | 14.3 | 36.6 | 12.6 | 63.5 |
| nd1a | 113.4/56.7 | 316.9/190.1 | 122.6/73.6 | 29 | 11.2 | 36.5 | 15.7 | 63.4 |
| g2 | 73.5/36.8 | 312.3/187.4 | 123.9/74.3 | 29 | 7.3 | 35.9 | 15.9 | 59.1 |
| g1 | 55.3/27.7 | 315.4/189.2 | 125.2/75.1 | 29 | 5.5 | 36.3 | 16.0 | 57.8 |
| nd2b | 74.8/37.4 | 298.8/179.3 | 99.9/59.9 | 23 | 7.4 | 34.4 | 12.8 | 54.6 |
| nd1b | 60.5/30.2 | 307.9/184.7 | 101.2/60.7 | 23 | 6.0 | 35.4 | 12.9 | 54.4 |
| nb_cascn | 73.2/36.6 | 325.9/195.5 | 72.0/43.2 | 17 | 7.3 | 37.5 | 9.2 | 54.0 |
| nd1c | 32.4/16.2 | 323.9/194.3 | 74.6/44.8 | 9 | 3.2 | 37.3 | 9.5 | 50.0 |
| nd2c | 37.6/18.8 | 318.8/191.3 | 73.3/44.0 | 9 | 3.7 | 36.7 | 9.4 | 49.8 |
| pb_tail | 42.0/21.0 | 330.4/198.2 | 3.9/2.3 | 17 | 4.2 | 38.0 | 0.5 | 42.7 |

Total routed wire cap (all nets, excl. supplies counted too): 1306 fF. Lengths um, areas um2.
Sensitive-node read: na/out/nd* wire cap is the layout increment on top of
device junction+gate cap (not included); g1/g2 include full trunk to pin.
Trunk-to-pin routing inflates single-row nets vs final floorplan (pins at
east edge x~310-334); treat as upper-bound-ish for those, lower bound overall
due to exclusions above. NOT a substitute for Magic/KLayout RC extraction.
