# Mission129 summary
Mosplot optimizer vs our sensitivity solver, ota_fc_v3 A/B, identical
equations/bounds/specs/ngspice+repair budget. Tie: both m3/Ib~10.9u/
Ccomp~0.37pF after 4 repair sims, ss105 PASS 65.6dB/10.04MHz/50.5deg/
57.2uA; tt27/ff105 spot PASS. Mosplot 300 evals/0.41s, ours 280/3.69s.
Analytic model error (gain +20dB, PM -18deg) >> optimizer difference.
PFET axis-sign + SI table fixes documented. No push, production HOLD.
