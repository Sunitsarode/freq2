import pandas as pd
import numpy as np
import talib.abstract as ta
from freqtrade.strategy import IStrategy

class TrendScoreStrategy(IStrategy):
    timeframe = '5m'
    startup_candle_count: int = 200

    stoploss = -0.15
    trailing_stop = True
    trailing_stop_positive = 0.02
    trailing_stop_positive_offset = 0.03
    trailing_only_offset_is_reached = True

    def get_strong_support_resistance(self, df: pd.DataFrame, window: int = 2, proximity: float = 0.005, min_touches: int = 2) -> tuple:
        swing_highs = []
        swing_lows = []
        for i in range(window, len(df) - window):
            low = df['low'].iloc[i]
            high = df['high'].iloc[i]
            if all(low < df['low'].iloc[i - j] for j in range(1, window + 1)) and \
               all(low < df['low'].iloc[i + j] for j in range(1, window + 1)):
                swing_lows.append(low)
            if all(high > df['high'].iloc[i - j] for j in range(1, window + 1)) and \
               all(high > df['high'].iloc[i + j] for j in range(1, window + 1)):
                swing_highs.append(high)

        def find_strong_zones(levels):
            zones = []
            for level in sorted(set(levels)):
                count = sum(abs(level - x) / x < proximity for x in levels)
                if count >= min_touches:
                    zones.append(level)
            return sorted(set(zones))

        strong_supports = find_strong_zones(swing_lows)
        strong_resistances = find_strong_zones(swing_highs)
        return strong_supports, strong_resistances

    def calculate_sr_score(self, price: float) -> float:
        if not self.support_levels or not self.resistance_levels:
            return 0.0

        closest_support = max([s for s in self.support_levels if s < price], default=None)
        closest_resistance = min([r for r in self.resistance_levels if r > price], default=None)

        if closest_support is None or closest_resistance is None:
            return 0.0

        price_range = closest_resistance - closest_support
        if price_range <= 0:
            return 0.0

        distance_from_support = price - closest_support
        score = (distance_from_support / price_range) * 100
        return score

    def get_trend_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        df['ema9'] = ta.EMA(df['close'], timeperiod=9)
        df['ema21'] = ta.EMA(df['close'], timeperiod=21)
        df['ema_cross_score'] = ((df['ema9'] - df['ema21']) / df['ema21'] * 1000).clip(-100, 100)

        df['price_action_score'] = (((df['close'] > df['close'].shift(1)) & (df['low'] > df['low'].shift(1))).rolling(10).sum() -
                                    ((df['close'] < df['close'].shift(1)) & (df['high'] < df['high'].shift(1))).rolling(10).sum()) * 10

        df['supertrend'] = ta.ATR(df, timeperiod=10)  # Placeholder for logic

        df['linreg_slope'] = ta.LINEARREG_SLOPE(df['close'], timeperiod=14).clip(-0.01, 0.01) * 10000
        return df

    def get_momentum_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        df['rsi'] = ta.RSI(df['close'], timeperiod=14)
        df['rsi_score'] = ((df['rsi'] - 50) / 50 * 100).clip(-100, 100)

        macd = ta.MACD(df['close'])
        df['macd_score'] = ((macd['macd'] - macd['macdsignal']) / df['close'] * 1000).clip(-100, 100)

        slowk, slowd = ta.STOCH(df['high'], df['low'], df['close'])
        df['stoch_score'] = ((slowk - slowd) / 100 * 100).clip(-100, 100)
        return df

    def get_volatility_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        upper, middle, lower = ta.BBANDS(df['close'], timeperiod=20)
        df['bb_score'] = ((df['close'] - middle) / (upper - middle) * 100).clip(-100, 100)
        return df

    def get_volume_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        df['obv'] = ta.OBV(df)
        df['obv_slope'] = df['obv'].diff().rolling(10).mean()
        df['obv_score'] = (np.sign(df['obv_slope']) * 100).clip(-100, 100)

        df['vol_score'] = (((df['volume'] / df['volume'].shift(1)) - 1).clip(-0.4, 0.4) *
                           np.sign(df['close'] - df['close'].shift(1)) * 25).clip(-100, 100)
        return df

    def get_trend_strength_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        momentum = df['close'].diff()
        abs_mom = momentum.abs()
        tsi_r1, tsi_r2 = 25, 13
        ema_mom1 = ta.EMA(momentum, timeperiod=tsi_r1)
        ema_mom2 = ta.EMA(ema_mom1, timeperiod=tsi_r2)
        ema_abs1 = ta.EMA(abs_mom, timeperiod=tsi_r1)
        ema_abs2 = ta.EMA(ema_abs1, timeperiod=tsi_r2)
        df['tsi'] = 100 * (ema_mom2 / ema_abs2)
        df['tsi_score'] = df['tsi'].clip(-100, 100)

        df['plus_di'] = ta.PLUS_DI(df)
        df['minus_di'] = ta.MINUS_DI(df)
        df['adx'] = ta.ADX(df)
        df['adx_score'] = ((df['adx'] / 25) * 10 * np.sign(df['plus_di'] - df['minus_di'])).clip(-100, 100)
        return df

    def populate_indicators(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df_resample = df.copy()
        df_resample.index = pd.to_datetime(df_resample['date'], unit='s')
        df_1h = df_resample.resample('1h').agg({
            'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'
        }).dropna()
        self.support_levels, self.resistance_levels = self.get_strong_support_resistance(df_1h)

        print(f"Strong Support Levels: {self.support_levels}")
        print(f"Strong Resistance Levels: {self.resistance_levels}")

        df = self.get_trend_scores(df)
        df = self.get_momentum_scores(df)
        df = self.get_volatility_scores(df)
        df = self.get_volume_scores(df)
        df = self.get_trend_strength_scores(df)
        df['sr_score'] = df['close'].apply(self.calculate_sr_score)
        return df

    def populate_entry_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df['total_score'] = (
            df['ema_cross_score'] +
            df['price_action_score'] +
            df['rsi_score'] +
            df['macd_score'] +
            df['stoch_score'] +
            df['bb_score'] +
            df['obv_score'] +
            df['vol_score'] +
            df['tsi_score'] +
            df['adx_score'] +
            df['sr_score'] - 50  # Normalize sr_score from 0–100 to -50–50
        ) / 11

        df['enter_long'] = 0
        df.loc[df['total_score'] > 25, 'enter_long'] = 1
        return df

    def populate_exit_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df['exit_long'] = 0
        df.loc[df['total_score'] < -25, 'exit_long'] = 1
        return df
