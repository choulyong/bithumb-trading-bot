"""
트레이딩 전략 모듈

5가지 주요 트레이딩 전략을 구현합니다:
1. RSI 전략 (과매도/과매수)
2. MACD 전략 (골든크로스/데드크로스)
3. 볼린저 밴드 전략 (밴드 터치)
4. 복합 전략 (다중 지표)
5. 변동성 돌파 전략 (Larry Williams)
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from ..indicators.technical_analysis import TechnicalAnalysis

class TradingStrategies:
    """트레이딩 전략 클래스"""

    def __init__(self):
        self.ta = TechnicalAnalysis()

    def analyze_rsi_signal(self, data: pd.DataFrame, params: Dict = None) -> int:
        """
        RSI 기반 신호 분석

        Args:
            data: OHLCV 데이터
            params: RSI 파라미터 {'period': 14, 'overbought': 70, 'oversold': 30}

        Returns:
            1: 매수, -1: 매도, 0: 중립
        """
        try:
            if len(data) < 14:
                return 0

            # 기본 파라미터
            default_params = {'period': 14, 'overbought': 70, 'oversold': 30}
            if params:
                default_params.update(params)

            # RSI 계산
            rsi = self.ta.calculate_rsi(data['close'], default_params['period'])

            if rsi.empty or len(rsi) == 0:
                return 0

            current_rsi = rsi.iloc[-1]

            if np.isnan(current_rsi):
                return 0

            # 신호 판단
            if current_rsi < default_params['oversold']:  # 과매도
                return 1  # 매수
            elif current_rsi > default_params['overbought']:  # 과매수
                return -1  # 매도
            else:
                return 0  # 중립

        except Exception as e:
            print(f"RSI 신호 분석 오류: {e}")
            return 0

    def analyze_macd_signal(self, data: pd.DataFrame, params: Dict = None) -> int:
        """
        MACD 기반 신호 분석

        Args:
            data: OHLCV 데이터
            params: MACD 파라미터 {'fast': 12, 'slow': 26, 'signal': 9}

        Returns:
            1: 매수, -1: 매도, 0: 중립
        """
        try:
            if len(data) < 26:
                return 0

            # 기본 파라미터
            default_params = {'fast': 12, 'slow': 26, 'signal': 9}
            if params:
                default_params.update(params)

            # MACD 계산
            macd_data = self.ta.calculate_macd(
                data['close'],
                default_params['fast'],
                default_params['slow'],
                default_params['signal']
            )

            macd_line = macd_data['macd']
            signal_line = macd_data['signal']

            if len(macd_line) < 2 or len(signal_line) < 2:
                return 0

            # 골든크로스/데드크로스 확인
            current_macd = macd_line.iloc[-1]
            current_signal = signal_line.iloc[-1]
            prev_macd = macd_line.iloc[-2]
            prev_signal = signal_line.iloc[-2]

            if (np.isnan(current_macd) or np.isnan(current_signal) or
                np.isnan(prev_macd) or np.isnan(prev_signal)):
                return 0

            # 골든크로스: MACD가 시그널선을 상향 돌파
            if current_macd > current_signal and prev_macd <= prev_signal:
                return 1  # 매수

            # 데드크로스: MACD가 시그널선을 하향 돌파
            elif current_macd < current_signal and prev_macd >= prev_signal:
                return -1  # 매도

            return 0

        except Exception as e:
            print(f"MACD 신호 분석 오류: {e}")
            return 0

    def analyze_bollinger_bands_signal(self, data: pd.DataFrame, params: Dict = None) -> int:
        """
        볼린저 밴드 기반 신호 분석

        Args:
            data: OHLCV 데이터
            params: BB 파라미터 {'period': 20, 'std_dev': 2}

        Returns:
            1: 매수, -1: 매도, 0: 중립
        """
        try:
            if len(data) < 20:
                return 0

            # 기본 파라미터
            default_params = {'period': 20, 'std_dev': 2}
            if params:
                default_params.update(params)

            # 볼린저 밴드 계산
            bb_data = self.ta.calculate_bollinger_bands(
                data['close'],
                default_params['period'],
                default_params['std_dev']
            )

            current_price = data['close'].iloc[-1]
            current_upper = bb_data['upper'].iloc[-1]
            current_lower = bb_data['lower'].iloc[-1]

            if (np.isnan(current_upper) or np.isnan(current_lower) or
                np.isnan(current_price)):
                return 0

            # 하단 밴드 터치 시 매수
            if current_price <= current_lower:
                return 1

            # 상단 밴드 터치 시 매도
            elif current_price >= current_upper:
                return -1

            return 0

        except Exception as e:
            print(f"볼린저 밴드 신호 분석 오류: {e}")
            return 0

    def analyze_volatility_breakout_signal(self, data: pd.DataFrame, params: Dict = None) -> Dict[str, Any]:
        """
        변동성 돌파 전략 신호 분석 (Larry Williams)

        Args:
            data: OHLCV 데이터
            params: {'k': 0.5, 'period': 20}

        Returns:
            신호 정보를 포함한 딕셔너리
        """
        try:
            if len(data) < 2:
                return {'signal': 0, 'target_price': None, 'reason': '데이터 부족'}

            # 기본 파라미터
            default_params = {'k': 0.5, 'period': 20}
            if params:
                default_params.update(params)

            # 현재와 전일 데이터
            current_open = data['open'].iloc[-1]
            prev_high = data['high'].iloc[-2]
            prev_low = data['low'].iloc[-2]
            current_price = data['close'].iloc[-1]

            # 전일 변동폭
            prev_range = prev_high - prev_low

            # 매수 목표가 계산
            base_target_price = current_open + (prev_range * default_params['k'])

            # 목표가가 현재가보다 낮으면 현재가 기준으로 조정
            if base_target_price <= current_price:
                target_price = current_price + (prev_range * default_params['k'] * 0.5)
                adjusted = True
            else:
                target_price = base_target_price
                adjusted = False

            # 신호 판단
            signal = 0
            reason = "조건 미충족"

            if adjusted:
                # 이미 돌파된 상황 - 추가 상승 여력 평가
                momentum_threshold = prev_range * 0.3
                if current_price > current_open + momentum_threshold:
                    signal = 1
                    reason = f"변동성 돌파 달성 (조정된 목표가: {target_price:.0f}원, 현재 모멘텀 양호)"
                else:
                    reason = f"변동성 돌파 달성하였으나 모멘텀 부족 (목표가: {target_price:.0f}원)"
            else:
                if current_price >= target_price:
                    signal = 1
                    reason = f"변동성 돌파 (목표가: {target_price:.0f}원, k={default_params['k']})"

            return {
                'signal': signal,
                'target_price': target_price,
                'current_price': current_price,
                'prev_range': prev_range,
                'k_value': default_params['k'],
                'reason': reason
            }

        except Exception as e:
            print(f"변동성 돌파 신호 분석 오류: {e}")
            return {'signal': 0, 'target_price': None, 'reason': f'오류: {str(e)}'}

    def analyze_combined_signal(self, data: pd.DataFrame, params: Dict = None) -> Dict[str, Any]:
        """
        복합 전략 신호 분석 (다중 지표)

        Args:
            data: OHLCV 데이터
            params: 각 지표별 파라미터와 가중치

        Returns:
            복합 신호 정보
        """
        try:
            # 기본 파라미터
            default_params = {
                'min_signals': 2,  # 최소 동의 신호 수
                'rsi_weight': 1,
                'macd_weight': 1,
                'bb_weight': 1,
                'rsi_params': {'period': 14, 'overbought': 70, 'oversold': 30},
                'macd_params': {'fast': 12, 'slow': 26, 'signal': 9},
                'bb_params': {'period': 20, 'std_dev': 2}
            }

            if params:
                default_params.update(params)

            # 각 지표별 신호 계산
            rsi_signal = self.analyze_rsi_signal(data, default_params['rsi_params'])
            macd_signal = self.analyze_macd_signal(data, default_params['macd_params'])
            bb_signal = self.analyze_bollinger_bands_signal(data, default_params['bb_params'])

            # 가중 신호 계산
            weighted_signal = (
                rsi_signal * default_params['rsi_weight'] +
                macd_signal * default_params['macd_weight'] +
                bb_signal * default_params['bb_weight']
            )

            # 신호 강도 계산
            signal_count = sum([1 for s in [rsi_signal, macd_signal, bb_signal] if s != 0])
            buy_signals = sum([1 for s in [rsi_signal, macd_signal, bb_signal] if s > 0])
            sell_signals = sum([1 for s in [rsi_signal, macd_signal, bb_signal] if s < 0])

            # 최종 신호 결정
            final_signal = 0
            confidence = 0
            reason = []

            if buy_signals >= default_params['min_signals']:
                final_signal = 1
                confidence = buy_signals / 3 * 100
                reason.append(f"매수 신호 {buy_signals}개")
            elif sell_signals >= default_params['min_signals']:
                final_signal = -1
                confidence = sell_signals / 3 * 100
                reason.append(f"매도 신호 {sell_signals}개")

            # 세부 신호 정보
            signal_details = {
                'RSI': '매수' if rsi_signal > 0 else '매도' if rsi_signal < 0 else '중립',
                'MACD': '매수' if macd_signal > 0 else '매도' if macd_signal < 0 else '중립',
                'BB': '매수' if bb_signal > 0 else '매도' if bb_signal < 0 else '중립'
            }

            return {
                'signal': final_signal,
                'confidence': confidence,
                'weighted_signal': weighted_signal,
                'signal_details': signal_details,
                'buy_signals': buy_signals,
                'sell_signals': sell_signals,
                'total_signals': signal_count,
                'reason': ', '.join(reason) if reason else '신호 부족'
            }

        except Exception as e:
            print(f"복합 전략 신호 분석 오류: {e}")
            return {
                'signal': 0,
                'confidence': 0,
                'reason': f'오류: {str(e)}',
                'signal_details': {}
            }

    def get_strategy_signals(self, data: pd.DataFrame, strategy_name: str, params: Dict = None) -> Dict[str, Any]:
        """
        특정 전략의 신호 조회

        Args:
            data: OHLCV 데이터
            strategy_name: 전략명
            params: 전략별 파라미터

        Returns:
            전략 신호 정보
        """
        try:
            strategy_map = {
                'RSI 전략': self.analyze_rsi_signal,
                'MACD 전략': self.analyze_macd_signal,
                'Bollinger Bands 전략': self.analyze_bollinger_bands_signal,
                '복합 전략': self.analyze_combined_signal,
                '변동성 돌파 전략': self.analyze_volatility_breakout_signal
            }

            if strategy_name not in strategy_map:
                return {'signal': 0, 'reason': f'알 수 없는 전략: {strategy_name}'}

            strategy_func = strategy_map[strategy_name]

            # 복합 전략과 변동성 돌파 전략은 딕셔너리 반환
            if strategy_name in ['복합 전략', '변동성 돌파 전략']:
                return strategy_func(data, params)
            else:
                signal = strategy_func(data, params)
                return {
                    'signal': signal,
                    'strategy': strategy_name,
                    'reason': self._get_signal_reason(strategy_name, signal)
                }

        except Exception as e:
            print(f"전략 신호 조회 오류: {e}")
            return {'signal': 0, 'reason': f'오류: {str(e)}'}

    def _get_signal_reason(self, strategy_name: str, signal: int) -> str:
        """신호에 대한 설명 반환"""
        if signal == 1:
            reasons = {
                'RSI 전략': 'RSI 과매도 영역',
                'MACD 전략': 'MACD 골든크로스',
                'Bollinger Bands 전략': '볼린저 밴드 하단 터치'
            }
        elif signal == -1:
            reasons = {
                'RSI 전략': 'RSI 과매수 영역',
                'MACD 전략': 'MACD 데드크로스',
                'Bollinger Bands 전략': '볼린저 밴드 상단 터치'
            }
        else:
            return '신호 없음'

        return reasons.get(strategy_name, '신호 발생')

    def get_all_strategy_signals(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        모든 전략의 신호를 한번에 조회

        Args:
            data: OHLCV 데이터

        Returns:
            모든 전략의 신호 정보
        """
        strategies = [
            'RSI 전략',
            'MACD 전략',
            'Bollinger Bands 전략',
            '복합 전략',
            '변동성 돌파 전략'
        ]

        all_signals = {}

        for strategy in strategies:
            try:
                signal_info = self.get_strategy_signals(data, strategy)
                all_signals[strategy] = signal_info
            except Exception as e:
                print(f"{strategy} 신호 조회 오류: {e}")
                all_signals[strategy] = {'signal': 0, 'reason': f'오류: {str(e)}'}

        return all_signals

# 기존 코드와의 호환성을 위한 클래스 별칭
class CombinedStrategy(TradingStrategies):
    """기존 CombinedStrategy 클래스와의 호환성"""

    def analyze_rsi_signal(self, data: pd.DataFrame, params: Dict = None) -> int:
        """RSI 신호 분석 (호환성 메서드)"""
        return super().analyze_rsi_signal(data, params)

    def analyze_macd_signal(self, data: pd.DataFrame, params: Dict = None) -> int:
        """MACD 신호 분석 (호환성 메서드)"""
        return super().analyze_macd_signal(data, params)

    def analyze_bb_signal(self, data: pd.DataFrame, params: Dict = None) -> int:
        """볼린저 밴드 신호 분석 (호환성 메서드)"""
        return super().analyze_bollinger_bands_signal(data, params)

    def get_combined_signal(self, data: pd.DataFrame) -> Dict[str, Any]:
        """복합 신호 조회 (호환성 메서드)"""
        return super().analyze_combined_signal(data)

# 편의 함수들 (기존 코드와의 호환성)

def analyze_rsi_signal(data: pd.DataFrame) -> int:
    """RSI 신호 분석 (전역 함수)"""
    strategy = TradingStrategies()
    return strategy.analyze_rsi_signal(data)

def analyze_macd_signal(data: pd.DataFrame) -> int:
    """MACD 신호 분석 (전역 함수)"""
    strategy = TradingStrategies()
    return strategy.analyze_macd_signal(data)

def analyze_bb_signal(data: pd.DataFrame) -> int:
    """볼린저 밴드 신호 분석 (전역 함수)"""
    strategy = TradingStrategies()
    return strategy.analyze_bollinger_bands_signal(data)

def analyze_combined_signal(data: pd.DataFrame) -> Dict[str, Any]:
    """복합 신호 분석 (전역 함수)"""
    strategy = TradingStrategies()
    return strategy.analyze_combined_signal(data)

def analyze_trading_signal(data: pd.DataFrame, strategy_name: str) -> int:
    """선택된 전략에 따른 거래 신호 분석 (원본 호환성 함수)"""
    try:
        strategy = TradingStrategies()
        signal_info = strategy.get_strategy_signals(data, strategy_name)
        return signal_info.get('signal', 0)
    except:
        return 0