def get_adjusted_price(price_str, size_str):
    p = float(price_str)
    fee_per_unit = 0.07 * p * (1 - p)
    return round(p + fee_per_unit, 4)


def prepare_adjusted_book(raw_asks):
    adjusted_book = []
    
    sorted_asks = sorted(raw_asks, key=lambda x: float(x['price']))
    
    for item in sorted_asks:
        adj_p = get_adjusted_price(item['price'], item['size'])
        adjusted_book.append({
            "original_price": item['price'],
            "adjusted_price": round(adj_p, 4),
            "size": item['size']
        })
    return adjusted_book

def check_arbitrage_opportunity(book1_raw, book2_raw):
    """
    Takes two raw orderbooks, adjusts them for fees, 
    and checks if the top levels create a profit.
    """
    adj_book1 = prepare_adjusted_book(book1_raw)
    adj_book2 = prepare_adjusted_book(book2_raw)
    best_p1 = adj_book1[0]['adjusted_price']
    best_p2 = adj_book2[0]['adjusted_price']
    
    combined = best_p1 + best_p2
    is_profitable = combined < 1.0
    
    return is_profitable, adj_book1, adj_book2, combined


def calculate_arbitrage(book1, book2, debug_prints):
    """
    Calculates total units to buy from two order books where 
    Side A + Side B = 1.00 payout.
    """
    total_to_buy = 0
    total_cost = 0
    
    i, j = 0, 0
    
    b1 = [{"price": float(x["adjusted_price"]), "size": float(x["size"])} for x in book1]
    b2 = [{"price": float(x["adjusted_price"]), "size": float(x["size"])} for x in book2]
    if debug_prints:
        print(f"{'Price 1':<8} | {'Price 2':<8} | {'Combined':<10} | {'Batch Size':<10} | {'Profit/Unit'}")
        print("-" * 60)

    while i < len(b1) and j < len(b2):
        p1, s1 = b1[i]["price"], b1[i]["size"]
        p2, s2 = b2[j]["price"], b2[j]["size"]
        
        combined_price = p1 + p2
        
        if combined_price >= (1.0):
            break
            
        batch_size = min(s1, s2)
        
        profit_per_unit = 1.0 - combined_price
        if debug_prints:
            print(f"{p1:<8.2f} | {p2:<8.2f} | {combined_price:<10.2f} | {batch_size:<10.2f} | {profit_per_unit:.4f}")

        total_to_buy += batch_size
        total_cost += batch_size * combined_price
        
        b1[i]["size"] -= batch_size
        b2[j]["size"] -= batch_size
        
        if b1[i]["size"] <= 0: i += 1
        if b2[j]["size"] <= 0: j += 1

    if debug_prints:
        print("-" * 60)
        print(f"Total Shares to Buy on Each Side: {total_to_buy:.2f}")
        print(f"Total Investment: ${total_cost:.2f}")
        print(f"Guaranteed Return: ${total_to_buy:.2f}")
        print(f"Net Profit: ${(total_to_buy - total_cost):.2f}")

    return total_to_buy, total_cost, total_to_buy, total_to_buy - total_cost
