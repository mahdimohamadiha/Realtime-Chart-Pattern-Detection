# Pattern extraction report

Generated: 2026-10-13 20:49:07

## 1. Totals

- Pattern types processed: **8**
- Images exported: **14869**
- OHLCV CSV files exported (one per image): **14869**

## 2. Per pattern

Numbering runs over the whole pattern folder (0001, 0002, ...); the **last number equals the total number of images** of that pattern.

| pattern | csv_files_processed | csv_files_with_error | images | csv_files_exported | confirmed | first_number | last_number | check |
|---|---|---|---|---|---|---|---|---|
| V-Top | 76 | 0 | 1426 | 1426 | 1426 | 1 | 1426 | OK |
| V-Bottom | 76 | 0 | 1482 | 1482 | 1482 | 1 | 1482 | OK |
| Double Top | 76 | 0 | 3761 | 3761 | 3761 | 1 | 3761 | OK |
| Double Bottom | 76 | 0 | 3819 | 3819 | 3819 | 1 | 3819 | OK |
| Triple Top | 76 | 0 | 1054 | 1054 | 1054 | 1 | 1054 | OK |
| Triple Bottom | 76 | 0 | 1072 | 1072 | 1072 | 1 | 1072 | OK |
| Head and Shoulders | 76 | 0 | 1048 | 1048 | 1048 | 1 | 1048 | OK |
| Inverse Head and Shoulders | 76 | 0 | 1207 | 1207 | 1207 | 1 | 1207 | OK |

Check: image count = CSV count = last image number for every pattern, no gaps in the numbering.

## 3. Images per timeframe and pattern

| timeframe | V-Top | V-Bottom | Double Top | Double Bottom | Triple Top | Triple Bottom | Head and Shoulders | Inverse Head and Shoulders | Total |
|---|---|---|---|---|---|---|---|---|---|
| 15M | 860 | 899 | 2169 | 2168 | 593 | 585 | 636 | 742 | 8652 |
| 1H | 392 | 396 | 1139 | 1191 | 338 | 350 | 298 | 316 | 4420 |
| 4H | 149 | 154 | 369 | 384 | 96 | 105 | 90 | 121 | 1468 |
| 1D | 25 | 33 | 84 | 76 | 27 | 32 | 24 | 28 | 329 |
| Total | 1426 | 1482 | 3761 | 3819 | 1054 | 1072 | 1048 | 1207 | 14869 |

## 4. Images per symbol (asset) and timeframe, all patterns together

| asset | 15M | 1H | 4H | 1D | Total |
|---|---|---|---|---|---|
| AUDCAD | 239 | 269 | 74 | 12 | 594 |
| AUDCHF | 302 | 251 | 73 | 15 | 641 |
| AUDUSD | 567 | 314 | 83 | 19 | 983 |
| EURAUD | 445 | 225 | 83 | 23 | 776 |
| EURCAD | 377 | 195 | 79 | 15 | 666 |
| EURCHF | 424 | 167 | 58 | 12 | 661 |
| EURGBP | 421 | 181 | 81 | 24 | 707 |
| EURJPY | 508 | 259 | 93 | 22 | 882 |
| EURNZD | 468 | 220 | 55 | 14 | 757 |
| EURUSD | 470 | 195 | 81 | 21 | 767 |
| GBPAUD | 427 | 219 | 69 | 16 | 731 |
| GBPCAD | 388 | 203 | 58 | 16 | 665 |
| GBPCHF | 449 | 170 | 68 | 14 | 701 |
| GBPJPY | 464 | 236 | 67 | 16 | 783 |
| GBPUSD | 437 | 257 | 89 | 22 | 805 |
| NZDUSD | 616 | 299 | 82 | 19 | 1016 |
| USDCAD | 529 | 262 | 100 | 15 | 906 |
| USDCHF | 533 | 253 | 87 | 20 | 893 |
| USDJPY | 588 | 245 | 88 | 14 | 935 |
| Total | 8652 | 4420 | 1468 | 329 | 14869 |

## 5. Detail per pattern, symbol and timeframe

### V-Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AUDCAD | 15M | 14 | 14 | 14 | 1 | 14 | ok |
| AUDCAD | 1H | 19 | 19 | 19 | 15 | 33 | ok |
| AUDCAD | 4H | 8 | 8 | 8 | 34 | 41 | ok |
| AUDCAD | 1D | 0 | 0 | 0 |  |  | ok |
| AUDCHF | 15M | 16 | 16 | 16 | 42 | 57 | ok |
| AUDCHF | 1H | 25 | 25 | 25 | 60 | 84 | ok |
| AUDCHF | 4H | 6 | 6 | 6 | 85 | 90 | ok |
| AUDCHF | 1D | 2 | 2 | 2 | 58 | 59 | ok |
| AUDUSD | 15M | 50 | 50 | 50 | 91 | 140 | ok |
| AUDUSD | 1H | 22 | 22 | 22 | 144 | 165 | ok |
| AUDUSD | 4H | 6 | 6 | 6 | 166 | 171 | ok |
| AUDUSD | 1D | 3 | 3 | 3 | 141 | 143 | ok |
| EURAUD | 15M | 43 | 43 | 43 | 172 | 214 | ok |
| EURAUD | 1H | 19 | 19 | 19 | 216 | 234 | ok |
| EURAUD | 4H | 11 | 11 | 11 | 235 | 245 | ok |
| EURAUD | 1D | 1 | 1 | 1 | 215 | 215 | ok |
| EURCAD | 15M | 48 | 48 | 48 | 246 | 293 | ok |
| EURCAD | 1H | 21 | 21 | 21 | 297 | 317 | ok |
| EURCAD | 4H | 12 | 12 | 12 | 318 | 329 | ok |
| EURCAD | 1D | 3 | 3 | 3 | 294 | 296 | ok |
| EURCHF | 15M | 49 | 49 | 49 | 330 | 378 | ok |
| EURCHF | 1H | 17 | 17 | 17 | 379 | 395 | ok |
| EURCHF | 4H | 5 | 5 | 5 | 396 | 400 | ok |
| EURCHF | 1D | 0 | 0 | 0 |  |  | ok |
| EURGBP | 15M | 58 | 58 | 58 | 401 | 458 | ok |
| EURGBP | 1H | 26 | 26 | 26 | 461 | 486 | ok |
| EURGBP | 4H | 11 | 11 | 11 | 487 | 497 | ok |
| EURGBP | 1D | 2 | 2 | 2 | 459 | 460 | ok |
| EURJPY | 15M | 55 | 55 | 55 | 498 | 552 | ok |
| EURJPY | 1H | 28 | 28 | 28 | 553 | 580 | ok |
| EURJPY | 4H | 6 | 6 | 6 | 581 | 586 | ok |
| EURJPY | 1D | 0 | 0 | 0 |  |  | ok |
| EURNZD | 15M | 55 | 55 | 55 | 587 | 641 | ok |
| EURNZD | 1H | 18 | 18 | 18 | 643 | 660 | ok |
| EURNZD | 4H | 1 | 1 | 1 | 661 | 661 | ok |
| EURNZD | 1D | 1 | 1 | 1 | 642 | 642 | ok |
| EURUSD | 15M | 51 | 51 | 51 | 662 | 712 | ok |
| EURUSD | 1H | 24 | 24 | 24 | 716 | 739 | ok |
| EURUSD | 4H | 10 | 10 | 10 | 740 | 749 | ok |
| EURUSD | 1D | 3 | 3 | 3 | 713 | 715 | ok |
| GBPAUD | 15M | 44 | 44 | 44 | 750 | 793 | ok |
| GBPAUD | 1H | 19 | 19 | 19 | 795 | 813 | ok |
| GBPAUD | 4H | 12 | 12 | 12 | 814 | 825 | ok |
| GBPAUD | 1D | 1 | 1 | 1 | 794 | 794 | ok |
| GBPCAD | 15M | 39 | 39 | 39 | 826 | 864 | ok |
| GBPCAD | 1H | 17 | 17 | 17 | 865 | 881 | ok |
| GBPCAD | 4H | 4 | 4 | 4 | 882 | 885 | ok |
| GBPCAD | 1D | 0 | 0 | 0 |  |  | ok |
| GBPCHF | 15M | 48 | 48 | 48 | 886 | 933 | ok |
| GBPCHF | 1H | 16 | 16 | 16 | 934 | 949 | ok |
| GBPCHF | 4H | 9 | 9 | 9 | 950 | 958 | ok |
| GBPCHF | 1D | 0 | 0 | 0 |  |  | ok |
| GBPJPY | 15M | 30 | 30 | 30 | 959 | 988 | ok |
| GBPJPY | 1H | 12 | 12 | 12 | 990 | 1001 | ok |
| GBPJPY | 4H | 7 | 7 | 7 | 1002 | 1008 | ok |
| GBPJPY | 1D | 1 | 1 | 1 | 989 | 989 | ok |
| GBPUSD | 15M | 49 | 49 | 49 | 1009 | 1057 | ok |
| GBPUSD | 1H | 31 | 31 | 31 | 1061 | 1091 | ok |
| GBPUSD | 4H | 11 | 11 | 11 | 1092 | 1102 | ok |
| GBPUSD | 1D | 3 | 3 | 3 | 1058 | 1060 | ok |
| NZDUSD | 15M | 59 | 59 | 59 | 1103 | 1161 | ok |
| NZDUSD | 1H | 21 | 21 | 21 | 1164 | 1184 | ok |
| NZDUSD | 4H | 4 | 4 | 4 | 1185 | 1188 | ok |
| NZDUSD | 1D | 2 | 2 | 2 | 1162 | 1163 | ok |
| USDCAD | 15M | 62 | 62 | 62 | 1189 | 1250 | ok |
| USDCAD | 1H | 23 | 23 | 23 | 1252 | 1274 | ok |
| USDCAD | 4H | 7 | 7 | 7 | 1275 | 1281 | ok |
| USDCAD | 1D | 1 | 1 | 1 | 1251 | 1251 | ok |
| USDCHF | 15M | 41 | 41 | 41 | 1282 | 1322 | ok |
| USDCHF | 1H | 21 | 21 | 21 | 1324 | 1344 | ok |
| USDCHF | 4H | 7 | 7 | 7 | 1345 | 1351 | ok |
| USDCHF | 1D | 1 | 1 | 1 | 1323 | 1323 | ok |
| USDJPY | 15M | 49 | 49 | 49 | 1352 | 1400 | ok |
| USDJPY | 1H | 13 | 13 | 13 | 1402 | 1414 | ok |
| USDJPY | 4H | 12 | 12 | 12 | 1415 | 1426 | ok |
| USDJPY | 1D | 1 | 1 | 1 | 1401 | 1401 | ok |

### V-Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AUDCAD | 15M | 28 | 28 | 28 | 1 | 28 | ok |
| AUDCAD | 1H | 20 | 20 | 20 | 30 | 49 | ok |
| AUDCAD | 4H | 6 | 6 | 6 | 50 | 55 | ok |
| AUDCAD | 1D | 1 | 1 | 1 | 29 | 29 | ok |
| AUDCHF | 15M | 32 | 32 | 32 | 56 | 87 | ok |
| AUDCHF | 1H | 20 | 20 | 20 | 90 | 109 | ok |
| AUDCHF | 4H | 9 | 9 | 9 | 110 | 118 | ok |
| AUDCHF | 1D | 2 | 2 | 2 | 88 | 89 | ok |
| AUDUSD | 15M | 57 | 57 | 57 | 119 | 175 | ok |
| AUDUSD | 1H | 35 | 35 | 35 | 178 | 212 | ok |
| AUDUSD | 4H | 9 | 9 | 9 | 213 | 221 | ok |
| AUDUSD | 1D | 2 | 2 | 2 | 176 | 177 | ok |
| EURAUD | 15M | 40 | 40 | 40 | 222 | 261 | ok |
| EURAUD | 1H | 26 | 26 | 26 | 263 | 288 | ok |
| EURAUD | 4H | 9 | 9 | 9 | 289 | 297 | ok |
| EURAUD | 1D | 1 | 1 | 1 | 262 | 262 | ok |
| EURCAD | 15M | 41 | 41 | 41 | 298 | 338 | ok |
| EURCAD | 1H | 11 | 11 | 11 | 340 | 350 | ok |
| EURCAD | 4H | 9 | 9 | 9 | 351 | 359 | ok |
| EURCAD | 1D | 1 | 1 | 1 | 339 | 339 | ok |
| EURCHF | 15M | 55 | 55 | 55 | 360 | 414 | ok |
| EURCHF | 1H | 16 | 16 | 16 | 416 | 431 | ok |
| EURCHF | 4H | 7 | 7 | 7 | 432 | 438 | ok |
| EURCHF | 1D | 1 | 1 | 1 | 415 | 415 | ok |
| EURGBP | 15M | 46 | 46 | 46 | 439 | 484 | ok |
| EURGBP | 1H | 16 | 16 | 16 | 486 | 501 | ok |
| EURGBP | 4H | 7 | 7 | 7 | 502 | 508 | ok |
| EURGBP | 1D | 1 | 1 | 1 | 485 | 485 | ok |
| EURJPY | 15M | 45 | 45 | 45 | 509 | 553 | ok |
| EURJPY | 1H | 27 | 27 | 27 | 555 | 581 | ok |
| EURJPY | 4H | 9 | 9 | 9 | 582 | 590 | ok |
| EURJPY | 1D | 1 | 1 | 1 | 554 | 554 | ok |
| EURNZD | 15M | 33 | 33 | 33 | 591 | 623 | ok |
| EURNZD | 1H | 21 | 21 | 21 | 625 | 645 | ok |
| EURNZD | 4H | 4 | 4 | 4 | 646 | 649 | ok |
| EURNZD | 1D | 1 | 1 | 1 | 624 | 624 | ok |
| EURUSD | 15M | 46 | 46 | 46 | 650 | 695 | ok |
| EURUSD | 1H | 13 | 13 | 13 | 696 | 708 | ok |
| EURUSD | 4H | 5 | 5 | 5 | 709 | 713 | ok |
| EURUSD | 1D | 0 | 0 | 0 |  |  | ok |
| GBPAUD | 15M | 33 | 33 | 33 | 714 | 746 | ok |
| GBPAUD | 1H | 13 | 13 | 13 | 750 | 762 | ok |
| GBPAUD | 4H | 10 | 10 | 10 | 763 | 772 | ok |
| GBPAUD | 1D | 3 | 3 | 3 | 747 | 749 | ok |
| GBPCAD | 15M | 45 | 45 | 45 | 773 | 817 | ok |
| GBPCAD | 1H | 26 | 26 | 26 | 820 | 845 | ok |
| GBPCAD | 4H | 6 | 6 | 6 | 846 | 851 | ok |
| GBPCAD | 1D | 2 | 2 | 2 | 818 | 819 | ok |
| GBPCHF | 15M | 63 | 63 | 63 | 852 | 914 | ok |
| GBPCHF | 1H | 16 | 16 | 16 | 918 | 933 | ok |
| GBPCHF | 4H | 9 | 9 | 9 | 934 | 942 | ok |
| GBPCHF | 1D | 3 | 3 | 3 | 915 | 917 | ok |
| GBPJPY | 15M | 52 | 52 | 52 | 943 | 994 | ok |
| GBPJPY | 1H | 20 | 20 | 20 | 999 | 1018 | ok |
| GBPJPY | 4H | 9 | 9 | 9 | 1019 | 1027 | ok |
| GBPJPY | 1D | 4 | 4 | 4 | 995 | 998 | ok |
| GBPUSD | 15M | 57 | 57 | 57 | 1028 | 1084 | ok |
| GBPUSD | 1H | 25 | 25 | 25 | 1086 | 1110 | ok |
| GBPUSD | 4H | 8 | 8 | 8 | 1111 | 1118 | ok |
| GBPUSD | 1D | 1 | 1 | 1 | 1085 | 1085 | ok |
| NZDUSD | 15M | 59 | 59 | 59 | 1119 | 1177 | ok |
| NZDUSD | 1H | 19 | 19 | 19 | 1179 | 1197 | ok |
| NZDUSD | 4H | 7 | 7 | 7 | 1198 | 1204 | ok |
| NZDUSD | 1D | 1 | 1 | 1 | 1178 | 1178 | ok |
| USDCAD | 15M | 56 | 56 | 56 | 1205 | 1260 | ok |
| USDCAD | 1H | 30 | 30 | 30 | 1263 | 1292 | ok |
| USDCAD | 4H | 8 | 8 | 8 | 1293 | 1300 | ok |
| USDCAD | 1D | 2 | 2 | 2 | 1261 | 1262 | ok |
| USDCHF | 15M | 58 | 58 | 58 | 1301 | 1358 | ok |
| USDCHF | 1H | 22 | 22 | 22 | 1362 | 1383 | ok |
| USDCHF | 4H | 10 | 10 | 10 | 1384 | 1393 | ok |
| USDCHF | 1D | 3 | 3 | 3 | 1359 | 1361 | ok |
| USDJPY | 15M | 53 | 53 | 53 | 1394 | 1446 | ok |
| USDJPY | 1H | 20 | 20 | 20 | 1450 | 1469 | ok |
| USDJPY | 4H | 13 | 13 | 13 | 1470 | 1482 | ok |
| USDJPY | 1D | 3 | 3 | 3 | 1447 | 1449 | ok |

### Double Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AUDCAD | 15M | 60 | 60 | 60 | 1 | 60 | ok |
| AUDCAD | 1H | 89 | 89 | 89 | 65 | 153 | ok |
| AUDCAD | 4H | 14 | 14 | 14 | 154 | 167 | ok |
| AUDCAD | 1D | 4 | 4 | 4 | 61 | 64 | ok |
| AUDCHF | 15M | 77 | 77 | 77 | 168 | 244 | ok |
| AUDCHF | 1H | 52 | 52 | 52 | 247 | 298 | ok |
| AUDCHF | 4H | 18 | 18 | 18 | 299 | 316 | ok |
| AUDCHF | 1D | 2 | 2 | 2 | 245 | 246 | ok |
| AUDUSD | 15M | 156 | 156 | 156 | 317 | 472 | ok |
| AUDUSD | 1H | 80 | 80 | 80 | 476 | 555 | ok |
| AUDUSD | 4H | 24 | 24 | 24 | 556 | 579 | ok |
| AUDUSD | 1D | 3 | 3 | 3 | 473 | 475 | ok |
| EURAUD | 15M | 123 | 123 | 123 | 580 | 702 | ok |
| EURAUD | 1H | 61 | 61 | 61 | 710 | 770 | ok |
| EURAUD | 4H | 21 | 21 | 21 | 771 | 791 | ok |
| EURAUD | 1D | 7 | 7 | 7 | 703 | 709 | ok |
| EURCAD | 15M | 100 | 100 | 100 | 792 | 891 | ok |
| EURCAD | 1H | 44 | 44 | 44 | 897 | 940 | ok |
| EURCAD | 4H | 19 | 19 | 19 | 941 | 959 | ok |
| EURCAD | 1D | 5 | 5 | 5 | 892 | 896 | ok |
| EURCHF | 15M | 93 | 93 | 93 | 960 | 1052 | ok |
| EURCHF | 1H | 33 | 33 | 33 | 1058 | 1090 | ok |
| EURCHF | 4H | 20 | 20 | 20 | 1091 | 1110 | ok |
| EURCHF | 1D | 5 | 5 | 5 | 1053 | 1057 | ok |
| EURGBP | 15M | 118 | 118 | 118 | 1111 | 1228 | ok |
| EURGBP | 1H | 51 | 51 | 51 | 1231 | 1281 | ok |
| EURGBP | 4H | 16 | 16 | 16 | 1282 | 1297 | ok |
| EURGBP | 1D | 2 | 2 | 2 | 1229 | 1230 | ok |
| EURJPY | 15M | 124 | 124 | 124 | 1298 | 1421 | ok |
| EURJPY | 1H | 59 | 59 | 59 | 1428 | 1486 | ok |
| EURJPY | 4H | 17 | 17 | 17 | 1487 | 1503 | ok |
| EURJPY | 1D | 6 | 6 | 6 | 1422 | 1427 | ok |
| EURNZD | 15M | 111 | 111 | 111 | 1504 | 1614 | ok |
| EURNZD | 1H | 54 | 54 | 54 | 1619 | 1672 | ok |
| EURNZD | 4H | 13 | 13 | 13 | 1673 | 1685 | ok |
| EURNZD | 1D | 4 | 4 | 4 | 1615 | 1618 | ok |
| EURUSD | 15M | 116 | 116 | 116 | 1686 | 1801 | ok |
| EURUSD | 1H | 50 | 50 | 50 | 1807 | 1856 | ok |
| EURUSD | 4H | 23 | 23 | 23 | 1857 | 1879 | ok |
| EURUSD | 1D | 5 | 5 | 5 | 1802 | 1806 | ok |
| GBPAUD | 15M | 101 | 101 | 101 | 1880 | 1980 | ok |
| GBPAUD | 1H | 58 | 58 | 58 | 1984 | 2041 | ok |
| GBPAUD | 4H | 20 | 20 | 20 | 2042 | 2061 | ok |
| GBPAUD | 1D | 3 | 3 | 3 | 1981 | 1983 | ok |
| GBPCAD | 15M | 100 | 100 | 100 | 2062 | 2161 | ok |
| GBPCAD | 1H | 49 | 49 | 49 | 2163 | 2211 | ok |
| GBPCAD | 4H | 20 | 20 | 20 | 2212 | 2231 | ok |
| GBPCAD | 1D | 1 | 1 | 1 | 2162 | 2162 | ok |
| GBPCHF | 15M | 120 | 120 | 120 | 2232 | 2351 | ok |
| GBPCHF | 1H | 43 | 43 | 43 | 2356 | 2398 | ok |
| GBPCHF | 4H | 16 | 16 | 16 | 2399 | 2414 | ok |
| GBPCHF | 1D | 4 | 4 | 4 | 2352 | 2355 | ok |
| GBPJPY | 15M | 112 | 112 | 112 | 2415 | 2526 | ok |
| GBPJPY | 1H | 59 | 59 | 59 | 2531 | 2589 | ok |
| GBPJPY | 4H | 16 | 16 | 16 | 2590 | 2605 | ok |
| GBPJPY | 1D | 4 | 4 | 4 | 2527 | 2530 | ok |
| GBPUSD | 15M | 94 | 94 | 94 | 2606 | 2699 | ok |
| GBPUSD | 1H | 68 | 68 | 68 | 2706 | 2773 | ok |
| GBPUSD | 4H | 19 | 19 | 19 | 2774 | 2792 | ok |
| GBPUSD | 1D | 6 | 6 | 6 | 2700 | 2705 | ok |
| NZDUSD | 15M | 151 | 151 | 151 | 2793 | 2943 | ok |
| NZDUSD | 1H | 81 | 81 | 81 | 2951 | 3031 | ok |
| NZDUSD | 4H | 19 | 19 | 19 | 3032 | 3050 | ok |
| NZDUSD | 1D | 7 | 7 | 7 | 2944 | 2950 | ok |
| USDCAD | 15M | 147 | 147 | 147 | 3051 | 3197 | ok |
| USDCAD | 1H | 74 | 74 | 74 | 3205 | 3278 | ok |
| USDCAD | 4H | 32 | 32 | 32 | 3279 | 3310 | ok |
| USDCAD | 1D | 7 | 7 | 7 | 3198 | 3204 | ok |
| USDCHF | 15M | 129 | 129 | 129 | 3311 | 3439 | ok |
| USDCHF | 1H | 63 | 63 | 63 | 3445 | 3507 | ok |
| USDCHF | 4H | 23 | 23 | 23 | 3508 | 3530 | ok |
| USDCHF | 1D | 5 | 5 | 5 | 3440 | 3444 | ok |
| USDJPY | 15M | 137 | 137 | 137 | 3531 | 3667 | ok |
| USDJPY | 1H | 71 | 71 | 71 | 3672 | 3742 | ok |
| USDJPY | 4H | 19 | 19 | 19 | 3743 | 3761 | ok |
| USDJPY | 1D | 4 | 4 | 4 | 3668 | 3671 | ok |

### Double Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AUDCAD | 15M | 63 | 63 | 63 | 1 | 63 | ok |
| AUDCAD | 1H | 67 | 67 | 67 | 66 | 132 | ok |
| AUDCAD | 4H | 18 | 18 | 18 | 133 | 150 | ok |
| AUDCAD | 1D | 2 | 2 | 2 | 64 | 65 | ok |
| AUDCHF | 15M | 70 | 70 | 70 | 151 | 220 | ok |
| AUDCHF | 1H | 77 | 77 | 77 | 225 | 301 | ok |
| AUDCHF | 4H | 23 | 23 | 23 | 302 | 324 | ok |
| AUDCHF | 1D | 4 | 4 | 4 | 221 | 224 | ok |
| AUDUSD | 15M | 129 | 129 | 129 | 325 | 453 | ok |
| AUDUSD | 1H | 86 | 86 | 86 | 459 | 544 | ok |
| AUDUSD | 4H | 21 | 21 | 21 | 545 | 565 | ok |
| AUDUSD | 1D | 5 | 5 | 5 | 454 | 458 | ok |
| EURAUD | 15M | 94 | 94 | 94 | 566 | 659 | ok |
| EURAUD | 1H | 52 | 52 | 52 | 666 | 717 | ok |
| EURAUD | 4H | 21 | 21 | 21 | 718 | 738 | ok |
| EURAUD | 1D | 6 | 6 | 6 | 660 | 665 | ok |
| EURCAD | 15M | 89 | 89 | 89 | 739 | 827 | ok |
| EURCAD | 1H | 56 | 56 | 56 | 829 | 884 | ok |
| EURCAD | 4H | 20 | 20 | 20 | 885 | 904 | ok |
| EURCAD | 1D | 1 | 1 | 1 | 828 | 828 | ok |
| EURCHF | 15M | 114 | 114 | 114 | 905 | 1018 | ok |
| EURCHF | 1H | 42 | 42 | 42 | 1021 | 1062 | ok |
| EURCHF | 4H | 13 | 13 | 13 | 1063 | 1075 | ok |
| EURCHF | 1D | 2 | 2 | 2 | 1019 | 1020 | ok |
| EURGBP | 15M | 90 | 90 | 90 | 1076 | 1165 | ok |
| EURGBP | 1H | 39 | 39 | 39 | 1176 | 1214 | ok |
| EURGBP | 4H | 25 | 25 | 25 | 1215 | 1239 | ok |
| EURGBP | 1D | 10 | 10 | 10 | 1166 | 1175 | ok |
| EURJPY | 15M | 137 | 137 | 137 | 1240 | 1376 | ok |
| EURJPY | 1H | 69 | 69 | 69 | 1384 | 1452 | ok |
| EURJPY | 4H | 38 | 38 | 38 | 1453 | 1490 | ok |
| EURJPY | 1D | 7 | 7 | 7 | 1377 | 1383 | ok |
| EURNZD | 15M | 113 | 113 | 113 | 1491 | 1603 | ok |
| EURNZD | 1H | 61 | 61 | 61 | 1605 | 1665 | ok |
| EURNZD | 4H | 21 | 21 | 21 | 1666 | 1686 | ok |
| EURNZD | 1D | 1 | 1 | 1 | 1604 | 1604 | ok |
| EURUSD | 15M | 112 | 112 | 112 | 1687 | 1798 | ok |
| EURUSD | 1H | 47 | 47 | 47 | 1805 | 1851 | ok |
| EURUSD | 4H | 17 | 17 | 17 | 1852 | 1868 | ok |
| EURUSD | 1D | 6 | 6 | 6 | 1799 | 1804 | ok |
| GBPAUD | 15M | 119 | 119 | 119 | 1869 | 1987 | ok |
| GBPAUD | 1H | 66 | 66 | 66 | 1992 | 2057 | ok |
| GBPAUD | 4H | 13 | 13 | 13 | 2058 | 2070 | ok |
| GBPAUD | 1D | 4 | 4 | 4 | 1988 | 1991 | ok |
| GBPCAD | 15M | 98 | 98 | 98 | 2071 | 2168 | ok |
| GBPCAD | 1H | 62 | 62 | 62 | 2173 | 2234 | ok |
| GBPCAD | 4H | 9 | 9 | 9 | 2235 | 2243 | ok |
| GBPCAD | 1D | 4 | 4 | 4 | 2169 | 2172 | ok |
| GBPCHF | 15M | 114 | 114 | 114 | 2244 | 2357 | ok |
| GBPCHF | 1H | 47 | 47 | 47 | 2361 | 2407 | ok |
| GBPCHF | 4H | 17 | 17 | 17 | 2408 | 2424 | ok |
| GBPCHF | 1D | 3 | 3 | 3 | 2358 | 2360 | ok |
| GBPJPY | 15M | 131 | 131 | 131 | 2425 | 2555 | ok |
| GBPJPY | 1H | 72 | 72 | 72 | 2558 | 2629 | ok |
| GBPJPY | 4H | 15 | 15 | 15 | 2630 | 2644 | ok |
| GBPJPY | 1D | 2 | 2 | 2 | 2556 | 2557 | ok |
| GBPUSD | 15M | 109 | 109 | 109 | 2645 | 2753 | ok |
| GBPUSD | 1H | 64 | 64 | 64 | 2761 | 2824 | ok |
| GBPUSD | 4H | 23 | 23 | 23 | 2825 | 2847 | ok |
| GBPUSD | 1D | 7 | 7 | 7 | 2754 | 2760 | ok |
| NZDUSD | 15M | 152 | 152 | 152 | 2848 | 2999 | ok |
| NZDUSD | 1H | 81 | 81 | 81 | 3004 | 3084 | ok |
| NZDUSD | 4H | 25 | 25 | 25 | 3085 | 3109 | ok |
| NZDUSD | 1D | 4 | 4 | 4 | 3000 | 3003 | ok |
| USDCAD | 15M | 131 | 131 | 131 | 3110 | 3240 | ok |
| USDCAD | 1H | 57 | 57 | 57 | 3242 | 3298 | ok |
| USDCAD | 4H | 24 | 24 | 24 | 3299 | 3322 | ok |
| USDCAD | 1D | 1 | 1 | 1 | 3241 | 3241 | ok |
| USDCHF | 15M | 140 | 140 | 140 | 3323 | 3462 | ok |
| USDCHF | 1H | 76 | 76 | 76 | 3468 | 3543 | ok |
| USDCHF | 4H | 18 | 18 | 18 | 3544 | 3561 | ok |
| USDCHF | 1D | 5 | 5 | 5 | 3463 | 3467 | ok |
| USDJPY | 15M | 163 | 163 | 163 | 3562 | 3724 | ok |
| USDJPY | 1H | 70 | 70 | 70 | 3727 | 3796 | ok |
| USDJPY | 4H | 23 | 23 | 23 | 3797 | 3819 | ok |
| USDJPY | 1D | 2 | 2 | 2 | 3725 | 3726 | ok |

### Triple Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AUDCAD | 15M | 17 | 17 | 17 | 1 | 17 | ok |
| AUDCAD | 1H | 14 | 14 | 14 | 18 | 31 | ok |
| AUDCAD | 4H | 7 | 7 | 7 | 32 | 38 | ok |
| AUDCAD | 1D | 0 | 0 | 0 |  |  | ok |
| AUDCHF | 15M | 25 | 25 | 25 | 39 | 63 | ok |
| AUDCHF | 1H | 10 | 10 | 10 | 66 | 75 | ok |
| AUDCHF | 4H | 5 | 5 | 5 | 76 | 80 | ok |
| AUDCHF | 1D | 2 | 2 | 2 | 64 | 65 | ok |
| AUDUSD | 15M | 41 | 41 | 41 | 81 | 121 | ok |
| AUDUSD | 1H | 20 | 20 | 20 | 123 | 142 | ok |
| AUDUSD | 4H | 3 | 3 | 3 | 143 | 145 | ok |
| AUDUSD | 1D | 1 | 1 | 1 | 122 | 122 | ok |
| EURAUD | 15M | 28 | 28 | 28 | 146 | 173 | ok |
| EURAUD | 1H | 27 | 27 | 27 | 175 | 201 | ok |
| EURAUD | 4H | 10 | 10 | 10 | 202 | 211 | ok |
| EURAUD | 1D | 1 | 1 | 1 | 174 | 174 | ok |
| EURCAD | 15M | 18 | 18 | 18 | 212 | 229 | ok |
| EURCAD | 1H | 22 | 22 | 22 | 233 | 254 | ok |
| EURCAD | 4H | 2 | 2 | 2 | 255 | 256 | ok |
| EURCAD | 1D | 3 | 3 | 3 | 230 | 232 | ok |
| EURCHF | 15M | 32 | 32 | 32 | 257 | 288 | ok |
| EURCHF | 1H | 16 | 16 | 16 | 289 | 304 | ok |
| EURCHF | 4H | 2 | 2 | 2 | 305 | 306 | ok |
| EURCHF | 1D | 0 | 0 | 0 |  |  | ok |
| EURGBP | 15M | 25 | 25 | 25 | 307 | 331 | ok |
| EURGBP | 1H | 12 | 12 | 12 | 334 | 345 | ok |
| EURGBP | 4H | 6 | 6 | 6 | 346 | 351 | ok |
| EURGBP | 1D | 2 | 2 | 2 | 332 | 333 | ok |
| EURJPY | 15M | 35 | 35 | 35 | 352 | 386 | ok |
| EURJPY | 1H | 19 | 19 | 19 | 389 | 407 | ok |
| EURJPY | 4H | 4 | 4 | 4 | 408 | 411 | ok |
| EURJPY | 1D | 2 | 2 | 2 | 387 | 388 | ok |
| EURNZD | 15M | 39 | 39 | 39 | 412 | 450 | ok |
| EURNZD | 1H | 16 | 16 | 16 | 453 | 468 | ok |
| EURNZD | 4H | 4 | 4 | 4 | 469 | 472 | ok |
| EURNZD | 1D | 2 | 2 | 2 | 451 | 452 | ok |
| EURUSD | 15M | 32 | 32 | 32 | 473 | 504 | ok |
| EURUSD | 1H | 15 | 15 | 15 | 507 | 521 | ok |
| EURUSD | 4H | 7 | 7 | 7 | 522 | 528 | ok |
| EURUSD | 1D | 2 | 2 | 2 | 505 | 506 | ok |
| GBPAUD | 15M | 37 | 37 | 37 | 529 | 565 | ok |
| GBPAUD | 1H | 17 | 17 | 17 | 568 | 584 | ok |
| GBPAUD | 4H | 6 | 6 | 6 | 585 | 590 | ok |
| GBPAUD | 1D | 2 | 2 | 2 | 566 | 567 | ok |
| GBPCAD | 15M | 24 | 24 | 24 | 591 | 614 | ok |
| GBPCAD | 1H | 14 | 14 | 14 | 616 | 629 | ok |
| GBPCAD | 4H | 3 | 3 | 3 | 630 | 632 | ok |
| GBPCAD | 1D | 1 | 1 | 1 | 615 | 615 | ok |
| GBPCHF | 15M | 29 | 29 | 29 | 633 | 661 | ok |
| GBPCHF | 1H | 16 | 16 | 16 | 663 | 678 | ok |
| GBPCHF | 4H | 1 | 1 | 1 | 679 | 679 | ok |
| GBPCHF | 1D | 1 | 1 | 1 | 662 | 662 | ok |
| GBPJPY | 15M | 37 | 37 | 37 | 680 | 716 | ok |
| GBPJPY | 1H | 14 | 14 | 14 | 717 | 730 | ok |
| GBPJPY | 4H | 5 | 5 | 5 | 731 | 735 | ok |
| GBPJPY | 1D | 0 | 0 | 0 |  |  | ok |
| GBPUSD | 15M | 15 | 15 | 15 | 736 | 750 | ok |
| GBPUSD | 1H | 15 | 15 | 15 | 753 | 767 | ok |
| GBPUSD | 4H | 7 | 7 | 7 | 768 | 774 | ok |
| GBPUSD | 1D | 2 | 2 | 2 | 751 | 752 | ok |
| NZDUSD | 15M | 48 | 48 | 48 | 775 | 822 | ok |
| NZDUSD | 1H | 26 | 26 | 26 | 825 | 850 | ok |
| NZDUSD | 4H | 2 | 2 | 2 | 851 | 852 | ok |
| NZDUSD | 1D | 2 | 2 | 2 | 823 | 824 | ok |
| USDCAD | 15M | 32 | 32 | 32 | 853 | 884 | ok |
| USDCAD | 1H | 25 | 25 | 25 | 887 | 911 | ok |
| USDCAD | 4H | 5 | 5 | 5 | 912 | 916 | ok |
| USDCAD | 1D | 2 | 2 | 2 | 885 | 886 | ok |
| USDCHF | 15M | 39 | 39 | 39 | 917 | 955 | ok |
| USDCHF | 1H | 21 | 21 | 21 | 957 | 977 | ok |
| USDCHF | 4H | 9 | 9 | 9 | 978 | 986 | ok |
| USDCHF | 1D | 1 | 1 | 1 | 956 | 956 | ok |
| USDJPY | 15M | 40 | 40 | 40 | 987 | 1026 | ok |
| USDJPY | 1H | 19 | 19 | 19 | 1028 | 1046 | ok |
| USDJPY | 4H | 8 | 8 | 8 | 1047 | 1054 | ok |
| USDJPY | 1D | 1 | 1 | 1 | 1027 | 1027 | ok |

### Triple Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AUDCAD | 15M | 21 | 21 | 21 | 1 | 21 | ok |
| AUDCAD | 1H | 17 | 17 | 17 | 25 | 41 | ok |
| AUDCAD | 4H | 6 | 6 | 6 | 42 | 47 | ok |
| AUDCAD | 1D | 3 | 3 | 3 | 22 | 24 | ok |
| AUDCHF | 15M | 28 | 28 | 28 | 48 | 75 | ok |
| AUDCHF | 1H | 26 | 26 | 26 | 76 | 101 | ok |
| AUDCHF | 4H | 7 | 7 | 7 | 102 | 108 | ok |
| AUDCHF | 1D | 0 | 0 | 0 |  |  | ok |
| AUDUSD | 15M | 41 | 41 | 41 | 109 | 149 | ok |
| AUDUSD | 1H | 20 | 20 | 20 | 151 | 170 | ok |
| AUDUSD | 4H | 2 | 2 | 2 | 171 | 172 | ok |
| AUDUSD | 1D | 1 | 1 | 1 | 150 | 150 | ok |
| EURAUD | 15M | 32 | 32 | 32 | 173 | 204 | ok |
| EURAUD | 1H | 13 | 13 | 13 | 208 | 220 | ok |
| EURAUD | 4H | 4 | 4 | 4 | 221 | 224 | ok |
| EURAUD | 1D | 3 | 3 | 3 | 205 | 207 | ok |
| EURCAD | 15M | 25 | 25 | 25 | 225 | 249 | ok |
| EURCAD | 1H | 15 | 15 | 15 | 250 | 264 | ok |
| EURCAD | 4H | 5 | 5 | 5 | 265 | 269 | ok |
| EURCAD | 1D | 0 | 0 | 0 |  |  | ok |
| EURCHF | 15M | 20 | 20 | 20 | 270 | 289 | ok |
| EURCHF | 1H | 19 | 19 | 19 | 290 | 308 | ok |
| EURCHF | 4H | 4 | 4 | 4 | 309 | 312 | ok |
| EURCHF | 1D | 0 | 0 | 0 |  |  | ok |
| EURGBP | 15M | 25 | 25 | 25 | 313 | 337 | ok |
| EURGBP | 1H | 12 | 12 | 12 | 340 | 351 | ok |
| EURGBP | 4H | 5 | 5 | 5 | 352 | 356 | ok |
| EURGBP | 1D | 2 | 2 | 2 | 338 | 339 | ok |
| EURJPY | 15M | 41 | 41 | 41 | 357 | 397 | ok |
| EURJPY | 1H | 20 | 20 | 20 | 401 | 420 | ok |
| EURJPY | 4H | 4 | 4 | 4 | 421 | 424 | ok |
| EURJPY | 1D | 3 | 3 | 3 | 398 | 400 | ok |
| EURNZD | 15M | 35 | 35 | 35 | 425 | 459 | ok |
| EURNZD | 1H | 13 | 13 | 13 | 463 | 475 | ok |
| EURNZD | 4H | 4 | 4 | 4 | 476 | 479 | ok |
| EURNZD | 1D | 3 | 3 | 3 | 460 | 462 | ok |
| EURUSD | 15M | 35 | 35 | 35 | 480 | 514 | ok |
| EURUSD | 1H | 15 | 15 | 15 | 517 | 531 | ok |
| EURUSD | 4H | 4 | 4 | 4 | 532 | 535 | ok |
| EURUSD | 1D | 2 | 2 | 2 | 515 | 516 | ok |
| GBPAUD | 15M | 27 | 27 | 27 | 536 | 562 | ok |
| GBPAUD | 1H | 18 | 18 | 18 | 566 | 583 | ok |
| GBPAUD | 4H | 3 | 3 | 3 | 584 | 586 | ok |
| GBPAUD | 1D | 3 | 3 | 3 | 563 | 565 | ok |
| GBPCAD | 15M | 13 | 13 | 13 | 587 | 599 | ok |
| GBPCAD | 1H | 14 | 14 | 14 | 603 | 616 | ok |
| GBPCAD | 4H | 5 | 5 | 5 | 617 | 621 | ok |
| GBPCAD | 1D | 3 | 3 | 3 | 600 | 602 | ok |
| GBPCHF | 15M | 21 | 21 | 21 | 622 | 642 | ok |
| GBPCHF | 1H | 9 | 9 | 9 | 644 | 652 | ok |
| GBPCHF | 4H | 6 | 6 | 6 | 653 | 658 | ok |
| GBPCHF | 1D | 1 | 1 | 1 | 643 | 643 | ok |
| GBPJPY | 15M | 31 | 31 | 31 | 659 | 689 | ok |
| GBPJPY | 1H | 19 | 19 | 19 | 691 | 709 | ok |
| GBPJPY | 4H | 4 | 4 | 4 | 710 | 713 | ok |
| GBPJPY | 1D | 1 | 1 | 1 | 690 | 690 | ok |
| GBPUSD | 15M | 29 | 29 | 29 | 714 | 742 | ok |
| GBPUSD | 1H | 27 | 27 | 27 | 744 | 770 | ok |
| GBPUSD | 4H | 11 | 11 | 11 | 771 | 781 | ok |
| GBPUSD | 1D | 1 | 1 | 1 | 743 | 743 | ok |
| NZDUSD | 15M | 47 | 47 | 47 | 782 | 828 | ok |
| NZDUSD | 1H | 30 | 30 | 30 | 831 | 860 | ok |
| NZDUSD | 4H | 7 | 7 | 7 | 861 | 867 | ok |
| NZDUSD | 1D | 2 | 2 | 2 | 829 | 830 | ok |
| USDCAD | 15M | 27 | 27 | 27 | 868 | 894 | ok |
| USDCAD | 1H | 20 | 20 | 20 | 895 | 914 | ok |
| USDCAD | 4H | 13 | 13 | 13 | 915 | 927 | ok |
| USDCAD | 1D | 0 | 0 | 0 |  |  | ok |
| USDCHF | 15M | 40 | 40 | 40 | 928 | 967 | ok |
| USDCHF | 1H | 19 | 19 | 19 | 972 | 990 | ok |
| USDCHF | 4H | 6 | 6 | 6 | 991 | 996 | ok |
| USDCHF | 1D | 4 | 4 | 4 | 968 | 971 | ok |
| USDJPY | 15M | 47 | 47 | 47 | 997 | 1043 | ok |
| USDJPY | 1H | 24 | 24 | 24 | 1044 | 1067 | ok |
| USDJPY | 4H | 5 | 5 | 5 | 1068 | 1072 | ok |
| USDJPY | 1D | 0 | 0 | 0 |  |  | ok |

### Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AUDCAD | 15M | 15 | 15 | 15 | 1 | 15 | ok |
| AUDCAD | 1H | 18 | 18 | 18 | 17 | 34 | ok |
| AUDCAD | 4H | 8 | 8 | 8 | 35 | 42 | ok |
| AUDCAD | 1D | 1 | 1 | 1 | 16 | 16 | ok |
| AUDCHF | 15M | 24 | 24 | 24 | 43 | 66 | ok |
| AUDCHF | 1H | 16 | 16 | 16 | 69 | 84 | ok |
| AUDCHF | 4H | 2 | 2 | 2 | 85 | 86 | ok |
| AUDCHF | 1D | 2 | 2 | 2 | 67 | 68 | ok |
| AUDUSD | 15M | 41 | 41 | 41 | 87 | 127 | ok |
| AUDUSD | 1H | 20 | 20 | 20 | 130 | 149 | ok |
| AUDUSD | 4H | 8 | 8 | 8 | 150 | 157 | ok |
| AUDUSD | 1D | 2 | 2 | 2 | 128 | 129 | ok |
| EURAUD | 15M | 46 | 46 | 46 | 158 | 203 | ok |
| EURAUD | 1H | 23 | 23 | 23 | 205 | 227 | ok |
| EURAUD | 4H | 5 | 5 | 5 | 228 | 232 | ok |
| EURAUD | 1D | 1 | 1 | 1 | 204 | 204 | ok |
| EURCAD | 15M | 21 | 21 | 21 | 233 | 253 | ok |
| EURCAD | 1H | 17 | 17 | 17 | 255 | 271 | ok |
| EURCAD | 4H | 5 | 5 | 5 | 272 | 276 | ok |
| EURCAD | 1D | 1 | 1 | 1 | 254 | 254 | ok |
| EURCHF | 15M | 24 | 24 | 24 | 277 | 300 | ok |
| EURCHF | 1H | 10 | 10 | 10 | 301 | 310 | ok |
| EURCHF | 4H | 3 | 3 | 3 | 311 | 313 | ok |
| EURCHF | 1D | 0 | 0 | 0 |  |  | ok |
| EURGBP | 15M | 35 | 35 | 35 | 314 | 348 | ok |
| EURGBP | 1H | 17 | 17 | 17 | 352 | 368 | ok |
| EURGBP | 4H | 6 | 6 | 6 | 369 | 374 | ok |
| EURGBP | 1D | 3 | 3 | 3 | 349 | 351 | ok |
| EURJPY | 15M | 24 | 24 | 24 | 375 | 398 | ok |
| EURJPY | 1H | 19 | 19 | 19 | 401 | 419 | ok |
| EURJPY | 4H | 6 | 6 | 6 | 420 | 425 | ok |
| EURJPY | 1D | 2 | 2 | 2 | 399 | 400 | ok |
| EURNZD | 15M | 43 | 43 | 43 | 426 | 468 | ok |
| EURNZD | 1H | 18 | 18 | 18 | 470 | 487 | ok |
| EURNZD | 4H | 3 | 3 | 3 | 488 | 490 | ok |
| EURNZD | 1D | 1 | 1 | 1 | 469 | 469 | ok |
| EURUSD | 15M | 35 | 35 | 35 | 491 | 525 | ok |
| EURUSD | 1H | 10 | 10 | 10 | 528 | 537 | ok |
| EURUSD | 4H | 6 | 6 | 6 | 538 | 543 | ok |
| EURUSD | 1D | 2 | 2 | 2 | 526 | 527 | ok |
| GBPAUD | 15M | 30 | 30 | 30 | 544 | 573 | ok |
| GBPAUD | 1H | 15 | 15 | 15 | 574 | 588 | ok |
| GBPAUD | 4H | 3 | 3 | 3 | 589 | 591 | ok |
| GBPAUD | 1D | 0 | 0 | 0 |  |  | ok |
| GBPCAD | 15M | 39 | 39 | 39 | 592 | 630 | ok |
| GBPCAD | 1H | 13 | 13 | 13 | 634 | 646 | ok |
| GBPCAD | 4H | 5 | 5 | 5 | 647 | 651 | ok |
| GBPCAD | 1D | 3 | 3 | 3 | 631 | 633 | ok |
| GBPCHF | 15M | 20 | 20 | 20 | 652 | 671 | ok |
| GBPCHF | 1H | 7 | 7 | 7 | 674 | 680 | ok |
| GBPCHF | 4H | 2 | 2 | 2 | 681 | 682 | ok |
| GBPCHF | 1D | 2 | 2 | 2 | 672 | 673 | ok |
| GBPJPY | 15M | 24 | 24 | 24 | 683 | 706 | ok |
| GBPJPY | 1H | 17 | 17 | 17 | 708 | 724 | ok |
| GBPJPY | 4H | 2 | 2 | 2 | 725 | 726 | ok |
| GBPJPY | 1D | 1 | 1 | 1 | 707 | 707 | ok |
| GBPUSD | 15M | 38 | 38 | 38 | 727 | 764 | ok |
| GBPUSD | 1H | 13 | 13 | 13 | 765 | 777 | ok |
| GBPUSD | 4H | 7 | 7 | 7 | 778 | 784 | ok |
| GBPUSD | 1D | 0 | 0 | 0 |  |  | ok |
| NZDUSD | 15M | 52 | 52 | 52 | 785 | 836 | ok |
| NZDUSD | 1H | 18 | 18 | 18 | 838 | 855 | ok |
| NZDUSD | 4H | 6 | 6 | 6 | 856 | 861 | ok |
| NZDUSD | 1D | 1 | 1 | 1 | 837 | 837 | ok |
| USDCAD | 15M | 46 | 46 | 46 | 862 | 907 | ok |
| USDCAD | 1H | 16 | 16 | 16 | 909 | 924 | ok |
| USDCAD | 4H | 5 | 5 | 5 | 925 | 929 | ok |
| USDCAD | 1D | 1 | 1 | 1 | 908 | 908 | ok |
| USDCHF | 15M | 44 | 44 | 44 | 930 | 973 | ok |
| USDCHF | 1H | 18 | 18 | 18 | 974 | 991 | ok |
| USDCHF | 4H | 6 | 6 | 6 | 992 | 997 | ok |
| USDCHF | 1D | 0 | 0 | 0 |  |  | ok |
| USDJPY | 15M | 35 | 35 | 35 | 998 | 1032 | ok |
| USDJPY | 1H | 13 | 13 | 13 | 1034 | 1046 | ok |
| USDJPY | 4H | 2 | 2 | 2 | 1047 | 1048 | ok |
| USDJPY | 1D | 1 | 1 | 1 | 1033 | 1033 | ok |

### Inverse Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AUDCAD | 15M | 21 | 21 | 21 | 1 | 21 | ok |
| AUDCAD | 1H | 25 | 25 | 25 | 23 | 47 | ok |
| AUDCAD | 4H | 7 | 7 | 7 | 48 | 54 | ok |
| AUDCAD | 1D | 1 | 1 | 1 | 22 | 22 | ok |
| AUDCHF | 15M | 30 | 30 | 30 | 55 | 84 | ok |
| AUDCHF | 1H | 25 | 25 | 25 | 86 | 110 | ok |
| AUDCHF | 4H | 3 | 3 | 3 | 111 | 113 | ok |
| AUDCHF | 1D | 1 | 1 | 1 | 85 | 85 | ok |
| AUDUSD | 15M | 52 | 52 | 52 | 114 | 165 | ok |
| AUDUSD | 1H | 31 | 31 | 31 | 168 | 198 | ok |
| AUDUSD | 4H | 10 | 10 | 10 | 199 | 208 | ok |
| AUDUSD | 1D | 2 | 2 | 2 | 166 | 167 | ok |
| EURAUD | 15M | 39 | 39 | 39 | 209 | 247 | ok |
| EURAUD | 1H | 4 | 4 | 4 | 251 | 254 | ok |
| EURAUD | 4H | 2 | 2 | 2 | 255 | 256 | ok |
| EURAUD | 1D | 3 | 3 | 3 | 248 | 250 | ok |
| EURCAD | 15M | 35 | 35 | 35 | 257 | 291 | ok |
| EURCAD | 1H | 9 | 9 | 9 | 293 | 301 | ok |
| EURCAD | 4H | 7 | 7 | 7 | 302 | 308 | ok |
| EURCAD | 1D | 1 | 1 | 1 | 292 | 292 | ok |
| EURCHF | 15M | 37 | 37 | 37 | 309 | 345 | ok |
| EURCHF | 1H | 14 | 14 | 14 | 350 | 363 | ok |
| EURCHF | 4H | 4 | 4 | 4 | 364 | 367 | ok |
| EURCHF | 1D | 4 | 4 | 4 | 346 | 349 | ok |
| EURGBP | 15M | 24 | 24 | 24 | 368 | 391 | ok |
| EURGBP | 1H | 8 | 8 | 8 | 394 | 401 | ok |
| EURGBP | 4H | 5 | 5 | 5 | 402 | 406 | ok |
| EURGBP | 1D | 2 | 2 | 2 | 392 | 393 | ok |
| EURJPY | 15M | 47 | 47 | 47 | 407 | 453 | ok |
| EURJPY | 1H | 18 | 18 | 18 | 455 | 472 | ok |
| EURJPY | 4H | 9 | 9 | 9 | 473 | 481 | ok |
| EURJPY | 1D | 1 | 1 | 1 | 454 | 454 | ok |
| EURNZD | 15M | 39 | 39 | 39 | 482 | 520 | ok |
| EURNZD | 1H | 19 | 19 | 19 | 522 | 540 | ok |
| EURNZD | 4H | 5 | 5 | 5 | 541 | 545 | ok |
| EURNZD | 1D | 1 | 1 | 1 | 521 | 521 | ok |
| EURUSD | 15M | 43 | 43 | 43 | 546 | 588 | ok |
| EURUSD | 1H | 21 | 21 | 21 | 590 | 610 | ok |
| EURUSD | 4H | 9 | 9 | 9 | 611 | 619 | ok |
| EURUSD | 1D | 1 | 1 | 1 | 589 | 589 | ok |
| GBPAUD | 15M | 36 | 36 | 36 | 620 | 655 | ok |
| GBPAUD | 1H | 13 | 13 | 13 | 656 | 668 | ok |
| GBPAUD | 4H | 2 | 2 | 2 | 669 | 670 | ok |
| GBPAUD | 1D | 0 | 0 | 0 |  |  | ok |
| GBPCAD | 15M | 30 | 30 | 30 | 671 | 700 | ok |
| GBPCAD | 1H | 8 | 8 | 8 | 703 | 710 | ok |
| GBPCAD | 4H | 6 | 6 | 6 | 711 | 716 | ok |
| GBPCAD | 1D | 2 | 2 | 2 | 701 | 702 | ok |
| GBPCHF | 15M | 34 | 34 | 34 | 717 | 750 | ok |
| GBPCHF | 1H | 16 | 16 | 16 | 751 | 766 | ok |
| GBPCHF | 4H | 8 | 8 | 8 | 767 | 774 | ok |
| GBPCHF | 1D | 0 | 0 | 0 |  |  | ok |
| GBPJPY | 15M | 47 | 47 | 47 | 775 | 821 | ok |
| GBPJPY | 1H | 23 | 23 | 23 | 825 | 847 | ok |
| GBPJPY | 4H | 9 | 9 | 9 | 848 | 856 | ok |
| GBPJPY | 1D | 3 | 3 | 3 | 822 | 824 | ok |
| GBPUSD | 15M | 46 | 46 | 46 | 857 | 902 | ok |
| GBPUSD | 1H | 14 | 14 | 14 | 905 | 918 | ok |
| GBPUSD | 4H | 3 | 3 | 3 | 919 | 921 | ok |
| GBPUSD | 1D | 2 | 2 | 2 | 903 | 904 | ok |
| NZDUSD | 15M | 48 | 48 | 48 | 922 | 969 | ok |
| NZDUSD | 1H | 23 | 23 | 23 | 970 | 992 | ok |
| NZDUSD | 4H | 12 | 12 | 12 | 993 | 1004 | ok |
| NZDUSD | 1D | 0 | 0 | 0 |  |  | ok |
| USDCAD | 15M | 28 | 28 | 28 | 1005 | 1032 | ok |
| USDCAD | 1H | 17 | 17 | 17 | 1034 | 1050 | ok |
| USDCAD | 4H | 6 | 6 | 6 | 1051 | 1056 | ok |
| USDCAD | 1D | 1 | 1 | 1 | 1033 | 1033 | ok |
| USDCHF | 15M | 42 | 42 | 42 | 1057 | 1098 | ok |
| USDCHF | 1H | 13 | 13 | 13 | 1100 | 1112 | ok |
| USDCHF | 4H | 8 | 8 | 8 | 1113 | 1120 | ok |
| USDCHF | 1D | 1 | 1 | 1 | 1099 | 1099 | ok |
| USDJPY | 15M | 64 | 64 | 64 | 1121 | 1184 | ok |
| USDJPY | 1H | 15 | 15 | 15 | 1187 | 1201 | ok |
| USDJPY | 4H | 6 | 6 | 6 | 1202 | 1207 | ok |
| USDJPY | 1D | 2 | 2 | 2 | 1185 | 1186 | ok |

