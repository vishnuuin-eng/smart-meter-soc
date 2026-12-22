load clamp_valid
box 0 0 10 10
magic::gencell gf180mcu::nfet_03v3 n0_D -spice w 10u l 1.5u m 1 nf 1 doports 0
box 92 0 102 10
magic::gencell gf180mcu::nfet_03v3 n1_DETN -spice w 10u l 1.5u m 1 nf 1 doports 0
box 184 0 194 10
magic::gencell gf180mcu::nfet_03v3 n2_DETN -spice w 10u l 1.5u m 1 nf 1 doports 0
box 276 0 286 10
magic::gencell gf180mcu::nfet_03v3 n3_INVN -spice w 10u l 1.5u m 1 nf 1 doports 0
box 368 0 378 10
magic::gencell gf180mcu::nfet_03v3 n4_KEEP -spice w 10u l 1.5u m 1 nf 1 doports 0
box 460 0 470 10
magic::gencell gf180mcu::nfet_03v3 n5_CLAMP -spice w 10u l 1.5u m 1 nf 1 doports 0
box 552 0 562 10
magic::gencell gf180mcu::nfet_03v3 n6_D -spice w 10u l 1.5u m 1 nf 1 doports 0
box 0 410 10 420
magic::gencell gf180mcu::pfet_03v3 p0_D -spice w 10u l 2u m 1 nf 1 doports 0
select cell p0_D
upsidedown
box 100 410 110 420
magic::gencell gf180mcu::pfet_03v3 p1_DETSW -spice w 10u l 2u m 1 nf 1 doports 0
select cell p1_DETSW
upsidedown
box 200 410 210 420
magic::gencell gf180mcu::pfet_03v3 p2_DETP -spice w 10u l 2u m 1 nf 1 doports 0
select cell p2_DETP
upsidedown
box 300 410 310 420
magic::gencell gf180mcu::pfet_03v3 p3_INVP -spice w 10u l 2u m 1 nf 1 doports 0
select cell p3_INVP
upsidedown
box 400 410 410 420
magic::gencell gf180mcu::pfet_03v3 p4_D -spice w 10u l 2u m 1 nf 1 doports 0
select cell p4_D
upsidedown
box 500 410 510 420
magic::gencell gf180mcu::pfet_03v3 p5_D -spice w 10u l 2u m 1 nf 1 doports 0
select cell p5_D
upsidedown
box 720 0 730 10
magic::gencell gf180mcu::ppolyf_u_1k rclamp -spice w 2u l 25.84u m 1 snake 1 nx 4
select top cell
expand
box -40 232 990 244
paint metal3
box -40 254 990 266
paint metal3
box -40 276 990 288
paint metal3
box -40 298 990 310
paint metal3
box -40 320 990 332
paint metal3
box -40 342 990 354
paint metal3
box -40 364 990 376
paint metal3
box -40 386 990 398
paint metal3
box 8 17 20 213
paint metal1
box 49 17 60 213
paint metal1
box 30 218 38 223
paint metal1
box 8 203 20 213
paint metal1
box 11 205 17 211
paint m2c
box 10 203 18 244
paint metal2
box 11 235 17 241
paint m3c
box 28 215 40 223
paint metal1
box 31 216 37 222
paint m2c
box 30 215 38 244
paint metal2
box 31 235 37 241
paint m3c
box 48 203 60 213
paint metal1
box 51 205 57 211
paint m2c
box 50 203 58 244
paint metal2
box 51 235 57 241
paint m3c
box 62 203 74 213
paint metal1
box 65 205 71 211
paint m2c
box 64 203 72 244
paint metal2
box 65 235 71 241
paint m3c
box 100 17 112 213
paint metal1
box 141 17 152 213
paint metal1
box 122 218 130 223
paint metal1
box 100 203 112 213
paint metal1
box 103 205 109 211
paint m2c
box 102 203 110 266
paint metal2
box 103 257 109 263
paint m3c
box 120 215 132 223
paint metal1
box 123 216 129 222
paint m2c
box 122 215 130 310
paint metal2
box 123 301 129 307
paint m3c
box 140 203 152 213
paint metal1
box 143 205 149 211
paint m2c
box 142 203 150 244
paint metal2
box 143 235 149 241
paint m3c
box 154 203 166 213
paint metal1
box 157 205 163 211
paint m2c
box 156 203 164 244
paint metal2
box 157 235 163 241
paint m3c
box 192 17 204 213
paint metal1
box 233 17 244 213
paint metal1
box 214 218 222 223
paint metal1
box 192 203 204 213
paint metal1
box 195 205 201 211
paint m2c
box 194 203 202 266
paint metal2
box 195 257 201 263
paint m3c
box 212 215 224 223
paint metal1
box 215 216 221 222
paint m2c
box 214 215 222 310
paint metal2
box 215 301 221 307
paint m3c
box 232 203 244 213
paint metal1
box 235 205 241 211
paint m2c
box 234 203 242 244
paint metal2
box 235 235 241 241
paint m3c
box 246 203 258 213
paint metal1
box 249 205 255 211
paint m2c
box 248 203 256 244
paint metal2
box 249 235 255 241
paint m3c
box 284 17 296 213
paint metal1
box 325 17 336 213
paint metal1
box 306 218 314 223
paint metal1
box 284 203 296 213
paint metal1
box 287 205 293 211
paint m2c
box 286 203 294 288
paint metal2
box 287 279 293 285
paint m3c
box 304 215 316 223
paint metal1
box 307 216 313 222
paint m2c
box 306 215 314 266
paint metal2
box 307 257 313 263
paint m3c
box 324 203 336 213
paint metal1
box 327 205 333 211
paint m2c
box 326 203 334 244
paint metal2
box 327 235 333 241
paint m3c
box 338 203 350 213
paint metal1
box 341 205 347 211
paint m2c
box 340 203 348 244
paint metal2
box 341 235 347 241
paint m3c
box 376 17 388 213
paint metal1
box 417 17 428 213
paint metal1
box 398 218 406 223
paint metal1
box 376 203 388 213
paint metal1
box 379 205 385 211
paint m2c
box 378 203 386 266
paint metal2
box 379 257 385 263
paint m3c
box 396 215 408 223
paint metal1
box 399 216 405 222
paint m2c
box 398 215 406 288
paint metal2
box 399 279 405 285
paint m3c
box 416 203 428 213
paint metal1
box 419 205 425 211
paint m2c
box 418 203 426 244
paint metal2
box 419 235 425 241
paint m3c
box 430 203 442 213
paint metal1
box 433 205 439 211
paint m2c
box 432 203 440 244
paint metal2
box 433 235 439 241
paint m3c
box 468 17 480 213
paint metal1
box 509 17 520 213
paint metal1
box 490 218 498 223
paint metal1
box 468 203 480 213
paint metal1
box 471 205 477 211
paint m2c
box 470 203 478 332
paint metal2
box 471 323 477 329
paint m3c
box 488 215 500 223
paint metal1
box 491 216 497 222
paint m2c
box 490 215 498 266
paint metal2
box 491 257 497 263
paint m3c
box 508 203 520 213
paint metal1
box 511 205 517 211
paint m2c
box 510 203 518 244
paint metal2
box 511 235 517 241
paint m3c
box 522 203 534 213
paint metal1
box 525 205 531 211
paint m2c
box 524 203 532 244
paint metal2
box 525 235 531 241
paint m3c
box 560 17 572 213
paint metal1
box 601 17 612 213
paint metal1
box 582 218 590 223
paint metal1
box 560 203 572 213
paint metal1
box 563 205 569 211
paint m2c
box 562 203 570 244
paint metal2
box 563 235 569 241
paint m3c
box 580 215 592 223
paint metal1
box 583 216 589 222
paint m2c
box 582 215 590 244
paint metal2
box 583 235 589 241
paint m3c
box 600 203 612 213
paint metal1
box 603 205 609 211
paint m2c
box 602 203 610 244
paint metal2
box 603 235 609 241
paint m3c
box 614 203 626 213
paint metal1
box 617 205 623 211
paint m2c
box 616 203 624 244
paint metal2
box 617 235 623 241
paint m3c
box 8 427 20 623
paint metal1
box 59 427 70 623
paint metal1
box 35 417 43 422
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
box 33 417 45 425
paint metal1
box 36 418 42 424
paint m2c
box 35 417 43 425
paint metal2
box 36 418 42 424
paint m3c
box 35 417 43 425
paint metal3
box 36 418 42 424
paint via3
box 35 386 43 425
paint metal4
box 36 389 42 395
paint via3
box 58 427 70 437
paint metal1
box 61 429 67 435
paint m2c
box 60 427 68 437
paint metal2
box 61 429 67 435
paint m3c
box 60 427 68 437
paint metal3
box 61 429 67 435
paint via3
box 60 386 68 437
paint metal4
box 61 389 67 395
paint via3
box 72 427 84 437
paint metal1
box 75 429 81 435
paint m2c
box 74 427 82 437
paint metal2
box 75 429 81 435
paint m3c
box 74 427 82 437
paint metal3
box 75 429 81 435
paint via3
box 74 386 82 437
paint metal4
box 75 389 81 395
paint via3
box 108 427 120 623
paint metal1
box 159 427 170 623
paint metal1
box 135 417 143 422
paint metal1
box 108 427 120 437
paint metal1
box 111 429 117 435
paint m2c
box 110 427 118 437
paint metal2
box 111 429 117 435
paint m3c
box 110 427 118 437
paint metal3
box 111 429 117 435
paint via3
box 110 364 118 437
paint metal4
box 111 367 117 373
paint via3
box 133 417 145 425
paint metal1
box 136 418 142 424
paint m2c
box 135 417 143 425
paint metal2
box 136 418 142 424
paint m3c
box 135 417 143 425
paint metal3
box 136 418 142 424
paint via3
box 135 276 143 425
paint metal4
box 136 279 142 285
paint via3
box 158 427 170 437
paint metal1
box 161 429 167 435
paint m2c
box 160 427 168 437
paint metal2
box 161 429 167 435
paint m3c
box 160 427 168 437
paint metal3
box 161 429 167 435
paint via3
box 160 386 168 437
paint metal4
box 161 389 167 395
paint via3
box 172 427 184 437
paint metal1
box 175 429 181 435
paint m2c
box 174 427 182 437
paint metal2
box 175 429 181 435
paint m3c
box 174 427 182 437
paint metal3
box 175 429 181 435
paint via3
box 174 386 182 437
paint metal4
box 175 389 181 395
paint via3
box 208 427 220 623
paint metal1
box 259 427 270 623
paint metal1
box 235 417 243 422
paint metal1
box 208 427 220 437
paint metal1
box 211 429 217 435
paint m2c
box 210 427 218 437
paint metal2
box 211 429 217 435
paint m3c
box 210 427 218 437
paint metal3
box 211 429 217 435
paint via3
box 210 254 218 437
paint metal4
box 211 257 217 263
paint via3
box 233 417 245 425
paint metal1
box 236 418 242 424
paint m2c
box 235 417 243 425
paint metal2
box 236 418 242 424
paint m3c
box 235 417 243 425
paint metal3
box 236 418 242 424
paint via3
box 235 298 243 425
paint metal4
box 236 301 242 307
paint via3
box 258 427 270 437
paint metal1
box 261 429 267 435
paint m2c
box 260 427 268 437
paint metal2
box 261 429 267 435
paint m3c
box 260 427 268 437
paint metal3
box 261 429 267 435
paint via3
box 260 364 268 437
paint metal4
box 261 367 267 373
paint via3
box 272 427 284 437
paint metal1
box 275 429 281 435
paint m2c
box 274 427 282 437
paint metal2
box 275 429 281 435
paint m3c
box 274 427 282 437
paint metal3
box 275 429 281 435
paint via3
box 274 386 282 437
paint metal4
box 275 389 281 395
paint via3
box 308 427 320 623
paint metal1
box 359 427 370 623
paint metal1
box 335 417 343 422
paint metal1
box 308 427 320 437
paint metal1
box 311 429 317 435
paint m2c
box 310 427 318 437
paint metal2
box 311 429 317 435
paint m3c
box 310 427 318 437
paint metal3
box 311 429 317 435
paint via3
box 310 276 318 437
paint metal4
box 311 279 317 285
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
box 335 254 343 425
paint metal4
box 336 257 342 263
paint via3
box 358 427 370 437
paint metal1
box 361 429 367 435
paint m2c
box 360 427 368 437
paint metal2
box 361 429 367 435
paint m3c
box 360 427 368 437
paint metal3
box 361 429 367 435
paint via3
box 360 386 368 437
paint metal4
box 361 389 367 395
paint via3
box 372 427 384 437
paint metal1
box 375 429 381 435
paint m2c
box 374 427 382 437
paint metal2
box 375 429 381 435
paint m3c
box 374 427 382 437
paint metal3
box 375 429 381 435
paint via3
box 374 386 382 437
paint metal4
box 375 389 381 395
paint via3
box 408 427 420 623
paint metal1
box 459 427 470 623
paint metal1
box 435 417 443 422
paint metal1
box 408 427 420 437
paint metal1
box 411 429 417 435
paint m2c
box 410 427 418 437
paint metal2
box 411 429 417 435
paint m3c
box 410 427 418 437
paint metal3
box 411 429 417 435
paint via3
box 410 386 418 437
paint metal4
box 411 389 417 395
paint via3
box 433 417 445 425
paint metal1
box 436 418 442 424
paint m2c
box 435 417 443 425
paint metal2
box 436 418 442 424
paint m3c
box 435 417 443 425
paint metal3
box 436 418 442 424
paint via3
box 435 386 443 425
paint metal4
box 436 389 442 395
paint via3
box 458 427 470 437
paint metal1
box 461 429 467 435
paint m2c
box 460 427 468 437
paint metal2
box 461 429 467 435
paint m3c
box 460 427 468 437
paint metal3
box 461 429 467 435
paint via3
box 460 386 468 437
paint metal4
box 461 389 467 395
paint via3
box 472 427 484 437
paint metal1
box 475 429 481 435
paint m2c
box 474 427 482 437
paint metal2
box 475 429 481 435
paint m3c
box 474 427 482 437
paint metal3
box 475 429 481 435
paint via3
box 474 386 482 437
paint metal4
box 475 389 481 395
paint via3
box 508 427 520 623
paint metal1
box 559 427 570 623
paint metal1
box 535 417 543 422
paint metal1
box 508 427 520 437
paint metal1
box 511 429 517 435
paint m2c
box 510 427 518 437
paint metal2
box 511 429 517 435
paint m3c
box 510 427 518 437
paint metal3
box 511 429 517 435
paint via3
box 510 386 518 437
paint metal4
box 511 389 517 395
paint via3
box 533 417 545 425
paint metal1
box 536 418 542 424
paint m2c
box 535 417 543 425
paint metal2
box 536 418 542 424
paint m3c
box 535 417 543 425
paint metal3
box 536 418 542 424
paint via3
box 535 386 543 425
paint metal4
box 536 389 542 395
paint via3
box 558 427 570 437
paint metal1
box 561 429 567 435
paint m2c
box 560 427 568 437
paint metal2
box 561 429 567 435
paint m3c
box 560 427 568 437
paint metal3
box 561 429 567 435
paint via3
box 560 386 568 437
paint metal4
box 561 389 567 395
paint via3
box 572 427 584 437
paint metal1
box 575 429 581 435
paint m2c
box 574 427 582 437
paint metal2
box 575 429 581 435
paint m3c
box 574 427 582 437
paint metal3
box 575 429 581 435
paint via3
box 574 386 582 437
paint metal4
box 575 389 581 395
paint via3
box 758 14 770 24
paint metal1
box 761 16 767 22
paint m2c
box 760 14 768 332
paint metal2
box 761 323 767 329
paint m3c
box 902 14 914 24
paint metal1
box 905 16 911 22
paint m2c
box 904 14 912 354
paint metal2
box 905 345 911 351
paint m3c
box 830 -4 842 4
paint metal1
box 833 -3 839 3
paint m2c
box 832 -4 840 244
paint metal2
box 833 235 839 241
paint m3c
box -30 304 -30 304
label X
port make
box -30 348 -30 348
label PG
port make
box -30 392 -30 392
label VDD
port make
box -30 238 -30 238
label VSS
port make
box -30 282 -30 282
label VALID
port make
box -30 260 -30 260
label VALID_N
box -30 326 -30 326
label CLD
box -30 370 -30 370
label DETVDD
select top cell
expand
drc check
drc count
puts "RESULT clamp_valid DRC_DONE"
foreach c [cellname list allcells] { if {[string match nfet_* $c] || [string match pfet_* $c] || [string match ppolyf_* $c] || [string match cap_* $c]} { load $c; save } }
load clamp_valid
save
load clamp_valid
select top cell
expand
extract all
ext2spice lvs
ext2spice -o clamp_valid_hier.spice
flatten clamp_valid_flat
load clamp_valid_flat
select top cell
expand
drc check
drc count
puts "RESULT clamp_valid FLAT_DRC_DONE"
save
gds write clamp_valid.gds
extract all
ext2spice -o clamp_valid_pex.spice
ext2spice lvs
ext2spice -o clamp_valid_lvs.spice
puts "RESULT clamp_valid DONE"
quit -noprompt
