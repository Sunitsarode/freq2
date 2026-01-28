import numpy as np
import pandas as pd

import skfuzzy as fuzz
from skfuzzy import control as ctrl

from ta.volatility import BollingerBands
from ta.trend import MACD, ADXIndicator
from ta.momentum import RSIIndicator, StochasticOscillator, ROCIndicator, StochRSIIndicator, KAMAIndicator
from ta.volume import OnBalanceVolumeIndicator, AccDistIndexIndicator, MFIIndicator
import scipy.stats
from scipy.signal import argrelextrema
from ta.trend import EMAIndicator
from ta.momentum import WilliamsRIndicator


def clamp(value, min_value, max_value):
    """
    Clamp a value to the specified range.
    """
    return max(min(value, max_value), min_value)

class FuzzyLogicSystem:
    def __init__(self):
        # Define input variables
        self.williams_r = ctrl.Antecedent(np.arange(-100, 0, 1), 'williams_r')
        self.roc = ctrl.Antecedent(np.arange(-10, 10, 0.1), 'roc')
        self.adi = ctrl.Antecedent(np.arange(0, 100, 1), 'adi')
        self.rsi = ctrl.Antecedent(np.arange(0, 100, 1), 'rsi')

        # Define output variable
        self.decision = ctrl.Consequent(np.arange(0, 100, 1), 'decision')

        # Define fuzzy sets for Williams %R
        self.williams_r['oversold'] = fuzz.trimf(self.williams_r.universe, [-100, -90, -80])
        self.williams_r['neutral'] = fuzz.trimf(self.williams_r.universe, [-85, -50, -15])
        self.williams_r['overbought'] = fuzz.trimf(self.williams_r.universe, [-20, -10, 0])

        # Define fuzzy sets for ROC
#        self.roc['weak_sell'] = fuzz.trimf(self.roc.universe, [-10, -5, 0])
#        self.roc['moderate_sell'] = fuzz.trimf(self.roc.universe, [-5, -2, 0])
#        self.roc['strong_sell'] = fuzz.trimf(self.roc.universe, [-2, 0, 0])
#        self.roc['neutral'] = fuzz.trimf(self.roc.universe, [-1, 0, 1])
#        self.roc['weak_buy'] = fuzz.trimf(self.roc.universe, [0, 0, 5])
#        self.roc['moderate_buy'] = fuzz.trimf(self.roc.universe, [0, 2, 5])
#        self.roc['strong_buy'] = fuzz.trimf(self.roc.universe, [0, 5, 10])
        self.roc['fast_fall'] = fuzz.trimf(self.roc.universe, [-10, -8, -5])
        self.roc['neutral'] = fuzz.trimf(self.roc.universe, [-4, 0, 4])
        self.roc['fast_rise'] = fuzz.trimf(self.roc.universe, [5, 8, 10])

        # Define fuzzy sets for ADI
        self.adi['distribution'] = fuzz.trimf(self.adi.universe, [0, 0, 50])
        self.adi['neutral'] = fuzz.trimf(self.adi.universe, [30, 50, 70])
        self.adi['accumulation'] = fuzz.trimf(self.adi.universe, [50, 100, 100])

        # Define fuzzy sets for RSI
        self.rsi['oversold'] = fuzz.trimf(self.rsi.universe, [0, 0, 30])
        self.rsi['neutral'] = fuzz.trimf(self.rsi.universe, [20, 50, 80])
        self.rsi['overbought'] = fuzz.trimf(self.rsi.universe, [70, 100, 100])

        # Define fuzzy sets for decision
        self.decision['sell'] = fuzz.trimf(self.decision.universe, [0, 0, 50])
        self.decision['hold'] = fuzz.trimf(self.decision.universe, [30, 50, 70])
        self.decision['buy'] = fuzz.trimf(self.decision.universe, [50, 100, 100])

        # Define rules
#        rule1 = ctrl.Rule(self.roc['strong_buy'] & self.adi['accumulation'] & self.rsi['oversold'], self.decision['buy'])
#        rule2 = ctrl.Rule(self.roc['strong_sell'] & self.adi['distribution'] & self.rsi['overbought'], self.decision['sell'])
#        rule3 = ctrl.Rule(self.roc['moderate_buy'] & self.adi['neutral'] & self.rsi['neutral'], self.decision['hold'])

#        rule1 = ctrl.Rule(self.roc['strong_buy'] & self.adi['accumulation'], self.decision['buy'])
#        rule2 = ctrl.Rule(self.roc['strong_sell'] & self.adi['distribution'], self.decision['sell'])


        # Strong Buy/Sell
#        rule1 = ctrl.Rule(self.roc['strong_buy'] & self.adi['accumulation'], self.decision['buy'])
#        rule2 = ctrl.Rule(self.roc['strong_sell'] & self.adi['distribution'], self.decision['sell'])

        # Moderate Buy/Sell
#        rule3 = ctrl.Rule(self.roc['moderate_buy'] & self.adi['accumulation'], self.decision['buy'])
#        rule4 = ctrl.Rule(self.roc['moderate_sell'] & self.adi['distribution'], self.decision['sell'])

        # Weak Buy/Sell
#        rule5 = ctrl.Rule(self.roc['weak_buy'] & self.adi['accumulation'], self.decision['buy'])
#        rule6 = ctrl.Rule(self.roc['weak_sell'] & self.adi['distribution'], self.decision['sell'])

#        rule1 = ctrl.Rule(self.roc['strong_buy'] & self.rsi['oversold'], self.decision['buy'])
#        rule2 = ctrl.Rule(self.roc['strong_sell'] & self.rsi['overbought'], self.decision['sell'])
#        rule3 = ctrl.Rule(self.roc['moderate_buy'] & self.rsi['neutral'], self.decision['buy'])
#        rule4 = ctrl.Rule(self.roc['moderate_sell'] & self.rsi['neutral'], self.decision['sell'])

        # Rules for buy signals
        rule1 = ctrl.Rule(self.williams_r['oversold'] & self.rsi['oversold'], self.decision['buy'])
        rule2 = ctrl.Rule(self.williams_r['oversold'] & self.roc['fast_rise'], self.decision['buy'])

        # Rules for sell signals
        rule3 = ctrl.Rule(self.williams_r['overbought'] & self.rsi['overbought'], self.decision['sell'])
        rule4 = ctrl.Rule(self.williams_r['overbought'] & self.roc['fast_fall'], self.decision['sell'])


        # Define rules
#        rule1 = ctrl.Rule(self.williams_r['oversold'] & self.rsi['oversold'], self.decision['buy'])
#        rule2 = ctrl.Rule(self.williams_r['oversold'] & self.roc['fast_rise'], self.decision['buy'])
#        rule3 = ctrl.Rule(self.williams_r['overbought'] & self.rsi['overbought'], self.decision['sell'])
#        rule4 = ctrl.Rule(self.williams_r['overbought'] & self.roc['fast_fall'], self.decision['sell'])
#        rule5 = ctrl.Rule(self.williams_r['oversold'] & self.rsi['neutral'], self.decision['buy'])
#        rule6 = ctrl.Rule(self.williams_r['overbought'] & self.rsi['neutral'], self.decision['sell'])


        # Add a default rule
#        default_rule = ctrl.Rule(self.roc['neutral'] | self.adi['neutral'] | self.rsi['neutral'], self.decision['hold'])
#        default_rule = ctrl.Rule(self.roc['neutral'] | self.rsi['neutral'], self.decision['hold'])

        default_rule = ctrl.Rule(self.williams_r['neutral'] | self.rsi['neutral'] | self.roc['neutral'], self.decision['hold'])

        # Create control system
#        self.decision_ctrl = ctrl.ControlSystem([rule1, rule3, default_rule])
        self.decision_ctrl = ctrl.ControlSystem([rule1, rule2, rule3, rule4, default_rule])
#        self.decision_ctrl = ctrl.ControlSystem([rule1, rule2, rule3, rule4, rule5, rule6, default_rule])
#        self.decision_ctrl = ctrl.ControlSystem([rule1, rule2, rule3, rule4, default_rule])

#        for rule in self.decision_ctrl.rules:
#            print(rule)


    def calculate_indicators(self, dataframe):
        """
        Calculate missing indicators (RSI, ROC, ADI) if they don't already exist in the DataFrame.
        """

        # Fill missing values in 'close' (e.g., with the previous value)
        dataframe['close'].fillna(method='ffill', inplace=True)

        # Drop rows with missing values (if necessary)
        dataframe.dropna(subset=['close'], inplace=True)

        # Check and calculate RSI
        if 'rsi' not in dataframe.columns:
            dataframe['rsi'] = RSIIndicator(dataframe['close']).rsi()

        # Check and calculate ROC
        if 'roc' not in dataframe.columns:
            dataframe['roc'] = ROCIndicator(dataframe['close']).roc()

        # Check and calculate Williams R
        if 'williams_r' not in dataframe.columns:
            dataframe['williams_r'] = WilliamsRIndicator(high=dataframe['high'], low=dataframe['low'], close=dataframe['close'], lbp=14).williams_r()

        # Check and calculate ADI
#        if 'adi' not in dataframe.columns:
#            dataframe['adi'] = AccDistIndexIndicator(
#                dataframe['high'], dataframe['low'], dataframe['close'], dataframe['volume']
#            ).acc_dist_index()

        # Calculate ADI
        adi_indicator = AccDistIndexIndicator(
            high=dataframe['high'],
            low=dataframe['low'],
            close=dataframe['close'],
            volume=dataframe['volume']
        )
        dataframe['adi'] = adi_indicator.acc_dist_index()

        # Normalize ADI to [0, 100]
        dataframe['adi'] = (dataframe['adi'] - dataframe['adi'].min()) / (dataframe['adi'].max() - dataframe['adi'].min()) * 100

        return dataframe


#        # Write input values to a file
#        with open("debug_log.txt", "a") as f:
#            f.write(f"Inputs - ROC: {roc_value}, ADI: {adi_value}, RSI: {rsi_value}\n")

    def compute_decision(self, roc_value, adi_value, rsi_value, williams_r_value):
        # Check for NaN values
        if pd.isna(williams_r_value) or pd.isna(roc_value) or pd.isna(adi_value) or pd.isna(rsi_value):
            print(f"Skipping row with NaN values: ROC={roc_value}, ADI={adi_value}, RSI={rsi_value}")
            return 50  # Default to "hold" if any value is NaN

        # Clamp ROC values to the range [-10, 10]
        roc_value = clamp(roc_value, -10, 10)

        # Validate input values
        if not (-10 <= roc_value <= 10):
            raise ValueError(f"ROC value {roc_value} is out of range [-10, 10]")
        if not (0 <= adi_value <= 100):
            raise ValueError(f"ADI value {adi_value} is out of range [0, 100]")
        if not (0 <= rsi_value <= 100):
            raise ValueError(f"RSI value {rsi_value} is out of range [0, 100]")

        # Create a simulation
        decision_sim = ctrl.ControlSystemSimulation(self.decision_ctrl)

        # Input values
        decision_sim.input['roc'] = roc_value
#        decision_sim.input['adi'] = adi_value
        decision_sim.input['rsi'] = rsi_value
        decision_sim.input['williams_r'] = williams_r_value

        # Compute the result
        try:
            decision_sim.compute()
        except Exception as e:
            print(f"Error computing decision for ROC={roc_value}, ADI={adi_value}, RSI={rsi_value}: {e}")
            return 50  # Default to "hold" if computation fails

#        # Plot decision membership functions
#        self.decision.view()
#        plt.title("Decision Membership Functions")
#        plt.show()

        # Return the decision
        return decision_sim.output.get('decision', 50)  # Default to "hold" if no output

    def compute_decision_for_dataframe(self, dataframe):
        """
        Compute the decision for each row in the DataFrame.
        """
        # Ensure the required columns exist
        if not all(col in dataframe.columns for col in ['roc', 'adi', 'rsi', 'williams_r']):
            raise ValueError("DataFrame must contain 'roc', 'adi', and 'rsi' columns.")

        # Initialize the 'fuzzy' column with default values (e.g., 50 for "hold")
        dataframe['fuzzy'] = 50

        # Compute the decision for each row
        for i, row in dataframe.iterrows():
            try:
                dataframe.at[i, 'fuzzy'] = self.compute_decision(row['roc'], row['adi'], row['rsi'], row['williams_r'])
            except Exception as e:
                print(f"Skipping row {i} due to error: {e}")

        return dataframe
