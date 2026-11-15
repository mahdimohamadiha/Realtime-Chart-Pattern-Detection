"""Class list and market definitions shared by all scripts."""
from __future__ import annotations

# class_id -> (folder name used in the source repos, short key, direction)
CLASSES = {
    1: ("1_V_Top", "v_top", "bearish"),
    2: ("2_V_Bottom", "v_bottom", "bullish"),
    3: ("3_Double_Top", "double_top", "bearish"),
    4: ("4_Double_Bottom", "double_bottom", "bullish"),
    5: ("5_Triple_Top", "triple_top", "bearish"),
    6: ("6_Triple_Bottom", "triple_bottom", "bullish"),
    7: ("7_Head_and_Shoulders", "head_shoulders", "bearish"),
    8: ("8_Inverse_Head_and_Shoulders", "inverse_head_shoulders", "bullish"),
}
FOLDER_TO_ID = {v[0]: k for k, v in CLASSES.items()}
KEY_TO_ID = {v[1]: k for k, v in CLASSES.items()}

# market -> (Hugging Face dataset, local folder name)
HF_USER = "mahdimohammadiha"
MARKETS = {
    "forex": "Financial_Time_Series_Forex_CSV_v2",
    "crypto": "Financial_Time_Series_Crypto_CSV",
    "stocks": "Financial_Time_Series_Stocks_CSV",
    "commodities": "Financial_Time_Series_Commodities_CSV",
    "indices": "Financial_Time_Series_Indices_CSV",
}

TIMEFRAMES = ("15M", "1H", "4H", "1D")
TF_MINUTES = {"15M": 15, "1H": 60, "4H": 240, "1D": 1440}
