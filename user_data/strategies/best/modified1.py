from freqtrade.strategy import IStrategy
from pandas_ta import ema, supertrend, rsi, macd, bbands
import pandas as pd

class grok1EMACrossoverStrategy(IStrategy):
    # Strategy parameters
    #timeframe = "1h"
    minimal_roi = {"0": 0.03}  # 5% target, adjustable
    stoploss = -0.01  # Default stop-loss, overridden by dynamic calculation
    trailing_stop = True

    def populate_indicators(self, dataframe: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        # Calculate EMAs
        dataframe['ema6'] = ema(dataframe['close'], length=6)
        dataframe['ema19'] = ema(dataframe['close'], length=19)
        dataframe['ema42'] = ema(dataframe['close'], length=42)

        # EMA crossover conditions
        dataframe['ema6_above_19'] = (dataframe['ema6'] > dataframe['ema19']) & (dataframe['ema19'].shift(1) >= dataframe['ema6'].shift(1))
        dataframe['both_above_42'] = (dataframe['ema6'] > dataframe['ema42']) & (dataframe['ema19'] > dataframe['ema42'])

        # SuperTrend for TrendScore
        st = supertrend(dataframe['high'], dataframe['low'], dataframe['close'], length=7, multiplier=3)
        dataframe['supertrend'] = st['SUPERT_7_3.0']
        dataframe['supertrend_direction'] = st['SUPERTd_7_3.0']  # 1 (bullish), -1 (bearish)

        # Trend Strength (simplified as ADX-like logic)
        dataframe['trend_strength'] = 100 * dataframe['supertrend_direction']  # +100 (bullish), -100 (bearish)

        # RSI for MomentumScore
        dataframe['rsi'] = rsi(dataframe['close'], length=14)
        dataframe['rsi_score'] = dataframe['rsi'].apply(
            lambda x: 100 if x > 70 else (-100 if x < 30 else (x - 50) * 2)
        )  # -100 to +100

        # MACD for MomentumScore
        macd_data = macd(dataframe['close'], fast=12, slow=26, signal=9)
        dataframe['macd'] = macd_data['MACD_12_26_9']
        dataframe['macd_signal'] = macd_data['MACDs_12_26_9']
        dataframe['macd_score'] = dataframe.apply(
            lambda row: 100 if row['macd'] > row['macd_signal'] else -100, axis=1
        )  # +100 (bullish), -100 (bearish)

        # Bollinger Bands for VolatilityScore
        bb = bbands(dataframe['close'], length=20, std=2)
        dataframe['bb_lower'] = bb['BBL_20_2.0']
        dataframe['bb_upper'] = bb['BBU_20_2.0']
        dataframe['volatility_score'] = dataframe.apply(
            lambda row: 100 if row['close'] <= row['bb_lower'] else (-100 if row['close'] >= row['bb_upper'] else 0), axis=1
        )

        # Calculate composite scores
        dataframe['trend_score'] = (dataframe['supertrend_direction'] * 100 + dataframe['trend_strength']) / 2
        dataframe['momentum_score'] = (dataframe['rsi_score'] + dataframe['macd_score']) / 2
        dataframe['combined_score'] = (dataframe['trend_score'] + dataframe['momentum_score'] + dataframe['volatility_score']) / 3

        return dataframe

    def populate_entry_trend(self, dataframe: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        dataframe.loc[
            (
                dataframe['ema6_above_19'] &  # EMA 6 crosses above EMA 19
                dataframe['both_above_42'] &  # Both above EMA 42
                (dataframe['combined_score'] >0)  # Strong bullish confirmation
            ),
            'enter_long'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        # Exit on EMA 6 crossing below EMA 19
        dataframe.loc[
            (dataframe['ema6'] < dataframe['ema19']) & (dataframe['ema19'].shift(1) <= dataframe['ema6'].shift(1)),
            'exit_long'] = 1
        return dataframe

    def custom_stoploss(self, pair: str, trade: 'Trade', current_time, current_rate: float,
                        current_profit: float, **kwargs) -> float:
        # Fetch the latest dataframe
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        last_row = dataframe.iloc[-1]

        # Dynamic stop-loss based on combined score
        combined_score = last_row['combined_score']
        if combined_score > 75:
            stoploss = -0.01  # -0.03Tighter stop for strong bullish signals
        elif combined_score > 50:
            stoploss = -0.01  # 0.05 Moderate stop
        else:
            stoploss = -0.01  # 0.08 Wider stop for weaker signals

        return stoploss
    
###################################################################################################################

from freqtrade.strategy import IStrategy
from pandas_ta import ema, supertrend, rsi, macd, bbands
import pandas as pd

class grok2EMACrossoverStrategy(IStrategy):
    # Strategy parameters
    #timeframe = "1h"
    minimal_roi = {"0": 0.05}  # 5% target, adjustable
    stoploss = -0.01  # Default stop-loss, overridden by dynamic calculation
    trailing_stop = False

    def populate_indicators(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        # Calculate EMAs
        df['ema6'] = ema(df['close'], length=6)
        df['ema19'] = ema(df['close'], length=19)
        df['ema42'] = ema(df['close'], length=51)

        # EMA crossover conditions
        df['ema6_above_19'] = (df['ema6'] > df['ema19']) & (df['ema19'].shift(1) >= df['ema6'].shift(1))
        df['both_above_42'] = (df['ema6'] > df['ema42']) & (df['ema19'] > df['ema42'])

        # SuperTrend for TrendScore
        st = supertrend(df['high'], df['low'], df['close'], length=7, multiplier=3)
        df['supertrend'] = st['SUPERT_7_3.0']
        df['supertrend_direction'] = st['SUPERTd_7_3.0']  # 1 (bullish), -1 (bearish)
        df['trend_strength'] = 100 * df['supertrend_direction']  # +100 (bullish), -100 (bearish)
        df['trend_score'] = (df['supertrend_direction'] * 100 + df['trend_strength']) / 2

        # RSI for MomentumScore
        df['rsi'] = rsi(df['close'], length=14)
        df['rsi_score'] = df['rsi'].apply(
            lambda x: 100 if x > 70 else (-100 if x < 30 else (x - 50) * 2)
        )  # -100 to +100

        # MACD for MomentumScore
        macd_data = macd(df['close'], fast=12, slow=26, signal=9)
        df['macd'] = macd_data['MACD_12_26_9']
        df['macd_signal'] = macd_data['MACDs_12_26_9']
        df['macd_score'] = df.apply(
            lambda row: 100 if row['macd'] > row['macd_signal'] else -100, axis=1
        )  # +100 (bullish), -100 (bearish)
        df['momentum_score'] = (df['rsi_score'] + df['macd_score']) / 2

        # Bollinger Bands for VolatilityScore
        bb = bbands(df['close'], length=20, std=2)
        df['bb_lower'] = bb['BBL_20_2.0']
        df['bb_upper'] = bb['BBU_20_2.0']
        df['volatility_score'] = df.apply(
            lambda row: 100 if row['close'] <= row['bb_lower'] else (-100 if row['close'] >= row['bb_upper'] else 0), axis=1
        )

        # Combined score for stop-loss
        df['combined_score'] = (df['trend_score'] + df['momentum_score'] + df['volatility_score']) / 3

        return df

    def populate_entry_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df.loc[
            (
               # df['ema6_above_19'] &  # EMA 6 crosses above EMA 19
               #  df['both_above_42'] &  # Both above EMA 42
                (df['trend_score'] > 150) &  # TrendScore >= 100
                (df['momentum_score'] > 100) &  # MomentumScore >= 100
                (df['volatility_score'] > 50)  # VolatilityScore > 50
            ),
            'enter_long'] = 1
        return df

    def populate_exit_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        # Exit on EMA 6 crossing below EMA 19 OR scores dropping
        df.loc[
            (
                ((df['ema6'] < df['ema19']) & (df['ema19'].shift(1) <= df['ema6'].shift(1))) |  # EMA crossover
                ((df['trend_score'] < 40) & (df['momentum_score'] < 40) & (df['volatility_score'] < 0))  # Score-based exit
            ),
            'exit_long'] = 1
        return df

    def custom_stoploss(self, pair: str, trade: 'Trade', current_time, current_rate: float,
                        current_profit: float, **kwargs) -> float:
        # Fetch the latest df
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        last_row = df.iloc[-1]

        # Dynamic stop-loss based on combined score
        combined_score = last_row['combined_score']
        if combined_score > 75:
            stoploss = -0.03  # Tighter stop for strong bullish signals
        elif combined_score > 50:
            stoploss = -0.05  # Moderate stop
        else:
            stoploss = -0.08  # Wider stop for weaker signals

        return stoploss
    
#####################################################################################################################

from freqtrade.strategy import IStrategy
from pandas_ta import supertrend, adx, rsi
import pandas as pd
import talib.abstract as ta

class SuperTrendRSIStrategy(IStrategy):
    # Strategy parameters
  #  timeframe = '15m'
    minimal_roi = {
        "60": 0.05,  # 5% after 60 min
        "30": 0.03,  # 3% after 30 min
        "0": 0.02    # 2% minimum
    }
    stoploss = -0.02  # Default, overridden by dynamic stop-loss
    trailing_stop = True
    trailing_stop_positive = 0.01  # 1% trailing stop
    trailing_stop_positive_offset = 0.02  # Start trailing at 2% profit

    def populate_indicators(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        # SuperTrend (length=7, multiplier=3)
        st = supertrend(df['high'], df['low'], df['close'], length=7, multiplier=3)
        df['supertrend'] = st['SUPERT_7_3.0']
        df['supertrend_direction'] = st['SUPERTd_7_3.0']  # 1 (bullish), -1 (bearish)

        # Trend Index (ADX, length=14)
        adx_data = adx(df['high'], df['low'], df['close'], length=14)
        df['adx'] = adx_data['ADX_14']

        # RSI Score (RSI 14, mapped to -100 to +100)
        df['rsi'] = rsi(df['close'], length=14)
        df['rsi_score'] = df['rsi'].apply(
            lambda x: 100 if x > 70 else (-100 if x < 30 else (x - 50) * 2)
        )

        # ATR for dynamic stop-loss
        df['atr'] = ta.ATR(df['high'], df['low'], df['close'], timeperiod=14)

        return df

    def populate_entry_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df.loc[
            (
                (df['supertrend_direction'] == 1)# &  # Bullish SuperTrend
                #(df['adx'] > 10) &  # Strong trend
            #    (df['rsi_score'] < 10) &  # Neutral to bullish RSI
               # (df['volume'] > 0)  # Non-zero volume
            ),
            'enter_long'] = 1
        return df

    def populate_exit_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df.loc[
            (
                ((df['supertrend_direction'] == -1) |  # Bearish SuperTrend
                 (df['rsi_score'] > 70)) &  # Overbought RSI
                (df['volume'] > 0)  # Non-zero volume
            ),
            'exit_long'] = 1
        return df

    def custom_stoploss(self, pair: str, trade: 'Trade', current_time, current_rate: float,
                        current_profit: float, **kwargs) -> float:
        # Fetch the latest dataframe
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        last_row = df.iloc[-1]

        # Dynamic stop-loss: 2x ATR, capped at 10%
        stoploss = - (last_row['atr'] * 2 / current_rate)
        return max(stoploss, -0.1)

    def leverage(self, pair: str, current_time, current_rate: float, proposed_leverage: float,
                 max_leverage: float, side: str, **kwargs) -> float:
        return min(3.0, max_leverage)  # Limit leverage to 3x