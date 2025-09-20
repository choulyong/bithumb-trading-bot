#!/usr/bin/env python3
"""
AI Trading Signal Generator - 실전 매매 신호 생성기

이 모듈은 차트 분석을 바탕으로 구체적인 매매 신호를 생성합니다:
- 확률 기반 매수/매도 신호
- 구체적인 진입가/목표가/손절가
- 미래 가격 예측 및 시나리오
- 리스크 분석 및 포지션 크기 제안
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import logging

from .chart_analysis_agent import ChartAnalysisAgent, PatternType, TrendDirection

class SignalStrength(Enum):
    """신호 강도"""
    VERY_STRONG = "매우 강함"
    STRONG = "강함"
    MODERATE = "보통"
    WEAK = "약함"
    VERY_WEAK = "매우 약함"

class SignalType(Enum):
    """신호 타입"""
    STRONG_BUY = "강력 매수"
    BUY = "매수"
    HOLD = "보유"
    SELL = "매도"
    STRONG_SELL = "강력 매도"

@dataclass
class TradingSignal:
    """트레이딩 신호"""
    symbol: str
    signal_type: SignalType
    probability: float  # 0-100%
    confidence: float   # 0-100%

    # 가격 정보
    current_price: float
    entry_price: float
    target_price_1: float
    target_price_2: float
    target_price_3: float
    stop_loss: float

    # 예측 정보
    expected_return: float  # 예상 수익률 (%)
    expected_timeframe: str  # 예상 기간
    risk_level: str

    # 포지션 정보
    suggested_position_size: float  # 제안 포지션 크기 (%)
    max_risk_per_trade: float  # 거래당 최대 리스크 (%)

    # 근거 정보
    main_reasons: List[str]
    supporting_factors: List[str]
    risk_factors: List[str]

    # 시나리오 분석
    bull_scenario: Dict[str, Any]
    bear_scenario: Dict[str, Any]
    base_scenario: Dict[str, Any]

    timestamp: datetime

@dataclass
class MarketInsight:
    """시장 인사이트"""
    symbol: str
    market_sentiment: str
    trend_analysis: str
    key_levels: Dict[str, float]
    volume_analysis: str
    momentum_status: str
    forecast_summary: str
    action_recommendation: str

class TradingSignalGenerator:
    """AI 트레이딩 신호 생성기"""

    def __init__(self):
        self.chart_agent = ChartAnalysisAgent()
        self.logger = logging.getLogger(__name__)

        # 신호 생성 파라미터
        self.min_signal_confidence = 60  # 최소 신호 신뢰도
        self.risk_per_trade = 2.0  # 기본 거래당 리스크 (%)
        self.max_position_size = 10.0  # 최대 포지션 크기 (%)

    def generate_trading_signal(self, symbol: str, timeframes: List[str] = None) -> TradingSignal:
        """종합 트레이딩 신호 생성"""
        if timeframes is None:
            timeframes = ['1h', '4h']

        try:
            # 1. 차트 분석 수행
            analysis_result = self.chart_agent.analyze_comprehensive_chart(symbol, timeframes)

            if 'error' in analysis_result:
                raise Exception(f"차트 분석 오류: {analysis_result['error']}")

            # 2. 현재 가격 정보 가져오기
            current_price = self._get_current_price(symbol, analysis_result)

            # 3. 신호 확률 계산
            signal_probability, signal_type = self._calculate_signal_probability(analysis_result)

            # 4. 가격 목표 계산
            price_targets = self._calculate_price_targets(
                current_price, signal_type, analysis_result
            )

            # 5. 리스크 분석
            risk_analysis = self._analyze_risk(analysis_result, signal_type)

            # 6. 포지션 크기 계산
            position_size = self._calculate_position_size(signal_probability, risk_analysis)

            # 7. 근거 및 시나리오 생성
            reasoning = self._generate_reasoning(analysis_result, signal_type)
            scenarios = self._generate_scenarios(current_price, signal_type, analysis_result)

            # 8. 신호 생성
            trading_signal = TradingSignal(
                symbol=symbol,
                signal_type=signal_type,
                probability=signal_probability,
                confidence=self._calculate_confidence(analysis_result),

                current_price=current_price,
                entry_price=price_targets['entry'],
                target_price_1=price_targets['target_1'],
                target_price_2=price_targets['target_2'],
                target_price_3=price_targets['target_3'],
                stop_loss=price_targets['stop_loss'],

                expected_return=self._calculate_expected_return(price_targets),
                expected_timeframe=self._estimate_timeframe(analysis_result),
                risk_level=risk_analysis['level'],

                suggested_position_size=position_size,
                max_risk_per_trade=self.risk_per_trade,

                main_reasons=reasoning['main'],
                supporting_factors=reasoning['supporting'],
                risk_factors=reasoning['risks'],

                bull_scenario=scenarios['bull'],
                bear_scenario=scenarios['bear'],
                base_scenario=scenarios['base'],

                timestamp=datetime.now()
            )

            return trading_signal

        except Exception as e:
            self.logger.error(f"Trading signal generation error for {symbol}: {e}")
            return self._create_error_signal(symbol, str(e))

    def generate_market_insight(self, symbol: str) -> MarketInsight:
        """시장 인사이트 생성"""
        try:
            # 차트 분석 수행
            analysis_result = self.chart_agent.analyze_comprehensive_chart(symbol, ['1h', '4h'])

            if 'error' in analysis_result:
                raise Exception(f"분석 오류: {analysis_result['error']}")

            # 시장 심리 분석
            market_sentiment = self._analyze_market_sentiment(analysis_result)

            # 트렌드 분석
            trend_analysis = self._analyze_trend_strength(analysis_result)

            # 주요 레벨 추출
            key_levels = self._extract_key_levels(analysis_result)

            # 거래량 분석
            volume_analysis = self._analyze_volume_context(analysis_result)

            # 모멘텀 상태
            momentum_status = self._analyze_momentum_status(analysis_result)

            # 예측 요약
            forecast_summary = self._generate_forecast_summary(analysis_result)

            # 행동 추천
            action_recommendation = self._generate_action_recommendation(analysis_result)

            return MarketInsight(
                symbol=symbol,
                market_sentiment=market_sentiment,
                trend_analysis=trend_analysis,
                key_levels=key_levels,
                volume_analysis=volume_analysis,
                momentum_status=momentum_status,
                forecast_summary=forecast_summary,
                action_recommendation=action_recommendation
            )

        except Exception as e:
            self.logger.error(f"Market insight generation error for {symbol}: {e}")
            return self._create_error_insight(symbol, str(e))

    def _get_current_price(self, symbol: str, analysis_result: Dict) -> float:
        """현재 가격 가져오기"""
        try:
            # 1. 빗썸 API에서 현재 가격 직접 가져오기
            from ..api.bithumb_client import get_real_ticker_data
            try:
                ticker_data = get_real_ticker_data(symbol)
                if ticker_data and 'closing_price' in ticker_data:
                    current_price = float(ticker_data['closing_price'])
                    if current_price > 0:
                        return current_price
            except Exception as e:
                print(f"빗썸 API 가격 조회 오류: {e}")

            # 2. 분석 결과에서 최신 가격 추출 (백업 방법)
            timeframes = analysis_result.get('timeframe_analysis', {})

            for tf, data in timeframes.items():
                if 'market_structure' in data:
                    market_structure = data['market_structure']
                    # 차트 분석에서 현재 가격 정보가 있다면 사용
                    if hasattr(market_structure, 'current_price'):
                        return float(market_structure.current_price)

            # 3. 차트 분석 결과에서 최근 close 가격 추출
            from ..utils.data_fetcher import get_historical_data
            try:
                recent_data = get_historical_data(symbol, '1h', 1)  # 최근 1시간 데이터
                if recent_data is not None and not recent_data.empty:
                    return float(recent_data['close'].iloc[-1])
            except Exception as e:
                print(f"역사적 데이터에서 가격 조회 오류: {e}")

            # 4. 기본값 (실제로는 이 경우는 드물어야 함)
            print(f"경고: {symbol} 현재 가격을 가져올 수 없어 기본값 사용")
            return 1000.0  # 50000에서 1000으로 조정

        except Exception as e:
            print(f"가격 조회 전체 오류: {e}")
            return 1000.0  # 기본값

    def _calculate_signal_probability(self, analysis_result: Dict) -> Tuple[float, SignalType]:
        """신호 확률 계산 - 개선된 로직"""
        try:
            overall_assessment = analysis_result.get('overall_assessment', {})
            trend = overall_assessment.get('overall_trend', 'neutral')
            confidence = overall_assessment.get('confidence_score', 50)

            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            # 시간대별 가중 점수 계산 (더 정확한 방식)
            weighted_bullish_score = 0
            weighted_bearish_score = 0
            total_weight = 0

            # 강한 기술적 신호 (MACD 데드크로스 등) 감지
            strong_bearish_signals = 0
            strong_bullish_signals = 0

            for tf, data in timeframe_analysis.items():
                tech_signals = data.get('technical_signals', {})
                summary = tech_signals.get('summary', {})
                signal_confidence = summary.get('signal_confidence', 0)
                dominant = summary.get('dominant_direction', 'neutral')

                # 시간대별 가중치 설정 (짧은 시간대가 더 중요)
                timeframe_weight = 1.0
                if tf == '1h':
                    timeframe_weight = 1.5  # 1시간 차트 가중치 증가
                elif tf == '4h':
                    timeframe_weight = 1.2
                elif tf == '1d':
                    timeframe_weight = 0.8

                # 강한 신호 감지 (신뢰도 90% 이상)
                if signal_confidence >= 90:
                    if dominant == 'bearish':
                        strong_bearish_signals += timeframe_weight
                        print(f"[DEBUG] 강한 하락 신호 감지: {tf} ({signal_confidence}%)")
                    elif dominant == 'bullish':
                        strong_bullish_signals += timeframe_weight
                        print(f"[DEBUG] 강한 상승 신호 감지: {tf} ({signal_confidence}%)")

                # 가중 점수 누적
                if dominant == 'bullish':
                    weighted_bullish_score += signal_confidence * timeframe_weight
                elif dominant == 'bearish':
                    weighted_bearish_score += signal_confidence * timeframe_weight

                total_weight += timeframe_weight

            # 신호 충돌 해결: 강한 신호가 있으면 우선 적용
            final_trend = trend
            final_confidence = confidence

            if strong_bearish_signals > strong_bullish_signals:
                final_trend = 'bearish'
                final_confidence = max(confidence, 80)  # 강한 신호이므로 신뢰도 높임
                print(f"[DEBUG] 강한 하락 신호 우선 적용 (하락신호: {strong_bearish_signals}, 상승신호: {strong_bullish_signals})")

            elif strong_bullish_signals > strong_bearish_signals:
                final_trend = 'bullish'
                final_confidence = max(confidence, 80)
                print(f"[DEBUG] 강한 상승 신호 우선 적용 (상승신호: {strong_bullish_signals}, 하락신호: {strong_bearish_signals})")

            # 일반적인 경우: 가중 평균으로 결정
            elif total_weight > 0:
                if weighted_bearish_score > weighted_bullish_score:
                    final_trend = 'bearish'
                    final_confidence = min(95, weighted_bearish_score / total_weight)
                elif weighted_bullish_score > weighted_bearish_score:
                    final_trend = 'bullish'
                    final_confidence = min(95, weighted_bullish_score / total_weight)
                else:
                    final_trend = 'neutral'
                    final_confidence = 50

            # 신호 타입 결정 (더 보수적 기준 적용)
            if final_trend == 'bullish' and final_confidence >= 85:
                signal_type = SignalType.STRONG_BUY
                final_probability = final_confidence
            elif final_trend == 'bullish' and final_confidence >= 70:
                signal_type = SignalType.BUY
                final_probability = final_confidence
            elif final_trend == 'bearish' and final_confidence >= 85:
                signal_type = SignalType.STRONG_SELL
                final_probability = final_confidence
            elif final_trend == 'bearish' and final_confidence >= 70:
                signal_type = SignalType.SELL
                final_probability = final_confidence
            else:
                signal_type = SignalType.HOLD
                final_probability = min(final_confidence, 60)

            print(f"[DEBUG] 최종 판단: {final_trend} (신뢰도: {final_confidence:.1f}%) -> {signal_type.value}")

            return final_probability, signal_type

        except Exception as e:
            self.logger.error(f"Signal probability calculation error: {e}")
            return 50.0, SignalType.HOLD

    def _calculate_price_targets(self, current_price: float, signal_type: SignalType,
                               analysis_result: Dict) -> Dict[str, float]:
        """가격 목표 계산"""
        try:
            if signal_type in [SignalType.BUY, SignalType.STRONG_BUY]:
                # 매수 신호 - 상승 목표
                entry_price = current_price * 0.995  # 0.5% 아래 진입

                # 패턴 기반 목표가 계산
                pattern_targets = self._extract_pattern_targets(analysis_result, 'bullish')

                target_1 = current_price * 1.03  # 3% 상승
                target_2 = current_price * 1.07  # 7% 상승
                target_3 = current_price * 1.12  # 12% 상승

                if pattern_targets:
                    target_1 = max(target_1, pattern_targets.get('conservative', target_1))
                    target_2 = max(target_2, pattern_targets.get('moderate', target_2))
                    target_3 = max(target_3, pattern_targets.get('aggressive', target_3))

                stop_loss = current_price * 0.97  # 3% 손절

            elif signal_type in [SignalType.SELL, SignalType.STRONG_SELL]:
                # 매도 신호 - 하락 목표
                entry_price = current_price * 1.005  # 0.5% 위에서 매도 진입

                pattern_targets = self._extract_pattern_targets(analysis_result, 'bearish')

                target_1 = current_price * 0.97  # 3% 하락
                target_2 = current_price * 0.93  # 7% 하락
                target_3 = current_price * 0.88  # 12% 하락

                if pattern_targets:
                    target_1 = min(target_1, pattern_targets.get('conservative', target_1))
                    target_2 = min(target_2, pattern_targets.get('moderate', target_2))
                    target_3 = min(target_3, pattern_targets.get('aggressive', target_3))

                stop_loss = current_price * 1.03  # 3% 손절

            else:  # HOLD
                entry_price = current_price
                target_1 = current_price * 1.02
                target_2 = current_price * 1.05
                target_3 = current_price * 1.08
                stop_loss = current_price * 0.95

            return {
                'entry': round(entry_price, 0),
                'target_1': round(target_1, 0),
                'target_2': round(target_2, 0),
                'target_3': round(target_3, 0),
                'stop_loss': round(stop_loss, 0)
            }

        except Exception as e:
            self.logger.error(f"Price target calculation error: {e}")
            return {
                'entry': current_price,
                'target_1': current_price * 1.03,
                'target_2': current_price * 1.07,
                'target_3': current_price * 1.12,
                'stop_loss': current_price * 0.97
            }

    def _extract_pattern_targets(self, analysis_result: Dict, direction: str) -> Dict[str, float]:
        """패턴 기반 목표가 추출"""
        targets = {}

        try:
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            for tf, data in timeframe_analysis.items():
                patterns = data.get('pattern_analysis', [])

                for pattern in patterns:
                    if hasattr(pattern, 'target_price') and pattern.target_price:
                        # 패턴 타입에 따른 신뢰도 조정
                        confidence_multiplier = pattern.confidence / 100

                        if direction == 'bullish' and pattern.target_price > pattern.entry_price:
                            conservative = pattern.entry_price + (pattern.target_price - pattern.entry_price) * 0.5 * confidence_multiplier
                            moderate = pattern.entry_price + (pattern.target_price - pattern.entry_price) * 0.8 * confidence_multiplier
                            aggressive = pattern.target_price * confidence_multiplier

                            targets = {
                                'conservative': conservative,
                                'moderate': moderate,
                                'aggressive': aggressive
                            }
                            break
                        elif direction == 'bearish' and pattern.target_price < pattern.entry_price:
                            conservative = pattern.entry_price - (pattern.entry_price - pattern.target_price) * 0.5 * confidence_multiplier
                            moderate = pattern.entry_price - (pattern.entry_price - pattern.target_price) * 0.8 * confidence_multiplier
                            aggressive = pattern.target_price * confidence_multiplier

                            targets = {
                                'conservative': conservative,
                                'moderate': moderate,
                                'aggressive': aggressive
                            }
                            break
        except Exception as e:
            self.logger.error(f"Pattern target extraction error: {e}")

        return targets

    def _analyze_risk(self, analysis_result: Dict, signal_type: SignalType) -> Dict[str, Any]:
        """리스크 분석"""
        try:
            # 변동성 분석
            volatility_score = 0

            # 트렌드 강도 기반 리스크
            overall_assessment = analysis_result.get('overall_assessment', {})
            confidence = overall_assessment.get('confidence_score', 50)

            # 신호 타입별 기본 리스크
            if signal_type in [SignalType.STRONG_BUY, SignalType.STRONG_SELL]:
                base_risk = 'HIGH' if confidence < 70 else 'MEDIUM'
            elif signal_type in [SignalType.BUY, SignalType.SELL]:
                base_risk = 'MEDIUM' if confidence > 60 else 'HIGH'
            else:
                base_risk = 'LOW'

            # 패턴 다양성 확인
            pattern_consistency = self._check_pattern_consistency(analysis_result)

            if pattern_consistency < 0.6:
                base_risk = 'HIGH'
            elif pattern_consistency > 0.8:
                if base_risk == 'HIGH':
                    base_risk = 'MEDIUM'
                elif base_risk == 'MEDIUM':
                    base_risk = 'LOW'

            return {
                'level': base_risk,
                'confidence': confidence,
                'pattern_consistency': pattern_consistency,
                'volatility_score': volatility_score
            }

        except Exception as e:
            self.logger.error(f"Risk analysis error: {e}")
            return {'level': 'HIGH', 'confidence': 50, 'pattern_consistency': 0.5, 'volatility_score': 0}

    def _check_pattern_consistency(self, analysis_result: Dict) -> float:
        """패턴 일관성 확인"""
        try:
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            bullish_patterns = 0
            bearish_patterns = 0
            total_patterns = 0

            for tf, data in timeframe_analysis.items():
                patterns = data.get('pattern_analysis', [])

                for pattern in patterns:
                    total_patterns += 1

                    # 패턴 타입에 따른 방향성 분류
                    bullish_pattern_types = [
                        PatternType.INVERSE_HEAD_AND_SHOULDERS,
                        PatternType.DOUBLE_BOTTOM,
                        PatternType.TRIANGLE_ASCENDING,
                        PatternType.FLAG_BULLISH,
                        PatternType.CUP_AND_HANDLE,
                        PatternType.WEDGE_FALLING
                    ]

                    if hasattr(pattern, 'pattern_type') and pattern.pattern_type in bullish_pattern_types:
                        bullish_patterns += 1
                    else:
                        bearish_patterns += 1

            if total_patterns == 0:
                return 0.5

            # 일관성 점수 (0-1)
            consistency = max(bullish_patterns, bearish_patterns) / total_patterns
            return consistency

        except Exception:
            return 0.5

    def _calculate_position_size(self, probability: float, risk_analysis: Dict) -> float:
        """포지션 크기 계산"""
        try:
            # 기본 포지션 크기
            base_size = self.max_position_size * 0.5  # 50%부터 시작

            # 확률 기반 조정
            probability_multiplier = probability / 100

            # 리스크 기반 조정
            risk_level = risk_analysis.get('level', 'HIGH')
            risk_multipliers = {
                'LOW': 1.2,
                'MEDIUM': 1.0,
                'HIGH': 0.6
            }

            risk_multiplier = risk_multipliers.get(risk_level, 0.6)

            # 최종 포지션 크기 계산
            final_size = base_size * probability_multiplier * risk_multiplier

            # 최대/최소 제한
            final_size = max(1.0, min(self.max_position_size, final_size))

            return round(final_size, 1)

        except Exception:
            return 3.0  # 기본값

    def _calculate_confidence(self, analysis_result: Dict) -> float:
        """신뢰도 계산"""
        try:
            overall_assessment = analysis_result.get('overall_assessment', {})
            base_confidence = overall_assessment.get('confidence_score', 50)

            # 패턴 수와 품질 고려
            pattern_bonus = 0
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            for tf, data in timeframe_analysis.items():
                patterns = data.get('pattern_analysis', [])
                high_confidence_patterns = [p for p in patterns if hasattr(p, 'confidence') and p.confidence > 70]
                pattern_bonus += len(high_confidence_patterns) * 5  # 패턴당 5점 보너스

            final_confidence = min(95, base_confidence + pattern_bonus)
            return final_confidence

        except Exception:
            return 60.0

    def _calculate_expected_return(self, price_targets: Dict) -> float:
        """예상 수익률 계산"""
        try:
            entry = price_targets['entry']
            target_2 = price_targets['target_2']  # 중간 목표 사용

            return round((target_2 - entry) / entry * 100, 1)

        except Exception:
            return 5.0

    def _estimate_timeframe(self, analysis_result: Dict) -> str:
        """예상 기간 추정"""
        try:
            # 패턴 타입과 시장 조건에 따른 기간 추정
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            has_4h_signals = '4h' in timeframe_analysis
            has_strong_patterns = False

            for tf, data in timeframe_analysis.items():
                patterns = data.get('pattern_analysis', [])
                strong_patterns = [p for p in patterns if hasattr(p, 'confidence') and p.confidence > 80]
                if strong_patterns:
                    has_strong_patterns = True
                    break

            if has_4h_signals and has_strong_patterns:
                return "3-7일"
            elif has_strong_patterns:
                return "1-3일"
            else:
                return "1-2일"

        except Exception:
            return "1-3일"

    def _generate_reasoning(self, analysis_result: Dict, signal_type: SignalType) -> Dict[str, List[str]]:
        """근거 생성"""
        try:
            main_reasons = []
            supporting_factors = []
            risk_factors = []

            # 주요 근거
            overall_assessment = analysis_result.get('overall_assessment', {})
            trend = overall_assessment.get('overall_trend', 'neutral')
            confidence = overall_assessment.get('confidence_score', 50)

            if signal_type in [SignalType.BUY, SignalType.STRONG_BUY]:
                main_reasons.append(f"다중 시간대에서 {confidence:.0f}% 신뢰도의 상승 신호 확인")

                if trend == 'bullish':
                    main_reasons.append("전체적인 상승 트렌드 지속")

            elif signal_type in [SignalType.SELL, SignalType.STRONG_SELL]:
                main_reasons.append(f"다중 시간대에서 {confidence:.0f}% 신뢰도의 하락 신호 확인")

                if trend == 'bearish':
                    main_reasons.append("전체적인 하락 트렌드 지속")

            # 지지 요인
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            for tf, data in timeframe_analysis.items():
                # 패턴 분석
                patterns = data.get('pattern_analysis', [])
                if patterns:
                    high_conf_patterns = [p for p in patterns if hasattr(p, 'confidence') and p.confidence > 70]
                    if high_conf_patterns:
                        supporting_factors.append(f"{tf} 시간대에서 고신뢰도 차트 패턴 {len(high_conf_patterns)}개 발견")

                # 기술적 신호
                tech_signals = data.get('technical_signals', {})
                summary = tech_signals.get('summary', {})
                signal_confidence = summary.get('signal_confidence', 0)

                if signal_confidence > 70:
                    supporting_factors.append(f"{tf} 시간대 기술적 지표 {signal_confidence:.0f}% 일치")

                # 거래량 분석
                volume_analysis = data.get('volume_analysis', {})
                if volume_analysis:
                    volume_confirmation = volume_analysis.get('volume_confirmation', False)
                    if volume_confirmation:
                        supporting_factors.append(f"{tf} 시간대 거래량 확인 신호")

            # 리스크 요인
            if confidence < 70:
                risk_factors.append("신호 신뢰도가 상대적으로 낮음")

            pattern_consistency = self._check_pattern_consistency(analysis_result)
            if pattern_consistency < 0.7:
                risk_factors.append("시간대간 패턴 일관성 부족")

            # 기본 리스크 요인 추가
            risk_factors.append("암호화폐 시장의 높은 변동성")
            risk_factors.append("외부 뉴스 및 이벤트 영향 가능성")

            return {
                'main': main_reasons,
                'supporting': supporting_factors,
                'risks': risk_factors
            }

        except Exception as e:
            self.logger.error(f"Reasoning generation error: {e}")
            return {
                'main': ["기본 차트 분석 기반 신호"],
                'supporting': ["기술적 지표 분석"],
                'risks': ["시장 변동성 리스크"]
            }

    def _generate_scenarios(self, current_price: float, signal_type: SignalType,
                          analysis_result: Dict) -> Dict[str, Dict[str, Any]]:
        """시나리오 생성"""
        try:
            # 기본 시나리오 (50% 확률)
            base_scenario = {
                'probability': 50,
                'description': "현재 분석에 따른 기본 예상 시나리오",
                'price_range': f"{current_price * 0.97:.0f} - {current_price * 1.03:.0f}원",
                'timeframe': "1-2일",
                'key_events': ["기술적 분석 신호에 따른 일반적인 움직임"]
            }

            # 상승 시나리오 (30% 확률)
            bull_scenario = {
                'probability': 30,
                'description': "긍정적 요인들이 결합된 상승 시나리오",
                'price_range': f"{current_price * 1.05:.0f} - {current_price * 1.15:.0f}원",
                'timeframe': "3-7일",
                'key_events': [
                    "강력한 매수 모멘텀 유입",
                    "주요 저항선 상향 돌파",
                    "거래량 급증과 함께 상승 지속"
                ]
            }

            # 하락 시나리오 (20% 확률)
            bear_scenario = {
                'probability': 20,
                'description': "부정적 요인으로 인한 조정 시나리오",
                'price_range': f"{current_price * 0.85:.0f} - {current_price * 0.95:.0f}원",
                'timeframe': "1-3일",
                'key_events': [
                    "주요 지지선 이탈",
                    "매도 물량 증가",
                    "시장 전반적 조정 압력"
                ]
            }

            # 신호 타입에 따른 확률 조정
            if signal_type in [SignalType.BUY, SignalType.STRONG_BUY]:
                bull_scenario['probability'] = 40
                bear_scenario['probability'] = 10
                base_scenario['probability'] = 50
            elif signal_type in [SignalType.SELL, SignalType.STRONG_SELL]:
                bull_scenario['probability'] = 15
                bear_scenario['probability'] = 35
                base_scenario['probability'] = 50

            return {
                'base': base_scenario,
                'bull': bull_scenario,
                'bear': bear_scenario
            }

        except Exception as e:
            self.logger.error(f"Scenario generation error: {e}")
            return {
                'base': {'probability': 50, 'description': '기본 시나리오', 'price_range': f"{current_price:.0f}원", 'timeframe': '1-2일', 'key_events': ['일반적인 시장 움직임']},
                'bull': {'probability': 30, 'description': '상승 시나리오', 'price_range': f"{current_price * 1.1:.0f}원", 'timeframe': '3-7일', 'key_events': ['상승 모멘텀']},
                'bear': {'probability': 20, 'description': '하락 시나리오', 'price_range': f"{current_price * 0.9:.0f}원", 'timeframe': '1-3일', 'key_events': ['조정 압력']}
            }

    def _analyze_market_sentiment(self, analysis_result: Dict) -> str:
        """시장 심리 분석"""
        try:
            overall_assessment = analysis_result.get('overall_assessment', {})
            trend = overall_assessment.get('overall_trend', 'neutral')
            confidence = overall_assessment.get('confidence_score', 50)

            if trend == 'bullish' and confidence > 70:
                return "강한 낙관 (Strong Bullish)"
            elif trend == 'bullish':
                return "약한 낙관 (Moderate Bullish)"
            elif trend == 'bearish' and confidence > 70:
                return "강한 비관 (Strong Bearish)"
            elif trend == 'bearish':
                return "약한 비관 (Moderate Bearish)"
            else:
                return "중립 (Neutral)"
        except Exception:
            return "중립 (Neutral)"

    def _analyze_trend_strength(self, analysis_result: Dict) -> str:
        """트렌드 강도 분석"""
        try:
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})
            trend_scores = []

            for tf, data in timeframe_analysis.items():
                market_structure = data.get('market_structure')
                if market_structure and hasattr(market_structure, 'trend_strength'):
                    trend_scores.append(market_structure.trend_strength)

            if trend_scores:
                avg_strength = sum(trend_scores) / len(trend_scores)

                if avg_strength > 70:
                    return "매우 강함 - 명확한 방향성과 지속 가능성"
                elif avg_strength > 50:
                    return "보통 - 일정한 방향성 유지"
                elif avg_strength > 30:
                    return "약함 - 불분명한 방향성"
                else:
                    return "매우 약함 - 횡보 또는 혼조세"

            return "보통 - 일반적인 시장 상황"

        except Exception:
            return "보통 - 일반적인 시장 상황"

    def _extract_key_levels(self, analysis_result: Dict) -> Dict[str, float]:
        """주요 레벨 추출"""
        try:
            key_levels = {}
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            for tf, data in timeframe_analysis.items():
                market_structure = data.get('market_structure')
                if market_structure:
                    # 지지선
                    if hasattr(market_structure, 'support_levels') and market_structure.support_levels:
                        key_levels[f'{tf}_nearest_support'] = market_structure.support_levels[0]

                    # 저항선
                    if hasattr(market_structure, 'resistance_levels') and market_structure.resistance_levels:
                        key_levels[f'{tf}_nearest_resistance'] = market_structure.resistance_levels[0]

            return key_levels

        except Exception:
            return {}

    def _analyze_volume_context(self, analysis_result: Dict) -> str:
        """거래량 맥락 분석"""
        try:
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})
            volume_insights = []

            for tf, data in timeframe_analysis.items():
                volume_analysis = data.get('volume_analysis', {})

                if volume_analysis:
                    volume_ratio = volume_analysis.get('volume_ratio', 1.0)
                    volume_trend = volume_analysis.get('volume_trend', 'stable')

                    if volume_ratio > 2.0:
                        volume_insights.append(f"{tf} 거래량 급증 (평균 대비 {volume_ratio:.1f}배)")
                    elif volume_ratio > 1.5:
                        volume_insights.append(f"{tf} 거래량 증가")
                    elif volume_ratio < 0.7:
                        volume_insights.append(f"{tf} 거래량 감소")

            if volume_insights:
                return " / ".join(volume_insights)
            else:
                return "정상적인 거래량 수준 유지"

        except Exception:
            return "거래량 분석 정보 없음"

    def _analyze_momentum_status(self, analysis_result: Dict) -> str:
        """모멘텀 상태 분석"""
        try:
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})
            momentum_signals = []

            for tf, data in timeframe_analysis.items():
                momentum_analysis = data.get('momentum_analysis', {})

                if momentum_analysis:
                    rsi_info = momentum_analysis.get('rsi', {})
                    macd_info = momentum_analysis.get('macd', {})

                    if rsi_info:
                        rsi_condition = rsi_info.get('condition', 'neutral')
                        if rsi_condition == 'overbought':
                            momentum_signals.append(f"{tf} RSI 과매수")
                        elif rsi_condition == 'oversold':
                            momentum_signals.append(f"{tf} RSI 과매도")

                    if macd_info:
                        macd_condition = macd_info.get('condition', 'neutral')
                        if macd_condition == 'bullish':
                            momentum_signals.append(f"{tf} MACD 상승")
                        elif macd_condition == 'bearish':
                            momentum_signals.append(f"{tf} MACD 하락")

            if momentum_signals:
                return " / ".join(momentum_signals)
            else:
                return "중립적 모멘텀 상태"

        except Exception:
            return "모멘텀 분석 정보 없음"

    def _generate_forecast_summary(self, analysis_result: Dict) -> str:
        """예측 요약 생성"""
        try:
            overall_assessment = analysis_result.get('overall_assessment', {})
            trend = overall_assessment.get('overall_trend', 'neutral')
            confidence = overall_assessment.get('confidence_score', 50)

            # 패턴 수 확인
            total_patterns = 0
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            for tf, data in timeframe_analysis.items():
                patterns = data.get('pattern_analysis', [])
                total_patterns += len(patterns)

            if trend == 'bullish':
                direction = "상승"
                if confidence > 70:
                    strength = "강한"
                else:
                    strength = "완만한"
            elif trend == 'bearish':
                direction = "하락"
                if confidence > 70:
                    strength = "강한"
                else:
                    strength = "완만한"
            else:
                direction = "횡보"
                strength = "불분명한"

            pattern_text = f"{total_patterns}개 패턴" if total_patterns > 0 else "패턴 부재"

            return f"{strength} {direction} 흐름 예상 ({confidence:.0f}% 신뢰도, {pattern_text})"

        except Exception:
            return "단기간 방향성 불분명, 추가 관찰 필요"

    def _generate_action_recommendation(self, analysis_result: Dict) -> str:
        """행동 추천 생성"""
        try:
            overall_assessment = analysis_result.get('overall_assessment', {})
            trend = overall_assessment.get('overall_trend', 'neutral')
            confidence = overall_assessment.get('confidence_score', 50)

            if trend == 'bullish' and confidence > 75:
                return "적극적 매수 검토 - 분할 매수 전략 권장"
            elif trend == 'bullish' and confidence > 60:
                return "신중한 매수 검토 - 소량 포지션으로 시작"
            elif trend == 'bearish' and confidence > 75:
                return "보유 포지션 정리 검토 - 손절 라인 설정"
            elif trend == 'bearish' and confidence > 60:
                return "신규 매수 지양 - 관망 자세 유지"
            else:
                return "중립 관망 - 명확한 신호 대기"

        except Exception:
            return "추가 분석 후 판단 권장"

    def _create_error_signal(self, symbol: str, error_msg: str) -> TradingSignal:
        """에러 신호 생성"""
        return TradingSignal(
            symbol=symbol,
            signal_type=SignalType.HOLD,
            probability=0.0,
            confidence=0.0,
            current_price=0.0,
            entry_price=0.0,
            target_price_1=0.0,
            target_price_2=0.0,
            target_price_3=0.0,
            stop_loss=0.0,
            expected_return=0.0,
            expected_timeframe="N/A",
            risk_level="HIGH",
            suggested_position_size=0.0,
            max_risk_per_trade=0.0,
            main_reasons=[f"분석 오류: {error_msg}"],
            supporting_factors=[],
            risk_factors=["분석 데이터 부족"],
            bull_scenario={'probability': 0, 'description': 'N/A', 'price_range': 'N/A', 'timeframe': 'N/A', 'key_events': []},
            bear_scenario={'probability': 0, 'description': 'N/A', 'price_range': 'N/A', 'timeframe': 'N/A', 'key_events': []},
            base_scenario={'probability': 0, 'description': 'N/A', 'price_range': 'N/A', 'timeframe': 'N/A', 'key_events': []},
            timestamp=datetime.now()
        )

    def _create_error_insight(self, symbol: str, error_msg: str) -> MarketInsight:
        """에러 인사이트 생성"""
        return MarketInsight(
            symbol=symbol,
            market_sentiment="분석 불가",
            trend_analysis="분석 불가",
            key_levels={},
            volume_analysis="분석 불가",
            momentum_status="분석 불가",
            forecast_summary=f"분석 오류: {error_msg}",
            action_recommendation="추가 데이터 확보 후 재분석 필요"
        )