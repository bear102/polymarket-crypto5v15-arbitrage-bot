import requests
import pytz
from datetime import datetime, timezone
import json

class PolymarketMarket:
    def __init__(self, slug_url):
        self.url = slug_url
        self.central_tz = pytz.timezone("America/Chicago")
        self.data = None
        self.market_info = None
        self.tokens = {}
        
        self.unix_timestamp = int(self.url.split('-')[-1])
        self.time_frame = self.url.split('-')[-2]
        self.ticker = self.url.split('-')[-4].split("/")[-1]
        
        self._fetch_market_data()
        self._get_price_to_beat()

    def _fetch_market_data(self):
        """Fetches market event data and token IDs."""
        response = requests.get(self.url)
        self.data = response.json()
        
        if 'markets' in self.data and len(self.data['markets']) > 0:
            self.market_info = self.data['markets'][0]
            raw_tokens = self.market_info.get("clobTokenIds", [])
            self.tokens = json.loads(raw_tokens) if isinstance(raw_tokens, str) else raw_tokens
        else:
            raise ValueError("Market data not found for this slug.")

    def get_formatted_times(self):
        dt_utc_start = datetime.fromtimestamp(self.unix_timestamp, tz=timezone.utc)
        start_utc = dt_utc_start.strftime("%Y-%m-%dT%H:%M:%SZ")
        start_central = dt_utc_start.astimezone(self.central_tz).strftime("%b %d, %Y %I:%M %p %Z")
        
        dt_utc_end = datetime.fromisoformat(self.market_info['endDate'].replace('Z', '+00:00'))
        end_central = dt_utc_end.astimezone(self.central_tz).strftime("%b %d, %Y %I:%M %p %Z")
        
        return {
            "start_utc": start_utc,
            "start_central": start_central,
            "end_utc": self.market_info['endDate'],
            "end_central": end_central
        }

    def _get_price_to_beat(self):
        """Fetches the target price from the price-to-beat API."""
        variant_map = {'5m': 'fiveminute', '15m': 'fifteen'}
        variant = variant_map.get(self.time_frame)
        
        times = self.get_formatted_times()
        
        params = {
            "symbol": self.ticker,
            "eventStartTime": times["start_utc"],
            "variant": variant,
        }
        
        res = requests.get("https://polymarket.com/api/crypto/crypto-price", params=params)
        self.price_to_beat = res.json()
        return self.price_to_beat

    def status(self):
        times = self.get_formatted_times()
        print(f"--- Market: {self.ticker} ({self.time_frame}) ---")
        print(f"Tokens: {self.tokens}")
        print(f"Start:  {times['start_central']}")
        print(f"End:    {times['end_central']}")
        print(f"Open:   Deploying: {self.data.get('deploying')} | Accepting Orders: {self.market_info.get('acceptingOrders')}")
        print(f"Target: {self.price_to_beat}")

