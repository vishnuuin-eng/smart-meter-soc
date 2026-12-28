# Missions 110-112 push note (2026-12-28)

Owner instruction: push 110-112 first, then BG layout. Candidate only; production baseline unchanged, REQUIRE_MANIFEST off, AFE schematic complete conditional, layout gated before this push, production HOLD, POR42 not executed.

- Mission110: trim stack FAIL 0/128 found (curvature dropped + ff105 tail collapse); fix candidate subset 64/64; x2 chosen, x4 fallback.
- Mission111: real curvature circuit (85% ppolyf_u + 15% pplus_u R2), full trim MC 127/128, PGA fold tail w1.5/iref18u 16/16.
- Mission112: dynamic shift x2 +0.262..+0.510mV, frozen static trim target 1.21555V, measured static 128/128 and dynamic gate x2 128/128 worst 1.714mV vs 1.824mV.

ZIPs verified on disk, unzip -t clean:
- AEIC-AUTONOMY110-2026-12-28.zip SHA-256 729ea4e4a493e05a8f419bd5bc96d5285cd37f8bb2a9e7c6e519668e186a319d
- AEIC-AUTONOMY111-2026-12-28.zip SHA-256 9fab19928a846c147aa3c841778edbe5b74d6329ebc958bf9793a0c6ca416ce5
- AEIC-AUTONOMY112-2026-12-28.zip SHA-256 9ad542f800fef09bd22917c7a00cba071ff5bbdd8c5b3f752148fd0084085559

Excluded from UTF-8 snapshot: logs/, raw/, __pycache__/*.pyc (regenerable via pushed decks+scripts; large raw outputs stay local). Curated files pushed: 4723.
