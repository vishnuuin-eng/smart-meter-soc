load diffpair_nmos
box 0 0 10 10
magic::gencell gf180mcu::nfet_03v3 n0_D -spice w 10u l 2u m 1 nf 1 doports 0
box 100 0 110 10
magic::gencell gf180mcu::nfet_03v3 n1_M1 -spice w 10u l 2u m 1 nf 1 doports 0
box 200 0 210 10
magic::gencell gf180mcu::nfet_03v3 n2_M2 -spice w 10u l 2u m 1 nf 1 doports 0
box 300 0 310 10
magic::gencell gf180mcu::nfet_03v3 n3_TAIL -spice w 10u l 1.5u m 1 nf 1 doports 0
box 400 0 410 10
magic::gencell gf180mcu::nfet_03v3 n4_TAIL -spice w 10u l 1.5u m 1 nf 1 doports 0
box 500 0 510 10
magic::gencell gf180mcu::nfet_03v3 n5_M2 -spice w 10u l 2u m 1 nf 1 doports 0
box 600 0 610 10
magic::gencell gf180mcu::nfet_03v3 n6_M1 -spice w 10u l 2u m 1 nf 1 doports 0
box 700 0 710 10
magic::gencell gf180mcu::nfet_03v3 n7_D -spice w 10u l 2u m 1 nf 1 doports 0
box 0 410 10 420
magic::gencell gf180mcu::pfet_03v3 p0_D -spice w 10u l 4u m 1 nf 1 doports 0
select cell p0_D
upsidedown
box 140 410 150 420
magic::gencell gf180mcu::pfet_03v3 p1_M3 -spice w 10u l 4u m 1 nf 1 doports 0
select cell p1_M3
upsidedown
box 280 410 290 420
magic::gencell gf180mcu::pfet_03v3 p2_M4 -spice w 10u l 4u m 1 nf 1 doports 0
select cell p2_M4
upsidedown
box 420 410 430 420
magic::gencell gf180mcu::pfet_03v3 p3_M4 -spice w 10u l 4u m 1 nf 1 doports 0
select cell p3_M4
upsidedown
box 560 410 570 420
magic::gencell gf180mcu::pfet_03v3 p4_M3 -spice w 10u l 4u m 1 nf 1 doports 0
select cell p4_M3
upsidedown
box 700 410 710 420
magic::gencell gf180mcu::pfet_03v3 p5_D -spice w 10u l 4u m 1 nf 1 doports 0
select cell p5_D
upsidedown
select top cell
expand
box -40 232 880 244
paint metal3
box -40 254 880 266
paint metal3
box -40 276 880 288
paint metal3
box -40 298 880 310
paint metal3
box -40 320 880 332
paint metal3
box -40 342 880 354
paint metal3
box -40 364 880 376
paint metal3
box -40 386 880 398
paint metal3
box 8 17 20 213
paint metal1
box 59 17 70 213
paint metal1
box 35 218 43 223
paint metal1
box 8 203 20 213
paint metal1
box 11 205 17 211
paint m2c
box 10 203 18 244
paint metal2
box 11 235 17 241
paint m3c
box 33 215 45 223
paint metal1
box 36 216 42 222
paint m2c
box 35 215 43 244
paint metal2
box 36 235 42 241
paint m3c
box 58 203 70 213
paint metal1
box 61 205 67 211
paint m2c
box 60 203 68 244
paint metal2
box 61 235 67 241
paint m3c
box 72 203 84 213
paint metal1
box 75 205 81 211
paint m2c
box 74 203 82 244
paint metal2
box 75 235 81 241
paint m3c
box 108 17 120 213
paint metal1
box 159 17 170 213
paint metal1
box 135 218 143 223
paint metal1
box 108 203 120 213
paint metal1
box 111 205 117 211
paint m2c
box 110 203 118 288
paint metal2
box 111 279 117 285
paint m3c
box 133 215 145 223
paint metal1
box 136 216 142 222
paint m2c
box 135 215 143 332
paint metal2
box 136 323 142 329
paint m3c
box 158 203 170 213
paint metal1
box 161 205 167 211
paint m2c
box 160 203 168 266
paint metal2
box 161 257 167 263
paint m3c
box 172 203 184 213
paint metal1
box 175 205 181 211
paint m2c
box 174 203 182 244
paint metal2
box 175 235 181 241
paint m3c
box 208 17 220 213
paint metal1
box 259 17 270 213
paint metal1
box 235 218 243 223
paint metal1
box 208 203 220 213
paint metal1
box 211 205 217 211
paint m2c
box 210 203 218 310
paint metal2
box 211 301 217 307
paint m3c
box 233 215 245 223
paint metal1
box 236 216 242 222
paint m2c
box 235 215 243 354
paint metal2
box 236 345 242 351
paint m3c
box 258 203 270 213
paint metal1
box 261 205 267 211
paint m2c
box 260 203 268 266
paint metal2
box 261 257 267 263
paint m3c
box 272 203 284 213
paint metal1
box 275 205 281 211
paint m2c
box 274 203 282 244
paint metal2
box 275 235 281 241
paint m3c
box 308 17 320 213
paint metal1
box 349 17 360 213
paint metal1
box 330 218 338 223
paint metal1
box 308 203 320 213
paint metal1
box 311 205 317 211
paint m2c
box 310 203 318 266
paint metal2
box 311 257 317 263
paint m3c
box 328 215 340 223
paint metal1
box 331 216 337 222
paint m2c
box 330 215 338 376
paint metal2
box 331 367 337 373
paint m3c
box 348 203 360 213
paint metal1
box 351 205 357 211
paint m2c
box 350 203 358 244
paint metal2
box 351 235 357 241
paint m3c
box 362 203 374 213
paint metal1
box 365 205 371 211
paint m2c
box 364 203 372 244
paint metal2
box 365 235 371 241
paint m3c
box 408 17 420 213
paint metal1
box 449 17 460 213
paint metal1
box 430 218 438 223
paint metal1
box 408 203 420 213
paint metal1
box 411 205 417 211
paint m2c
box 410 203 418 266
paint metal2
box 411 257 417 263
paint m3c
box 428 215 440 223
paint metal1
box 431 216 437 222
paint m2c
box 430 215 438 376
paint metal2
box 431 367 437 373
paint m3c
box 448 203 460 213
paint metal1
box 451 205 457 211
paint m2c
box 450 203 458 244
paint metal2
box 451 235 457 241
paint m3c
box 462 203 474 213
paint metal1
box 465 205 471 211
paint m2c
box 464 203 472 244
paint metal2
box 465 235 471 241
paint m3c
box 508 17 520 213
paint metal1
box 559 17 570 213
paint metal1
box 535 218 543 223
paint metal1
box 508 203 520 213
paint metal1
box 511 205 517 211
paint m2c
box 510 203 518 310
paint metal2
box 511 301 517 307
paint m3c
box 533 215 545 223
paint metal1
box 536 216 542 222
paint m2c
box 535 215 543 354
paint metal2
box 536 345 542 351
paint m3c
box 558 203 570 213
paint metal1
box 561 205 567 211
paint m2c
box 560 203 568 266
paint metal2
box 561 257 567 263
paint m3c
box 572 203 584 213
paint metal1
box 575 205 581 211
paint m2c
box 574 203 582 244
paint metal2
box 575 235 581 241
paint m3c
box 608 17 620 213
paint metal1
box 659 17 670 213
paint metal1
box 635 218 643 223
paint metal1
box 608 203 620 213
paint metal1
box 611 205 617 211
paint m2c
box 610 203 618 288
paint metal2
box 611 279 617 285
paint m3c
box 633 215 645 223
paint metal1
box 636 216 642 222
paint m2c
box 635 215 643 332
paint metal2
box 636 323 642 329
paint m3c
box 658 203 670 213
paint metal1
box 661 205 667 211
paint m2c
box 660 203 668 266
paint metal2
box 661 257 667 263
paint m3c
box 672 203 684 213
paint metal1
box 675 205 681 211
paint m2c
box 674 203 682 244
paint metal2
box 675 235 681 241
paint m3c
box 708 17 720 213
paint metal1
box 759 17 770 213
paint metal1
box 735 218 743 223
paint metal1
box 708 203 720 213
paint metal1
box 711 205 717 211
paint m2c
box 710 203 718 244
paint metal2
box 711 235 717 241
paint m3c
box 733 215 745 223
paint metal1
box 736 216 742 222
paint m2c
box 735 215 743 244
paint metal2
box 736 235 742 241
paint m3c
box 758 203 770 213
paint metal1
box 761 205 767 211
paint m2c
box 760 203 768 244
paint metal2
box 761 235 767 241
paint m3c
box 772 203 784 213
paint metal1
box 775 205 781 211
paint m2c
box 774 203 782 244
paint metal2
box 775 235 781 241
paint m3c
box 8 427 20 623
paint metal1
box 99 427 110 623
paint metal1
box 55 417 63 422
paint metal1
box 8 427 20 437
paint metal1
box 11 429 17 435
paint m2c
box 10 427 18 437
paint metal2
box 11 429 17 435
paint m3c
box 10 427 18 437
paint metal3
box 11 429 17 435
paint via3
box 10 386 18 437
paint metal4
box 11 389 17 395
paint via3
box 53 417 65 425
paint metal1
box 56 418 62 424
paint m2c
box 55 417 63 425
paint metal2
box 56 418 62 424
paint m3c
box 55 417 63 425
paint metal3
box 56 418 62 424
paint via3
box 55 386 63 425
paint metal4
box 56 389 62 395
paint via3
box 98 427 110 437
paint metal1
box 101 429 107 435
paint m2c
box 100 427 108 437
paint metal2
box 101 429 107 435
paint m3c
box 100 427 108 437
paint metal3
box 101 429 107 435
paint via3
box 100 386 108 437
paint metal4
box 101 389 107 395
paint via3
box 112 427 124 437
paint metal1
box 115 429 121 435
paint m2c
box 114 427 122 437
paint metal2
box 115 429 121 435
paint m3c
box 114 427 122 437
paint metal3
box 115 429 121 435
paint via3
box 114 386 122 437
paint metal4
box 115 389 121 395
paint via3
box 148 427 160 623
paint metal1
box 239 427 250 623
paint metal1
box 195 417 203 422
paint metal1
box 148 427 160 437
paint metal1
box 151 429 157 435
paint m2c
box 150 427 158 437
paint metal2
box 151 429 157 435
paint m3c
box 150 427 158 437
paint metal3
box 151 429 157 435
paint via3
box 150 276 158 437
paint metal4
box 151 279 157 285
paint via3
box 193 417 205 425
paint metal1
box 196 418 202 424
paint m2c
box 195 417 203 425
paint metal2
box 196 418 202 424
paint m3c
box 195 417 203 425
paint metal3
box 196 418 202 424
paint via3
box 195 276 203 425
paint metal4
box 196 279 202 285
paint via3
box 238 427 250 437
paint metal1
box 241 429 247 435
paint m2c
box 240 427 248 437
paint metal2
box 241 429 247 435
paint m3c
box 240 427 248 437
paint metal3
box 241 429 247 435
paint via3
box 240 386 248 437
paint metal4
box 241 389 247 395
paint via3
box 252 427 264 437
paint metal1
box 255 429 261 435
paint m2c
box 254 427 262 437
paint metal2
box 255 429 261 435
paint m3c
box 254 427 262 437
paint metal3
box 255 429 261 435
paint via3
box 254 386 262 437
paint metal4
box 255 389 261 395
paint via3
box 288 427 300 623
paint metal1
box 379 427 390 623
paint metal1
box 335 417 343 422
paint metal1
box 288 427 300 437
paint metal1
box 291 429 297 435
paint m2c
box 290 427 298 437
paint metal2
box 291 429 297 435
paint m3c
box 290 427 298 437
paint metal3
box 291 429 297 435
paint via3
box 290 298 298 437
paint metal4
box 291 301 297 307
paint via3
box 333 417 345 425
paint metal1
box 336 418 342 424
paint m2c
box 335 417 343 425
paint metal2
box 336 418 342 424
paint m3c
box 335 417 343 425
paint metal3
box 336 418 342 424
paint via3
box 335 276 343 425
paint metal4
box 336 279 342 285
paint via3
box 378 427 390 437
paint metal1
box 381 429 387 435
paint m2c
box 380 427 388 437
paint metal2
box 381 429 387 435
paint m3c
box 380 427 388 437
paint metal3
box 381 429 387 435
paint via3
box 380 386 388 437
paint metal4
box 381 389 387 395
paint via3
box 392 427 404 437
paint metal1
box 395 429 401 435
paint m2c
box 394 427 402 437
paint metal2
box 395 429 401 435
paint m3c
box 394 427 402 437
paint metal3
box 395 429 401 435
paint via3
box 394 386 402 437
paint metal4
box 395 389 401 395
paint via3
box 428 427 440 623
paint metal1
box 519 427 530 623
paint metal1
box 475 417 483 422
paint metal1
box 428 427 440 437
paint metal1
box 431 429 437 435
paint m2c
box 430 427 438 437
paint metal2
box 431 429 437 435
paint m3c
box 430 427 438 437
paint metal3
box 431 429 437 435
paint via3
box 430 298 438 437
paint metal4
box 431 301 437 307
paint via3
box 473 417 485 425
paint metal1
box 476 418 482 424
paint m2c
box 475 417 483 425
paint metal2
box 476 418 482 424
paint m3c
box 475 417 483 425
paint metal3
box 476 418 482 424
paint via3
box 475 276 483 425
paint metal4
box 476 279 482 285
paint via3
box 518 427 530 437
paint metal1
box 521 429 527 435
paint m2c
box 520 427 528 437
paint metal2
box 521 429 527 435
paint m3c
box 520 427 528 437
paint metal3
box 521 429 527 435
paint via3
box 520 386 528 437
paint metal4
box 521 389 527 395
paint via3
box 532 427 544 437
paint metal1
box 535 429 541 435
paint m2c
box 534 427 542 437
paint metal2
box 535 429 541 435
paint m3c
box 534 427 542 437
paint metal3
box 535 429 541 435
paint via3
box 534 386 542 437
paint metal4
box 535 389 541 395
paint via3
box 568 427 580 623
paint metal1
box 659 427 670 623
paint metal1
box 615 417 623 422
paint metal1
box 568 427 580 437
paint metal1
box 571 429 577 435
paint m2c
box 570 427 578 437
paint metal2
box 571 429 577 435
paint m3c
box 570 427 578 437
paint metal3
box 571 429 577 435
paint via3
box 570 276 578 437
paint metal4
box 571 279 577 285
paint via3
box 613 417 625 425
paint metal1
box 616 418 622 424
paint m2c
box 615 417 623 425
paint metal2
box 616 418 622 424
paint m3c
box 615 417 623 425
paint metal3
box 616 418 622 424
paint via3
box 615 276 623 425
paint metal4
box 616 279 622 285
paint via3
box 658 427 670 437
paint metal1
box 661 429 667 435
paint m2c
box 660 427 668 437
paint metal2
box 661 429 667 435
paint m3c
box 660 427 668 437
paint metal3
box 661 429 667 435
paint via3
box 660 386 668 437
paint metal4
box 661 389 667 395
paint via3
box 672 427 684 437
paint metal1
box 675 429 681 435
paint m2c
box 674 427 682 437
paint metal2
box 675 429 681 435
paint m3c
box 674 427 682 437
paint metal3
box 675 429 681 435
paint via3
box 674 386 682 437
paint metal4
box 675 389 681 395
paint via3
box 708 427 720 623
paint metal1
box 799 427 810 623
paint metal1
box 755 417 763 422
paint metal1
box 708 427 720 437
paint metal1
box 711 429 717 435
paint m2c
box 710 427 718 437
paint metal2
box 711 429 717 435
paint m3c
box 710 427 718 437
paint metal3
box 711 429 717 435
paint via3
box 710 386 718 437
paint metal4
box 711 389 717 395
paint via3
box 753 417 765 425
paint metal1
box 756 418 762 424
paint m2c
box 755 417 763 425
paint metal2
box 756 418 762 424
paint m3c
box 755 417 763 425
paint metal3
box 756 418 762 424
paint via3
box 755 386 763 425
paint metal4
box 756 389 762 395
paint via3
box 798 427 810 437
paint metal1
box 801 429 807 435
paint m2c
box 800 427 808 437
paint metal2
box 801 429 807 435
paint m3c
box 800 427 808 437
paint metal3
box 801 429 807 435
paint via3
box 800 386 808 437
paint metal4
box 801 389 807 395
paint via3
box 812 427 824 437
paint metal1
box 815 429 821 435
paint m2c
box 814 427 822 437
paint metal2
box 815 429 821 435
paint m3c
box 814 427 822 437
paint metal3
box 815 429 821 435
paint via3
box 814 386 822 437
paint metal4
box 815 389 821 395
paint via3
box -30 392 -30 392
label VDD
port make
box -30 238 -30 238
label VSS
port make
box -30 326 -30 326
label INP
port make
box -30 348 -30 348
label INN
port make
box -30 304 -30 304
label OUT
port make
box -30 370 -30 370
label VBTAIL
port make
box -30 282 -30 282
label D1
box -30 260 -30 260
label TAIL
select top cell
expand
drc check
drc count
puts "RESULT diffpair_nmos DRC_DONE"
foreach c [cellname list allcells] { if {[string match nfet_* $c] || [string match pfet_* $c] || [string match ppolyf_* $c] || [string match cap_* $c]} { load $c; save } }
load diffpair_nmos
save
load diffpair_nmos
select top cell
expand
extract all
ext2spice lvs
ext2spice -o diffpair_nmos_hier.spice
flatten diffpair_nmos_flat
load diffpair_nmos_flat
select top cell
expand
drc check
drc count
puts "RESULT diffpair_nmos FLAT_DRC_DONE"
save
gds write diffpair_nmos.gds
extract all
ext2spice -o diffpair_nmos_pex.spice
ext2spice lvs
ext2spice -o diffpair_nmos_lvs.spice
puts "RESULT diffpair_nmos DONE"
quit -noprompt
