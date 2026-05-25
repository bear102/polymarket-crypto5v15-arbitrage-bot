import asyncio
import time
import src.calculator as calc
from src.utils import wait_for_market_alignment, determine_market_butterfly
from src.market import PolymarketMarket
from src.websocket import polymarket_handler
from src.logger import start_logger, stop_logger, log_general, log_trade
import sys

EVAL_INTERVAL_MS = 100

async def run_arb_session(ticker, debug=False):
    session_count = 0
    while True:
        session_count += 1
        fiveMinStart, fifteenMinStart = wait_for_market_alignment()

        fiveMinMarket = PolymarketMarket(
            f"https://gamma-api.polymarket.com/events/slug/{ticker}-updown-5m-{fiveMinStart}"
        )
        fifteenMinMarket = PolymarketMarket(
            f"https://gamma-api.polymarket.com/events/slug/{ticker}-updown-15m-{fifteenMinStart}"
        )

        fiveMinMarket.status()
        fifteenMinMarket.status()

        five_selected_token, fifteen_selected_token = determine_market_butterfly(
            fiveMinMarket, fifteenMinMarket
        )
        asset_ids = [five_selected_token, fifteen_selected_token]

        asks_by_token = {}
        book_timestamps = {}
        stop_event = asyncio.Event()

        async def handle_book_update(asset, bids, asks):
            if not asks:
                return
            asks_by_token[asset] = asks
            book_timestamps[asset] = time.time()

        async def evaluation_loop():
            try:
                while not stop_event.is_set():
                    await asyncio.sleep(EVAL_INTERVAL_MS / 1000)
                    if (
                        five_selected_token not in asks_by_token
                        or fifteen_selected_token not in asks_by_token
                    ):
                        continue



                    five_best_ask    = asks_by_token[five_selected_token][-1]
                    fifteen_best_ask = asks_by_token[fifteen_selected_token][-1]

                    is_profitable, _, _, combined = calc.check_arbitrage_opportunity(
                        [five_best_ask], [fifteen_best_ask]
                    )
                    
                    if is_profitable:
                        five_all_adj_asks    = calc.prepare_adjusted_book(asks_by_token[five_selected_token])
                        fifteen_all_adj_asks = calc.prepare_adjusted_book(asks_by_token[fifteen_selected_token])

                        total_to_buy, total_cost, _, total_profit = calc.calculate_arbitrage(
                            five_all_adj_asks, fifteen_all_adj_asks, debug
                        )

                        await log_trade({
                            "ticker":            ticker.upper(),
                            "profit":            total_profit,
                            "cost":              total_cost,
                            "total_buy":         total_to_buy,
                            "five_best_ask":     five_best_ask,
                            "fifteen_best_ask":  fifteen_best_ask,
                            "five_top7_asks":    asks_by_token[five_selected_token][-7:],
                            "fifteen_top7_asks": asks_by_token[fifteen_selected_token][-7:],
                        })

                    if time.time() > fiveMinStart + 300:
                        print(f"\033[91m\n--- Market Expired. Restarting session for next interval | Ended session: {session_count} ---\033[0m")
                        stop_event.set()
                        break
            except Exception as e:
                print(e)
                import traceback
                traceback.print_exc()


        try:
            ws_task   = asyncio.create_task(polymarket_handler(asset_ids, handle_book_update))
            eval_task = asyncio.create_task(evaluation_loop())

            #print(f"ws_task created: {ws_task}")
            #print(f"eval_task created: {eval_task}")

            await stop_event.wait()
            ws_task.cancel()
            eval_task.cancel()

            #print(f"ws_task state: {ws_task.done()}, {ws_task.cancelled()}")
            #print(f"eval_task state: {eval_task.done()}, {eval_task.cancelled()}")
            try:
                await asyncio.gather(ws_task, eval_task, return_exceptions=True)
            except asyncio.CancelledError:
                pass

        except Exception as e:
            print(f"Session Error: {e}")
            await asyncio.sleep(5)


if __name__ == "__main__":
    async def main():
        ticker = sys.argv[1].lower() if len(sys.argv) > 1 else "sol"
        debug = "--debug" in sys.argv
        await start_logger(ticker)
        try:
            await run_arb_session(ticker, debug)
        except KeyboardInterrupt:
            print("Bot stopped by user.")
        finally:
            await stop_logger()

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass