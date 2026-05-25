import asyncio
import json
import websockets

POLYMARKET_WS_URI = "wss://ws-subscriptions-clob.polymarket.com/ws/market"

async def polymarket_handler(asset_ids: list[str], on_book_update) -> None:
    async with websockets.connect(POLYMARKET_WS_URI) as websocket:
        subscribe_msg = {
            "type": "subscribe",
            "assets_ids": asset_ids,
            "channels": ["book"],
        }
        await websocket.send(json.dumps(subscribe_msg))
        print(f"Subscribed to assets: {asset_ids}")

        async def heartbeat():
            while True:
                try:
                    await asyncio.sleep(10)
                    await websocket.send("ping")
                except asyncio.CancelledError:
                    raise
                except Exception:
                    break

        hb_task = asyncio.create_task(heartbeat())

        try:
            while True:
                try:
                    message = await websocket.recv()

                    if message in ["PONG", "", None]:
                        continue

                    data = json.loads(message)

                    events = data if isinstance(data, list) else [data]

                    for event in events:
                        if event.get("event_type") == "book":
                            asset = event.get("asset_id")
                            asks  = event.get("asks", [])
                            bids  = event.get("bids", [])
                            await on_book_update(asset, bids, asks)

                except (websockets.exceptions.ConnectionClosed, asyncio.CancelledError):
                    raise
                except Exception as e:
                    print(f"WS Error: {e}")

        except asyncio.CancelledError:
            pass
        finally:
            hb_task.cancel()
            try:
                await hb_task
            except (asyncio.CancelledError, Exception):
                pass