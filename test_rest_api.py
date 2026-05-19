#!/usr/bin/env python3
"""
TEST POLYMARKET REST API - Real market data
Fetches live BTC market data and tests strategies
"""
import asyncio
import aiohttp
import json
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(message)s')
logger = logging.getLogger('RESTTest')


class PolymarketRESTTester:
    """Test with real Polymarket REST API"""
    
    def __init__(self):
        self.gamma_url = "https://gamma-api.polymarket.com"
        self.clob_url = "https://clob.polymarket.com"
        self.recorded_ticks = []
        
    async def run_test(self):
        """Run complete test"""
        logger.info("="*70)
        logger.info("TESTING POLYMARKET REST API - REAL DATA")
        logger.info("="*70)
        
        async with aiohttp.ClientSession() as session:
            # Step 1: Get markets
            await self._get_markets(session)
            
            # Step 2: Get prices
            await self._get_prices(session)
            
            # Step 3: Test strategies
            await self._test_strategies()
            
            # Step 4: Save results
            await self._save_results()
        
        logger.info("\n" + "="*70)
        logger.info("TEST COMPLETE")
        logger.info("="*70)
    
    async def _get_markets(self, session):
        """Get active markets"""
        logger.info("\n[1/4] Fetching active markets...")
        
        try:
            # GraphQL query for markets
            query = {
                "query": """
                {
                    markets(
                        where: {active: true, closed: false}
                        orderBy: volume
                        orderDirection: desc
                        first: 10
                    ) {
                        id
                        question
                        slug
                        conditionId
                        volume
                        outcomes
                    }
                }
                """
            }
            
            async with session.post(
                f"{self.gamma_url}/query",
                json=query
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    markets = data.get('data', {}).get('markets', [])
                    
                    logger.info(f"[OK] Found {len(markets)} active markets")
                    
                    # Show BTC-related markets
                    btc_markets = [m for m in markets if 'BTC' in m.get('question', '') or 'Bitcoin' in m.get('question', '')]
                    logger.info(f"[OK] Found {len(btc_markets)} BTC markets")
                    
                    for market in btc_markets[:3]:
                        logger.info(f"\n  Market: {market.get('question', 'N/A')[:60]}...")
                        logger.info(f"  Volume: ${float(market.get('volume', 0)):,.0f}")
                        
                else:
                    logger.error(f"Failed to fetch markets: {resp.status}")
                    
        except Exception as e:
            logger.error(f"Error: {e}")
    
    async def _get_prices(self, session):
        """Get current prices"""
        logger.info("\n[2/4] Fetching current prices...")
        
        # Try to get mid-market prices
        try:
            # Get CLOB markets
            async with session.get(
                f"{self.clob_url}/markets",
                params={"active": "true", "limit": "5"}
            ) as resp:
                if resp.status == 200:
                    markets = await resp.json()
                    logger.info(f"[OK] Fetched {len(markets)} markets from CLOB")
                    
                    for market in markets[:3]:
                        condition_id = market.get('condition_id')
                        if condition_id:
                            await self._get_market_orderbook(session, condition_id)
                            
        except Exception as e:
            logger.error(f"Price fetch error: {e}")
    
    async def _get_market_orderbook(self, session, condition_id):
        """Get orderbook for specific market"""
        try:
            async with session.get(
                f"{self.clob_url}/markets/{condition_id}"
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    
                    # Extract prices
                    if 'bids' in data and len(data['bids']) > 0:
                        best_bid = float(data['bids'][0]['price'])
                        best_ask = float(data['asks'][0]['price']) if 'asks' in data and len(data['asks']) > 0 else best_bid + 0.02
                        mid = (best_bid + best_ask) / 2
                        spread = best_ask - best_bid
                        
                        logger.info(f"\n  Market: {condition_id[:15]}...")
                        logger.info(f"    Bid: ${best_bid:.3f} | Ask: ${best_ask:.3f}")
                        logger.info(f"    Mid: ${mid:.3f} | Spread: {spread:.3f}")
                        
                        # Record tick
                        self.recorded_ticks.append({
                            'timestamp': datetime.now().isoformat(),
                            'market_id': condition_id,
                            'bid': best_bid,
                            'ask': best_ask,
                            'mid': mid,
                            'spread': spread
                        })
                        
        except Exception as e:
            logger.error(f"Orderbook error: {e}")
    
    async def _test_strategies(self):
        """Test strategies on recorded data"""
        logger.info("\n[3/4] Testing strategies on live data...")
        
        if not self.recorded_ticks:
            logger.warning("No ticks recorded, using simulated data")
            # Use demo data
            self.recorded_ticks = [
                {'timestamp': datetime.now().isoformat(), 'market_id': 'BTC-5M-TEST', 'mid': 0.52, 'spread': 0.02},
                {'timestamp': datetime.now().isoformat(), 'market_id': 'BTC-5M-TEST', 'mid': 0.48, 'spread': 0.02},
            ]
        
        # Import and test strategies
        try:
            from ENHANCED_ULTIMATE_BOT import AllStrategies
            
            strategies = AllStrategies()
            hour = datetime.now().hour
            
            logger.info(f"\nTesting at hour {hour:02d} UTC...")
            
            for tick in self.recorded_ticks[:3]:
                price = tick.get('mid', 0.5)
                
                market = {
                    'market_id': tick.get('market_id', 'unknown'),
                    'yes_price': price,
                    'no_price': 1 - price,
                    'current_price': price,
                    'recent_high': price * 1.1,
                    'recent_low': price * 0.9,
                }
                
                context = {
                    'recent_prices': [0.50, price, price * 0.99, price * 1.01, price],
                    'btc_move': 0.003,
                    'outcome_history': ['UP', 'DOWN', 'UP'],
                    'oracle_data': {}
                }
                
                signals = strategies.analyze_all(market, context)
                
                if signals:
                    best = signals[0]
                    logger.info(f"\n  Signal from {best.strategy}:")
                    logger.info(f"    Action: {best.signal.value}")
                    logger.info(f"    Price: ${best.price:.3f}")
                    logger.info(f"    Confidence: {best.confidence:.1%}")
                    logger.info(f"    Size: {best.size*100:.0f}%")
                else:
                    logger.info(f"  Price ${price:.3f}: No signal (confidence too low)")
                    
        except Exception as e:
            logger.error(f"Strategy test error: {e}")
            import traceback
            traceback.print_exc()
    
    async def _save_results(self):
        """Save recorded data"""
        logger.info("\n[4/4] Saving results...")
        
        import os
        os.makedirs('ticks', exist_ok=True)
        
        filename = f"ticks/rest_live_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(filename, 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'tick_count': len(self.recorded_ticks),
                'ticks': self.recorded_ticks
            }, f, indent=2)
        
        logger.info(f"[OK] Saved {len(self.recorded_ticks)} ticks to {filename}")


async def main():
    tester = PolymarketRESTTester()
    await tester.run_test()


if __name__ == "__main__":
    asyncio.run(main())
