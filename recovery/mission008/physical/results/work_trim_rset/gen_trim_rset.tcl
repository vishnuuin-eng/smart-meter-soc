load trim_rset
box 0 0 10 10
magic::gencell gf180mcu::ppolyf_u rbase -spice w 4u l 29.84u m 1 snake 1 nx 4
box 420 0 430 10
magic::gencell gf180mcu::ppolyf_u rs32 -spice w 4u l 23.2u m 1 snake 1 nx 2
box 660 0 670 10
magic::gencell gf180mcu::ppolyf_u rs16 -spice w 4u l 12.24u m 1 snake 1 nx 2
box 900 0 910 10
magic::gencell gf180mcu::ppolyf_u rs8 -spice w 4u l 6.76u m 1 snake 1 nx 2
box 1140 0 1150 10
magic::gencell gf180mcu::ppolyf_u rs4 -spice w 4u l 4.02u m 1 snake 1 nx 2
box 1380 0 1390 10
magic::gencell gf180mcu::ppolyf_u rs2 -spice w 4u l 2.74u m 1 snake 0 nx 1
box 1620 0 1630 10
magic::gencell gf180mcu::ppolyf_u rs1 -spice w 4u l 1.37u m 1 snake 0 nx 1
box 1860 0 1870 10
magic::gencell gf180mcu::ppolyf_u rs05 -spice w 4u l 0.7u m 1 snake 0 nx 1
box 0 -720 10 -710
magic::gencell gf180mcu::nfet_03v3 sw0_D -spice w 20u l 0.5u m 1 nf 1 doports 0
box 70 -720 80 -710
magic::gencell gf180mcu::nfet_03v3 sw1_S32 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 140 -720 150 -710
magic::gencell gf180mcu::nfet_03v3 sw2_S32 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 210 -720 220 -710
magic::gencell gf180mcu::nfet_03v3 sw3_S32 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 280 -720 290 -710
magic::gencell gf180mcu::nfet_03v3 sw4_S16 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 350 -720 360 -710
magic::gencell gf180mcu::nfet_03v3 sw5_S16 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 420 -720 430 -710
magic::gencell gf180mcu::nfet_03v3 sw6_S16 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 490 -720 500 -710
magic::gencell gf180mcu::nfet_03v3 sw7_S8 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 560 -720 570 -710
magic::gencell gf180mcu::nfet_03v3 sw8_S8 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 630 -720 640 -710
magic::gencell gf180mcu::nfet_03v3 sw9_S8 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 700 -720 710 -710
magic::gencell gf180mcu::nfet_03v3 sw10_S4 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 770 -720 780 -710
magic::gencell gf180mcu::nfet_03v3 sw11_S4 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 840 -720 850 -710
magic::gencell gf180mcu::nfet_03v3 sw12_S4 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 910 -720 920 -710
magic::gencell gf180mcu::nfet_03v3 sw13_S2 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 980 -720 990 -710
magic::gencell gf180mcu::nfet_03v3 sw14_S2 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 1050 -720 1060 -710
magic::gencell gf180mcu::nfet_03v3 sw15_S2 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 1120 -720 1130 -710
magic::gencell gf180mcu::nfet_03v3 sw16_S1 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 1190 -720 1200 -710
magic::gencell gf180mcu::nfet_03v3 sw17_S1 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 1260 -720 1270 -710
magic::gencell gf180mcu::nfet_03v3 sw18_S1 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 1330 -720 1340 -710
magic::gencell gf180mcu::nfet_03v3 sw19_S05 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 1400 -720 1410 -710
magic::gencell gf180mcu::nfet_03v3 sw20_S05 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 1470 -720 1480 -710
magic::gencell gf180mcu::nfet_03v3 sw21_S05 -spice w 20u l 0.5u m 1 nf 1 doports 0
box 1540 -720 1550 -710
magic::gencell gf180mcu::nfet_03v3 sw22_D -spice w 20u l 0.5u m 1 nf 1 doports 0
select top cell
expand
box -40 -46 2140 -34
paint metal3
box -40 -69 2140 -57
paint metal3
box -40 -92 2140 -80
paint metal3
box -40 -115 2140 -103
paint metal3
box -40 -138 2140 -126
paint metal3
box -40 -161 2140 -149
paint metal3
box -40 -184 2140 -172
paint metal3
box -40 -207 2140 -195
paint metal3
box -40 -230 2140 -218
paint metal3
box 88 -1006 240 -994
paint metal4
box 298 -1006 450 -994
paint metal4
box 508 -1006 660 -994
paint metal4
box 718 -1006 870 -994
paint metal4
box 928 -1006 1080 -994
paint metal4
box 1138 -1006 1290 -994
paint metal4
box 1348 -1006 1500 -994
paint metal4
box 50 14 62 24
paint metal1
box 53 16 59 22
paint m2c
box 52 -46 60 24
paint metal2
box 53 -43 59 -37
paint m3c
box 314 14 326 24
paint metal1
box 317 16 323 22
paint m2c
box 316 -69 324 24
paint metal2
box 317 -66 323 -60
paint m3c
box 182 -4 194 4
paint metal1
box 185 -3 191 3
paint m2c
box 184 -4 192 4
paint metal2
box 185 -3 191 3
paint m3c
box 184 -4 192 4
paint metal3
box 185 -3 191 3
paint via3
box 184 -230 192 4
paint metal4
box 185 -227 191 -221
paint via3
box 470 14 482 24
paint metal1
box 473 16 479 22
paint m2c
box 472 -69 480 24
paint metal2
box 473 -66 479 -60
paint m3c
box 558 14 570 24
paint metal1
box 561 16 567 22
paint m2c
box 560 -92 568 24
paint metal2
box 561 -89 567 -83
paint m3c
box 514 -4 526 4
paint metal1
box 517 -3 523 3
paint m2c
box 516 -4 524 4
paint metal2
box 517 -3 523 3
paint m3c
box 516 -4 524 4
paint metal3
box 517 -3 523 3
paint via3
box 516 -230 524 4
paint metal4
box 517 -227 523 -221
paint via3
box 710 14 722 24
paint metal1
box 713 16 719 22
paint m2c
box 712 -92 720 24
paint metal2
box 713 -89 719 -83
paint m3c
box 798 14 810 24
paint metal1
box 801 16 807 22
paint m2c
box 800 -115 808 24
paint metal2
box 801 -112 807 -106
paint m3c
box 754 -4 766 4
paint metal1
box 757 -3 763 3
paint m2c
box 756 -4 764 4
paint metal2
box 757 -3 763 3
paint m3c
box 756 -4 764 4
paint metal3
box 757 -3 763 3
paint via3
box 756 -230 764 4
paint metal4
box 757 -227 763 -221
paint via3
box 950 14 962 24
paint metal1
box 953 16 959 22
paint m2c
box 952 -115 960 24
paint metal2
box 953 -112 959 -106
paint m3c
box 1038 14 1050 24
paint metal1
box 1041 16 1047 22
paint m2c
box 1040 -138 1048 24
paint metal2
box 1041 -135 1047 -129
paint m3c
box 994 -4 1006 4
paint metal1
box 997 -3 1003 3
paint m2c
box 996 -4 1004 4
paint metal2
box 997 -3 1003 3
paint m3c
box 996 -4 1004 4
paint metal3
box 997 -3 1003 3
paint via3
box 996 -230 1004 4
paint metal4
box 997 -227 1003 -221
paint via3
box 1190 14 1202 24
paint metal1
box 1193 16 1199 22
paint m2c
box 1192 -138 1200 24
paint metal2
box 1193 -135 1199 -129
paint m3c
box 1278 14 1290 24
paint metal1
box 1281 16 1287 22
paint m2c
box 1280 -161 1288 24
paint metal2
box 1281 -158 1287 -152
paint m3c
box 1234 -4 1246 4
paint metal1
box 1237 -3 1243 3
paint m2c
box 1236 -4 1244 4
paint metal2
box 1237 -3 1243 3
paint m3c
box 1236 -4 1244 4
paint metal3
box 1237 -3 1243 3
paint via3
box 1236 -230 1244 4
paint metal4
box 1237 -227 1243 -221
paint via3
box 1430 14 1442 24
paint metal1
box 1433 16 1439 22
paint m2c
box 1432 -184 1440 24
paint metal2
box 1433 -181 1439 -175
paint m3c
box 1474 -4 1486 4
paint metal1
box 1477 -3 1483 3
paint m2c
box 1476 -4 1484 4
paint metal2
box 1477 -3 1483 3
paint m3c
box 1476 -4 1484 4
paint metal3
box 1477 -3 1483 3
paint via3
box 1476 -230 1484 4
paint metal4
box 1477 -227 1483 -221
paint via3
box 1430 82 1442 92
paint metal1
box 1433 84 1439 90
paint m2c
box 1432 83 1510 91
paint metal2
box 1502 -161 1510 91
paint metal2
box 1503 -158 1509 -152
paint m3c
box 1670 14 1682 24
paint metal1
box 1673 16 1679 22
paint m2c
box 1672 -207 1680 24
paint metal2
box 1673 -204 1679 -198
paint m3c
box 1714 -4 1726 4
paint metal1
box 1717 -3 1723 3
paint m2c
box 1716 -4 1724 4
paint metal2
box 1717 -3 1723 3
paint m3c
box 1716 -4 1724 4
paint metal3
box 1717 -3 1723 3
paint via3
box 1716 -230 1724 4
paint metal4
box 1717 -227 1723 -221
paint via3
box 1670 55 1682 65
paint metal1
box 1673 57 1679 63
paint m2c
box 1672 56 1750 64
paint metal2
box 1742 -184 1750 64
paint metal2
box 1743 -181 1749 -175
paint m3c
box 1910 14 1922 24
paint metal1
box 1913 16 1919 22
paint m2c
box 1912 -230 1920 24
paint metal2
box 1913 -227 1919 -221
paint m3c
box 1954 -4 1966 4
paint metal1
box 1957 -3 1963 3
paint m2c
box 1956 -4 1964 4
paint metal2
box 1957 -3 1963 3
paint m3c
box 1956 -4 1964 4
paint metal3
box 1957 -3 1963 3
paint via3
box 1956 -230 1964 4
paint metal4
box 1957 -227 1963 -221
paint via3
box 1910 41 1922 51
paint metal1
box 1913 43 1919 49
paint m2c
box 1912 42 1990 50
paint metal2
box 1982 -207 1990 50
paint metal2
box 1983 -204 1989 -198
paint m3c
box 8 -703 19 -307
paint metal1
box 29 -703 40 -307
paint metal1
box 21 -302 27 -297
paint metal1
box 8 -317 20 -307
paint metal1
box 11 -315 17 -309
paint m2c
box 10 -317 18 -218
paint metal2
box 11 -227 17 -221
paint m3c
box 18 -305 30 -297
paint metal1
box 21 -304 27 -298
paint m2c
box 20 -305 28 -218
paint metal2
box 21 -227 27 -221
paint m3c
box 28 -317 40 -307
paint metal1
box 31 -315 37 -309
paint m2c
box 30 -317 38 -218
paint metal2
box 31 -227 37 -221
paint m3c
box 42 -317 54 -307
paint metal1
box 45 -315 51 -309
paint m2c
box 44 -317 52 -218
paint metal2
box 45 -227 51 -221
paint m3c
box 78 -703 89 -307
paint metal1
box 99 -703 110 -307
paint metal1
box 91 -302 97 -297
paint metal1
box 78 -317 90 -307
paint metal1
box 81 -315 87 -309
paint m2c
box 80 -317 88 -57
paint metal2
box 81 -66 87 -60
paint m3c
box 88 -305 100 -297
paint metal1
box 91 -304 97 -298
paint m2c
box 90 -305 98 -297
paint metal2
box 91 -304 97 -298
paint m3c
box 90 -305 98 -297
paint metal3
box 91 -304 97 -298
paint via3
box 90 -305 98 -297
paint metal4
box 91 -304 97 -298
paint via4
box 90 -1006 98 -297
paint metal5
box 91 -1003 97 -997
paint via4
box 98 -317 110 -307
paint metal1
box 101 -315 107 -309
paint m2c
box 100 -317 108 -80
paint metal2
box 101 -89 107 -83
paint m3c
box 112 -317 124 -307
paint metal1
box 115 -315 121 -309
paint m2c
box 114 -317 122 -218
paint metal2
box 115 -227 121 -221
paint m3c
box 148 -703 159 -307
paint metal1
box 169 -703 180 -307
paint metal1
box 161 -302 167 -297
paint metal1
box 148 -317 160 -307
paint metal1
box 151 -315 157 -309
paint m2c
box 150 -317 158 -57
paint metal2
box 151 -66 157 -60
paint m3c
box 158 -305 170 -297
paint metal1
box 161 -304 167 -298
paint m2c
box 160 -305 168 -297
paint metal2
box 161 -304 167 -298
paint m3c
box 160 -305 168 -297
paint metal3
box 161 -304 167 -298
paint via3
box 160 -305 168 -297
paint metal4
box 161 -304 167 -298
paint via4
box 160 -1006 168 -297
paint metal5
box 161 -1003 167 -997
paint via4
box 168 -317 180 -307
paint metal1
box 171 -315 177 -309
paint m2c
box 170 -317 178 -80
paint metal2
box 171 -89 177 -83
paint m3c
box 182 -317 194 -307
paint metal1
box 185 -315 191 -309
paint m2c
box 184 -317 192 -218
paint metal2
box 185 -227 191 -221
paint m3c
box 218 -703 229 -307
paint metal1
box 239 -703 250 -307
paint metal1
box 231 -302 237 -297
paint metal1
box 218 -317 230 -307
paint metal1
box 221 -315 227 -309
paint m2c
box 220 -317 228 -57
paint metal2
box 221 -66 227 -60
paint m3c
box 228 -305 240 -297
paint metal1
box 231 -304 237 -298
paint m2c
box 230 -305 238 -297
paint metal2
box 231 -304 237 -298
paint m3c
box 230 -305 238 -297
paint metal3
box 231 -304 237 -298
paint via3
box 230 -305 238 -297
paint metal4
box 231 -304 237 -298
paint via4
box 230 -1006 238 -297
paint metal5
box 231 -1003 237 -997
paint via4
box 238 -317 250 -307
paint metal1
box 241 -315 247 -309
paint m2c
box 240 -317 248 -80
paint metal2
box 241 -89 247 -83
paint m3c
box 252 -317 264 -307
paint metal1
box 255 -315 261 -309
paint m2c
box 254 -317 262 -218
paint metal2
box 255 -227 261 -221
paint m3c
box 288 -703 299 -307
paint metal1
box 309 -703 320 -307
paint metal1
box 301 -302 307 -297
paint metal1
box 288 -317 300 -307
paint metal1
box 291 -315 297 -309
paint m2c
box 290 -317 298 -80
paint metal2
box 291 -89 297 -83
paint m3c
box 298 -305 310 -297
paint metal1
box 301 -304 307 -298
paint m2c
box 300 -305 308 -297
paint metal2
box 301 -304 307 -298
paint m3c
box 300 -305 308 -297
paint metal3
box 301 -304 307 -298
paint via3
box 300 -305 308 -297
paint metal4
box 301 -304 307 -298
paint via4
box 300 -1006 308 -297
paint metal5
box 301 -1003 307 -997
paint via4
box 308 -317 320 -307
paint metal1
box 311 -315 317 -309
paint m2c
box 310 -317 318 -103
paint metal2
box 311 -112 317 -106
paint m3c
box 322 -317 334 -307
paint metal1
box 325 -315 331 -309
paint m2c
box 324 -317 332 -218
paint metal2
box 325 -227 331 -221
paint m3c
box 358 -703 369 -307
paint metal1
box 379 -703 390 -307
paint metal1
box 371 -302 377 -297
paint metal1
box 358 -317 370 -307
paint metal1
box 361 -315 367 -309
paint m2c
box 360 -317 368 -80
paint metal2
box 361 -89 367 -83
paint m3c
box 368 -305 380 -297
paint metal1
box 371 -304 377 -298
paint m2c
box 370 -305 378 -297
paint metal2
box 371 -304 377 -298
paint m3c
box 370 -305 378 -297
paint metal3
box 371 -304 377 -298
paint via3
box 370 -305 378 -297
paint metal4
box 371 -304 377 -298
paint via4
box 370 -1006 378 -297
paint metal5
box 371 -1003 377 -997
paint via4
box 378 -317 390 -307
paint metal1
box 381 -315 387 -309
paint m2c
box 380 -317 388 -103
paint metal2
box 381 -112 387 -106
paint m3c
box 392 -317 404 -307
paint metal1
box 395 -315 401 -309
paint m2c
box 394 -317 402 -218
paint metal2
box 395 -227 401 -221
paint m3c
box 428 -703 439 -307
paint metal1
box 449 -703 460 -307
paint metal1
box 441 -302 447 -297
paint metal1
box 428 -317 440 -307
paint metal1
box 431 -315 437 -309
paint m2c
box 430 -317 438 -80
paint metal2
box 431 -89 437 -83
paint m3c
box 438 -305 450 -297
paint metal1
box 441 -304 447 -298
paint m2c
box 440 -305 448 -297
paint metal2
box 441 -304 447 -298
paint m3c
box 440 -305 448 -297
paint metal3
box 441 -304 447 -298
paint via3
box 440 -305 448 -297
paint metal4
box 441 -304 447 -298
paint via4
box 440 -1006 448 -297
paint metal5
box 441 -1003 447 -997
paint via4
box 448 -317 460 -307
paint metal1
box 451 -315 457 -309
paint m2c
box 450 -317 458 -103
paint metal2
box 451 -112 457 -106
paint m3c
box 462 -317 474 -307
paint metal1
box 465 -315 471 -309
paint m2c
box 464 -317 472 -218
paint metal2
box 465 -227 471 -221
paint m3c
box 498 -703 509 -307
paint metal1
box 519 -703 530 -307
paint metal1
box 511 -302 517 -297
paint metal1
box 498 -317 510 -307
paint metal1
box 501 -315 507 -309
paint m2c
box 500 -317 508 -103
paint metal2
box 501 -112 507 -106
paint m3c
box 508 -305 520 -297
paint metal1
box 511 -304 517 -298
paint m2c
box 510 -305 518 -297
paint metal2
box 511 -304 517 -298
paint m3c
box 510 -305 518 -297
paint metal3
box 511 -304 517 -298
paint via3
box 510 -305 518 -297
paint metal4
box 511 -304 517 -298
paint via4
box 510 -1006 518 -297
paint metal5
box 511 -1003 517 -997
paint via4
box 518 -317 530 -307
paint metal1
box 521 -315 527 -309
paint m2c
box 520 -317 528 -126
paint metal2
box 521 -135 527 -129
paint m3c
box 532 -317 544 -307
paint metal1
box 535 -315 541 -309
paint m2c
box 534 -317 542 -218
paint metal2
box 535 -227 541 -221
paint m3c
box 568 -703 579 -307
paint metal1
box 589 -703 600 -307
paint metal1
box 581 -302 587 -297
paint metal1
box 568 -317 580 -307
paint metal1
box 571 -315 577 -309
paint m2c
box 570 -317 578 -103
paint metal2
box 571 -112 577 -106
paint m3c
box 578 -305 590 -297
paint metal1
box 581 -304 587 -298
paint m2c
box 580 -305 588 -297
paint metal2
box 581 -304 587 -298
paint m3c
box 580 -305 588 -297
paint metal3
box 581 -304 587 -298
paint via3
box 580 -305 588 -297
paint metal4
box 581 -304 587 -298
paint via4
box 580 -1006 588 -297
paint metal5
box 581 -1003 587 -997
paint via4
box 588 -317 600 -307
paint metal1
box 591 -315 597 -309
paint m2c
box 590 -317 598 -126
paint metal2
box 591 -135 597 -129
paint m3c
box 602 -317 614 -307
paint metal1
box 605 -315 611 -309
paint m2c
box 604 -317 612 -218
paint metal2
box 605 -227 611 -221
paint m3c
box 638 -703 649 -307
paint metal1
box 659 -703 670 -307
paint metal1
box 651 -302 657 -297
paint metal1
box 638 -317 650 -307
paint metal1
box 641 -315 647 -309
paint m2c
box 640 -317 648 -103
paint metal2
box 641 -112 647 -106
paint m3c
box 648 -305 660 -297
paint metal1
box 651 -304 657 -298
paint m2c
box 650 -305 658 -297
paint metal2
box 651 -304 657 -298
paint m3c
box 650 -305 658 -297
paint metal3
box 651 -304 657 -298
paint via3
box 650 -305 658 -297
paint metal4
box 651 -304 657 -298
paint via4
box 650 -1006 658 -297
paint metal5
box 651 -1003 657 -997
paint via4
box 658 -317 670 -307
paint metal1
box 661 -315 667 -309
paint m2c
box 660 -317 668 -126
paint metal2
box 661 -135 667 -129
paint m3c
box 672 -317 684 -307
paint metal1
box 675 -315 681 -309
paint m2c
box 674 -317 682 -218
paint metal2
box 675 -227 681 -221
paint m3c
box 708 -703 719 -307
paint metal1
box 729 -703 740 -307
paint metal1
box 721 -302 727 -297
paint metal1
box 708 -317 720 -307
paint metal1
box 711 -315 717 -309
paint m2c
box 710 -317 718 -126
paint metal2
box 711 -135 717 -129
paint m3c
box 718 -305 730 -297
paint metal1
box 721 -304 727 -298
paint m2c
box 720 -305 728 -297
paint metal2
box 721 -304 727 -298
paint m3c
box 720 -305 728 -297
paint metal3
box 721 -304 727 -298
paint via3
box 720 -305 728 -297
paint metal4
box 721 -304 727 -298
paint via4
box 720 -1006 728 -297
paint metal5
box 721 -1003 727 -997
paint via4
box 728 -317 740 -307
paint metal1
box 731 -315 737 -309
paint m2c
box 730 -317 738 -149
paint metal2
box 731 -158 737 -152
paint m3c
box 742 -317 754 -307
paint metal1
box 745 -315 751 -309
paint m2c
box 744 -317 752 -218
paint metal2
box 745 -227 751 -221
paint m3c
box 778 -703 789 -307
paint metal1
box 799 -703 810 -307
paint metal1
box 791 -302 797 -297
paint metal1
box 778 -317 790 -307
paint metal1
box 781 -315 787 -309
paint m2c
box 780 -317 788 -126
paint metal2
box 781 -135 787 -129
paint m3c
box 788 -305 800 -297
paint metal1
box 791 -304 797 -298
paint m2c
box 790 -305 798 -297
paint metal2
box 791 -304 797 -298
paint m3c
box 790 -305 798 -297
paint metal3
box 791 -304 797 -298
paint via3
box 790 -305 798 -297
paint metal4
box 791 -304 797 -298
paint via4
box 790 -1006 798 -297
paint metal5
box 791 -1003 797 -997
paint via4
box 798 -317 810 -307
paint metal1
box 801 -315 807 -309
paint m2c
box 800 -317 808 -149
paint metal2
box 801 -158 807 -152
paint m3c
box 812 -317 824 -307
paint metal1
box 815 -315 821 -309
paint m2c
box 814 -317 822 -218
paint metal2
box 815 -227 821 -221
paint m3c
box 848 -703 859 -307
paint metal1
box 869 -703 880 -307
paint metal1
box 861 -302 867 -297
paint metal1
box 848 -317 860 -307
paint metal1
box 851 -315 857 -309
paint m2c
box 850 -317 858 -126
paint metal2
box 851 -135 857 -129
paint m3c
box 858 -305 870 -297
paint metal1
box 861 -304 867 -298
paint m2c
box 860 -305 868 -297
paint metal2
box 861 -304 867 -298
paint m3c
box 860 -305 868 -297
paint metal3
box 861 -304 867 -298
paint via3
box 860 -305 868 -297
paint metal4
box 861 -304 867 -298
paint via4
box 860 -1006 868 -297
paint metal5
box 861 -1003 867 -997
paint via4
box 868 -317 880 -307
paint metal1
box 871 -315 877 -309
paint m2c
box 870 -317 878 -149
paint metal2
box 871 -158 877 -152
paint m3c
box 882 -317 894 -307
paint metal1
box 885 -315 891 -309
paint m2c
box 884 -317 892 -218
paint metal2
box 885 -227 891 -221
paint m3c
box 918 -703 929 -307
paint metal1
box 939 -703 950 -307
paint metal1
box 931 -302 937 -297
paint metal1
box 918 -317 930 -307
paint metal1
box 921 -315 927 -309
paint m2c
box 920 -317 928 -149
paint metal2
box 921 -158 927 -152
paint m3c
box 928 -305 940 -297
paint metal1
box 931 -304 937 -298
paint m2c
box 930 -305 938 -297
paint metal2
box 931 -304 937 -298
paint m3c
box 930 -305 938 -297
paint metal3
box 931 -304 937 -298
paint via3
box 930 -305 938 -297
paint metal4
box 931 -304 937 -298
paint via4
box 930 -1006 938 -297
paint metal5
box 931 -1003 937 -997
paint via4
box 938 -317 950 -307
paint metal1
box 941 -315 947 -309
paint m2c
box 940 -317 948 -172
paint metal2
box 941 -181 947 -175
paint m3c
box 952 -317 964 -307
paint metal1
box 955 -315 961 -309
paint m2c
box 954 -317 962 -218
paint metal2
box 955 -227 961 -221
paint m3c
box 988 -703 999 -307
paint metal1
box 1009 -703 1020 -307
paint metal1
box 1001 -302 1007 -297
paint metal1
box 988 -317 1000 -307
paint metal1
box 991 -315 997 -309
paint m2c
box 990 -317 998 -149
paint metal2
box 991 -158 997 -152
paint m3c
box 998 -305 1010 -297
paint metal1
box 1001 -304 1007 -298
paint m2c
box 1000 -305 1008 -297
paint metal2
box 1001 -304 1007 -298
paint m3c
box 1000 -305 1008 -297
paint metal3
box 1001 -304 1007 -298
paint via3
box 1000 -305 1008 -297
paint metal4
box 1001 -304 1007 -298
paint via4
box 1000 -1006 1008 -297
paint metal5
box 1001 -1003 1007 -997
paint via4
box 1008 -317 1020 -307
paint metal1
box 1011 -315 1017 -309
paint m2c
box 1010 -317 1018 -172
paint metal2
box 1011 -181 1017 -175
paint m3c
box 1022 -317 1034 -307
paint metal1
box 1025 -315 1031 -309
paint m2c
box 1024 -317 1032 -218
paint metal2
box 1025 -227 1031 -221
paint m3c
box 1058 -703 1069 -307
paint metal1
box 1079 -703 1090 -307
paint metal1
box 1071 -302 1077 -297
paint metal1
box 1058 -317 1070 -307
paint metal1
box 1061 -315 1067 -309
paint m2c
box 1060 -317 1068 -149
paint metal2
box 1061 -158 1067 -152
paint m3c
box 1068 -305 1080 -297
paint metal1
box 1071 -304 1077 -298
paint m2c
box 1070 -305 1078 -297
paint metal2
box 1071 -304 1077 -298
paint m3c
box 1070 -305 1078 -297
paint metal3
box 1071 -304 1077 -298
paint via3
box 1070 -305 1078 -297
paint metal4
box 1071 -304 1077 -298
paint via4
box 1070 -1006 1078 -297
paint metal5
box 1071 -1003 1077 -997
paint via4
box 1078 -317 1090 -307
paint metal1
box 1081 -315 1087 -309
paint m2c
box 1080 -317 1088 -172
paint metal2
box 1081 -181 1087 -175
paint m3c
box 1092 -317 1104 -307
paint metal1
box 1095 -315 1101 -309
paint m2c
box 1094 -317 1102 -218
paint metal2
box 1095 -227 1101 -221
paint m3c
box 1128 -703 1139 -307
paint metal1
box 1149 -703 1160 -307
paint metal1
box 1141 -302 1147 -297
paint metal1
box 1128 -317 1140 -307
paint metal1
box 1131 -315 1137 -309
paint m2c
box 1130 -317 1138 -172
paint metal2
box 1131 -181 1137 -175
paint m3c
box 1138 -305 1150 -297
paint metal1
box 1141 -304 1147 -298
paint m2c
box 1140 -305 1148 -297
paint metal2
box 1141 -304 1147 -298
paint m3c
box 1140 -305 1148 -297
paint metal3
box 1141 -304 1147 -298
paint via3
box 1140 -305 1148 -297
paint metal4
box 1141 -304 1147 -298
paint via4
box 1140 -1006 1148 -297
paint metal5
box 1141 -1003 1147 -997
paint via4
box 1148 -317 1160 -307
paint metal1
box 1151 -315 1157 -309
paint m2c
box 1150 -317 1158 -195
paint metal2
box 1151 -204 1157 -198
paint m3c
box 1162 -317 1174 -307
paint metal1
box 1165 -315 1171 -309
paint m2c
box 1164 -317 1172 -218
paint metal2
box 1165 -227 1171 -221
paint m3c
box 1198 -703 1209 -307
paint metal1
box 1219 -703 1230 -307
paint metal1
box 1211 -302 1217 -297
paint metal1
box 1198 -317 1210 -307
paint metal1
box 1201 -315 1207 -309
paint m2c
box 1200 -317 1208 -172
paint metal2
box 1201 -181 1207 -175
paint m3c
box 1208 -305 1220 -297
paint metal1
box 1211 -304 1217 -298
paint m2c
box 1210 -305 1218 -297
paint metal2
box 1211 -304 1217 -298
paint m3c
box 1210 -305 1218 -297
paint metal3
box 1211 -304 1217 -298
paint via3
box 1210 -305 1218 -297
paint metal4
box 1211 -304 1217 -298
paint via4
box 1210 -1006 1218 -297
paint metal5
box 1211 -1003 1217 -997
paint via4
box 1218 -317 1230 -307
paint metal1
box 1221 -315 1227 -309
paint m2c
box 1220 -317 1228 -195
paint metal2
box 1221 -204 1227 -198
paint m3c
box 1232 -317 1244 -307
paint metal1
box 1235 -315 1241 -309
paint m2c
box 1234 -317 1242 -218
paint metal2
box 1235 -227 1241 -221
paint m3c
box 1268 -703 1279 -307
paint metal1
box 1289 -703 1300 -307
paint metal1
box 1281 -302 1287 -297
paint metal1
box 1268 -317 1280 -307
paint metal1
box 1271 -315 1277 -309
paint m2c
box 1270 -317 1278 -172
paint metal2
box 1271 -181 1277 -175
paint m3c
box 1278 -305 1290 -297
paint metal1
box 1281 -304 1287 -298
paint m2c
box 1280 -305 1288 -297
paint metal2
box 1281 -304 1287 -298
paint m3c
box 1280 -305 1288 -297
paint metal3
box 1281 -304 1287 -298
paint via3
box 1280 -305 1288 -297
paint metal4
box 1281 -304 1287 -298
paint via4
box 1280 -1006 1288 -297
paint metal5
box 1281 -1003 1287 -997
paint via4
box 1288 -317 1300 -307
paint metal1
box 1291 -315 1297 -309
paint m2c
box 1290 -317 1298 -195
paint metal2
box 1291 -204 1297 -198
paint m3c
box 1302 -317 1314 -307
paint metal1
box 1305 -315 1311 -309
paint m2c
box 1304 -317 1312 -218
paint metal2
box 1305 -227 1311 -221
paint m3c
box 1338 -703 1349 -307
paint metal1
box 1359 -703 1370 -307
paint metal1
box 1351 -302 1357 -297
paint metal1
box 1338 -317 1350 -307
paint metal1
box 1341 -315 1347 -309
paint m2c
box 1340 -317 1348 -195
paint metal2
box 1341 -204 1347 -198
paint m3c
box 1348 -305 1360 -297
paint metal1
box 1351 -304 1357 -298
paint m2c
box 1350 -305 1358 -297
paint metal2
box 1351 -304 1357 -298
paint m3c
box 1350 -305 1358 -297
paint metal3
box 1351 -304 1357 -298
paint via3
box 1350 -305 1358 -297
paint metal4
box 1351 -304 1357 -298
paint via4
box 1350 -1006 1358 -297
paint metal5
box 1351 -1003 1357 -997
paint via4
box 1358 -317 1370 -307
paint metal1
box 1361 -315 1367 -309
paint m2c
box 1360 -317 1368 -218
paint metal2
box 1361 -227 1367 -221
paint m3c
box 1372 -317 1384 -307
paint metal1
box 1375 -315 1381 -309
paint m2c
box 1374 -317 1382 -218
paint metal2
box 1375 -227 1381 -221
paint m3c
box 1408 -703 1419 -307
paint metal1
box 1429 -703 1440 -307
paint metal1
box 1421 -302 1427 -297
paint metal1
box 1408 -317 1420 -307
paint metal1
box 1411 -315 1417 -309
paint m2c
box 1410 -317 1418 -195
paint metal2
box 1411 -204 1417 -198
paint m3c
box 1418 -305 1430 -297
paint metal1
box 1421 -304 1427 -298
paint m2c
box 1420 -305 1428 -297
paint metal2
box 1421 -304 1427 -298
paint m3c
box 1420 -305 1428 -297
paint metal3
box 1421 -304 1427 -298
paint via3
box 1420 -305 1428 -297
paint metal4
box 1421 -304 1427 -298
paint via4
box 1420 -1006 1428 -297
paint metal5
box 1421 -1003 1427 -997
paint via4
box 1428 -317 1440 -307
paint metal1
box 1431 -315 1437 -309
paint m2c
box 1430 -317 1438 -218
paint metal2
box 1431 -227 1437 -221
paint m3c
box 1442 -317 1454 -307
paint metal1
box 1445 -315 1451 -309
paint m2c
box 1444 -317 1452 -218
paint metal2
box 1445 -227 1451 -221
paint m3c
box 1478 -703 1489 -307
paint metal1
box 1499 -703 1510 -307
paint metal1
box 1491 -302 1497 -297
paint metal1
box 1478 -317 1490 -307
paint metal1
box 1481 -315 1487 -309
paint m2c
box 1480 -317 1488 -195
paint metal2
box 1481 -204 1487 -198
paint m3c
box 1488 -305 1500 -297
paint metal1
box 1491 -304 1497 -298
paint m2c
box 1490 -305 1498 -297
paint metal2
box 1491 -304 1497 -298
paint m3c
box 1490 -305 1498 -297
paint metal3
box 1491 -304 1497 -298
paint via3
box 1490 -305 1498 -297
paint metal4
box 1491 -304 1497 -298
paint via4
box 1490 -1006 1498 -297
paint metal5
box 1491 -1003 1497 -997
paint via4
box 1498 -317 1510 -307
paint metal1
box 1501 -315 1507 -309
paint m2c
box 1500 -317 1508 -218
paint metal2
box 1501 -227 1507 -221
paint m3c
box 1512 -317 1524 -307
paint metal1
box 1515 -315 1521 -309
paint m2c
box 1514 -317 1522 -218
paint metal2
box 1515 -227 1521 -221
paint m3c
box 1548 -703 1559 -307
paint metal1
box 1569 -703 1580 -307
paint metal1
box 1561 -302 1567 -297
paint metal1
box 1548 -317 1560 -307
paint metal1
box 1551 -315 1557 -309
paint m2c
box 1550 -317 1558 -218
paint metal2
box 1551 -227 1557 -221
paint m3c
box 1558 -305 1570 -297
paint metal1
box 1561 -304 1567 -298
paint m2c
box 1560 -305 1568 -218
paint metal2
box 1561 -227 1567 -221
paint m3c
box 1568 -317 1580 -307
paint metal1
box 1571 -315 1577 -309
paint m2c
box 1570 -317 1578 -218
paint metal2
box 1571 -227 1577 -221
paint m3c
box 1582 -317 1594 -307
paint metal1
box 1585 -315 1591 -309
paint m2c
box 1584 -317 1592 -218
paint metal2
box 1585 -227 1591 -221
paint m3c
box -30 -40 -30 -40
label X
port make
box -30 -224 -30 -224
label VSS
port make
box 164 -1000 164 -1000
label T32
port make
box 374 -1000 374 -1000
label T16
port make
box 584 -1000 584 -1000
label T8
port make
box 794 -1000 794 -1000
label T4
port make
box 1004 -1000 1004 -1000
label T2
port make
box 1214 -1000 1214 -1000
label T1
port make
box 1424 -1000 1424 -1000
label T05
port make
box -30 -63 -30 -63
label N0
box -30 -86 -30 -86
label N1
box -30 -109 -30 -109
label N2
box -30 -132 -30 -132
label N3
box -30 -155 -30 -155
label N4
box -30 -178 -30 -178
label N5
box -30 -201 -30 -201
label N6
select top cell
expand
drc check
drc count
puts "RESULT trim_rset DRC_DONE"
foreach c [cellname list allcells] { if {[string match nfet_* $c] || [string match pfet_* $c] || [string match ppolyf_* $c] || [string match cap_* $c]} { load $c; save } }
load trim_rset
save
load trim_rset
select top cell
expand
extract all
ext2spice lvs
ext2spice -o trim_rset_hier.spice
flatten trim_rset_flat
load trim_rset_flat
select top cell
expand
drc check
drc count
puts "RESULT trim_rset FLAT_DRC_DONE"
save
gds write trim_rset.gds
extract all
ext2spice -o trim_rset_pex.spice
ext2spice lvs
ext2spice -o trim_rset_lvs.spice
puts "RESULT trim_rset DONE"
quit -noprompt
