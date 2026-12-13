# HF SDR shield: cost

Written by `hardware/sdr-shield/bom/cost.py --write`; change that, not this. USD. Prices read 2026-12-13 from JLC's public parts list. No shipping, duty, tax or spare parts.

| Per board | 5 boards | 20 boards | 100 boards |
|---|---|---|---|
| Parts the board house fits | 5.72 | 4.98 | 4.30 |
| Fee for each Extended type | 4.18 | 1.05 | 0.42 |
| Solder joints | 0.82 | 0.82 | 0.82 |
| Setup | 1.49 | 0.37 | 0.15 |
| Bare board | 0.98 | 0.53 | 0.44 |
| Connectors and headers, fitted by hand | 2.53 | 2.42 | 2.30 |
| **Total a board** | **15.73** | **10.17** | **8.44** |
| The whole order | 79 | 203 | 844 |
| A board through JLC's international service | 16.88 | 10.83 | 8.95 |
| In the total: parts of blocks not designed yet | 0.73 | 0.66 | 0.58 |

213 parts of 36 types, 7 of them Extended.

| Choice, a board | 5 boards | 20 boards | 100 boards | Extended types |
|---|---|---|---|---|
| chosen | 15.73 | 10.17 | 8.44 | 7 |
| one part per value | 24.25 | 11.74 | 8.67 | 23 |
| gain by jumper | 15.60 | 10.09 | 8.36 | 7 |
| gain by jumper, transmit or receive by the mixers' own enable pins | 14.91 | 9.85 | 8.22 | 6 |
| LOW filter only | 15.07 | 9.55 | 7.94 | 7 |
| MS5351M for the Si5351A | 15.47 | 9.90 | 8.22 | 7 |

| By block, 5 boards, fees included | USD a board |
|---|---|
| receive | 3.06 |
| transmit | 1.93 |
| filters | 2.37 |
| clock | 1.81 |
| switching | 0.89 |
| supply | 0.60 |
| protection | 0.07 |

| Part | LCSC | a board | class | USD each at 5 boards | stock | boards that stock makes |
|---|---|---|---|---|---|---|
| Si5351A (SI5351A-B-GTR) | C504891 | 1 | Extended | 1.1893 | 9292 | 9292 |
| SN74CBTLV3253 (SN74CBTLV3253PWR) | C105246 | 2 | Extended | 0.4542 | 1994 | 997 |
| SMA (BWSMA-KWE-Z001) | C496551 | 2 | Extended | 0.4036 | 121748 | 60874 |
| TLV9062 (TLV9062IDR) | C398355 | 7 | Extended | 0.1141 | 169326 | 24189 |
| 560nH (MLF2012DR56JT000) | C275383 | 13 | Extended | 0.0491 | 1928 | 148 |
| SN74LVC74A (SN74LVC74APWR) | C350561 | 2 | Extended | 0.3072 | 2237 | 1118 |
| 330pF (CL10C331JB8NNNC) | C1664 | 37 | Basic | 0.0154 | 817767 | 22101 |
| 220nH (MLF2012DR22JT000) | C76740 | 8 | Extended | 0.0406 | 2105 | 263 |
| SN74LVC1G3157 (SN74LVC1G3157DBVR) | C10426 | 3 | Extended | 0.0963 | 1305 | 435 |
| XC6206 3.3 V (XC6206P332MR-G) | C5446 | 1 | Basic | 0.1296 | 730334 | 730334 |
| 100pF (CL10C101JB8NNNC) | C14858 | 20 | Basic | 0.0060 | 5785637 | 289281 |
| 10uF (CL21A106KAYNNNE) | C15850 | 5 | Basic | 0.0221 | 9367090 | 1873418 |
| 25 MHz crystal (X322525MOB4SI) | C9006 | 1 | Basic | 0.0927 | 343341 | 343341 |
| 100nF (CC0603KRX7R9BB104) | C14663 | 14 | Basic | 0.0051 | 37330736 | 2666481 |
| 1x3 pins (2.54-1*3PPin) | C49257 | 2 | Extended | 0.0290 | 347558 | 173779 |
| 12pF (CL10C120JB8NNNC) | C38523 | 4 | Basic | 0.0127 | 681149 | 170287 |
| 22pF (CL10C220JB8NNNC) | C1653 | 6 | Basic | 0.0080 | 2302109 | 383684 |
| 20pF (CL10C200JB8NNNC) | C1648 | 6 | Basic | 0.0077 | 2056212 | 342702 |
| BAV99 (BAV99,215) | C2500 | 4 | Basic | 0.0108 | 1595026 | 398756 |
| 2k (0603WAF2001T5E) | C22975 | 16 | Basic | 0.0016 | 9033375 | 564585 |
| 15pF (CL10C150JB8NNNC) | C1644 | 2 | Basic | 0.0111 | 1124913 | 562456 |
| ferrite bead (GZ1608D601TF) | C1002 | 2 | Basic | 0.0106 | 939487 | 469743 |
| shunt (2.54Short Circuit Cap Closed) | C100114 | 2 | Extended | 0.0097 | 476465 | 238232 |
| 10k (0603WAF1002T5E) | C25804 | 9 | Basic | 0.0017 | 45628195 | 5069799 |
| 10nF (0603B103K500NT) | C57112 | 4 | Basic | 0.0038 | 4306528 | 1076632 |
| 1k (0603WAF1001T5E) | C21190 | 10 | Basic | 0.0015 | 34953041 | 3495304 |
| 33R (0603WAF330JT5E) | C23140 | 8 | Basic | 0.0018 | 3857195 | 482149 |
| 10pF (CL10C100JB8NNNC) | C1634 | 2 | Basic | 0.0065 | 1875984 | 937992 |
| 47pF (CL10C470JB8NNNC) | C1671 | 2 | Basic | 0.0060 | 709833 | 354916 |
| 47nF (CL10B473KB8NNNC) | C1622 | 2 | Basic | 0.0054 | 1681059 | 840529 |
| 30pF (0603CG300J500NT) | C1658 | 2 | Basic | 0.0050 | 417576 | 208788 |
| 33pF (CL10C330JB8NNNC) | C1663 | 1 | Basic | 0.0089 | 1192263 | 1192263 |
| 220R (0603WAF2200T5E) | C22962 | 4 | Basic | 0.0016 | 3111234 | 777808 |
| 100R (0603WAF1000T5E) | C22775 | 4 | Basic | 0.0016 | 13778173 | 3444543 |
| 22R (0603WAF220JT5E) | C23345 | 4 | Basic | 0.0014 | 5858233 | 1464558 |
| 30k (0603WAF3002T5E) | C22984 | 2 | Basic | 0.0017 | 2412523 | 1206261 |
| 20R (0603WAF200JT5E) | C22950 | 2 | Basic | 0.0017 | 1267386 | 633693 |
| 1.5k (0603WAF1501T5E) | C22843 | 2 | Basic | 0.0015 | 2849959 | 1424979 |
| 100k (0603WAF1003T5E) | C25803 | 1 | Basic | 0.0020 | 18241339 | 18241339 |
