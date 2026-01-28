from freqtrade.strategy import IStrategy, IntParameter, DecimalParameter
from pandas import DataFrame
import talib.abstract as talib
from datetime import time
import pandas as pd
import logging
from freqtrade.persistence import Trade

logger = logging.getLogger(__name__)


class DhanushyaBuySell5m(IStrategy):

    INTERFACE_VERSION = 3
    
    # Enable both Long and Short
    can_short = True

    timeframe = "1m"
    startup_candle_count = 250
    max_open_trades = 2

    # ======================
    # HARD COOLDOWN
    # ======================
    protections = [
        {
            "method": "CooldownPeriod",
            "stop_duration_candles": 2 # 1 hour cooldown
        }
    ]

    # Add this inside your class
    plot_config = {
        'main_plot': {
            'ema_9': {'color': 'blue'},
            'ema_200': {'color': 'red'},
        },
        'subplots': {
            "Sumit Indicators": {
                'sumit_rsi': {'color': 'cyan'},
                'signal_ma3': {'color': 'green'},
                'signal_ma11': {'color': 'red'},
                'rsi_1h_smooth': {'color': 'magenta'},
            },
            "Score": {
                'score': {'color': 'yellow'},
            },
        }
    }

    # ======================
    # RISK MANAGEMENT
    # ======================
    minimal_roi = {"0": 0.003}
    stoploss = -0.015

    trailing_stop = True
    trailing_stop_positive = 0.01
    trailing_stop_positive_offset = 0.015
    trailing_only_offset_is_reached = True

    # ======================
    # TIME-BASED TRADING
    # ======================
    enable_timebase_trading = False

    entry_time_ranges = [
        (time(10, 0), time(13, 0)),
    ]

    # ======================
    # PARAMETERS
    # ======================
    sumit_ma_buy_threshold = IntParameter(10, 12, default=11, space="buy")
    sumit_ma_sell_threshold = IntParameter(70, 90, default=75, space="sell")

    rsi_1h_period = IntParameter(50, 150, default=101, space="buy")
    rsi_1h_buy_threshold = IntParameter(10, 45, default=45, space="buy")
    rsi_1h_sell_threshold = IntParameter(70, 90, default=70, space="sell")

    # LONG ENTRY PARAMETERS
    min_score_long = IntParameter(-5, -3, default=-3, space="buy")
    
    # SHORT ENTRY PARAMETERS
    min_score_short = IntParameter(3, 5, default=3, space="sell")
    
    # COMMON PARAMETERS
    profit_exit_threshold = DecimalParameter(0.008, 0.02, default=0.005, space="sell", decimals=3) #take profit when goes to 0.5%
    volume_multiplier = DecimalParameter(1.3, 2.0, default=1.5, space="buy", decimals=1)

    # ======================
    # TIME FILTER
    # ======================
    def is_entry_time_allowed(self, current_time):
        if not self.enable_timebase_trading:
            return True

        now = current_time.time()
        for start, end in self.entry_time_ranges:
            if start <= now <= end:
                return True
        return False

    # ======================
    # HEIKIN ASHI
    # ======================
    @staticmethod
    def heikin_ashi(df: DataFrame) -> DataFrame:
        ha = df.copy()
        ha["ha_close"] = (df["open"] + df["high"] + df["low"] + df["close"]) / 4
        ha["ha_open"] = (df["open"] + df["close"]) / 2

        for i in range(1, len(ha)):
            ha.iloc[i, ha.columns.get_loc("ha_open")] = (
                ha.iloc[i - 1]["ha_open"] + ha.iloc[i - 1]["ha_close"]
            ) / 2

        return ha

    # ======================
    # SUMIT MA-RSI
    # ======================
    @staticmethod
    def sumit_ma_rsi(df: DataFrame) -> DataFrame:
        tp = (df["open"] + df["high"] + df["low"] + df["close"]) / 4
        sma3 = talib.SMA(tp, 3)
        sma201 = talib.SMA(tp, 201)
        momentum = sma3 - sma201

        rsi = talib.RSI(momentum, 7)

        out = DataFrame(index=df.index)
        out["sumit_rsi"] = rsi
        out["signal_ma3"] = talib.SMA(rsi, 3)
        out["signal_ma11"] = talib.SMA(rsi, 11)
        return out

    # ======================
    # INDICATORS
    # ======================
    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:

        dataframe["ema_9"] = talib.EMA(dataframe["close"], 9)
        dataframe["ema_200"] = talib.EMA(dataframe["close"], 200)

        dataframe["rsi_1h_smooth"] = talib.RSI(
            dataframe["close"], self.rsi_1h_period.value
        )

        dataframe["ema_9"] = dataframe["ema_9"].bfill()
        dataframe["ema_200"] = dataframe["ema_200"].bfill()
        dataframe["rsi_1h_smooth"] = dataframe["rsi_1h_smooth"].bfill()

        ha = self.heikin_ashi(dataframe)
        dataframe["ha_open"] = ha["ha_open"]
        dataframe["ha_close"] = ha["ha_close"]

        sumit = self.sumit_ma_rsi(dataframe)
        dataframe["sumit_rsi"] = sumit["sumit_rsi"]
        dataframe["signal_ma3"] = sumit["signal_ma3"]
        dataframe["signal_ma11"] = sumit["signal_ma11"]

        # ======================
        # COMMON INDICATORS
        # ======================
        # Volume confirmation
        dataframe["volume_avg"] = dataframe["volume"].rolling(20).mean()
        dataframe["volume_spike"] = dataframe["volume"] > (dataframe["volume_avg"] * self.volume_multiplier.value)

        # RSI momentum (for LONG)
        dataframe["rsi_rising"] = dataframe["sumit_rsi"] > dataframe["sumit_rsi"].shift(2)
        
        # RSI momentum (for SHORT)
        dataframe["rsi_falling"] = dataframe["sumit_rsi"] < dataframe["sumit_rsi"].shift(2)

        # ======================
        # SCORE CALCULATION
        # ======================
        dataframe["score"] = 0

        dataframe["score"] += (dataframe["signal_ma3"] > self.sumit_ma_sell_threshold.value).astype(int)
        dataframe["score"] += (dataframe["signal_ma11"] > self.sumit_ma_sell_threshold.value).astype(int)
        dataframe["score"] += (dataframe["sumit_rsi"] > self.sumit_ma_sell_threshold.value).astype(int)
        dataframe["score"] += (dataframe["rsi_1h_smooth"] > self.rsi_1h_sell_threshold.value).astype(int)

        dataframe["score"] -= (dataframe["signal_ma3"] < self.sumit_ma_buy_threshold.value).astype(int)
        dataframe["score"] -= (dataframe["signal_ma11"] < self.sumit_ma_buy_threshold.value).astype(int)
        dataframe["score"] -= (dataframe["sumit_rsi"] < self.sumit_ma_buy_threshold.value).astype(int)
        dataframe["score"] -= (dataframe["rsi_1h_smooth"] < self.rsi_1h_buy_threshold.value).astype(int)

        # ======================
        # REVERSAL CONFIRMATIONS
        # ======================
        # BULLISH REVERSAL (for LONG)
        dataframe["signal_reversal_buy"] = (
            (dataframe["signal_ma3"] > dataframe["signal_ma11"]) &
            (dataframe["signal_ma3"].shift(1) <= dataframe["signal_ma11"].shift(1))
        )

        # BEARISH REVERSAL (for SHORT)
        dataframe["signal_reversal_sell"] = (
            (dataframe["signal_ma3"] < dataframe["signal_ma11"]) &
            (dataframe["signal_ma3"].shift(1) >= dataframe["signal_ma11"].shift(1))
        )

        # ======================
        # PRICE CONFIRMATIONS
        # ======================
        dataframe["price_confirmation_buy"] = dataframe["close"] > dataframe["close"].shift(1)
        dataframe["price_confirmation_sell"] = dataframe["close"] < dataframe["close"].shift(1)

        return dataframe

    # ======================
    # ENTRY TRENDS
    # ======================
    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:

        dataframe["enter_long"] = 0
        dataframe["enter_short"] = 0

        for i, row in dataframe.iterrows():
            if not self.is_entry_time_allowed(row["date"]):
                continue

            # ==================
            # LONG ENTRY
            # ==================
            if (
                row["score"] <= self.min_score_long.value  # Oversold
                # and row["signal_reversal_buy"]  # Bullish cross
                and row["price_confirmation_buy"]  # Price rising
                # and row["close"] > row["ema_200"]  # Above 200 EMA
                # and row["ha_close"] > row["ha_open"]  # Green candle
                # and row["volume_spike"]  # Volume confirmation
                # and row["rsi_rising"]  # RSI momentum
                and row["ema_9"] > row["ema_200"]  # Trend alignment
            ):
                dataframe.at[i, "enter_long"] = 1

            # ==================
            # SHORT ENTRY
            # ==================
            if (
                row["score"] >= self.min_score_short.value  # Overbought
                and row["signal_reversal_sell"]  # Bearish cross
                and row["price_confirmation_sell"]  # Price falling
                and row["close"] < row["ema_200"]  # Below 200 EMA
                and row["ha_close"] < row["ha_open"]  # Red candle
                # and row["volume_spike"]  # Volume confirmation
                and row["rsi_falling"]  # RSI momentum
                and row["ema_9"] < row["ema_200"]  # Trend alignment
            ):
                dataframe.at[i, "enter_short"] = 1

        return dataframe

    # ======================
    # EXIT TRENDS
    # ======================
    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["exit_long"] = 0
        dataframe["exit_short"] = 0
        dataframe["exit_tag"] = ""
        return dataframe

    # ======================
    # SMART EXIT (BOTH LONG & SHORT)
    # ======================
    def custom_exit(self, pair, trade, current_time, current_rate, current_profit, **kwargs):

        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        last = df.iloc[-1]

        # ======================
        # LONG EXIT LOGIC
        # ======================
        if trade.is_short is False:  # LONG position
            
            # IMMEDIATE PROFIT PROTECTION
            if current_profit >= self.profit_exit_threshold.value:
                if last["ha_close"] < last["ha_open"]:
                    return "profit_protect_ha_red"
                if last["close"] < last["ema_9"]:
                    return "profit_protect_ema9"

       
            # FULL EXIT MODE
            if last["score"] >= 2:
                if last["close"] < last["ema_9"]:
                    return "close_below_ema9"
                if last["ha_close"] < last["ha_open"]:
                    return "ha_red"

            # DRAWDOWN PROTECTION
            if current_profit < -0.01:
                trade_duration = (current_time - trade.open_date_utc).total_seconds()
                if trade_duration > 3600:
                    return "underwater_timeout"

        # ======================
        # SHORT EXIT LOGIC
        # ======================
        else:  # SHORT position
            
            # IMMEDIATE PROFIT PROTECTION
            if current_profit >= self.profit_exit_threshold.value:
                if last["ha_close"] > last["ha_open"]:
                    return "profit_protect_ha_green"
                if last["close"] > last["ema_9"]:
                    return "profit_protect_ema9_cross"


            # FULL EXIT MODE
            if last["score"] <= -2:
                if last["close"] > last["ema_9"]:
                    return "close_above_ema9"
                if last["ha_close"] > last["ha_open"]:
                    return "ha_green"

            # DRAWDOWN PROTECTION
            if current_profit < -0.01:
                trade_duration = (current_time - trade.open_date_utc).total_seconds()
                if trade_duration > 3600:
                    return "underwater_timeout"

        return None

    # ======================
    # TRADE FILTER
    # ======================
    def confirm_trade_entry(self, pair, order_type, amount, rate, 
                            time_in_force, current_time, entry_tag, side, **kwargs):
        """
        Reject trade if recent losing streak on same pair
        """
        try:
            trades = Trade.get_trades_proxy(
                pair=pair, 
                is_open=False
            ).order_by(Trade.close_date.desc()).limit(3)
            
            recent_losses = sum(1 for t in trades if t.close_profit < 0)
            
            if recent_losses >= 2:
                logger.info(f"Trade entry rejected for {pair}: {recent_losses} recent losses")
                return False
            
        except Exception as e:
            logger.warning(f"Error in confirm_trade_entry: {e}")
            pass
        
        return True

    # ======================
    # DYNAMIC POSITION SIZING
    # ======================
    def custom_stake_amount(self, pair, current_time, current_rate, 
                            proposed_stake, min_stake, max_stake, 
                            leverage, entry_tag, side, **kwargs):
        """
        Adjust position size based on signal strength
        """
        try:
            df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
            last = df.iloc[-1]
            
            # For LONG positions (negative score)
            if side == "long":
                if last["score"] == -3:
                    return proposed_stake * 0.7  # 70% position
                elif last["score"] <= -4:
                    return proposed_stake  # Full position
            
            # For SHORT positions (positive score)
            else:
                if last["score"] == 3:
                    return proposed_stake * 0.7  # 70% position
                elif last["score"] >= 4:
                    return proposed_stake  # Full position
            
        except Exception as e:
            logger.warning(f"Error in custom_stake_amount: {e}")
            pass
        
        return proposed_stake