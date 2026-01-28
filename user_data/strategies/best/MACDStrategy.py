
# --- Do not remove these libs ---
from freqtrade.strategy import IStrategy
from freqtrade.strategy import CategoricalParameter, DecimalParameter, IntParameter
from pandas import DataFrame
# --------------------------------

import talib.abstract as ta


class MACDStrategy(IStrategy):
    """
    author@: Gert Wohlgemuth

    idea:

        uptrend definition:
            MACD above MACD signal
            and CCI < -50

        downtrend definition:
            MACD below MACD signal
            and CCI > 100

    freqtrade hyperopt --strategy MACDStrategy --hyperopt-loss <someLossFunction> --spaces buy sell

    The idea is to optimize only the CCI value.
    - Buy side: CCI between -700 and 0
    - Sell side: CCI between 0 and 700

    """
    INTERFACE_VERSION: int = 3

    # Minimal ROI designed for the strategy.
    # This attribute will be overridden if the config file contains "minimal_roi"
    minimal_roi = {
        "60":  0.01,
        "30":  0.03,
        "20":  0.04,
        "0":  0.05
    }

    # Optimal stoploss designed for the strategy
    # This attribute will be overridden if the config file contains "stoploss"
    stoploss = -0.3

    # Optimal timeframe for the strategy
    timeframe = '5m'

    buy_cci = IntParameter(low=-700, high=0, default=-50, space='buy', optimize=True)
    sell_cci = IntParameter(low=0, high=700, default=100, space='sell', optimize=True)

    # Buy hyperspace params:
    buy_params = {
        "buy_cci": -48,
    }

    # Sell hyperspace params:
    sell_params = {
        "sell_cci": 687,
    }

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:

        macd = ta.MACD(dataframe)
        dataframe['macd'] = macd['macd']
        dataframe['macdsignal'] = macd['macdsignal']
        dataframe['macdhist'] = macd['macdhist']
        dataframe['cci'] = ta.CCI(dataframe)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Based on TA indicators, populates the buy signal for the given dataframe
        :param dataframe: DataFrame
        :return: DataFrame with buy column
        """
        dataframe.loc[
            (
                (dataframe['macd'] > dataframe['macdsignal']) &
                (dataframe['cci'] <= self.buy_cci.value) &
                (dataframe['volume'] > 0)  # Make sure Volume is not 0
            ),
            'enter_long'] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Based on TA indicators, populates the sell signal for the given dataframe
        :param dataframe: DataFrame
        :return: DataFrame with buy column
        """
        dataframe.loc[
            (
                (dataframe['macd'] < dataframe['macdsignal']) &
                (dataframe['cci'] >= self.sell_cci.value) &
                (dataframe['volume'] > 0)  # Make sure Volume is not 0
            ),
            'exit_long'] = 1

        return dataframe



from freqtrade.strategy import IStrategy
from freqtrade.strategy import CategoricalParameter, DecimalParameter, IntParameter
from pandas import DataFrame
# --------------------------------

import talib.abstract as ta


class MACDStrategy_1(IStrategy):
    
    INTERFACE_VERSION: int = 3

    minimal_roi = {
    "0": 0.02,     # Take 1.5% profit immediately if available
    "30": 0.03,     # If 30 mins pass, wait for 3%
    "60": 0.04,     # If 1 hour passes, wait for 5%
    "120": 0.05     # If 2 hours pass, wait for 7%
}

    stoploss = -0.02  # Default, overridden by dynamic stop-loss
    trailing_stop = True
    trailing_stop_positive = 0.01  # 1% trailing stop
    trailing_stop_positive_offset = 0.01  # Start trailing at 2% profit

    # Optimal timeframe for the strategy
   # timeframe = '5m'

    buy_cci = IntParameter(low=-700, high=0, default=-50, space='buy', optimize=True)
    sell_cci = IntParameter(low=0, high=700, default=100, space='sell', optimize=True)

    # Buy hyperspace params:
    buy_params = {
        "buy_cci": -94,
    }

    # Sell hyperspace params:
    sell_params = {
        "sell_cci": 691,
    }

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:

        macd = ta.MACD(dataframe)
        dataframe['macd'] = macd['macd']
        dataframe['macdsignal'] = macd['macdsignal']
        dataframe['macdhist'] = macd['macdhist']
        dataframe['cci'] = ta.CCI(dataframe)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Based on TA indicators, populates the buy signal for the given dataframe
        :param dataframe: DataFrame
        :return: DataFrame with buy column
        """
        dataframe.loc[
            (
                (dataframe['macd'] > dataframe['macdsignal']) &
                (dataframe['cci'] <= self.buy_cci.value) &
                (dataframe['volume'] > 0)  # Make sure Volume is not 0
            ),
            'enter_long'] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Based on TA indicators, populates the sell signal for the given dataframe
        :param dataframe: DataFrame
        :return: DataFrame with buy column
        """
        dataframe.loc[
            (
                (dataframe['macd'] < dataframe['macdsignal']) &
                (dataframe['cci'] >= self.sell_cci.value) &
                (dataframe['volume'] > 0)  # Make sure Volume is not 0
            ),
            'exit_long'] = 1

        return dataframe


#####################################################

from freqtrade.strategy import IStrategy
from freqtrade.strategy import CategoricalParameter, DecimalParameter, IntParameter
import pandas as pd
import talib.abstract as ta
from pandas_ta import ema, adx, bbands

class MACD_enhanced(IStrategy):
    INTERFACE_VERSION: int = 3

    # Strategy parameters
   # timeframe = '15m'  # Changed to 15m for less noise
    minimal_roi = {
        "120" : 0.07,
        "90" : 0.06,
        "60": 0.05,
        "30": 0.04,
        "20": 0.03,
        "0": 0.02
    }
    stoploss = -0.015  # Default, overridden by dynamic stop-loss
    trailing_stop = True
    trailing_stop_positive = 0.01  # 1% trailing stop
    trailing_stop_positive_offset = 0.02  # Start trailing at 2% profit

    # Hyperopt parameters
    buy_cci = IntParameter(low=-700, high=0, default=-50, space='buy', optimize=True)
    sell_cci = IntParameter(low=0, high=700, default=100, space='sell', optimize=True)
    atr_period = IntParameter(low=10, high=20, default=14, space='buy', optimize=True)
    adx_threshold = IntParameter(low=20, high=40, default=25, space='buy', optimize=True)

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # MACD
        macd = ta.MACD(dataframe, fastperiod=12, slowperiod=26, signalperiod=9)
        dataframe['macd'] = macd['macd']
        dataframe['macdsignal'] = macd['macdsignal']
        dataframe['macdhist'] = macd['macdhist']

        # CCI
        dataframe['cci'] = ta.CCI(dataframe, timeperiod=14)

        # EMA 50 for trend confirmation
        dataframe['ema50'] = ema(dataframe['close'], length=50)

        # ADX for trend strength
        adx_data = adx(dataframe['high'], dataframe['low'], dataframe['close'], length=14)
        dataframe['adx'] = adx_data['ADX_14']

        # Bollinger Bands for volatility
        bb = bbands(dataframe['close'], length=20, std=2)
        dataframe['bb_lower'] = bb['BBL_20_2.0']
        dataframe['bb_upper'] = bb['BBU_20_2.0']

        # RSI for exit confirmation
        dataframe['rsi'] = ta.RSI(dataframe, timeperiod=14)

        # ATR for dynamic stop-loss
        dataframe['atr'] = ta.ATR(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=self.atr_period.value)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe['macd'] > dataframe['macdsignal']) &  # Bullish MACD
                (dataframe['cci'] <= self.buy_cci.value) &  # Oversold CCI
                (dataframe['close'] > dataframe['ema50']) &  # Price above EMA 50
                (dataframe['adx'] > self.adx_threshold.value) &  # Strong trend
                (dataframe['close'] <= dataframe['bb_lower']) &  # Near lower Bollinger Band
                (dataframe['volume'] > 0)  # Non-zero volume
            ),
            'enter_long'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (
                    (dataframe['macd'] < dataframe['macdsignal']) &  # Bearish MACD
                    (dataframe['cci'] >= self.sell_cci.value)  # Overbought CCI
                ) |
                (dataframe['rsi'] > 70) |  # Overbought RSI
                (dataframe['macdhist'] < 0) & (dataframe['macdhist'].shift(1) > 0)  # Weakening MACD histogram
            ) &
            (dataframe['volume'] > 0),  # Non-zero volume
            'exit_long'] = 1
        return dataframe

    def custom_stoploss(self, pair: str, trade: 'Trade', current_time, current_rate: float,
                        current_profit: float, **kwargs) -> float:
        # Fetch the latest dataframe
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        last_row = dataframe.iloc[-1]

        # Dynamic stop-loss based on ATR and CCI
        atr_multiplier = 2 if last_row['cci'] < -200 else 3  # Tighter stop for strongly oversold CCI
        stoploss = - (last_row['atr'] * atr_multiplier / current_rate)
        return max(stoploss, -0.1)  # Cap at -10% to avoid extreme losses

    def leverage(self, pair: str, current_time, current_rate: float, proposed_leverage: float,
                 max_leverage: float, side: str, **kwargs) -> float:
        return min(3.0, max_leverage)  # Limit leverage to 3x for safety
    

##################################################################################
from freqtrade.strategy import IStrategy
from freqtrade.strategy import CategoricalParameter, DecimalParameter, IntParameter
import pandas as pd
import talib.abstract as ta
from pandas_ta import ema, bbands
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MACD_Enhanced1(IStrategy):
    INTERFACE_VERSION: int = 3

    # Strategy parameters
   # timeframe = '5m'  # Changed to 15m for less noise
    minimal_roi = {
        "60": 0.05,
        "30": 0.04,
        "20": 0.03,
        "0": 0.02
    }
    stoploss = -0.015  # Default, overridden by dynamic stop-loss
    trailing_stop = True
    trailing_stop_positive = 0.01  # 1% trailing stop
    trailing_stop_positive_offset = 0.02  # Start trailing at 2% profit

    # Hyperopt parameters
    buy_cci = IntParameter(low=-200, high=0, default=-100, space='buy', optimize=True)
    sell_cci = IntParameter(low=100, high=300, default=150, space='sell', optimize=True)
    atr_period = IntParameter(low=10, high=20, default=14, space='buy', optimize=True)
    ema_period = IntParameter(low=50, high=200, default=50, space='buy', optimize=True)
    macd_fast = IntParameter(low=8, high=16, default=12, space='buy', optimize=True)
    macd_slow = IntParameter(low=20, high=36, default=26, space='buy', optimize=True)
    macd_signal = IntParameter(low=7, high=12, default=9, space='buy', optimize=True)

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # MACD with hyperoptable parameters
        macd = ta.MACD(dataframe, fastperiod=self.macd_fast.value, slowperiod=self.macd_slow.value, signalperiod=self.macd_signal.value)
        dataframe['macd'] = macd['macd']
        dataframe['macdsignal'] = macd['macdsignal']
        dataframe['macdhist'] = macd['macdhist']

        # CCI
        dataframe['cci'] = ta.CCI(dataframe, timeperiod=14)

        # EMA for trend confirmation
        dataframe['ema'] = ema(dataframe['close'], length=self.ema_period.value)

        # EMA 6/19 for alternative exit (inspired by your previous strategy)
        dataframe['ema6'] = ema(dataframe['close'], length=6)
        dataframe['ema19'] = ema(dataframe['close'], length=19)

        # Bollinger Bands for volatility
        bb = bbands(dataframe['close'], length=20, std=2)
        dataframe['bb_lower'] = bb['BBL_20_2.0']
        dataframe['bb_upper'] = bb['BBU_20_2.0']

        # RSI for exit confirmation
        dataframe['rsi'] = ta.RSI(dataframe, timeperiod=14)

        # ATR for dynamic stop-loss
        dataframe['atr'] = ta.ATR(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=self.atr_period.value)

        # Volume spike (relative to 20-period SMA)
        dataframe['volume_sma'] = dataframe['volume'].rolling(window=20).mean()
        dataframe['volume_spike'] = dataframe['volume'] > (dataframe['volume_sma'] * 1.5)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        conditions = [
            (dataframe['macd'] > dataframe['macdsignal']),  # Bullish MACD
            (dataframe['cci'] <= self.buy_cci.value),  # Oversold CCI
            (dataframe['close'] > dataframe['ema']),  # Price above EMA
            (dataframe['close'] <= dataframe['bb_lower']),  # Near lower Bollinger Band
            (dataframe['volume_spike']),  # Volume spike
            (dataframe['volume'] > 0)  # Non-zero volume
        ]

        # Log why conditions fail
        for i, cond in enumerate(conditions):
            if not cond.all():
                logger.info(f"Entry condition {i} failed for {metadata['pair']}")

        dataframe.loc[pd.concat(conditions, axis=1).all(axis=1), 'enter_long'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        conditions = [
            (
                (dataframe['macd'] < dataframe['macdsignal']) &  # Bearish MACD
                (dataframe['cci'] >= self.sell_cci.value)  # Overbought CCI
            ) |
            (dataframe['rsi'] > 70) |  # Overbought RSI
            (dataframe['macdhist'] < 0) & (dataframe['macdhist'].shift(1) > 0) |  # Weakening MACD histogram
            ((dataframe['ema6'] < dataframe['ema19']) & (dataframe['ema19'].shift(1) <= dataframe['ema6'].shift(1))),  # EMA 6/19 crossover
            (dataframe['volume'] > 0)  # Non-zero volume
        ]

        dataframe.loc[pd.concat(conditions[:-1], axis=1).any(axis=1) & conditions[-1], 'exit_long'] = 1
        return dataframe

    def custom_stoploss(self, pair: str, trade: 'Trade', current_time, current_rate: float,
                        current_profit: float, **kwargs) -> float:
        # Fetch the latest dataframe
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        last_row = dataframe.iloc[-1]

        # Dynamic stop-loss based on ATR and CCI
        atr_multiplier = 2 if last_row['cci'] < -150 else 3  # Tighter stop for strongly oversold CCI
        stoploss = - (last_row['atr'] * atr_multiplier / current_rate)
        return max(stoploss, -0.1)  # Cap at -10%

    def leverage(self, pair: str, current_time, current_rate: float, proposed_leverage: float,
                 max_leverage: float, side: str, **kwargs) -> float:
        return min(3.0, max_leverage)  # Limit leverage to 3x