"""
전략 신뢰성 평가 시스템

각 트레이딩 전략의 신뢰도를 실시간으로 평가하고 점수를 계산합니다.
- 전략별 성공률 추적
- 시장 상황별 적합성 평가
- 신뢰도 점수 및 가중치 동적 조정
- 리스크 조정 수익률 계산
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path

class MarketCondition(Enum):
    """시장 상황"""
    TRENDING_UP = "상승 트렌드"
    TRENDING_DOWN = "하락 트렌드"
    SIDEWAYS = "횡보"
    HIGH_VOLATILITY = "고변동성"
    LOW_VOLATILITY = "저변동성"

@dataclass
class StrategyPerformance:
    """전략 성과 데이터"""
    strategy_name: str
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    avg_return: float
    max_drawdown: float
    sharpe_ratio: float
    sortino_ratio: float
    profit_factor: float
    reliability_score: float
    market_condition_performance: Dict[str, float]
    last_updated: datetime

@dataclass
class SignalReliability:
    """신호 신뢰성 정보"""
    signal_strength: float  # 0-100
    confidence_level: float  # 0-100
    market_alignment: float  # 시장 상황 적합도 0-100
    technical_confirmation: float  # 기술적 확인 0-100
    historical_accuracy: float  # 과거 정확도 0-100
    final_score: float  # 최종 신뢰도 점수 0-100
    risk_adjustment: float  # 리스크 조정 계수 0-1
    position_size_recommendation: float  # 권장 포지션 크기 %

class StrategyReliabilitySystem:
    """전략 신뢰성 평가 시스템"""

    def __init__(self, data_path: str = None):
        self.data_path = data_path or "data/strategy_performance.json"
        self.performance_history: Dict[str, StrategyPerformance] = {}
        self.market_analyzer = MarketConditionAnalyzer()
        self.load_performance_data()

        # 신뢰성 가중치 설정
        self.reliability_weights = {
            'win_rate': 0.25,
            'sharpe_ratio': 0.20,
            'profit_factor': 0.20,
            'max_drawdown': 0.15,
            'market_alignment': 0.15,
            'recent_performance': 0.05
        }

    def evaluate_strategy_reliability(self, strategy_name: str,
                                   current_market_data: pd.DataFrame,
                                   signal_data: Dict = None) -> SignalReliability:
        """전략 신뢰성 종합 평가"""
        try:
            # 1. 과거 성과 기반 평가
            historical_score = self._calculate_historical_reliability(strategy_name)

            # 2. 현재 시장 상황 분석
            market_condition = self.market_analyzer.analyze_market_condition(current_market_data)
            market_alignment = self._calculate_market_alignment(strategy_name, market_condition)

            # 3. 기술적 신호 확인
            technical_confirmation = self._evaluate_technical_confirmation(
                strategy_name, current_market_data, signal_data
            )

            # 4. 신호 강도 계산
            signal_strength = self._calculate_signal_strength(signal_data)

            # 5. 최종 신뢰도 점수 계산
            final_score = self._calculate_final_reliability_score(
                historical_score, market_alignment, technical_confirmation, signal_strength
            )

            # 6. 리스크 조정 및 포지션 크기 권장
            risk_adjustment = self._calculate_risk_adjustment(final_score, market_condition)
            position_recommendation = self._recommend_position_size(final_score, risk_adjustment)

            return SignalReliability(
                signal_strength=signal_strength,
                confidence_level=final_score,
                market_alignment=market_alignment,
                technical_confirmation=technical_confirmation,
                historical_accuracy=historical_score,
                final_score=final_score,
                risk_adjustment=risk_adjustment,
                position_size_recommendation=position_recommendation
            )

        except Exception as e:
            print(f"전략 신뢰성 평가 오류: {e}")
            return self._get_default_reliability()

    def _calculate_historical_reliability(self, strategy_name: str) -> float:
        """과거 성과 기반 신뢰도 계산"""
        if strategy_name not in self.performance_history:
            return 50.0  # 기본값

        perf = self.performance_history[strategy_name]

        # 성과 지표들을 0-100 점수로 정규화
        win_rate_score = min(100, perf.win_rate * 100)
        sharpe_score = min(100, max(0, (perf.sharpe_ratio + 2) / 4 * 100))  # -2~2를 0~100으로
        profit_factor_score = min(100, max(0, perf.profit_factor / 3 * 100))  # 0~3을 0~100으로
        drawdown_score = max(0, (1 - abs(perf.max_drawdown) / 50) * 100)  # 최대 50% 손실 기준

        # 가중 평균 계산
        weighted_score = (
            win_rate_score * self.reliability_weights['win_rate'] +
            sharpe_score * self.reliability_weights['sharpe_ratio'] +
            profit_factor_score * self.reliability_weights['profit_factor'] +
            drawdown_score * self.reliability_weights['max_drawdown']
        )

        return round(weighted_score, 2)

    def _calculate_market_alignment(self, strategy_name: str,
                                  market_condition: MarketCondition) -> float:
        """시장 상황과 전략 적합도 계산"""
        if strategy_name not in self.performance_history:
            return 50.0

        perf = self.performance_history[strategy_name]
        condition_performance = perf.market_condition_performance

        condition_key = market_condition.value
        if condition_key in condition_performance:
            # 해당 시장 상황에서의 과거 성과를 0-100으로 정규화
            raw_performance = condition_performance[condition_key]
            return min(100, max(0, (raw_performance + 50) * 2))  # -50%~50%를 0~100으로

        return 50.0  # 데이터 없으면 중간값

    def _evaluate_technical_confirmation(self, strategy_name: str,
                                       market_data: pd.DataFrame,
                                       signal_data: Dict = None) -> float:
        """기술적 지표 확인 점수"""
        try:
            from ..indicators.technical_analysis import TechnicalAnalysis
            ta = TechnicalAnalysis()

            # 기본 지표들 계산
            rsi = ta.calculate_rsi(market_data['close'])
            macd_data = ta.calculate_macd(market_data['close'])
            bb_data = ta.calculate_bollinger_bands(market_data['close'])

            confirmation_score = 0
            total_indicators = 0

            if not rsi.empty and len(rsi) > 0:
                current_rsi = rsi.iloc[-1]
                if not np.isnan(current_rsi):
                    # RSI 기반 확인 점수
                    if strategy_name == 'RSI 전략':
                        if current_rsi < 35 or current_rsi > 65:
                            confirmation_score += 80
                        else:
                            confirmation_score += 40
                    else:
                        # 다른 전략의 경우 RSI로 추가 확인
                        if 30 < current_rsi < 70:
                            confirmation_score += 60
                        else:
                            confirmation_score += 30
                    total_indicators += 1

            # MACD 확인
            macd_line = macd_data['macd']
            signal_line = macd_data['signal']

            if len(macd_line) >= 2 and len(signal_line) >= 2:
                current_macd = macd_line.iloc[-1]
                current_signal = signal_line.iloc[-1]
                prev_macd = macd_line.iloc[-2]
                prev_signal = signal_line.iloc[-2]

                if not any(np.isnan([current_macd, current_signal, prev_macd, prev_signal])):
                    # MACD 크로스오버 확인
                    if strategy_name == 'MACD 전략':
                        if ((current_macd > current_signal and prev_macd <= prev_signal) or
                            (current_macd < current_signal and prev_macd >= prev_signal)):
                            confirmation_score += 85
                        else:
                            confirmation_score += 45
                    else:
                        # 방향성 일치 확인
                        if current_macd > current_signal:
                            confirmation_score += 65
                        else:
                            confirmation_score += 35
                    total_indicators += 1

            # 볼린저 밴드 확인
            if not bb_data['upper'].empty and not bb_data['lower'].empty:
                current_price = market_data['close'].iloc[-1]
                current_upper = bb_data['upper'].iloc[-1]
                current_lower = bb_data['lower'].iloc[-1]
                current_middle = bb_data['middle'].iloc[-1]

                if not any(np.isnan([current_price, current_upper, current_lower, current_middle])):
                    bb_position = (current_price - current_lower) / (current_upper - current_lower)

                    if strategy_name == 'Bollinger Bands 전략':
                        if bb_position <= 0.1 or bb_position >= 0.9:
                            confirmation_score += 75
                        else:
                            confirmation_score += 35
                    else:
                        # 정상 범위 내 확인
                        if 0.2 <= bb_position <= 0.8:
                            confirmation_score += 60
                        else:
                            confirmation_score += 40
                    total_indicators += 1

            if total_indicators > 0:
                return round(confirmation_score / total_indicators, 2)
            else:
                return 50.0

        except Exception as e:
            print(f"기술적 확인 계산 오류: {e}")
            return 50.0

    def _calculate_signal_strength(self, signal_data: Dict = None) -> float:
        """신호 강도 계산"""
        if not signal_data:
            return 50.0

        try:
            # 신호 데이터에서 강도 관련 정보 추출
            signal_value = signal_data.get('signal', 0)
            confidence = signal_data.get('confidence', 50)

            # 신호 강도 기본 점수
            if abs(signal_value) == 1:
                base_strength = 70  # 명확한 신호
            elif signal_value == 0:
                base_strength = 30  # 신호 없음
            else:
                base_strength = 50  # 기본값

            # 신뢰도로 조정
            adjusted_strength = (base_strength + confidence) / 2

            return round(min(100, max(0, adjusted_strength)), 2)

        except Exception:
            return 50.0

    def _calculate_final_reliability_score(self, historical_score: float,
                                         market_alignment: float,
                                         technical_confirmation: float,
                                         signal_strength: float) -> float:
        """최종 신뢰도 점수 계산"""
        # 각 요소별 가중치
        weights = {
            'historical': 0.35,
            'market_alignment': 0.25,
            'technical': 0.25,
            'signal_strength': 0.15
        }

        final_score = (
            historical_score * weights['historical'] +
            market_alignment * weights['market_alignment'] +
            technical_confirmation * weights['technical'] +
            signal_strength * weights['signal_strength']
        )

        return round(min(100, max(0, final_score)), 2)

    def _calculate_risk_adjustment(self, reliability_score: float,
                                 market_condition: MarketCondition) -> float:
        """리스크 조정 계수 계산"""
        # 신뢰도 기반 조정
        base_adjustment = reliability_score / 100

        # 시장 조건별 추가 조정
        market_adjustments = {
            MarketCondition.HIGH_VOLATILITY: 0.7,
            MarketCondition.LOW_VOLATILITY: 1.1,
            MarketCondition.TRENDING_UP: 1.0,
            MarketCondition.TRENDING_DOWN: 0.8,
            MarketCondition.SIDEWAYS: 0.9
        }

        market_factor = market_adjustments.get(market_condition, 1.0)

        final_adjustment = base_adjustment * market_factor
        return round(min(1.0, max(0.1, final_adjustment)), 3)

    def _recommend_position_size(self, reliability_score: float,
                               risk_adjustment: float) -> float:
        """권장 포지션 크기 계산"""
        # 기본 포지션 크기 (최대 10%)
        max_position = 10.0

        # 신뢰도와 리스크 조정을 반영
        recommended_size = max_position * (reliability_score / 100) * risk_adjustment

        # 최소 1%, 최대 15% 제한
        return round(min(15.0, max(1.0, recommended_size)), 1)

    def update_strategy_performance(self, strategy_name: str, trade_result: Dict):
        """전략 성과 업데이트"""
        try:
            if strategy_name not in self.performance_history:
                self.performance_history[strategy_name] = StrategyPerformance(
                    strategy_name=strategy_name,
                    total_trades=0,
                    winning_trades=0,
                    losing_trades=0,
                    win_rate=0.0,
                    avg_return=0.0,
                    max_drawdown=0.0,
                    sharpe_ratio=0.0,
                    sortino_ratio=0.0,
                    profit_factor=0.0,
                    reliability_score=50.0,
                    market_condition_performance={},
                    last_updated=datetime.now()
                )

            perf = self.performance_history[strategy_name]

            # 거래 결과 반영
            perf.total_trades += 1

            if trade_result.get('return_pct', 0) > 0:
                perf.winning_trades += 1
            else:
                perf.losing_trades += 1

            # 승률 업데이트
            perf.win_rate = perf.winning_trades / perf.total_trades

            # 평균 수익률 업데이트 (단순화)
            return_pct = trade_result.get('return_pct', 0)
            perf.avg_return = (perf.avg_return * (perf.total_trades - 1) + return_pct) / perf.total_trades

            # 최대 손실 업데이트
            if return_pct < perf.max_drawdown:
                perf.max_drawdown = return_pct

            # 샤프 비율 계산 (단순화된 버전)
            if perf.total_trades >= 10:
                perf.sharpe_ratio = perf.avg_return / max(0.1, abs(perf.max_drawdown))

            # 수익 팩터 계산
            if perf.losing_trades > 0:
                avg_win = sum([r for r in trade_result.get('all_returns', []) if r > 0]) / max(1, perf.winning_trades)
                avg_loss = abs(sum([r for r in trade_result.get('all_returns', []) if r < 0])) / perf.losing_trades
                perf.profit_factor = avg_win / max(0.1, avg_loss)

            # 신뢰도 점수 재계산
            perf.reliability_score = self._calculate_strategy_reliability_score(perf)

            perf.last_updated = datetime.now()

            # 데이터 저장
            self.save_performance_data()

        except Exception as e:
            print(f"성과 업데이트 오류: {e}")

    def _calculate_strategy_reliability_score(self, perf: StrategyPerformance) -> float:
        """전략 신뢰도 점수 재계산"""
        if perf.total_trades < 5:
            return 50.0  # 충분한 데이터 없음

        # 각 지표를 0-100으로 정규화
        win_rate_score = perf.win_rate * 100
        sharpe_score = min(100, max(0, (perf.sharpe_ratio + 1) / 3 * 100))
        profit_factor_score = min(100, perf.profit_factor / 2 * 100)
        drawdown_score = max(0, (1 - abs(perf.max_drawdown) / 30) * 100)

        # 거래 수 가중치 (더 많은 거래일수록 신뢰도 증가)
        trade_weight = min(1.0, perf.total_trades / 50)

        base_score = (
            win_rate_score * 0.3 +
            sharpe_score * 0.25 +
            profit_factor_score * 0.25 +
            drawdown_score * 0.2
        )

        final_score = base_score * trade_weight + 50 * (1 - trade_weight)

        return round(min(100, max(0, final_score)), 2)

    def get_strategy_rankings(self) -> List[Tuple[str, float]]:
        """전략별 신뢰도 순위 반환"""
        rankings = []
        for strategy_name, perf in self.performance_history.items():
            rankings.append((strategy_name, perf.reliability_score))

        rankings.sort(key=lambda x: x[1], reverse=True)
        return rankings

    def _get_default_reliability(self) -> SignalReliability:
        """기본 신뢰성 객체 반환"""
        return SignalReliability(
            signal_strength=50.0,
            confidence_level=50.0,
            market_alignment=50.0,
            technical_confirmation=50.0,
            historical_accuracy=50.0,
            final_score=50.0,
            risk_adjustment=0.5,
            position_size_recommendation=3.0
        )

    def load_performance_data(self):
        """성과 데이터 로드"""
        try:
            if Path(self.data_path).exists():
                with open(self.data_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                for strategy_name, perf_dict in data.items():
                    self.performance_history[strategy_name] = StrategyPerformance(
                        **perf_dict,
                        last_updated=datetime.fromisoformat(perf_dict['last_updated'])
                    )
        except Exception as e:
            print(f"성과 데이터 로드 오류: {e}")

    def save_performance_data(self):
        """성과 데이터 저장"""
        try:
            Path(self.data_path).parent.mkdir(parents=True, exist_ok=True)

            data = {}
            for strategy_name, perf in self.performance_history.items():
                perf_dict = {
                    'strategy_name': perf.strategy_name,
                    'total_trades': perf.total_trades,
                    'winning_trades': perf.winning_trades,
                    'losing_trades': perf.losing_trades,
                    'win_rate': perf.win_rate,
                    'avg_return': perf.avg_return,
                    'max_drawdown': perf.max_drawdown,
                    'sharpe_ratio': perf.sharpe_ratio,
                    'sortino_ratio': perf.sortino_ratio,
                    'profit_factor': perf.profit_factor,
                    'reliability_score': perf.reliability_score,
                    'market_condition_performance': perf.market_condition_performance,
                    'last_updated': perf.last_updated.isoformat()
                }
                data[strategy_name] = perf_dict

            with open(self.data_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"성과 데이터 저장 오류: {e}")

class MarketConditionAnalyzer:
    """시장 상황 분석기"""

    def analyze_market_condition(self, data: pd.DataFrame) -> MarketCondition:
        """현재 시장 상황 분석"""
        try:
            if len(data) < 20:
                return MarketCondition.SIDEWAYS

            # 변동성 계산 (20일 표준편차)
            returns = data['close'].pct_change()
            volatility = returns.rolling(20).std().iloc[-1] * np.sqrt(252)  # 연환산

            # 트렌드 분석 (20일 이동평균 기울기)
            sma_20 = data['close'].rolling(20).mean()
            trend_slope = (sma_20.iloc[-1] - sma_20.iloc[-10]) / sma_20.iloc[-10]

            # 시장 상황 판단
            if volatility > 0.4:  # 40% 이상 변동성
                return MarketCondition.HIGH_VOLATILITY
            elif volatility < 0.15:  # 15% 미만 변동성
                return MarketCondition.LOW_VOLATILITY
            elif trend_slope > 0.05:  # 5% 이상 상승
                return MarketCondition.TRENDING_UP
            elif trend_slope < -0.05:  # 5% 이상 하락
                return MarketCondition.TRENDING_DOWN
            else:
                return MarketCondition.SIDEWAYS

        except Exception as e:
            print(f"시장 상황 분석 오류: {e}")
            return MarketCondition.SIDEWAYS

# 편의 함수들
def get_strategy_reliability(strategy_name: str, market_data: pd.DataFrame,
                           signal_data: Dict = None) -> SignalReliability:
    """전략 신뢰성 평가 (전역 함수)"""
    system = StrategyReliabilitySystem()
    return system.evaluate_strategy_reliability(strategy_name, market_data, signal_data)

def update_strategy_performance(strategy_name: str, trade_result: Dict):
    """전략 성과 업데이트 (전역 함수)"""
    system = StrategyReliabilitySystem()
    system.update_strategy_performance(strategy_name, trade_result)

def get_all_strategy_rankings() -> List[Tuple[str, float]]:
    """모든 전략 신뢰도 순위 반환 (전역 함수)"""
    system = StrategyReliabilitySystem()
    return system.get_strategy_rankings()