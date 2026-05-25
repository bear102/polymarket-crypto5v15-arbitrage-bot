import msgpack

def load_msgpack_to_list(filepath):
    trades_list = []
    
    try:
        with open(filepath, "rb") as f:
            unpacker = msgpack.Unpacker(f, raw=False)
            
            for record in unpacker:
                trades_list.append(record)
                
        print(f"Successfully loaded {len(trades_list)} records.")
        return trades_list

    except FileNotFoundError:
        print(f"Error: The file '{filepath}' was not found.")
        return []
    except Exception as e:
        print(f"An error occurred: {e}")
        return []

# --- Execution ---
atotalprofit = 0
atotalcost = 0
alltickers = ['btc', 'xrp', 'sol', 'eth', 'bnb', 'doge', 'hype']
for ticker in alltickers:
    print("-" * 10 + ticker + "-"*10)
    file_path = f"serverlogs/trades_{ticker}.msgpack"
    trades = load_msgpack_to_list(file_path)

    all_trades = []
    if trades:
        prev_trade = None

        for trade in trades:
            # --- Duplicate Filter ---
            if prev_trade is not None:
                prev_five = prev_trade.get('five_best_ask')
                prev_fifteen = prev_trade.get('fifteen_best_ask')
                curr_five = trade.get('five_best_ask')
                curr_fifteen = trade.get('fifteen_best_ask')

                five_match = (
                    prev_five and curr_five and
                    prev_five.get('price') == curr_five.get('price') and
                    prev_five.get('size') == curr_five.get('size')
                )
                fifteen_match = (
                    prev_fifteen and curr_fifteen and
                    prev_fifteen.get('price') == curr_fifteen.get('price') and
                    prev_fifteen.get('size') == curr_fifteen.get('size')
                )

                if five_match or fifteen_match:
                    prev_trade = trade
                    continue  # Skip duplicate
                if abs(trade.get('profit') - prev_trade.get('profit') )< .1*trade.get('profit') :
                    continue

            # Calculate profit-to-cost ratio
            cost = trade.get('cost', 0)
            profit = trade.get('profit', 0)
            ratio = profit / cost if cost != 0 else 0
            
            trade['profit_ratio'] = ratio
            all_trades.append(trade)
            prev_trade = trade

    duplicates_removed = len(trades) - len(all_trades)
    print(f"Duplicates removed: {duplicates_removed}")
    print(f"Trades after filtering: {len(all_trades)}")

    # --- Sorting Logic ---

    # 1. Sort by Profit-to-Cost Ratio (Highest first)
    all_trades.sort(key=lambda x: x['profit_ratio'], reverse=True)
    print("\nTop 3 Trades by Profit-to-Cost Ratio:")
    for t in all_trades[:3]:
        print(f"Profit: {t['profit']}, Cost: {t['cost']}, Ratio: {t['profit_ratio']:.2f}")

    # --- Final Totals ---
    total_profit = sum(t['profit'] for t in all_trades)
    total_cost = sum(t['cost'] for t in all_trades)
    overall_ratio = total_profit / total_cost if total_cost != 0 else 0

    atotalprofit += total_profit
    atotalcost += total_cost

    print(f"Overall Profit: {total_profit}")
    print(f"Overall Cost: {total_cost}")
    print(f"Overall Ratio: {overall_ratio:.4f}")

print()
print("-" * 10 + "totals" + "-"*10)
print("total profit: $" + str(atotalprofit))
print("total cost: $" + str(atotalcost))