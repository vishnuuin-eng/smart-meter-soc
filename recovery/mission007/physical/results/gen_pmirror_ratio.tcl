load pmirror_ratio
box 0 0 10 10
magic::gencell gf180mcu::pfet_03v3 u0_D -spice w 10u l 2u m 1 nf 1 doports 0
box 100 0 110 10
magic::gencell gf180mcu::pfet_03v3 u1_GEN -spice w 10u l 2u m 1 nf 1 doports 0
box 200 0 210 10
magic::gencell gf180mcu::pfet_03v3 u2_TOP -spice w 10u l 2u m 1 nf 1 doports 0
box 300 0 310 10
magic::gencell gf180mcu::pfet_03v3 u3_REF -spice w 10u l 2u m 1 nf 1 doports 0
box 400 0 410 10
magic::gencell gf180mcu::pfet_03v3 u4_REF -spice w 10u l 2u m 1 nf 1 doports 0
box 500 0 510 10
magic::gencell gf180mcu::pfet_03v3 u5_TOP -spice w 10u l 2u m 1 nf 1 doports 0
box 600 0 610 10
magic::gencell gf180mcu::pfet_03v3 u6_GEN -spice w 10u l 2u m 1 nf 1 doports 0
box 700 0 710 10
magic::gencell gf180mcu::pfet_03v3 u7_D -spice w 10u l 2u m 1 nf 1 doports 0
box 800 0 810 10
magic::gencell gf180mcu::pfet_03v3 u8_GEN -spice w 10u l 2u m 1 nf 1 doports 0
box 900 0 910 10
magic::gencell gf180mcu::pfet_03v3 u9_D -spice w 10u l 2u m 1 nf 1 doports 0
box 1000 0 1010 10
magic::gencell gf180mcu::pfet_03v3 u10_GEN -spice w 10u l 2u m 1 nf 1 doports 0
box 1100 0 1110 10
magic::gencell gf180mcu::pfet_03v3 u11_TOP -spice w 10u l 2u m 1 nf 1 doports 0
box 1200 0 1210 10
magic::gencell gf180mcu::pfet_03v3 u12_REF -spice w 10u l 2u m 1 nf 1 doports 0
box 1300 0 1310 10
magic::gencell gf180mcu::pfet_03v3 u13_REF -spice w 10u l 2u m 1 nf 1 doports 0
box 1400 0 1410 10
magic::gencell gf180mcu::pfet_03v3 u14_TOP -spice w 10u l 2u m 1 nf 1 doports 0
box 1500 0 1510 10
magic::gencell gf180mcu::pfet_03v3 u15_GEN -spice w 10u l 2u m 1 nf 1 doports 0
box 1600 0 1610 10
magic::gencell gf180mcu::pfet_03v3 u16_D -spice w 10u l 2u m 1 nf 1 doports 0
select top cell
expand
box -40 254 1700 266
paint metal3
box -40 278 1700 290
paint metal3
box -40 302 1700 314
paint metal3
box -40 326 1700 338
paint metal3
box -40 350 1700 362
paint metal3
box 8 17 20 213
paint metal1
box 59 17 70 213
paint metal1
box 35 218 43 223
paint metal1
box 10 203 17 213
paint metal1
box 11 205 17 211
paint m2c
box 10 203 18 266
paint metal2
box 10 254 18 266
paint metal2
box 11 257 17 263
paint m3c
box 35 215 43 223
paint metal1
box 36 216 42 222
paint m2c
box 35 215 43 266
paint metal2
box 35 254 43 266
paint metal2
box 36 257 42 263
paint m3c
box 61 203 68 213
paint metal1
box 61 205 67 211
paint m2c
box 60 203 68 266
paint metal2
box 60 254 68 266
paint metal2
box 61 257 67 263
paint m3c
box 74 215 82 223
paint metal1
box 75 216 81 222
paint m2c
box 74 215 82 266
paint metal2
box 74 254 82 266
paint metal2
box 75 257 81 263
paint m3c
box 108 17 120 213
paint metal1
box 159 17 170 213
paint metal1
box 135 218 143 223
paint metal1
box 110 203 117 213
paint metal1
box 111 205 117 211
paint m2c
box 110 203 118 362
paint metal2
box 110 350 118 362
paint metal2
box 111 353 117 359
paint m3c
box 135 215 143 223
paint metal1
box 136 216 142 222
paint m2c
box 135 215 143 290
paint metal2
box 135 278 143 290
paint metal2
box 136 281 142 287
paint m3c
box 161 203 168 213
paint metal1
box 161 205 167 211
paint m2c
box 160 203 168 266
paint metal2
box 160 254 168 266
paint metal2
box 161 257 167 263
paint m3c
box 174 215 182 223
paint metal1
box 175 216 181 222
paint m2c
box 174 215 182 266
paint metal2
box 174 254 182 266
paint metal2
box 175 257 181 263
paint m3c
box 208 17 220 213
paint metal1
box 259 17 270 213
paint metal1
box 235 218 243 223
paint metal1
box 210 203 217 213
paint metal1
box 211 205 217 211
paint m2c
box 210 203 218 338
paint metal2
box 210 326 218 338
paint metal2
box 211 329 217 335
paint m3c
box 235 215 243 223
paint metal1
box 236 216 242 222
paint m2c
box 235 215 243 290
paint metal2
box 235 278 243 290
paint metal2
box 236 281 242 287
paint m3c
box 261 203 268 213
paint metal1
box 261 205 267 211
paint m2c
box 260 203 268 266
paint metal2
box 260 254 268 266
paint metal2
box 261 257 267 263
paint m3c
box 274 215 282 223
paint metal1
box 275 216 281 222
paint m2c
box 274 215 282 266
paint metal2
box 274 254 282 266
paint metal2
box 275 257 281 263
paint m3c
box 308 17 320 213
paint metal1
box 359 17 370 213
paint metal1
box 335 218 343 223
paint metal1
box 310 203 317 213
paint metal1
box 311 205 317 211
paint m2c
box 310 203 318 314
paint metal2
box 310 302 318 314
paint metal2
box 311 305 317 311
paint m3c
box 335 215 343 223
paint metal1
box 336 216 342 222
paint m2c
box 335 215 343 290
paint metal2
box 335 278 343 290
paint metal2
box 336 281 342 287
paint m3c
box 361 203 368 213
paint metal1
box 361 205 367 211
paint m2c
box 360 203 368 266
paint metal2
box 360 254 368 266
paint metal2
box 361 257 367 263
paint m3c
box 374 215 382 223
paint metal1
box 375 216 381 222
paint m2c
box 374 215 382 266
paint metal2
box 374 254 382 266
paint metal2
box 375 257 381 263
paint m3c
box 408 17 420 213
paint metal1
box 459 17 470 213
paint metal1
box 435 218 443 223
paint metal1
box 410 203 417 213
paint metal1
box 411 205 417 211
paint m2c
box 410 203 418 314
paint metal2
box 410 302 418 314
paint metal2
box 411 305 417 311
paint m3c
box 435 215 443 223
paint metal1
box 436 216 442 222
paint m2c
box 435 215 443 290
paint metal2
box 435 278 443 290
paint metal2
box 436 281 442 287
paint m3c
box 461 203 468 213
paint metal1
box 461 205 467 211
paint m2c
box 460 203 468 266
paint metal2
box 460 254 468 266
paint metal2
box 461 257 467 263
paint m3c
box 474 215 482 223
paint metal1
box 475 216 481 222
paint m2c
box 474 215 482 266
paint metal2
box 474 254 482 266
paint metal2
box 475 257 481 263
paint m3c
box 508 17 520 213
paint metal1
box 559 17 570 213
paint metal1
box 535 218 543 223
paint metal1
box 510 203 517 213
paint metal1
box 511 205 517 211
paint m2c
box 510 203 518 338
paint metal2
box 510 326 518 338
paint metal2
box 511 329 517 335
paint m3c
box 535 215 543 223
paint metal1
box 536 216 542 222
paint m2c
box 535 215 543 290
paint metal2
box 535 278 543 290
paint metal2
box 536 281 542 287
paint m3c
box 561 203 568 213
paint metal1
box 561 205 567 211
paint m2c
box 560 203 568 266
paint metal2
box 560 254 568 266
paint metal2
box 561 257 567 263
paint m3c
box 574 215 582 223
paint metal1
box 575 216 581 222
paint m2c
box 574 215 582 266
paint metal2
box 574 254 582 266
paint metal2
box 575 257 581 263
paint m3c
box 608 17 620 213
paint metal1
box 659 17 670 213
paint metal1
box 635 218 643 223
paint metal1
box 610 203 617 213
paint metal1
box 611 205 617 211
paint m2c
box 610 203 618 362
paint metal2
box 610 350 618 362
paint metal2
box 611 353 617 359
paint m3c
box 635 215 643 223
paint metal1
box 636 216 642 222
paint m2c
box 635 215 643 290
paint metal2
box 635 278 643 290
paint metal2
box 636 281 642 287
paint m3c
box 661 203 668 213
paint metal1
box 661 205 667 211
paint m2c
box 660 203 668 266
paint metal2
box 660 254 668 266
paint metal2
box 661 257 667 263
paint m3c
box 674 215 682 223
paint metal1
box 675 216 681 222
paint m2c
box 674 215 682 266
paint metal2
box 674 254 682 266
paint metal2
box 675 257 681 263
paint m3c
box 708 17 720 213
paint metal1
box 759 17 770 213
paint metal1
box 735 218 743 223
paint metal1
box 710 203 717 213
paint metal1
box 711 205 717 211
paint m2c
box 710 203 718 266
paint metal2
box 710 254 718 266
paint metal2
box 711 257 717 263
paint m3c
box 735 215 743 223
paint metal1
box 736 216 742 222
paint m2c
box 735 215 743 266
paint metal2
box 735 254 743 266
paint metal2
box 736 257 742 263
paint m3c
box 761 203 768 213
paint metal1
box 761 205 767 211
paint m2c
box 760 203 768 266
paint metal2
box 760 254 768 266
paint metal2
box 761 257 767 263
paint m3c
box 774 215 782 223
paint metal1
box 775 216 781 222
paint m2c
box 774 215 782 266
paint metal2
box 774 254 782 266
paint metal2
box 775 257 781 263
paint m3c
box 808 17 820 213
paint metal1
box 859 17 870 213
paint metal1
box 835 218 843 223
paint metal1
box 810 203 817 213
paint metal1
box 811 205 817 211
paint m2c
box 810 203 818 362
paint metal2
box 810 350 818 362
paint metal2
box 811 353 817 359
paint m3c
box 835 215 843 223
paint metal1
box 836 216 842 222
paint m2c
box 835 215 843 290
paint metal2
box 835 278 843 290
paint metal2
box 836 281 842 287
paint m3c
box 861 203 868 213
paint metal1
box 861 205 867 211
paint m2c
box 860 203 868 266
paint metal2
box 860 254 868 266
paint metal2
box 861 257 867 263
paint m3c
box 874 215 882 223
paint metal1
box 875 216 881 222
paint m2c
box 874 215 882 266
paint metal2
box 874 254 882 266
paint metal2
box 875 257 881 263
paint m3c
box 908 17 920 213
paint metal1
box 959 17 970 213
paint metal1
box 935 218 943 223
paint metal1
box 910 203 917 213
paint metal1
box 911 205 917 211
paint m2c
box 910 203 918 266
paint metal2
box 910 254 918 266
paint metal2
box 911 257 917 263
paint m3c
box 935 215 943 223
paint metal1
box 936 216 942 222
paint m2c
box 935 215 943 266
paint metal2
box 935 254 943 266
paint metal2
box 936 257 942 263
paint m3c
box 961 203 968 213
paint metal1
box 961 205 967 211
paint m2c
box 960 203 968 266
paint metal2
box 960 254 968 266
paint metal2
box 961 257 967 263
paint m3c
box 974 215 982 223
paint metal1
box 975 216 981 222
paint m2c
box 974 215 982 266
paint metal2
box 974 254 982 266
paint metal2
box 975 257 981 263
paint m3c
box 1008 17 1020 213
paint metal1
box 1059 17 1070 213
paint metal1
box 1035 218 1043 223
paint metal1
box 1010 203 1017 213
paint metal1
box 1011 205 1017 211
paint m2c
box 1010 203 1018 362
paint metal2
box 1010 350 1018 362
paint metal2
box 1011 353 1017 359
paint m3c
box 1035 215 1043 223
paint metal1
box 1036 216 1042 222
paint m2c
box 1035 215 1043 290
paint metal2
box 1035 278 1043 290
paint metal2
box 1036 281 1042 287
paint m3c
box 1061 203 1068 213
paint metal1
box 1061 205 1067 211
paint m2c
box 1060 203 1068 266
paint metal2
box 1060 254 1068 266
paint metal2
box 1061 257 1067 263
paint m3c
box 1074 215 1082 223
paint metal1
box 1075 216 1081 222
paint m2c
box 1074 215 1082 266
paint metal2
box 1074 254 1082 266
paint metal2
box 1075 257 1081 263
paint m3c
box 1108 17 1120 213
paint metal1
box 1159 17 1170 213
paint metal1
box 1135 218 1143 223
paint metal1
box 1110 203 1117 213
paint metal1
box 1111 205 1117 211
paint m2c
box 1110 203 1118 338
paint metal2
box 1110 326 1118 338
paint metal2
box 1111 329 1117 335
paint m3c
box 1135 215 1143 223
paint metal1
box 1136 216 1142 222
paint m2c
box 1135 215 1143 290
paint metal2
box 1135 278 1143 290
paint metal2
box 1136 281 1142 287
paint m3c
box 1161 203 1168 213
paint metal1
box 1161 205 1167 211
paint m2c
box 1160 203 1168 266
paint metal2
box 1160 254 1168 266
paint metal2
box 1161 257 1167 263
paint m3c
box 1174 215 1182 223
paint metal1
box 1175 216 1181 222
paint m2c
box 1174 215 1182 266
paint metal2
box 1174 254 1182 266
paint metal2
box 1175 257 1181 263
paint m3c
box 1208 17 1220 213
paint metal1
box 1259 17 1270 213
paint metal1
box 1235 218 1243 223
paint metal1
box 1210 203 1217 213
paint metal1
box 1211 205 1217 211
paint m2c
box 1210 203 1218 314
paint metal2
box 1210 302 1218 314
paint metal2
box 1211 305 1217 311
paint m3c
box 1235 215 1243 223
paint metal1
box 1236 216 1242 222
paint m2c
box 1235 215 1243 290
paint metal2
box 1235 278 1243 290
paint metal2
box 1236 281 1242 287
paint m3c
box 1261 203 1268 213
paint metal1
box 1261 205 1267 211
paint m2c
box 1260 203 1268 266
paint metal2
box 1260 254 1268 266
paint metal2
box 1261 257 1267 263
paint m3c
box 1274 215 1282 223
paint metal1
box 1275 216 1281 222
paint m2c
box 1274 215 1282 266
paint metal2
box 1274 254 1282 266
paint metal2
box 1275 257 1281 263
paint m3c
box 1308 17 1320 213
paint metal1
box 1359 17 1370 213
paint metal1
box 1335 218 1343 223
paint metal1
box 1310 203 1317 213
paint metal1
box 1311 205 1317 211
paint m2c
box 1310 203 1318 314
paint metal2
box 1310 302 1318 314
paint metal2
box 1311 305 1317 311
paint m3c
box 1335 215 1343 223
paint metal1
box 1336 216 1342 222
paint m2c
box 1335 215 1343 290
paint metal2
box 1335 278 1343 290
paint metal2
box 1336 281 1342 287
paint m3c
box 1361 203 1368 213
paint metal1
box 1361 205 1367 211
paint m2c
box 1360 203 1368 266
paint metal2
box 1360 254 1368 266
paint metal2
box 1361 257 1367 263
paint m3c
box 1374 215 1382 223
paint metal1
box 1375 216 1381 222
paint m2c
box 1374 215 1382 266
paint metal2
box 1374 254 1382 266
paint metal2
box 1375 257 1381 263
paint m3c
box 1408 17 1420 213
paint metal1
box 1459 17 1470 213
paint metal1
box 1435 218 1443 223
paint metal1
box 1410 203 1417 213
paint metal1
box 1411 205 1417 211
paint m2c
box 1410 203 1418 338
paint metal2
box 1410 326 1418 338
paint metal2
box 1411 329 1417 335
paint m3c
box 1435 215 1443 223
paint metal1
box 1436 216 1442 222
paint m2c
box 1435 215 1443 290
paint metal2
box 1435 278 1443 290
paint metal2
box 1436 281 1442 287
paint m3c
box 1461 203 1468 213
paint metal1
box 1461 205 1467 211
paint m2c
box 1460 203 1468 266
paint metal2
box 1460 254 1468 266
paint metal2
box 1461 257 1467 263
paint m3c
box 1474 215 1482 223
paint metal1
box 1475 216 1481 222
paint m2c
box 1474 215 1482 266
paint metal2
box 1474 254 1482 266
paint metal2
box 1475 257 1481 263
paint m3c
box 1508 17 1520 213
paint metal1
box 1559 17 1570 213
paint metal1
box 1535 218 1543 223
paint metal1
box 1510 203 1517 213
paint metal1
box 1511 205 1517 211
paint m2c
box 1510 203 1518 362
paint metal2
box 1510 350 1518 362
paint metal2
box 1511 353 1517 359
paint m3c
box 1535 215 1543 223
paint metal1
box 1536 216 1542 222
paint m2c
box 1535 215 1543 290
paint metal2
box 1535 278 1543 290
paint metal2
box 1536 281 1542 287
paint m3c
box 1561 203 1568 213
paint metal1
box 1561 205 1567 211
paint m2c
box 1560 203 1568 266
paint metal2
box 1560 254 1568 266
paint metal2
box 1561 257 1567 263
paint m3c
box 1574 215 1582 223
paint metal1
box 1575 216 1581 222
paint m2c
box 1574 215 1582 266
paint metal2
box 1574 254 1582 266
paint metal2
box 1575 257 1581 263
paint m3c
box 1608 17 1620 213
paint metal1
box 1659 17 1670 213
paint metal1
box 1635 218 1643 223
paint metal1
box 1610 203 1617 213
paint metal1
box 1611 205 1617 211
paint m2c
box 1610 203 1618 266
paint metal2
box 1610 254 1618 266
paint metal2
box 1611 257 1617 263
paint m3c
box 1635 215 1643 223
paint metal1
box 1636 216 1642 222
paint m2c
box 1635 215 1643 266
paint metal2
box 1635 254 1643 266
paint metal2
box 1636 257 1642 263
paint m3c
box 1661 203 1668 213
paint metal1
box 1661 205 1667 211
paint m2c
box 1660 203 1668 266
paint metal2
box 1660 254 1668 266
paint metal2
box 1661 257 1667 263
paint m3c
box 1674 215 1682 223
paint metal1
box 1675 216 1681 222
paint m2c
box 1674 215 1682 266
paint metal2
box 1674 254 1682 266
paint metal2
box 1675 257 1681 263
paint m3c
box -30 260 -30 260
label VDD
port make
box -30 284 -30 284
label PG
port make
box -30 308 -30 308
label X
port make
box -30 332 -30 332
label TOP
port make
box -30 356 -30 356
label VB
port make
select top cell
expand
drc check
drc count
puts "RESULT pmirror_ratio DRC_DONE"
foreach c [cellname list allcells] { if {[string match nfet_* $c] || [string match pfet_* $c] || [string match ppolyf_* $c]} { load $c; save } }
load pmirror_ratio
save
load pmirror_ratio
select top cell
expand
extract all
ext2spice lvs
ext2spice -o pmirror_ratio_hier.spice
flatten pmirror_ratio_flat
load pmirror_ratio_flat
select top cell
expand
drc check
drc count
puts "RESULT pmirror_ratio FLAT_DRC_DONE"
save
gds write pmirror_ratio.gds
extract all
ext2spice -o pmirror_ratio_pex.spice
ext2spice lvs
ext2spice -o pmirror_ratio_lvs.spice
puts "RESULT pmirror_ratio DONE"
quit -noprompt
