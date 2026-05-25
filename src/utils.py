import time
import math
from datetime import datetime

def wait_for_market_alignment():
    five_min_seconds = 300
    fifteen_min_seconds = 900
    
    print("Checking for market alignment...")
    
    while True:
        now = time.time()
        end_5 = math.ceil(now / five_min_seconds) * five_min_seconds
        end_15 = math.ceil(now / fifteen_min_seconds) * fifteen_min_seconds
        
        if end_5 == end_15:
        #if True:
            print(f"Match found: Both markets end at {datetime.fromtimestamp(end_5).strftime('%H:%M:%S')}")
            return math.floor(now / five_min_seconds) * five_min_seconds, math.floor(now / fifteen_min_seconds) * fifteen_min_seconds
        

        print(f"Waiting: 5m ends in {int(end_5 - now)}s, 15m ends in {int(end_15 - now)}s. Waiting:{round((end_15-285)-now,2)}")
        time.sleep(round((end_15-285)-now,2))

def determine_market_butterfly(fiveMinMarket, fifteenMinMarket):
    five_open = fiveMinMarket.price_to_beat["openPrice"]
    fifteen_open = fifteenMinMarket.price_to_beat["openPrice"]

    five_tokens = fiveMinMarket.tokens
    fifteen_tokens = fifteenMinMarket.tokens

    if five_open < fifteen_open:
        five_selected_token = five_tokens[0]
        fifteen_selected_token = fifteen_tokens[1]
    else:
        five_selected_token = five_tokens[1]
        fifteen_selected_token = fifteen_tokens[0]

    return five_selected_token, fifteen_selected_token