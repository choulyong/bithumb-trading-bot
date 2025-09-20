"""
적응형 전략 관리자

시장 변동성과 상황에 따라 전략 가중치를 동적으로 조정합니다.
- 시장 상황별 전략 성과 분석
- 변동성 기반 전략 가중치 조정
- 실시간 전략 포트폴리오 최적화
- 리스크 패리티 모델 적용
- 동적 포지션 크기 조정
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path

class MarketRegime(Enum):
    """시장 상태"""
    BULL_LOW_VOL = "상승_저변동"
    BULL_HIGH_VOL = "상승_고변동"
    BEAR_LOW_VOL = "하락_저변동"
    BEAR_HIGH_VOL = "하락_고변동"
    SIDEWAYS_LOW_VOL = "횡보_저변동"
    SIDEWAYS_HIGH_VOL = "횡보_고변동"
    CRISIS = "위기"
    RECOVERY = "회복"

@dataclass
class StrategyWeight:
    """전략 가중치"""
    strategy_name: str
    base_weight: float
    current_weight: float
    performance_score: float
    volatility_score: float
    market_alignment_score: float
    confidence_level: float
    last_updated: datetime

@dataclass
class MarketState:
    """시장 상태 정보"""
    regime: MarketRegime
    volatility_level: float
    trend_strength: float
    momentum: float
    volume_profile: float
    correlation_stability: float
    regime_duration: int
    regime_confidence: float

class AdaptiveStrategyManager:
    """적응형 전략 관리자"""

    def __init__(self, rebalance_frequency: int = 24):  # 24시간마다 재조정
        self.rebalance_frequency = rebalance_frequency
        self.strategies = [
            'RSI 전략',
            'MACD 전략',
            'Bollinger Bands 전략',
            '복합 전략',
            '변동성 돌파 전략'
        ]

        # 전략별 기본 가중치
        self.base_weights = {
            'RSI 전략': 0.20,
            'MACD 전략': 0.20,
            'Bollinger Bands 전략': 0.20,
            '복합 전략': 0.25,
            '변동성 돌파 전략': 0.15
        }

        # 시장 상황별 전략 선호도
        self.regime_preferences = {
            MarketRegime.BULL_LOW_VOL: {
                'RSI 전략': 1.2,
                'MACD 전략': 1.3,
                'Bollinger Bands 전략': 0.8,
                '복합 전략': 1.1,
                '변동성 돌파 전략': 0.7
            },
            MarketRegime.BULL_HIGH_VOL: {
                'RSI 전략': 0.9,
                'MACD 전략': 1.1,
                'Bollinger Bands 전략': 1.3,
                '복합 전략': 1.2,
                '변동성 돌파 전략': 1.4
            },
            MarketRegime.BEAR_LOW_VOL: {
                'RSI 전략': 1.3,
                'MACD 전략': 1.2,
                'Bollinger Bands 전략': 1.1,
                '복합 전략': 1.0,
                '변동성 돌파 전략': 0.6
            },
            MarketRegime.BEAR_HIGH_VOL: {
                'RSI 전략': 1.4,
                'MACD 전략': 0.8,
                'Bollinger Bands 전략': 1.3,
                '복합 전략': 1.1,
                '변동성 돌파 전략': 0.5
            },
            MarketRegime.SIDEWAYS_LOW_VOL: {
                'RSI 전략': 1.1,
                'MACD 전략': 0.7,
                'Bollinger Bands 전략': 1.4,
                '복합 전략': 1.0,
                '변동성 돌파 전략': 0.8
            },
            MarketRegime.SIDEWAYS_HIGH_VOL: {
                'RSI 전략': 1.2,
                'MACD 전략': 0.8,
                'Bollinger Bands 전략': 1.3,
                '복합 전략': 1.1,
                '변동성 돌파 전략': 1.2
            },
            MarketRegime.CRISIS: {
                'RSI 전략': 1.5,
                'MACD 전략': 0.5,
                'Bollinger Bands 전략': 1.2,
                '복합 전략': 0.8,
                '변동성 돌파 전략': 0.3
            },
            MarketRegime.RECOVERY: {
                'RSI 전략': 1.1,
                'MACD 전략': 1.4,
                'Bollinger Bands 전략': 0.9,
                '복합 전략': 1.2,
                '변동성 돌파 전략': 1.3
            }
        }

        # 가중치 이력 저장
        self.weight_history: List[Dict[str, StrategyWeight]] = []
        self.market_state_history: List[MarketState] = []

        # 설정
        self.max_weight = 0.4  # 단일 전략 최대 가중치
        self.min_weight = 0.05  # 단일 전략 최소 가중치
        self.volatility_threshold_high = 0.4  # 고변동성 기준
        self.volatility_threshold_low = 0.15  # 저변동성 기준

        # 데이터 저장 경로
        self.data_path = "data/adaptive_strategy"
        Path(self.data_path).mkdir(parents=True, exist_ok=True)

    def update_strategy_weights(self, market_data: pd.DataFrame,
                              strategy_performances: Dict[str, Dict] = None) -> Dict[str, float]:
        """전략 가중치 업데이트"""
        try:
            # 1. 현재 시장 상태 분석
            current_market_state = self.analyze_market_state(market_data)

            # 2. 전략별 성과 점수 계산
            performance_scores = self._calculate_strategy_performance_scores(strategy_performances)

            # 3. 변동성 점수 계산
            volatility_scores = self._calculate_volatility_scores(current_market_state)

            # 4. 시장 적합성 점수 계산
            alignment_scores = self._calculate_market_alignment_scores(current_market_state)

            # 5. 최적 가중치 계산
            optimal_weights = self._optimize_strategy_weights(
                current_market_state,
                performance_scores,
                volatility_scores,
                alignment_scores
            )

            # 6. 가중치 이력 저장
            self._save_weight_update(
                optimal_weights,
                performance_scores,
                volatility_scores,
                alignment_scores
            )

            # 7. 시장 상태 이력 저장
            self.market_state_history.append(current_market_state)

            print(f"전략 가중치 업데이트 완료 - 시장 상태: {current_market_state.regime.value}")

            return optimal_weights

        except Exception as e:
            print(f"전략 가중치 업데이트 오류: {e}")
            return self.base_weights.copy()

    def analyze_market_state(self, market_data: pd.DataFrame) -> MarketState:
        """시장 상태 분석"""
        try:
            if len(market_data) < 50:
                return self._get_default_market_state()

            # 변동성 계산
            returns = market_data['close'].pct_change()
            volatility = returns.rolling(20).std().iloc[-1] * np.sqrt(252)

            # 트렌드 강도 계산
            sma_20 = market_data['close'].rolling(20).mean()
            sma_50 = market_data['close'].rolling(50).mean()

            trend_strength = abs((sma_20.iloc[-1] - sma_50.iloc[-1]) / sma_50.iloc[-1])

            # 트렌드 방향
            trend_direction = 1 if sma_20.iloc[-1] > sma_50.iloc[-1] else -1

            # 모멘텀 계산
            momentum = (market_data['close'].iloc[-1] - market_data['close'].iloc[-10]) / market_data['close'].iloc[-10]

            # 거래량 프로필
            volume_ma = market_data['volume'].rolling(20).mean()
            volume_profile = market_data['volume'].iloc[-1] / volume_ma.iloc[-1] if 'volume' in market_data.columns else 1.0

            # 시장 상태 분류
            regime = self._classify_market_regime(volatility, trend_direction, trend_strength, momentum)

            # 상관관계 안정성 (단순화)
            correlation_stability = 0.5  # 실제로는 다중 자산 간 상관관계 변화 분석

            # 체제 지속 기간 추정
            regime_duration = self._estimate_regime_duration()

            # 체제 신뢰도
            regime_confidence = self._calculate_regime_confidence(volatility, trend_strength, momentum)

            return MarketState(
                regime=regime,
                volatility_level=round(volatility, 3),
                trend_strength=round(trend_strength, 3),
                momentum=round(momentum, 3),
                volume_profile=round(volume_profile, 2),
                correlation_stability=correlation_stability,
                regime_duration=regime_duration,
                regime_confidence=round(regime_confidence, 2)
            )

        except Exception as e:
            print(f"시장 상태 분석 오류: {e}")
            return self._get_default_market_state()

    def _classify_market_regime(self, volatility: float, trend_direction: int,
                              trend_strength: float, momentum: float) -> MarketRegime:
        """시장 체제 분류"""
        # 위기 상황 체크
        if volatility > 0.8 or abs(momentum) > 0.3:
            return MarketRegime.CRISIS

        # 회복 상황 체크
        if trend_direction > 0 and momentum > 0.1 and volatility > 0.3:
            return MarketRegime.RECOVERY

        # 변동성 레벨 분류
        is_high_vol = volatility > self.volatility_threshold_high
        is_low_vol = volatility < self.volatility_threshold_low

        # 트렌드 강도 기반 분류
        if trend_strength > 0.05:  # 명확한 트렌드
            if trend_direction > 0:  # 상승 트렌드
                return MarketRegime.BULL_HIGH_VOL if is_high_vol else MarketRegime.BULL_LOW_VOL
            else:  # 하락 트렌드
                return MarketRegime.BEAR_HIGH_VOL if is_high_vol else MarketRegime.BEAR_LOW_VOL
        else:  # 횡보
            return MarketRegime.SIDEWAYS_HIGH_VOL if is_high_vol else MarketRegime.SIDEWAYS_LOW_VOL

    def _calculate_strategy_performance_scores(self,
                                             strategy_performances: Dict[str, Dict] = None) -> Dict[str, float]:
        """전략별 성과 점수 계산"""
        scores = {}

        if not strategy_performances:
            # 기본 점수 (균등)
            for strategy in self.strategies:
                scores[strategy] = 50.0
            return scores

        for strategy in self.strategies:
            if strategy in strategy_performances:
                perf = strategy_performances[strategy]

                # 각 지표별 점수 계산
                win_rate_score = perf.get('win_rate', 50)
                return_score = min(100, max(0, (perf.get('avg_return', 0) + 10) * 5))  # -10%~10%를 0~100으로
                sharpe_score = min(100, max(0, (perf.get('sharpe_ratio', 0) + 2) * 25))  # -2~2를 0~100으로

                # 가중 평균
                total_score = (
                    win_rate_score * 0.4 +
                    return_score * 0.3 +
                    sharpe_score * 0.3
                )

                scores[strategy] = round(total_score, 1)
            else:
                scores[strategy] = 50.0

        return scores

    def _calculate_volatility_scores(self, market_state: MarketState) -> Dict[str, float]:
        """변동성 기반 점수 계산"""
        scores = {}
        volatility = market_state.volatility_level

        # 전략별 변동성 선호도
        volatility_preferences = {
            'RSI 전략': 0.3,  # 중간 변동성 선호
            'MACD 전략': 0.25,  # 낮은 변동성 선호
            'Bollinger Bands 전략': 0.4,  # 높은 변동성 선호
            '복합 전략': 0.3,  # 중간 변동성 선호
            '변동성 돌파 전략': 0.5  # 매우 높은 변동성 선호
        }

        for strategy in self.strategies:
            preferred_vol = volatility_preferences.get(strategy, 0.3)

            # 현재 변동성과 선호 변동성의 차이 기반 점수
            vol_diff = abs(volatility - preferred_vol)
            score = max(0, 100 - vol_diff * 200)  # 차이가 클수록 점수 감소

            scores[strategy] = round(score, 1)

        return scores

    def _calculate_market_alignment_scores(self, market_state: MarketState) -> Dict[str, float]:
        """시장 적합성 점수 계산"""
        scores = {}
        regime = market_state.regime

        if regime in self.regime_preferences:
            preferences = self.regime_preferences[regime]

            for strategy in self.strategies:
                preference_multiplier = preferences.get(strategy, 1.0)

                # 선호도를 0-100 점수로 변환
                base_score = 50
                adjustment = (preference_multiplier - 1.0) * 50

                final_score = base_score + adjustment
                scores[strategy] = round(min(100, max(0, final_score)), 1)
        else:
            # 기본 점수
            for strategy in self.strategies:
                scores[strategy] = 50.0

        return scores

    def _optimize_strategy_weights(self, market_state: MarketState,
                                 performance_scores: Dict[str, float],
                                 volatility_scores: Dict[str, float],
                                 alignment_scores: Dict[str, float]) -> Dict[str, float]:
        """전략 가중치 최적화"""
        try:
            # 종합 점수 계산
            combined_scores = {}

            for strategy in self.strategies:
                performance_score = performance_scores.get(strategy, 50)
                volatility_score = volatility_scores.get(strategy, 50)
                alignment_score = alignment_scores.get(strategy, 50)

                # 가중 평균 (시장 적합성에 더 높은 가중치)
                combined_score = (
                    performance_score * 0.3 +
                    volatility_score * 0.2 +
                    alignment_score * 0.5
                )

                combined_scores[strategy] = combined_score

            # 점수를 가중치로 변환
            total_score = sum(combined_scores.values())
            raw_weights = {}

            for strategy in self.strategies:
                if total_score > 0:
                    raw_weights[strategy] = combined_scores[strategy] / total_score
                else:
                    raw_weights[strategy] = self.base_weights[strategy]

            # 가중치 제약 적용
            constrained_weights = self._apply_weight_constraints(raw_weights)

            # 리스크 패리티 조정 (선택적)
            if market_state.volatility_level > 0.5:  # 고변동성 시장에서만
                constrained_weights = self._apply_risk_parity_adjustment(constrained_weights, market_state)

            return constrained_weights

        except Exception as e:
            print(f"가중치 최적화 오류: {e}")
            return self.base_weights.copy()

    def _apply_weight_constraints(self, weights: Dict[str, float]) -> Dict[str, float]:
        """가중치 제약 조건 적용"""
        constrained = {}

        # 최대/최소 제약 적용
        for strategy, weight in weights.items():
            constrained[strategy] = min(self.max_weight, max(self.min_weight, weight))

        # 정규화 (합계가 1이 되도록)
        total_weight = sum(constrained.values())
        if total_weight > 0:
            for strategy in constrained:
                constrained[strategy] = constrained[strategy] / total_weight

        return constrained

    def _apply_risk_parity_adjustment(self, weights: Dict[str, float],
                                    market_state: MarketState) -> Dict[str, float]:
        """리스크 패리티 조정"""
        try:
            # 단순화된 리스크 패리티 (실제로는 각 전략의 변동성 데이터 필요)
            strategy_volatilities = {
                'RSI 전략': 0.15,
                'MACD 전략': 0.12,
                'Bollinger Bands 전략': 0.18,
                '복합 전략': 0.14,
                '변동성 돌파 전략': 0.22
            }

            # 변동성 역수를 가중치로 사용
            inverse_vol_weights = {}
            total_inverse_vol = 0

            for strategy in self.strategies:
                vol = strategy_volatilities.get(strategy, 0.15)
                inverse_vol = 1 / vol
                inverse_vol_weights[strategy] = inverse_vol
                total_inverse_vol += inverse_vol

            # 정규화
            risk_parity_weights = {}
            for strategy in self.strategies:
                risk_parity_weights[strategy] = inverse_vol_weights[strategy] / total_inverse_vol

            # 기존 가중치와 리스크 패리티 가중치의 혼합
            blend_factor = 0.3  # 30% 리스크 패리티, 70% 성과 기반

            blended_weights = {}
            for strategy in self.strategies:
                blended_weights[strategy] = (
                    weights[strategy] * (1 - blend_factor) +
                    risk_parity_weights[strategy] * blend_factor
                )

            return blended_weights

        except Exception as e:
            print(f"리스크 패리티 조정 오류: {e}")
            return weights

    def calculate_position_size_multiplier(self, market_state: MarketState = None) -> float:
        """포지션 크기 배수 계산"""
        try:
            if not market_state:
                return 1.0

            # 변동성 기반 조정
            vol_adjustment = 1.0
            if market_state.volatility_level > 0.4:
                vol_adjustment = 0.7  # 고변동성 시 포지션 크기 감소
            elif market_state.volatility_level < 0.15:
                vol_adjustment = 1.2  # 저변동성 시 포지션 크기 증가

            # 체제 기반 조정
            regime_adjustments = {
                MarketRegime.BULL_LOW_VOL: 1.1,
                MarketRegime.BULL_HIGH_VOL: 0.9,
                MarketRegime.BEAR_LOW_VOL: 0.8,
                MarketRegime.BEAR_HIGH_VOL: 0.6,
                MarketRegime.SIDEWAYS_LOW_VOL: 1.0,
                MarketRegime.SIDEWAYS_HIGH_VOL: 0.8,
                MarketRegime.CRISIS: 0.4,
                MarketRegime.RECOVERY: 1.3
            }

            regime_adjustment = regime_adjustments.get(market_state.regime, 1.0)

            # 신뢰도 기반 조정
            confidence_adjustment = market_state.regime_confidence / 100

            # 최종 배수 계산
            final_multiplier = vol_adjustment * regime_adjustment * confidence_adjustment

            # 제한 (0.2배 ~ 1.5배)
            return round(min(1.5, max(0.2, final_multiplier)), 2)

        except Exception:
            return 1.0

    def get_strategy_recommendations(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """전략 추천 정보 반환"""
        try:
            market_state = self.analyze_market_state(market_data)
            optimal_weights = self.update_strategy_weights(market_data)
            position_multiplier = self.calculate_position_size_multiplier(market_state)

            # 상위 3개 전략 선택
            sorted_strategies = sorted(optimal_weights.items(), key=lambda x: x[1], reverse=True)
            top_strategies = sorted_strategies[:3]

            recommendations = {
                'market_state': {
                    'regime': market_state.regime.value,
                    'volatility': market_state.volatility_level,
                    'trend_strength': market_state.trend_strength,
                    'confidence': market_state.regime_confidence
                },
                'strategy_weights': optimal_weights,
                'top_strategies': [
                    {'strategy': name, 'weight': round(weight * 100, 1)}
                    for name, weight in top_strategies
                ],
                'position_size_multiplier': position_multiplier,
                'risk_level': self._assess_current_risk_level(market_state),
                'trading_advice': self._generate_trading_advice(market_state, optimal_weights)
            }

            return recommendations

        except Exception as e:
            print(f"전략 추천 생성 오류: {e}")
            return {}

    def _assess_current_risk_level(self, market_state: MarketState) -> str:
        """현재 리스크 레벨 평가"""
        if market_state.regime == MarketRegime.CRISIS:
            return "매우 높음"
        elif market_state.volatility_level > 0.5:
            return "높음"
        elif market_state.volatility_level > 0.3:
            return "보통"
        elif market_state.volatility_level > 0.15:
            return "낮음"
        else:
            return "매우 낮음"

    def _generate_trading_advice(self, market_state: MarketState,
                               optimal_weights: Dict[str, float]) -> List[str]:
        """거래 조언 생성"""
        advice = []

        # 시장 상태 기반 조언
        if market_state.regime == MarketRegime.CRISIS:
            advice.append("위기 상황 - 포지션 크기를 대폭 줄이고 방어적 전략 사용")
        elif market_state.regime == MarketRegime.RECOVERY:
            advice.append("회복 국면 - 점진적 포지션 확대 고려")
        elif "HIGH_VOL" in market_state.regime.value:
            advice.append("고변동성 구간 - 리스크 관리 강화 필요")
        elif "LOW_VOL" in market_state.regime.value:
            advice.append("저변동성 구간 - 포지션 크기 확대 가능")

        # 전략 가중치 기반 조언
        dominant_strategy = max(optimal_weights.items(), key=lambda x: x[1])
        if dominant_strategy[1] > 0.35:
            advice.append(f"{dominant_strategy[0]}이 현재 최적 전략으로 권장됨")

        # 변동성 기반 조언
        if market_state.volatility_level > 0.6:
            advice.append("극고변동성 - 스톱로스 설정 필수")
        elif market_state.volatility_level < 0.1:
            advice.append("극저변동성 - 브레이크아웃 전략 유리")

        return advice

    def _save_weight_update(self, weights: Dict[str, float],
                          performance_scores: Dict[str, float],
                          volatility_scores: Dict[str, float],
                          alignment_scores: Dict[str, float]):
        """가중치 업데이트 이력 저장"""
        try:
            weight_record = {}
            current_time = datetime.now()

            for strategy in self.strategies:
                weight_record[strategy] = StrategyWeight(
                    strategy_name=strategy,
                    base_weight=self.base_weights[strategy],
                    current_weight=weights.get(strategy, 0),
                    performance_score=performance_scores.get(strategy, 50),
                    volatility_score=volatility_scores.get(strategy, 50),
                    market_alignment_score=alignment_scores.get(strategy, 50),
                    confidence_level=80,  # 기본값
                    last_updated=current_time
                )

            self.weight_history.append(weight_record)

            # 최근 100개 기록만 유지
            if len(self.weight_history) > 100:
                self.weight_history = self.weight_history[-100:]

        except Exception as e:
            print(f"가중치 이력 저장 오류: {e}")

    def _estimate_regime_duration(self) -> int:
        """체제 지속 기간 추정"""
        if len(self.market_state_history) < 2:
            return 1

        # 최근 체제 변화 확인
        current_regime = self.market_state_history[-1].regime if self.market_state_history else None
        duration = 1

        for state in reversed(self.market_state_history[:-1]):
            if state.regime == current_regime:
                duration += 1
            else:
                break

        return duration

    def _calculate_regime_confidence(self, volatility: float,
                                   trend_strength: float, momentum: float) -> float:
        """체제 신뢰도 계산"""
        # 단순화된 신뢰도 계산
        vol_confidence = 100 - abs(volatility - 0.3) * 200  # 0.3 근처에서 최대
        trend_confidence = min(100, trend_strength * 1000)
        momentum_confidence = 100 - abs(momentum) * 200

        avg_confidence = (vol_confidence + trend_confidence + momentum_confidence) / 3
        return max(0, min(100, avg_confidence))

    def _get_default_market_state(self) -> MarketState:
        """기본 시장 상태 반환"""
        return MarketState(
            regime=MarketRegime.SIDEWAYS_LOW_VOL,
            volatility_level=0.2,
            trend_strength=0.1,
            momentum=0.0,
            volume_profile=1.0,
            correlation_stability=0.5,
            regime_duration=1,
            regime_confidence=50.0
        )

# 편의 함수들
def get_adaptive_strategy_weights(market_data: pd.DataFrame,
                                strategy_performances: Dict[str, Dict] = None) -> Dict[str, float]:
    """적응형 전략 가중치 조회 (전역 함수)"""
    manager = AdaptiveStrategyManager()
    return manager.update_strategy_weights(market_data, strategy_performances)

def get_market_regime(market_data: pd.DataFrame) -> str:
    """현재 시장 체제 조회 (전역 함수)"""
    manager = AdaptiveStrategyManager()
    market_state = manager.analyze_market_state(market_data)
    return market_state.regime.value

def get_position_size_recommendation(market_data: pd.DataFrame) -> float:
    """포지션 크기 추천 (전역 함수)"""
    manager = AdaptiveStrategyManager()
    market_state = manager.analyze_market_state(market_data)
    return manager.calculate_position_size_multiplier(market_state)

def get_trading_recommendations(market_data: pd.DataFrame) -> Dict[str, Any]:
    """종합 거래 추천 (전역 함수)"""
    manager = AdaptiveStrategyManager()
    return manager.get_strategy_recommendations(market_data)