#!/usr/bin/env python3
"""
LIVE POLYMARKET TEST - Real WebSocket Data
Connects to real Polymarket API, records ticks, tests all strategies
"""
import asyncio
import json
import websockets
import aiohttp
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(message)s')
logger = logging.getLogger('LiveTest')


class PolymarketWebSocket:
    """Real Polymarket WebSocket connection"""
    
    def __init__(self):
        self.ws_url = "wss://clob.polymarket.com/ws/market"
        self.rest_url = "https://gamma-api.polymarket.com"
        self.tick_recorder = []
        self.running = False
        
    async def get_active_markets(self):
        """Get currently active BTC markets from Gamma API"""
        async with aiohttp.ClientSession() as session:
            # Query for active BTC markets
            query = """
            {
                markets(
                    where: {
                        active: true,
                        closed: false,
                        question_: {question_contains_nocase: "BTC"}
                    }
                    orderBy: createdAt
                    orderDirection: desc
                    first: 5
                ) {
                    id
                    question
                    conditionId
                    createdAt
                    outcomes
                }
            }
            """
            
            try:
                async with session.post(
                    f"{self.rest_url}/query",
                    json={"query": query}
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        markets = data.get('data', {}).get('markets', [])
                        logger.info(f"Found {len(markets)} active BTC markets")
                        return markets
            except Exception as e:
                logger.error(f"Error fetching markets: {e}")
                
        return []
    
    async def connect(self):
        """Connect to Polymarket WebSocket"""
        logger.info("="*70)
        logger.info("CONNECTING TO REAL POLYMARKET WEBSOCKET")
        logger.info("="*70)
        
        self.running = True
        
        try:
            async with websockets.connect(self.ws_url) as ws:
                logger.info("[OK] Connected to Polymarket WebSocket")
                
                # Subscribe to market updates
                # Get active markets first
                markets = await self.get_active_markets()
                
                if not markets:
                    logger.warning("No active markets found, subscribing to all")
                    # Subscribe to all market updates
                    subscribe_msg = {
                        "type": "subscribe",
                        "channel": "market_updates"
                    }
                else:
                    # Subscribe to specific markets
                    market_ids = [m['conditionId'] for m in markets if m.get('conditionId')]
                    subscribe_msg = {
                        "type": "subscribe",
                        "markets": market_ids
                    }
                
                await ws.send(json.dumps(subscribe_msg))
                logger.info(f"[OK] Subscribed to markets")
                
                # Record start time
                start_time = datetime.now()
                tick_count = 0
                
                logger.info("\n" + "="*70)
                logger.info("RECORDING LIVE TICKS - PRESS CTRL+C TO STOP")
                logger.info("="*70)
                
                while self.running:
                    try:
                        message = await asyncio.wait_for(ws.recv(), timeout=30.0)
                        data = json.loads(message)
                        
                        # Process tick
                        tick = self._process_message(data)
                        if tick:
                            self.tick_recorder.append(tick)
                            tick_count += 1
                            
                            # Log every 10 ticks
                            if tick_count % 10 == 0:
                                elapsed = (datetime.now() - start_time).seconds
                                logger.info(f"Ticks recorded: {tick_count} | Elapsed: {elapsed}s")
                        
                        # Test strategies on this tick
                        await self._test_strategies(tick)
                        
                    except asyncio.TimeoutError:
                        logger.warning("WebSocket timeout, reconnecting...")
                        break
                    except Exception as e:
                        logger.error(f"Error processing message: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        
        finally:
            # Save recorded ticks
            await self._save_ticks()
            logger.info("\n[OK] Connection closed, ticks saved")
    
    def _process_message(self, data: dict) -> dict:
        """Process WebSocket message into tick format"""
        try:
            # Extract relevant data
            event_type = data.get('event_type', 'unknown')
            
            if event_type == 'book' or 'price' in data:
                tick = {
                    'timestamp': datetime.now().isoformat(),
                    'market_id': data.get('market', 'unknown'),
                    'price': float(data.get('price', 0.5)),
                    'side': data.get('side', 'unknown'),
                    'size': float(data.get('size', 0)),
                    'event_type': event_type,
                    'raw_data': data
                }
                return tick
                
        except Exception as e:
            logger.error(f"Error processing tick: {e}")
        
        return None
    
    async def _test_strategies(self, tick: dict):
        """Test all strategies on live tick"""
        if not tick:
            return
        
        # Import strategies
        from ENHANCED_ULTIMATE_BOT import AllStrategies
        
        strategies = AllStrategies()
        
        # Create market context from tick
        price = tick.get('price', 0.5)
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
        
        # Get signals
        signals = strategies.analyze_all(market, context)
        
        if signals and signals[0].confidence >= 0.55:
            best = signals[0]
            logger.info(f"[SIGNAL] {best.strategy}: {best.signal.value} "
                      f"@ {best.price:.3f} (conf: {best.confidence:.1%})")
    
    async def _save_ticks(self):
        """Save recorded ticks to file"""
        if not self.tick_recorder:
            return
        
        import os
        os.makedirs('ticks', exist_ok=True)
        
        filename = f"ticks/live_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
        
        with open(filename, 'w') as f:
            for tick in self.tick_recorder:
                f.write(json.dumps(tick) + '\n')
        
        logger.info(f"[OK] Saved {len(self.tick_recorder)} ticks to {filename}")
    
    def stop(self):
        """Stop recording"""
        self.running = False


class SimplePolymarketREST:
    """Fallback to REST API if WebSocket fails"""
    
    def __init__(self):
        self.base_url = "https://gamma-api.polymarket.com"
        self.clob_url = "https://clob.polymarket.com"
        
    async def get_market_prices(self):
        """Get current market prices via REST"""
        async with aiohttp.ClientSession() as session:
            try:
                # Get markets
                async with session.get(
                    f"{self.base_url}/markets",
                    params={"active": "true", "closed": "false", "limit": "10"}
                ) as resp:
                    if resp.status == 200:
                        markets = await resp.json()
                        
                        logger.info(f"\nFound {len(markets)} active markets via REST")
                        
                        for market in markets:
                            question = market.get('question', 'N/A')
                            if 'BTC' in question or 'Bitcoin' in question:
                                logger.info(f"\n[BTC Market] {question[:50]}...")
                                logger.info(f"  ID: {market.get('conditionId', 'N/A')[:20]}...")
                                logger.info(f"  Created: {market.get('createdAt', 'N/A')}")
                                
                                # Get orderbook
                                await self._get_orderbook(
                                    session, 
                                    market.get('conditionId')
                                )
                                
            except Exception as e:
                logger.error(f"REST API error: {e}")
    
    async def _get_orderbook(self, session, condition_id):
        """Get orderbook for market"""
        if not condition_id:
            return
        
        try:
            async with session.get(
                f"{self.clob_url}/markets/{condition_id}"
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    logger.info(f"  Orderbook: Available")
                    
                    # Extract best prices
                    if 'bids' in data and 'asks' in data:
                        best_bid = data['bids'][0]['price'] if data['bids'] else 0
                        best_ask = data['asks'][0]['price'] if data['asks'] else 1
                        mid = (best_bid + best_ask) / 2
                        
                        logger.info(f"  Best Bid: ${best_bid:.3f}")
                        logger.info(f"  Best Ask: ${best_ask:.3f}")
                        logger.info(f"  Mid Price: ${mid:.3f}")
                        
        except Exception as e:
            logger.error(f"Orderbook error: {e}")


async def main():
    """Main test function"""
    
    print("="*70)
    print("LIVE POLYMARKET TEST")
    print("="*70)
    print("\nThis will connect to REAL Polymarket API")
    print("and record live market data.\n")
    
    # Try WebSocket first
    ws = PolymarketWebSocket()
    
    try:
        await ws.connect()
    except KeyboardInterrupt:
        logger.info("\n[STOP] Interrupted by user")
        ws.stop()
    except Exception as e:
        logger.error(f"WebSocket failed: {e}")
        logger.info("\nFalling back to REST API...")
        
        # Fallback to REST
        rest = SimplePolymarketREST()
        await rest.get_market_prices()
    
    logger.info("\n" + "="*70)
    logger.info("TEST COMPLETE")
    logger.info("="*70)


if __name__ == "__main__":
    asyncio.run(main())
