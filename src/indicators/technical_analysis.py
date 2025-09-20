"""
기술적 분석 지표 모듈

RSI, MACD, 볼린저 밴드, 이동평균선 등 모든 기술적 지표를 계산합니다.
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional, Any

class TechnicalAnalysis:
    """기술적 분석 지표 계산 클래스"""

    @staticmethod
    def calculate_rsi(data: pd.Series, period: int = 14) -> pd.Series:
        """
        RSI (Relative Strength Index) 계산

        Args:
            data: 가격 데이터 (close price)
            period: 계산 기간 (기본: 14)

        Returns:
            RSI 값 시리즈
        """
        try:
            delta = data.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))

            return rsi
        except Exception as e:
            print(f"RSI 계산 오류: {e}")
            return pd.Series(index=data.index, dtype=float)

    @staticmethod
    def calculate_macd(data: pd.Series, fast_period: int = 12,
                      slow_period: int = 26, signal_period: int = 9) -> Dict[str, pd.Series]:
        """
        MACD (Moving Average Convergence Divergence) 계산

        Args:
            data: 가격 데이터 (close price)
            fast_period: 빠른 이동평균 기간 (기본: 12)
            slow_period: 느린 이동평균 기간 (기본: 26)
            signal_period: 신호선 기간 (기본: 9)

        Returns:
            MACD, Signal, Histogram을 포함한 딕셔너리
        """
        try:
            # 지수이동평균 계산
            exp1 = data.ewm(span=fast_period).mean()
            exp2 = data.ewm(span=slow_period).mean()

            # MACD 라인
            macd_line = exp1 - exp2

            # 신호선
            signal_line = macd_line.ewm(span=signal_period).mean()

            # 히스토그램
            histogram = macd_line - signal_line

            return {
                'macd': macd_line,
                'signal': signal_line,
                'histogram': histogram
            }
        except Exception as e:
            print(f"MACD 계산 오류: {e}")
            return {
                'macd': pd.Series(index=data.index, dtype=float),
                'signal': pd.Series(index=data.index, dtype=float),
                'histogram': pd.Series(index=data.index, dtype=float)
            }

    @staticmethod
    def calculate_bollinger_bands(data: pd.Series, period: int = 20,
                                 std_dev: float = 2) -> Dict[str, pd.Series]:
        """
        볼린저 밴드 (Bollinger Bands) 계산

        Args:
            data: 가격 데이터 (close price)
            period: 이동평균 기간 (기본: 20)
            std_dev: 표준편차 배수 (기본: 2)

        Returns:
            상단밴드, 중간밴드(SMA), 하단밴드를 포함한 딕셔너리
        """
        try:
            # 단순이동평균
            sma = data.rolling(window=period).mean()

            # 표준편차
            rolling_std = data.rolling(window=period).std()

            # 상단밴드와 하단밴드
            upper_band = sma + (rolling_std * std_dev)
            lower_band = sma - (rolling_std * std_dev)

            return {
                'upper': upper_band,
                'middle': sma,
                'lower': lower_band
            }
        except Exception as e:
            print(f"볼린저 밴드 계산 오류: {e}")
            return {
                'upper': pd.Series(index=data.index, dtype=float),
                'middle': pd.Series(index=data.index, dtype=float),
                'lower': pd.Series(index=data.index, dtype=float)
            }

    @staticmethod
    def calculate_sma(data: pd.Series, period: int) -> pd.Series:
        """
        단순이동평균 (Simple Moving Average) 계산

        Args:
            data: 가격 데이터
            period: 계산 기간

        Returns:
            SMA 값 시리즈
        """
        try:
            return data.rolling(window=period).mean()
        except Exception as e:
            print(f"SMA 계산 오류: {e}")
            return pd.Series(index=data.index, dtype=float)

    @staticmethod
    def calculate_ema(data: pd.Series, period: int) -> pd.Series:
        """
        지수이동평균 (Exponential Moving Average) 계산

        Args:
            data: 가격 데이터
            period: 계산 기간

        Returns:
            EMA 값 시리즈
        """
        try:
            return data.ewm(span=period).mean()
        except Exception as e:
            print(f"EMA 계산 오류: {e}")
            return pd.Series(index=data.index, dtype=float)

    @staticmethod
    def calculate_stochastic(high: pd.Series, low: pd.Series, close: pd.Series,
                           k_period: int = 14, d_period: int = 3) -> Dict[str, pd.Series]:
        """
        스토캐스틱 (Stochastic Oscillator) 계산

        Args:
            high: 고가 데이터
            low: 저가 데이터
            close: 종가 데이터
            k_period: %K 기간 (기본: 14)
            d_period: %D 기간 (기본: 3)

        Returns:
            %K와 %D를 포함한 딕셔너리
        """
        try:
            # 최고가와 최저가
            highest_high = high.rolling(window=k_period).max()
            lowest_low = low.rolling(window=k_period).min()

            # %K 계산
            k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))

            # %D 계산 (3일 이동평균)
            d_percent = k_percent.rolling(window=d_period).mean()

            return {
                'k_percent': k_percent,
                'd_percent': d_percent
            }
        except Exception as e:
            print(f"스토캐스틱 계산 오류: {e}")
            return {
                'k_percent': pd.Series(index=close.index, dtype=float),
                'd_percent': pd.Series(index=close.index, dtype=float)
            }

    @staticmethod
    def calculate_williams_r(high: pd.Series, low: pd.Series, close: pd.Series,
                           period: int = 14) -> pd.Series:
        """
        윌리엄스 %R (Williams %R) 계산

        Args:
            high: 고가 데이터
            low: 저가 데이터
            close: 종가 데이터
            period: 계산 기간 (기본: 14)

        Returns:
            Williams %R 값 시리즈
        """
        try:
            highest_high = high.rolling(window=period).max()
            lowest_low = low.rolling(window=period).min()

            williams_r = -100 * ((highest_high - close) / (highest_high - lowest_low))

            return williams_r
        except Exception as e:
            print(f"Williams %R 계산 오류: {e}")
            return pd.Series(index=close.index, dtype=float)

    @staticmethod
    def calculate_cci(high: pd.Series, low: pd.Series, close: pd.Series,
                     period: int = 20) -> pd.Series:
        """
        상품채널지수 (Commodity Channel Index) 계산

        Args:
            high: 고가 데이터
            low: 저가 데이터
            close: 종가 데이터
            period: 계산 기간 (기본: 20)

        Returns:
            CCI 값 시리즈
        """
        try:
            # 전형적인 가격 (Typical Price)
            tp = (high + low + close) / 3

            # 단순이동평균
            sma_tp = tp.rolling(window=period).mean()

            # 평균편차
            mad = tp.rolling(window=period).apply(lambda x: np.abs(x - x.mean()).mean())

            # CCI 계산
            cci = (tp - sma_tp) / (0.015 * mad)

            return cci
        except Exception as e:
            print(f"CCI 계산 오류: {e}")
            return pd.Series(index=close.index, dtype=float)

    @staticmethod
    def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series,
                     period: int = 14) -> pd.Series:
        """
        평균진정범위 (Average True Range) 계산

        Args:
            high: 고가 데이터
            low: 저가 데이터
            close: 종가 데이터
            period: 계산 기간 (기본: 14)

        Returns:
            ATR 값 시리즈
        """
        try:
            # 전일 종가
            prev_close = close.shift(1)

            # True Range 계산
            tr1 = high - low
            tr2 = np.abs(high - prev_close)
            tr3 = np.abs(low - prev_close)

            true_range = np.maximum(tr1, np.maximum(tr2, tr3))

            # ATR은 True Range의 지수이동평균
            atr = true_range.ewm(span=period).mean()

            return atr
        except Exception as e:
            print(f"ATR 계산 오류: {e}")
            return pd.Series(index=close.index, dtype=float)

    @staticmethod
    def calculate_obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        온밸런스볼륨 (On-Balance Volume) 계산

        Args:
            close: 종가 데이터
            volume: 거래량 데이터

        Returns:
            OBV 값 시리즈
        """
        try:
            obv = pd.Series(index=close.index, dtype=float)
            obv.iloc[0] = volume.iloc[0]

            for i in range(1, len(close)):
                if close.iloc[i] > close.iloc[i-1]:
                    obv.iloc[i] = obv.iloc[i-1] + volume.iloc[i]
                elif close.iloc[i] < close.iloc[i-1]:
                    obv.iloc[i] = obv.iloc[i-1] - volume.iloc[i]
                else:
                    obv.iloc[i] = obv.iloc[i-1]

            return obv
        except Exception as e:
            print(f"OBV 계산 오류: {e}")
            return pd.Series(index=close.index, dtype=float)

    @staticmethod
    def calculate_vwap(high: pd.Series, low: pd.Series, close: pd.Series,
                      volume: pd.Series) -> pd.Series:
        """
        거래량가중평균가격 (Volume Weighted Average Price) 계산

        Args:
            high: 고가 데이터
            low: 저가 데이터
            close: 종가 데이터
            volume: 거래량 데이터

        Returns:
            VWAP 값 시리즈
        """
        try:
            # 전형적인 가격
            typical_price = (high + low + close) / 3

            # 가격*거래량
            price_volume = typical_price * volume

            # 누적 계산
            cumulative_pv = price_volume.cumsum()
            cumulative_volume = volume.cumsum()

            # VWAP
            vwap = cumulative_pv / cumulative_volume

            return vwap
        except Exception as e:
            print(f"VWAP 계산 오류: {e}")
            return pd.Series(index=close.index, dtype=float)

    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        모든 지표를 한 번에 계산

        Args:
            df: OHLCV 데이터프레임

        Returns:
            모든 지표가 추가된 데이터프레임
        """
        try:
            result_df = df.copy()

            # 기본 지표들
            result_df['rsi'] = self.calculate_rsi(df['close'])

            macd_data = self.calculate_macd(df['close'])
            result_df['macd'] = macd_data['macd']
            result_df['macd_signal'] = macd_data['signal']
            result_df['macd_histogram'] = macd_data['histogram']

            bb_data = self.calculate_bollinger_bands(df['close'])
            result_df['bb_upper'] = bb_data['upper']
            result_df['bb_middle'] = bb_data['middle']
            result_df['bb_lower'] = bb_data['lower']

            # 이동평균선들
            result_df['sma_5'] = self.calculate_sma(df['close'], 5)
            result_df['sma_20'] = self.calculate_sma(df['close'], 20)
            result_df['sma_60'] = self.calculate_sma(df['close'], 60)
            result_df['ema_12'] = self.calculate_ema(df['close'], 12)
            result_df['ema_26'] = self.calculate_ema(df['close'], 26)

            # 기타 지표들
            stoch_data = self.calculate_stochastic(df['high'], df['low'], df['close'])
            result_df['stoch_k'] = stoch_data['k_percent']
            result_df['stoch_d'] = stoch_data['d_percent']

            result_df['williams_r'] = self.calculate_williams_r(df['high'], df['low'], df['close'])
            result_df['cci'] = self.calculate_cci(df['high'], df['low'], df['close'])
            result_df['atr'] = self.calculate_atr(df['high'], df['low'], df['close'])

            if 'volume' in df.columns:
                result_df['obv'] = self.calculate_obv(df['close'], df['volume'])
                result_df['vwap'] = self.calculate_vwap(df['high'], df['low'], df['close'], df['volume'])

            return result_df

        except Exception as e:
            print(f"지표 일괄 계산 오류: {e}")
            return df

    def add_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        모든 지표 추가 (calculate_all_indicators와 동일)

        Args:
            df: OHLCV 데이터프레임

        Returns:
            모든 지표가 추가된 데이터프레임
        """
        return self.calculate_all_indicators(df)

# 편의 함수들 (기존 코드와의 호환성을 위해)

def calculate_rsi(data: pd.Series, period: int = 14) -> pd.Series:
    """RSI 계산 (전역 함수)"""
    return TechnicalAnalysis.calculate_rsi(data, period)

def calculate_macd(data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
    """MACD 계산 (전역 함수)"""
    return TechnicalAnalysis.calculate_macd(data, fast, slow, signal)

def calculate_bollinger_bands(data: pd.Series, period: int = 20, std_dev: float = 2) -> Dict[str, pd.Series]:
    """볼린저 밴드 계산 (전역 함수)"""
    return TechnicalAnalysis.calculate_bollinger_bands(data, period, std_dev)

def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """모든 지표 추가 (전역 함수)"""
    ta = TechnicalAnalysis()
    return ta.calculate_all_indicators(df)