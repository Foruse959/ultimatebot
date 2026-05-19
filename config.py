"""Unified safe config for Ultimatebot."""
from dataclasses import dataclass, field
from typing import Dict, List
import os


def _bool(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    return default if v is None else v.lower() in {"1", "true", "yes", "on"}


@dataclass
class RiskConfig:
    starting_balance: float = float(os.getenv("STARTING_BALANCE", "100"))
    daily_max_loss_pct: float = float(os.getenv("DAILY_MAX_LOSS_PCT", "0.05"))
    monthly_max_loss_pct: float = float(os.getenv("MONTHLY_MAX_LOSS_PCT", "0.15"))
    max_drawdown_pct: float = float(os.getenv("MAX_DRAWDOWN_PCT", "0.25"))
    total_max_loss_pct: float = float(os.getenv("TOTAL_MAX_LOSS_PCT", "0.40"))
    base_position_pct: float = float(os.getenv("BASE_POSITION_PCT", "0.02"))
    max_position_pct: float = float(os.getenv("MAX_POSITION_PCT", "0.05"))
    min_trade_size: float = float(os.getenv("MIN_TRADE_SIZE", "1.50"))
    take_profit_pct: float = float(os.getenv("TAKE_PROFIT_PCT", "0.30"))
    stop_loss_pct: float = float(os.getenv("STOP_LOSS_PCT", "0.15"))
    trailing_stop_pct: float = float(os.getenv("TRAILING_STOP_PCT", "0.10"))
    consecutive_loss_halt: int = int(os.getenv("CONSECUTIVE_LOSS_HALT", "8"))
    kelly_fraction: float = float(os.getenv("KELLY_FRACTION", "0.25"))


@dataclass
class WalletConfig:
    private_key: str = os.getenv("POLY_PRIVATE_KEY", "")
    signature_type: int = int(os.getenv("POLY_SIGNATURE_TYPE", "2"))
    proxy_wallet: str = os.getenv("POLY_PROXY_WALLET", "")
    funder_address: str = os.getenv("POLY_FUNDER_ADDRESS", "")
    builder_api_key: str = os.getenv("POLY_BUILDER_API_KEY", "")
    builder_secret: str = os.getenv("POLY_BUILDER_SECRET", "")
    builder_passphrase: str = os.getenv("POLY_BUILDER_PASSPHRASE", "")
    builder_code: str = os.getenv("POLY_BUILDER_CODE", "")


@dataclass
class MarketConfig:
    coins: List[str] = field(default_factory=lambda: [c.strip().upper() for c in os.getenv("ENABLED_COINS", "BTC,ETH,SOL,XRP").split(",") if c.strip()])
    timeframes: List[int] = field(default_factory=lambda: [int(t) for t in os.getenv("ENABLED_TIMEFRAMES", "5,15,30").split(",") if t.strip()])
    min_liquidity: float = float(os.getenv("MIN_LIQUIDITY", "1000"))
    min_volume_24h: float = float(os.getenv("MIN_VOLUME_24H", "500"))
    max_spread_bps: float = float(os.getenv("MAX_SPREAD_BPS", "500"))
    spread_multipliers: Dict[str, float] = field(default_factory=lambda: {
        "finance": 1.0, "politics": 1.25, "crypto": 1.5, "sports": 1.75,
        "entertainment": 2.0, "culture": 2.0, "other": 1.5,
    })


@dataclass
class RuntimeConfig:
    mode: str = os.getenv("TRADING_MODE", "paper")
    maker_first: bool = _bool("MAKER_FIRST", True)
    require_live_confirmation: bool = _bool("REQUIRE_LIVE_CONFIRMATION", True)
    telegram_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")
    tick_recorder_enabled: bool = _bool("TICK_RECORDER_ENABLED", True)
    ml_enabled: bool = _bool("ML_ENABLED", True)
    clob_url: str = os.getenv("CLOB_RELAY_URL", "https://clob.polymarket.com")
    gamma_url: str = "https://gamma-api.polymarket.com"
    binance_rest: str = "https://api.binance.com/api/v3"
    binance_ws: str = "wss://stream.binance.com:9443/ws"
    polymarket_ws: str = "wss://ws-subscriptions-clob.polymarket.com/ws/market"


@dataclass
class Config:
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    wallet: WalletConfig = field(default_factory=WalletConfig)
    market: MarketConfig = field(default_factory=MarketConfig)

    def is_live(self) -> bool:
        return self.runtime.mode.lower() == "live"


CONFIG = Config()
