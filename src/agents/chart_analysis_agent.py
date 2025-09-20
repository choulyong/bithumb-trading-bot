#!/usr/bin/env python3
"""
차트 분석 AI Agent - 고급 차트 패턴 분석 및 예측

이 모듈은 다음 기능을 제공합니다:
- 고급 차트 패턴 인식 (헤드앤숄더, 삼각패턴, 플래그 등)
- AI 기반 시장 심리 분석
- 다중 시간대 분석
- 볼륨-가격 상관관계 분석
- 지지/저항 레벨 자동 탐지
- 트렌드 강도 및 지속성 평가
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
from enum import Enum

# 프로젝트 내부 모듈
from ..indicators.technical_analysis import TechnicalAnalysis
from ..strategies.trading_strategies import TradingStrategies
from ..utils.data_fetcher import DataFetcher

class PatternType(Enum):
    """차트 패턴 타입"""
    HEAD_AND_SHOULDERS = "head_and_shoulders"
    INVERSE_HEAD_AND_SHOULDERS = "inverse_head_and_shoulders"
    TRIANGLE_ASCENDING = "triangle_ascending"
    TRIANGLE_DESCENDING = "triangle_descending"
    TRIANGLE_SYMMETRICAL = "triangle_symmetrical"
    FLAG_BULLISH = "flag_bullish"
    FLAG_BEARISH = "flag_bearish"
    PENNANT = "pennant"
    DOUBLE_TOP = "double_top"
    DOUBLE_BOTTOM = "double_bottom"
    CUP_AND_HANDLE = "cup_and_handle"
    WEDGE_RISING = "wedge_rising"
    WEDGE_FALLING = "wedge_falling"

class TrendDirection(Enum):
    """트렌드 방향"""
    BULLISH = "bullish"
    BEARISH = "bearish"
    SIDEWAYS = "sideways"
    UNKNOWN = "unknown"

@dataclass
class PatternSignal:
    """패턴 분석 결과"""
    pattern_type: PatternType
    confidence: float  # 0-100
    entry_price: float
    target_price: float
    stop_loss: float
    risk_reward_ratio: float
    time_horizon: str  # short, medium, long
    description: str

@dataclass
class MarketStructure:
    """시장 구조 분석 결과"""
    trend_direction: TrendDirection
    trend_strength: float  # 0-100
    support_levels: List[float]
    resistance_levels: List[float]
    key_levels: List[Dict[str, Any]]
    volume_profile: Dict[str, float]

class ChartAnalysisAgent:
    """차트 분석 AI Agent 메인 클래스"""

    def __init__(self):
        self.technical_analysis = TechnicalAnalysis()
        self.trading_strategies = TradingStrategies()
        self.data_fetcher = DataFetcher()
        self.logger = logging.getLogger(__name__)

        # 패턴 인식 파라미터
        self.pattern_sensitivity = 0.7  # 패턴 감지 민감도
        self.min_pattern_confidence = 60  # 최소 신뢰도 (%)

    def analyze_comprehensive_chart(self, symbol: str, timeframes: List[str] = None) -> Dict[str, Any]:
        """
        종합적인 차트 분석 수행

        Args:
            symbol: 분석할 심볼 (예: 'BTC')
            timeframes: 분석할 시간대 리스트

        Returns:
            종합 분석 결과
        """
        if timeframes is None:
            timeframes = ['1h', '4h']

        try:
            analysis_result = {
                'symbol': symbol,
                'timestamp': datetime.now(),
                'timeframe_analysis': {},
                'overall_assessment': {},
                'trading_recommendations': []
            }

            # 각 시간대별 분석
            for timeframe in timeframes:
                tf_analysis = self._analyze_single_timeframe(symbol, timeframe)
                analysis_result['timeframe_analysis'][timeframe] = tf_analysis

            # 종합 평가
            analysis_result['overall_assessment'] = self._create_overall_assessment(
                analysis_result['timeframe_analysis']
            )

            # 거래 추천 생성
            analysis_result['trading_recommendations'] = self._generate_trading_recommendations(
                analysis_result
            )

            return analysis_result

        except Exception as e:
            self.logger.error(f"Comprehensive chart analysis error for {symbol}: {e}")
            return {'error': str(e)}

    def _analyze_single_timeframe(self, symbol: str, timeframe: str) -> Dict[str, Any]:
        """단일 시간대 분석"""
        try:
            # 데이터 수집 (충분한 기간)
            periods = 200 if timeframe in ['1m', '5m'] else 500

            # 기존 시스템의 get_historical_data 함수 사용
            from ..api.bithumb_client import get_historical_data
            data = get_historical_data(symbol, timeframe, periods)

            if data is None or data.empty:
                return {'error': 'No data available'}

            # 기술적 지표 추가
            from ..indicators.technical_analysis import add_all_indicators
            data_with_indicators = add_all_indicators(data)

            analysis = {
                'market_structure': self._analyze_market_structure(data_with_indicators),
                'pattern_analysis': self._detect_chart_patterns(data_with_indicators),
                'technical_signals': self._analyze_technical_signals(data_with_indicators),
                'volume_analysis': self._analyze_volume_patterns(data_with_indicators),
                'momentum_analysis': self._analyze_momentum(data_with_indicators)
            }

            return analysis

        except Exception as e:
            self.logger.error(f"Single timeframe analysis error: {e}")
            return {'error': str(e)}

    def _analyze_market_structure(self, data: pd.DataFrame) -> MarketStructure:
        """시장 구조 분석"""
        try:
            # 트렌드 방향 및 강도 계산
            trend_direction, trend_strength = self._calculate_trend_metrics(data)

            # 지지/저항 레벨 탐지
            support_levels = self._find_support_levels(data)
            resistance_levels = self._find_resistance_levels(data)

            # 주요 레벨 식별
            key_levels = self._identify_key_levels(data, support_levels, resistance_levels)

            # 볼륨 프로파일
            volume_profile = self._calculate_volume_profile(data)

            return MarketStructure(
                trend_direction=trend_direction,
                trend_strength=trend_strength,
                support_levels=support_levels,
                resistance_levels=resistance_levels,
                key_levels=key_levels,
                volume_profile=volume_profile
            )

        except Exception as e:
            self.logger.error(f"Market structure analysis error: {e}")
            return MarketStructure(
                trend_direction=TrendDirection.UNKNOWN,
                trend_strength=0,
                support_levels=[],
                resistance_levels=[],
                key_levels=[],
                volume_profile={}
            )

    def _calculate_trend_metrics(self, data: pd.DataFrame) -> Tuple[TrendDirection, float]:
        """트렌드 방향과 강도 계산"""
        if len(data) < 50:
            return TrendDirection.UNKNOWN, 0

        # 이동평균선 기반 트렌드 판단
        ma_short = data['close'].rolling(20).mean()
        ma_long = data['close'].rolling(50).mean()

        current_price = data['close'].iloc[-1]
        ma_short_current = ma_short.iloc[-1]
        ma_long_current = ma_long.iloc[-1]

        # 트렌드 방향 결정
        if current_price > ma_short_current > ma_long_current:
            trend_direction = TrendDirection.BULLISH
        elif current_price < ma_short_current < ma_long_current:
            trend_direction = TrendDirection.BEARISH
        else:
            trend_direction = TrendDirection.SIDEWAYS

        # 트렌드 강도 계산 (0-100)
        if 'adx' in data.columns:
            adx_current = data['adx'].iloc[-1]
            trend_strength = min(adx_current, 100) if not pd.isna(adx_current) else 0
        else:
            # ADX가 없으면 가격 변동성으로 대체
            price_change = abs(current_price - data['close'].iloc[-20]) / data['close'].iloc[-20] * 100
            trend_strength = min(price_change * 2, 100)

        return trend_direction, trend_strength

    def _find_support_levels(self, data: pd.DataFrame, lookback: int = 50) -> List[float]:
        """지지선 레벨 탐지"""
        try:
            lows = data['low'].values
            support_levels = []

            # 로컬 최저점 찾기
            for i in range(lookback, len(lows) - lookback):
                if lows[i] == min(lows[i-lookback:i+lookback]):
                    support_levels.append(lows[i])

            # 중복 제거 및 정렬
            support_levels = sorted(list(set(support_levels)))

            # 현재 가격 근처의 주요 지지선만 반환
            current_price = data['close'].iloc[-1]
            relevant_supports = [
                level for level in support_levels
                if level < current_price and (current_price - level) / current_price < 0.1
            ]

            return relevant_supports[-5:]  # 최근 5개 지지선

        except Exception as e:
            self.logger.error(f"Support level detection error: {e}")
            return []

    def _find_resistance_levels(self, data: pd.DataFrame, lookback: int = 50) -> List[float]:
        """저항선 레벨 탐지"""
        try:
            highs = data['high'].values
            resistance_levels = []

            # 로컬 최고점 찾기
            for i in range(lookback, len(highs) - lookback):
                if highs[i] == max(highs[i-lookback:i+lookback]):
                    resistance_levels.append(highs[i])

            # 중복 제거 및 정렬
            resistance_levels = sorted(list(set(resistance_levels)))

            # 현재 가격 근처의 주요 저항선만 반환
            current_price = data['close'].iloc[-1]
            relevant_resistances = [
                level for level in resistance_levels
                if level > current_price and (level - current_price) / current_price < 0.1
            ]

            return relevant_resistances[:5]  # 최근 5개 저항선

        except Exception as e:
            self.logger.error(f"Resistance level detection error: {e}")
            return []

    def _identify_key_levels(self, data: pd.DataFrame, supports: List[float],
                           resistances: List[float]) -> List[Dict[str, Any]]:
        """주요 레벨 식별"""
        key_levels = []
        current_price = data['close'].iloc[-1]

        # 지지선을 주요 레벨로 추가
        for support in supports:
            distance = abs(current_price - support) / current_price
            key_levels.append({
                'level': support,
                'type': 'support',
                'strength': self._calculate_level_strength(data, support),
                'distance_pct': distance * 100
            })

        # 저항선을 주요 레벨로 추가
        for resistance in resistances:
            distance = abs(current_price - resistance) / current_price
            key_levels.append({
                'level': resistance,
                'type': 'resistance',
                'strength': self._calculate_level_strength(data, resistance),
                'distance_pct': distance * 100
            })

        # 강도순으로 정렬
        key_levels.sort(key=lambda x: x['strength'], reverse=True)

        return key_levels[:10]  # 상위 10개 주요 레벨

    def _calculate_level_strength(self, data: pd.DataFrame, level: float) -> float:
        """레벨의 강도 계산"""
        try:
            tolerance = level * 0.005  # 0.5% 허용오차
            touches = 0

            # 해당 레벨 근처에서 터치된 횟수 계산
            for _, row in data.iterrows():
                if abs(row['low'] - level) <= tolerance or abs(row['high'] - level) <= tolerance:
                    touches += 1

            # 터치 횟수를 기반으로 강도 계산 (0-100)
            strength = min(touches * 10, 100)
            return strength

        except Exception:
            return 0

    def _calculate_volume_profile(self, data: pd.DataFrame) -> Dict[str, float]:
        """볼륨 프로파일 계산"""
        try:
            recent_data = data.tail(50)  # 최근 50개 캔들

            profile = {
                'avg_volume': recent_data['volume'].mean(),
                'volume_trend': self._calculate_volume_trend(recent_data),
                'volume_spike_ratio': recent_data['volume'].iloc[-1] / recent_data['volume'].mean(),
                'high_volume_price_levels': self._find_high_volume_levels(recent_data)
            }

            return profile

        except Exception as e:
            self.logger.error(f"Volume profile calculation error: {e}")
            return {}

    def _calculate_volume_trend(self, data: pd.DataFrame) -> float:
        """볼륨 트렌드 계산"""
        if len(data) < 10:
            return 0

        volume_ma_short = data['volume'].rolling(5).mean()
        volume_ma_long = data['volume'].rolling(10).mean()

        trend = (volume_ma_short.iloc[-1] - volume_ma_long.iloc[-1]) / volume_ma_long.iloc[-1] * 100
        return trend

    def _find_high_volume_levels(self, data: pd.DataFrame) -> List[float]:
        """고거래량 가격대 찾기"""
        try:
            # 가격별 거래량 집계
            price_volume = {}

            for _, row in data.iterrows():
                price_range = round(row['close'] / 1000) * 1000  # 1000원 단위로 그룹화
                if price_range in price_volume:
                    price_volume[price_range] += row['volume']
                else:
                    price_volume[price_range] = row['volume']

            # 거래량 상위 3개 가격대 반환
            sorted_levels = sorted(price_volume.items(), key=lambda x: x[1], reverse=True)
            return [level[0] for level in sorted_levels[:3]]

        except Exception:
            return []

    def _detect_chart_patterns(self, data: pd.DataFrame) -> List[PatternSignal]:
        """차트 패턴 탐지"""
        patterns = []

        try:
            if len(data) < 50:
                return patterns

            # 1. 헤드앤숄더 패턴 탐지
            head_shoulder_patterns = self._detect_head_and_shoulders(data)
            patterns.extend(head_shoulder_patterns)

            # 2. 더블탑/더블바텀 패턴 탐지
            double_patterns = self._detect_double_patterns(data)
            patterns.extend(double_patterns)

            # 3. 삼각패턴 탐지
            triangle_patterns = self._detect_triangle_patterns(data)
            patterns.extend(triangle_patterns)

            # 4. 플래그/패넌트 패턴 탐지
            flag_patterns = self._detect_flag_patterns(data)
            patterns.extend(flag_patterns)

            # 5. 웨지 패턴 탐지
            wedge_patterns = self._detect_wedge_patterns(data)
            patterns.extend(wedge_patterns)

            # 6. 컵앤핸들 패턴 탐지
            cup_handle_patterns = self._detect_cup_and_handle(data)
            patterns.extend(cup_handle_patterns)

            # 신뢰도 기준으로 필터링
            patterns = [p for p in patterns if p.confidence >= self.min_pattern_confidence]

            # 신뢰도 순으로 정렬
            patterns.sort(key=lambda x: x.confidence, reverse=True)

        except Exception as e:
            self.logger.error(f"Pattern detection error: {e}")

        return patterns

    def _detect_head_and_shoulders(self, data: pd.DataFrame) -> List[PatternSignal]:
        """헤드앤숄더 패턴 탐지"""
        patterns = []

        try:
            highs = data['high'].values
            lows = data['low'].values
            closes = data['close'].values

            # 최근 40개 캔들에서 패턴 찾기
            for i in range(20, len(data) - 20):
                # 피크 찾기 (좌어깨, 머리, 우어깨)
                left_shoulder_idx = self._find_local_peak(highs, i-15, i-5)
                head_idx = self._find_local_peak(highs, i-5, i+5)
                right_shoulder_idx = self._find_local_peak(highs, i+5, i+15)

                if left_shoulder_idx and head_idx and right_shoulder_idx:
                    left_shoulder = highs[left_shoulder_idx]
                    head = highs[head_idx]
                    right_shoulder = highs[right_shoulder_idx]

                    # 헤드앤숄더 조건 확인
                    if (head > left_shoulder * 1.02 and head > right_shoulder * 1.02 and
                        abs(left_shoulder - right_shoulder) / left_shoulder < 0.05):

                        # 넥라인 계산
                        left_valley = self._find_local_valley(lows, left_shoulder_idx, head_idx)
                        right_valley = self._find_local_valley(lows, head_idx, right_shoulder_idx)

                        if left_valley and right_valley:
                            neckline = (lows[left_valley] + lows[right_valley]) / 2
                            current_price = closes[-1]

                            # 패턴 완성 확인 (가격이 넥라인 아래로 돌파)
                            if current_price < neckline:
                                # 목표가 계산 (헤드에서 넥라인까지 거리만큼 하락)
                                pattern_height = head - neckline
                                target_price = neckline - pattern_height
                                stop_loss = head * 1.02

                                confidence = self._calculate_pattern_confidence(
                                    data, 'head_and_shoulders',
                                    [left_shoulder_idx, head_idx, right_shoulder_idx]
                                )

                                patterns.append(PatternSignal(
                                    pattern_type=PatternType.HEAD_AND_SHOULDERS,
                                    confidence=confidence,
                                    entry_price=current_price,
                                    target_price=target_price,
                                    stop_loss=stop_loss,
                                    risk_reward_ratio=(current_price - target_price) / (stop_loss - current_price),
                                    time_horizon="medium",
                                    description=f"헤드앤숄더 패턴 - 넥라인: {neckline:.0f}, 목표가: {target_price:.0f}"
                                ))

            # 역 헤드앤숄더 패턴도 탐지
            inv_patterns = self._detect_inverse_head_and_shoulders(data)
            patterns.extend(inv_patterns)

        except Exception as e:
            self.logger.error(f"Head and shoulders detection error: {e}")

        return patterns

    def _detect_inverse_head_and_shoulders(self, data: pd.DataFrame) -> List[PatternSignal]:
        """역 헤드앤숄더 패턴 탐지"""
        patterns = []

        try:
            highs = data['high'].values
            lows = data['low'].values
            closes = data['close'].values

            for i in range(20, len(data) - 20):
                # 밸리 찾기 (좌어깨, 머리, 우어깨)
                left_shoulder_idx = self._find_local_valley(lows, i-15, i-5)
                head_idx = self._find_local_valley(lows, i-5, i+5)
                right_shoulder_idx = self._find_local_valley(lows, i+5, i+15)

                if left_shoulder_idx and head_idx and right_shoulder_idx:
                    left_shoulder = lows[left_shoulder_idx]
                    head = lows[head_idx]
                    right_shoulder = lows[right_shoulder_idx]

                    # 역 헤드앤숄더 조건 확인
                    if (head < left_shoulder * 0.98 and head < right_shoulder * 0.98 and
                        abs(left_shoulder - right_shoulder) / left_shoulder < 0.05):

                        # 넥라인 계산
                        left_peak = self._find_local_peak(highs, left_shoulder_idx, head_idx)
                        right_peak = self._find_local_peak(highs, head_idx, right_shoulder_idx)

                        if left_peak and right_peak:
                            neckline = (highs[left_peak] + highs[right_peak]) / 2
                            current_price = closes[-1]

                            # 패턴 완성 확인 (가격이 넥라인 위로 돌파)
                            if current_price > neckline:
                                pattern_height = neckline - head
                                target_price = neckline + pattern_height
                                stop_loss = head * 0.98

                                confidence = self._calculate_pattern_confidence(
                                    data, 'inverse_head_and_shoulders',
                                    [left_shoulder_idx, head_idx, right_shoulder_idx]
                                )

                                patterns.append(PatternSignal(
                                    pattern_type=PatternType.INVERSE_HEAD_AND_SHOULDERS,
                                    confidence=confidence,
                                    entry_price=current_price,
                                    target_price=target_price,
                                    stop_loss=stop_loss,
                                    risk_reward_ratio=(target_price - current_price) / (current_price - stop_loss),
                                    time_horizon="medium",
                                    description=f"역 헤드앤숄더 패턴 - 넥라인: {neckline:.0f}, 목표가: {target_price:.0f}"
                                ))

        except Exception as e:
            self.logger.error(f"Inverse head and shoulders detection error: {e}")

        return patterns

    def _detect_double_patterns(self, data: pd.DataFrame) -> List[PatternSignal]:
        """더블탑/더블바텀 패턴 탐지"""
        patterns = []

        try:
            highs = data['high'].values
            lows = data['low'].values
            closes = data['close'].values

            # 더블탑 패턴
            for i in range(15, len(data) - 15):
                first_peak_idx = self._find_local_peak(highs, i-10, i)
                second_peak_idx = self._find_local_peak(highs, i, i+10)

                if first_peak_idx and second_peak_idx:
                    first_peak = highs[first_peak_idx]
                    second_peak = highs[second_peak_idx]

                    # 더블탑 조건: 두 피크가 비슷한 높이
                    if abs(first_peak - second_peak) / first_peak < 0.03:
                        # 중간 밸리 찾기
                        valley_idx = self._find_local_valley(lows, first_peak_idx, second_peak_idx)

                        if valley_idx:
                            valley = lows[valley_idx]
                            current_price = closes[-1]

                            # 패턴 완성 확인
                            if current_price < valley:
                                pattern_height = first_peak - valley
                                target_price = valley - pattern_height
                                stop_loss = max(first_peak, second_peak) * 1.02

                                confidence = self._calculate_pattern_confidence(
                                    data, 'double_top', [first_peak_idx, valley_idx, second_peak_idx]
                                )

                                patterns.append(PatternSignal(
                                    pattern_type=PatternType.DOUBLE_TOP,
                                    confidence=confidence,
                                    entry_price=current_price,
                                    target_price=target_price,
                                    stop_loss=stop_loss,
                                    risk_reward_ratio=(current_price - target_price) / (stop_loss - current_price),
                                    time_horizon="medium",
                                    description=f"더블탑 패턴 - 지지선: {valley:.0f}, 목표가: {target_price:.0f}"
                                ))

            # 더블바텀 패턴
            for i in range(15, len(data) - 15):
                first_valley_idx = self._find_local_valley(lows, i-10, i)
                second_valley_idx = self._find_local_valley(lows, i, i+10)

                if first_valley_idx and second_valley_idx:
                    first_valley = lows[first_valley_idx]
                    second_valley = lows[second_valley_idx]

                    # 더블바텀 조건
                    if abs(first_valley - second_valley) / first_valley < 0.03:
                        # 중간 피크 찾기
                        peak_idx = self._find_local_peak(highs, first_valley_idx, second_valley_idx)

                        if peak_idx:
                            peak = highs[peak_idx]
                            current_price = closes[-1]

                            # 패턴 완성 확인
                            if current_price > peak:
                                pattern_height = peak - first_valley
                                target_price = peak + pattern_height
                                stop_loss = min(first_valley, second_valley) * 0.98

                                confidence = self._calculate_pattern_confidence(
                                    data, 'double_bottom', [first_valley_idx, peak_idx, second_valley_idx]
                                )

                                patterns.append(PatternSignal(
                                    pattern_type=PatternType.DOUBLE_BOTTOM,
                                    confidence=confidence,
                                    entry_price=current_price,
                                    target_price=target_price,
                                    stop_loss=stop_loss,
                                    risk_reward_ratio=(target_price - current_price) / (current_price - stop_loss),
                                    time_horizon="medium",
                                    description=f"더블바텀 패턴 - 저항선: {peak:.0f}, 목표가: {target_price:.0f}"
                                ))

        except Exception as e:
            self.logger.error(f"Double pattern detection error: {e}")

        return patterns

    def _detect_triangle_patterns(self, data: pd.DataFrame) -> List[PatternSignal]:
        """삼각패턴 탐지"""
        patterns = []

        try:
            highs = data['high'].values
            lows = data['low'].values
            closes = data['close'].values

            # 최근 30개 캔들에서 삼각패턴 찾기
            recent_data = data.tail(30)

            if len(recent_data) < 20:
                return patterns

            # 상승 삼각패턴 (수평 저항선 + 상승 지지선)
            resistance_level = recent_data['high'].max()

            # 지지선의 기울기 계산
            lows_recent = recent_data['low'].values
            x_vals = np.arange(len(lows_recent))

            # 선형 회귀로 지지선 기울기 계산
            if len(x_vals) > 5:
                slope, intercept = np.polyfit(x_vals, lows_recent, 1)

                # 상승 삼각패턴 조건
                if slope > 0:  # 상승하는 지지선
                    current_price = closes[-1]

                    # 저항선 근처에서 돌파 확인
                    if current_price >= resistance_level * 0.98:
                        target_price = resistance_level * 1.1  # 10% 상승 목표
                        support_line = slope * len(x_vals) + intercept
                        stop_loss = support_line * 0.98

                        confidence = self._calculate_triangle_confidence(recent_data, 'ascending')

                        patterns.append(PatternSignal(
                            pattern_type=PatternType.TRIANGLE_ASCENDING,
                            confidence=confidence,
                            entry_price=current_price,
                            target_price=target_price,
                            stop_loss=stop_loss,
                            risk_reward_ratio=(target_price - current_price) / (current_price - stop_loss),
                            time_horizon="short",
                            description=f"상승 삼각패턴 - 저항선: {resistance_level:.0f}, 목표가: {target_price:.0f}"
                        ))

                # 하락 삼각패턴 (하락 저항선 + 수평 지지선)
                elif slope < 0:  # 하락하는 저항선
                    support_level = recent_data['low'].min()
                    current_price = closes[-1]

                    # 지지선 근처에서 하락 돌파 확인
                    if current_price <= support_level * 1.02:
                        target_price = support_level * 0.9  # 10% 하락 목표
                        resistance_line = slope * len(x_vals) + intercept
                        stop_loss = resistance_line * 1.02

                        confidence = self._calculate_triangle_confidence(recent_data, 'descending')

                        patterns.append(PatternSignal(
                            pattern_type=PatternType.TRIANGLE_DESCENDING,
                            confidence=confidence,
                            entry_price=current_price,
                            target_price=target_price,
                            stop_loss=stop_loss,
                            risk_reward_ratio=(current_price - target_price) / (stop_loss - current_price),
                            time_horizon="short",
                            description=f"하락 삼각패턴 - 지지선: {support_level:.0f}, 목표가: {target_price:.0f}"
                        ))

        except Exception as e:
            self.logger.error(f"Triangle pattern detection error: {e}")

        return patterns

    def _detect_flag_patterns(self, data: pd.DataFrame) -> List[PatternSignal]:
        """플래그/패넌트 패턴 탐지"""
        patterns = []

        try:
            if len(data) < 30:
                return patterns

            closes = data['close'].values
            volumes = data['volume'].values

            # 최근 강한 움직임 후 횡보 구간 찾기
            recent_20 = data.tail(20)
            previous_20 = data.iloc[-40:-20] if len(data) >= 40 else data.iloc[:-20]

            if len(previous_20) < 10:
                return patterns

            # 이전 구간의 가격 변동률
            prev_change = (previous_20['close'].iloc[-1] - previous_20['close'].iloc[0]) / previous_20['close'].iloc[0]

            # 최근 구간의 변동성 (횡보 여부 확인)
            recent_volatility = recent_20['close'].std() / recent_20['close'].mean()

            # 강한 상승 후 횡보 (상승 플래그)
            if prev_change > 0.1 and recent_volatility < 0.05:  # 10% 상승 후 5% 미만 변동성
                current_price = closes[-1]
                flag_high = recent_20['high'].max()
                flag_low = recent_20['low'].min()

                # 플래그 높이
                flag_height = flag_high - flag_low

                # 상승 돌파 확인
                if current_price >= flag_high * 0.99:
                    target_price = current_price + (previous_20['close'].iloc[-1] - previous_20['close'].iloc[0])
                    stop_loss = flag_low * 0.98

                    confidence = self._calculate_flag_confidence(data, 'bullish')

                    patterns.append(PatternSignal(
                        pattern_type=PatternType.FLAG_BULLISH,
                        confidence=confidence,
                        entry_price=current_price,
                        target_price=target_price,
                        stop_loss=stop_loss,
                        risk_reward_ratio=(target_price - current_price) / (current_price - stop_loss),
                        time_horizon="short",
                        description=f"상승 플래그 패턴 - 목표가: {target_price:.0f}"
                    ))

            # 강한 하락 후 횡보 (하락 플래그)
            elif prev_change < -0.1 and recent_volatility < 0.05:
                current_price = closes[-1]
                flag_high = recent_20['high'].max()
                flag_low = recent_20['low'].min()

                # 하락 돌파 확인
                if current_price <= flag_low * 1.01:
                    target_price = current_price - abs(previous_20['close'].iloc[-1] - previous_20['close'].iloc[0])
                    stop_loss = flag_high * 1.02

                    confidence = self._calculate_flag_confidence(data, 'bearish')

                    patterns.append(PatternSignal(
                        pattern_type=PatternType.FLAG_BEARISH,
                        confidence=confidence,
                        entry_price=current_price,
                        target_price=target_price,
                        stop_loss=stop_loss,
                        risk_reward_ratio=(current_price - target_price) / (stop_loss - current_price),
                        time_horizon="short",
                        description=f"하락 플래그 패턴 - 목표가: {target_price:.0f}"
                    ))

        except Exception as e:
            self.logger.error(f"Flag pattern detection error: {e}")

        return patterns

    def _detect_wedge_patterns(self, data: pd.DataFrame) -> List[PatternSignal]:
        """웨지 패턴 탐지"""
        patterns = []

        try:
            if len(data) < 25:
                return patterns

            recent_data = data.tail(25)
            highs = recent_data['high'].values
            lows = recent_data['low'].values
            closes = recent_data['close'].values

            # 상승/하락 추세선 계산
            x_vals = np.arange(len(highs))

            # 저항선 기울기 (고점들)
            high_peaks = []
            for i in range(2, len(highs)-2):
                if highs[i] > highs[i-1] and highs[i] > highs[i+1]:
                    high_peaks.append((i, highs[i]))

            # 지지선 기울기 (저점들)
            low_valleys = []
            for i in range(2, len(lows)-2):
                if lows[i] < lows[i-1] and lows[i] < lows[i+1]:
                    low_valleys.append((i, lows[i]))

            if len(high_peaks) >= 2 and len(low_valleys) >= 2:
                # 저항선 기울기
                resist_x = [p[0] for p in high_peaks]
                resist_y = [p[1] for p in high_peaks]
                resist_slope = np.polyfit(resist_x, resist_y, 1)[0]

                # 지지선 기울기
                support_x = [p[0] for p in low_valleys]
                support_y = [p[1] for p in low_valleys]
                support_slope = np.polyfit(support_x, support_y, 1)[0]

                current_price = closes[-1]

                # 상승 웨지 (두 선 모두 상승하지만 지지선이 더 가파름)
                if resist_slope > 0 and support_slope > 0 and support_slope > resist_slope:
                    # 하락 돌파 시 하락 신호
                    current_support = support_y[-1] + support_slope * (len(closes) - support_x[-1])

                    if current_price <= current_support * 1.01:
                        wedge_height = resist_y[-1] - support_y[0]
                        target_price = current_price - wedge_height
                        stop_loss = resist_y[-1] * 1.02

                        confidence = self._calculate_wedge_confidence(recent_data, 'rising')

                        patterns.append(PatternSignal(
                            pattern_type=PatternType.WEDGE_RISING,
                            confidence=confidence,
                            entry_price=current_price,
                            target_price=target_price,
                            stop_loss=stop_loss,
                            risk_reward_ratio=(current_price - target_price) / (stop_loss - current_price),
                            time_horizon="medium",
                            description=f"상승 웨지 패턴 - 목표가: {target_price:.0f}"
                        ))

                # 하락 웨지 (두 선 모두 하락하지만 저항선이 더 가파름)
                elif resist_slope < 0 and support_slope < 0 and resist_slope < support_slope:
                    # 상승 돌파 시 상승 신호
                    current_resistance = resist_y[-1] + resist_slope * (len(closes) - resist_x[-1])

                    if current_price >= current_resistance * 0.99:
                        wedge_height = resist_y[0] - support_y[-1]
                        target_price = current_price + wedge_height
                        stop_loss = support_y[-1] * 0.98

                        confidence = self._calculate_wedge_confidence(recent_data, 'falling')

                        patterns.append(PatternSignal(
                            pattern_type=PatternType.WEDGE_FALLING,
                            confidence=confidence,
                            entry_price=current_price,
                            target_price=target_price,
                            stop_loss=stop_loss,
                            risk_reward_ratio=(target_price - current_price) / (current_price - stop_loss),
                            time_horizon="medium",
                            description=f"하락 웨지 패턴 - 목표가: {target_price:.0f}"
                        ))

        except Exception as e:
            self.logger.error(f"Wedge pattern detection error: {e}")

        return patterns

    def _detect_cup_and_handle(self, data: pd.DataFrame) -> List[PatternSignal]:
        """컵앤핸들 패턴 탐지"""
        patterns = []

        try:
            if len(data) < 50:
                return patterns

            closes = data['close'].values
            highs = data['high'].values
            lows = data['low'].values

            # 컵 형성 구간 (전체의 80%)
            cup_size = int(len(data) * 0.8)
            cup_data = data.iloc[:cup_size]

            # 핸들 구간 (나머지 20%)
            handle_data = data.iloc[cup_size:]

            if len(handle_data) < 10:
                return patterns

            # 컵의 특성 확인
            cup_high = cup_data['high'].max()
            cup_low = cup_data['low'].min()
            cup_depth = (cup_high - cup_low) / cup_high

            # 컵 조건: 20-50% 조정
            if 0.2 <= cup_depth <= 0.5:
                # 핸들 특성 확인
                handle_high = handle_data['high'].max()
                handle_low = handle_data['low'].min()
                handle_depth = (handle_high - handle_low) / handle_high

                # 핸들 조건: 컵보다 얕은 조정 (5-15%)
                if 0.05 <= handle_depth <= 0.15 and handle_high < cup_high:
                    current_price = closes[-1]

                    # 돌파 확인 (컵의 고점 근처)
                    if current_price >= cup_high * 0.98:
                        # 목표가: 컵의 깊이만큼 상승
                        target_price = cup_high + (cup_high - cup_low)
                        stop_loss = handle_low * 0.98

                        confidence = self._calculate_cup_handle_confidence(cup_data, handle_data)

                        patterns.append(PatternSignal(
                            pattern_type=PatternType.CUP_AND_HANDLE,
                            confidence=confidence,
                            entry_price=current_price,
                            target_price=target_price,
                            stop_loss=stop_loss,
                            risk_reward_ratio=(target_price - current_price) / (current_price - stop_loss),
                            time_horizon="long",
                            description=f"컵앤핸들 패턴 - 컵 고점: {cup_high:.0f}, 목표가: {target_price:.0f}"
                        ))

        except Exception as e:
            self.logger.error(f"Cup and handle detection error: {e}")

        return patterns

    def _find_local_peak(self, data: np.ndarray, start: int, end: int) -> Optional[int]:
        """지정 구간에서 로컬 최고점 찾기"""
        try:
            if start < 0 or end >= len(data) or start >= end:
                return None

            max_idx = start
            for i in range(start, end + 1):
                if data[i] > data[max_idx]:
                    max_idx = i

            # 실제 로컬 피크인지 확인
            if (max_idx > 0 and max_idx < len(data) - 1 and
                data[max_idx] > data[max_idx - 1] and data[max_idx] > data[max_idx + 1]):
                return max_idx

            return None

        except Exception:
            return None

    def _find_local_valley(self, data: np.ndarray, start: int, end: int) -> Optional[int]:
        """지정 구간에서 로컬 최저점 찾기"""
        try:
            if start < 0 or end >= len(data) or start >= end:
                return None

            min_idx = start
            for i in range(start, end + 1):
                if data[i] < data[min_idx]:
                    min_idx = i

            # 실제 로컬 밸리인지 확인
            if (min_idx > 0 and min_idx < len(data) - 1 and
                data[min_idx] < data[min_idx - 1] and data[min_idx] < data[min_idx + 1]):
                return min_idx

            return None

        except Exception:
            return None

    def _calculate_pattern_confidence(self, data: pd.DataFrame, pattern_type: str, key_points: List[int]) -> float:
        """패턴 신뢰도 계산"""
        try:
            base_confidence = 60

            # 거래량 확인 보너스
            if 'volume' in data.columns:
                recent_volume = data['volume'].tail(5).mean()
                avg_volume = data['volume'].mean()
                if recent_volume > avg_volume * 1.5:
                    base_confidence += 15

            # 패턴의 대칭성 확인
            if len(key_points) >= 3:
                symmetry_score = self._calculate_symmetry_score(data, key_points)
                base_confidence += symmetry_score * 10

            # RSI 다이버전스 확인
            if 'rsi' in data.columns:
                rsi_confirmation = self._check_rsi_divergence(data, pattern_type)
                if rsi_confirmation:
                    base_confidence += 10

            return min(base_confidence, 95)  # 최대 95%

        except Exception:
            return 60

    def _calculate_symmetry_score(self, data: pd.DataFrame, key_points: List[int]) -> float:
        """패턴 대칭성 점수 계산 (0-1)"""
        try:
            if len(key_points) < 3:
                return 0.5

            # 간격의 일관성 확인
            intervals = []
            for i in range(1, len(key_points)):
                intervals.append(key_points[i] - key_points[i-1])

            if len(intervals) > 1:
                interval_std = np.std(intervals)
                interval_mean = np.mean(intervals)
                symmetry = 1 - min(interval_std / interval_mean, 1) if interval_mean > 0 else 0.5
                return symmetry

            return 0.5

        except Exception:
            return 0.5

    def _check_rsi_divergence(self, data: pd.DataFrame, pattern_type: str) -> bool:
        """RSI 다이버전스 확인"""
        try:
            if 'rsi' in data.columns and len(data) >= 20:
                recent_rsi = data['rsi'].tail(10)
                recent_close = data['close'].tail(10)

                rsi_trend = recent_rsi.iloc[-1] - recent_rsi.iloc[0]
                price_trend = recent_close.iloc[-1] - recent_close.iloc[0]

                # 가격과 RSI의 방향이 반대면 다이버전스
                if (price_trend > 0 and rsi_trend < 0) or (price_trend < 0 and rsi_trend > 0):
                    return True

            return False

        except Exception:
            return False

    def _calculate_triangle_confidence(self, data: pd.DataFrame, triangle_type: str) -> float:
        """삼각패턴 신뢰도 계산"""
        base_confidence = 65

        try:
            # 거래량 감소 패턴 확인 (삼각패턴의 특징)
            if 'volume' in data.columns:
                early_volume = data['volume'].head(10).mean()
                late_volume = data['volume'].tail(10).mean()

                if late_volume < early_volume * 0.8:  # 20% 이상 감소
                    base_confidence += 10

            # 수렴도 확인
            convergence_score = self._calculate_convergence_score(data)
            base_confidence += convergence_score * 15

            return min(base_confidence, 90)

        except Exception:
            return 65

    def _calculate_convergence_score(self, data: pd.DataFrame) -> float:
        """삼각패턴 수렴도 계산 (0-1)"""
        try:
            highs = data['high'].values
            lows = data['low'].values

            # 초기와 최종 구간의 고저 차이 비교
            initial_range = np.mean(highs[:5]) - np.mean(lows[:5])
            final_range = np.mean(highs[-5:]) - np.mean(lows[-5:])

            if initial_range > 0:
                convergence = 1 - (final_range / initial_range)
                return max(0, min(1, convergence))

            return 0.5

        except Exception:
            return 0.5

    def _calculate_flag_confidence(self, data: pd.DataFrame, flag_type: str) -> float:
        """플래그 패턴 신뢰도 계산"""
        base_confidence = 70

        try:
            # 이전 강한 움직임 확인
            if len(data) >= 40:
                prev_movement = abs(data['close'].iloc[-20] - data['close'].iloc[-40]) / data['close'].iloc[-40]
                if prev_movement > 0.15:  # 15% 이상 움직임
                    base_confidence += 10

            # 플래그 구간의 거래량 감소 확인
            if 'volume' in data.columns:
                flag_volume = data['volume'].tail(15).mean()
                trend_volume = data['volume'].iloc[-35:-20].mean()

                if flag_volume < trend_volume * 0.7:  # 30% 이상 감소
                    base_confidence += 10

            return min(base_confidence, 85)

        except Exception:
            return 70

    def _calculate_wedge_confidence(self, data: pd.DataFrame, wedge_type: str) -> float:
        """웨지 패턴 신뢰도 계산"""
        base_confidence = 65

        try:
            # 거래량 패턴 확인
            if 'volume' in data.columns:
                volume_trend = data['volume'].tail(10).mean() / data['volume'].head(10).mean()
                if volume_trend < 0.8:  # 거래량 감소
                    base_confidence += 10

            # 웨지의 기울기 적절성 확인
            price_range_initial = data['high'].head(5).mean() - data['low'].head(5).mean()
            price_range_final = data['high'].tail(5).mean() - data['low'].tail(5).mean()

            if price_range_final < price_range_initial * 0.6:  # 40% 이상 수렴
                base_confidence += 15

            return min(base_confidence, 85)

        except Exception:
            return 65

    def _calculate_cup_handle_confidence(self, cup_data: pd.DataFrame, handle_data: pd.DataFrame) -> float:
        """컵앤핸들 패턴 신뢰도 계산"""
        base_confidence = 75

        try:
            # 컵의 형태 확인 (U자 형태)
            cup_shape_score = self._evaluate_cup_shape(cup_data)
            base_confidence += cup_shape_score * 10

            # 핸들의 거래량 확인
            if 'volume' in handle_data.columns and 'volume' in cup_data.columns:
                handle_volume = handle_data['volume'].mean()
                cup_volume = cup_data['volume'].mean()

                if handle_volume < cup_volume * 0.7:  # 핸들에서 거래량 감소
                    base_confidence += 10

            return min(base_confidence, 90)

        except Exception:
            return 75

    def _evaluate_cup_shape(self, cup_data: pd.DataFrame) -> float:
        """컵 형태 평가 (0-1, U자 형태일수록 높은 점수)"""
        try:
            lows = cup_data['low'].values

            # 컵의 좌우 대칭성 확인
            mid_point = len(lows) // 2
            left_side = lows[:mid_point]
            right_side = lows[mid_point:]

            # 최저점이 중간 부근에 있는지 확인
            min_idx = np.argmin(lows)
            center_score = 1 - abs(min_idx - mid_point) / mid_point

            return max(0, min(1, center_score))

        except Exception:
            return 0.5

    def _analyze_technical_signals(self, data: pd.DataFrame) -> Dict[str, Any]:
        """기술적 신호 분석"""
        try:
            signals = self.trading_strategies.get_all_strategy_signals(data)

            # 신호 요약
            buy_signals = sum(1 for s in signals.values() if s.get('signal', 0) > 0)
            sell_signals = sum(1 for s in signals.values() if s.get('signal', 0) < 0)
            neutral_signals = len(signals) - buy_signals - sell_signals

            # 신뢰도 계산
            total_signals = buy_signals + sell_signals
            signal_confidence = (max(buy_signals, sell_signals) / total_signals * 100) if total_signals > 0 else 0

            return {
                'signals': signals,
                'summary': {
                    'buy_signals': buy_signals,
                    'sell_signals': sell_signals,
                    'neutral_signals': neutral_signals,
                    'signal_confidence': signal_confidence,
                    'dominant_direction': 'bullish' if buy_signals > sell_signals else 'bearish' if sell_signals > buy_signals else 'neutral'
                }
            }

        except Exception as e:
            self.logger.error(f"Technical signals analysis error: {e}")
            return {'error': str(e)}

    def _analyze_volume_patterns(self, data: pd.DataFrame) -> Dict[str, Any]:
        """거래량 패턴 분석"""
        try:
            recent_data = data.tail(20)

            # 거래량 지표들
            volume_sma = recent_data['volume'].rolling(10).mean()
            current_volume = recent_data['volume'].iloc[-1]
            avg_volume = volume_sma.iloc[-1]

            # OBV 계산
            obv = self._calculate_obv(recent_data)

            analysis = {
                'current_volume': current_volume,
                'average_volume': avg_volume,
                'volume_ratio': current_volume / avg_volume if avg_volume > 0 else 0,
                'obv_trend': 'rising' if obv[-1] > obv[-5] else 'falling',
                'volume_pattern': self._identify_volume_pattern(recent_data),
                'volume_confirmation': self._check_volume_confirmation(recent_data)
            }

            return analysis

        except Exception as e:
            self.logger.error(f"Volume pattern analysis error: {e}")
            return {}

    def _calculate_obv(self, data: pd.DataFrame) -> np.ndarray:
        """OBV (On-Balance Volume) 계산"""
        obv = np.zeros(len(data))
        obv[0] = data['volume'].iloc[0]

        for i in range(1, len(data)):
            if data['close'].iloc[i] > data['close'].iloc[i-1]:
                obv[i] = obv[i-1] + data['volume'].iloc[i]
            elif data['close'].iloc[i] < data['close'].iloc[i-1]:
                obv[i] = obv[i-1] - data['volume'].iloc[i]
            else:
                obv[i] = obv[i-1]

        return obv

    def _identify_volume_pattern(self, data: pd.DataFrame) -> str:
        """거래량 패턴 식별"""
        volume_trend = data['volume'].pct_change().tail(5).mean()

        if volume_trend > 0.1:
            return "increasing"
        elif volume_trend < -0.1:
            return "decreasing"
        else:
            return "stable"

    def _check_volume_confirmation(self, data: pd.DataFrame) -> bool:
        """거래량 확인 신호"""
        price_change = data['close'].pct_change().iloc[-1]
        volume_change = data['volume'].pct_change().iloc[-1]

        # 가격 상승 시 거래량도 증가하면 확인 신호
        return (price_change > 0 and volume_change > 0) or (price_change < 0 and volume_change > 0)

    def _analyze_momentum(self, data: pd.DataFrame) -> Dict[str, Any]:
        """모멘텀 분석"""
        try:
            analysis = {}

            # RSI 모멘텀
            if 'rsi' in data.columns:
                rsi_current = data['rsi'].iloc[-1]
                analysis['rsi'] = {
                    'value': rsi_current,
                    'condition': 'overbought' if rsi_current > 70 else 'oversold' if rsi_current < 30 else 'neutral'
                }

            # MACD 모멘텀
            if 'macd' in data.columns and 'macd_signal' in data.columns:
                macd_current = data['macd'].iloc[-1]
                macd_signal_current = data['macd_signal'].iloc[-1]
                analysis['macd'] = {
                    'value': macd_current,
                    'signal': macd_signal_current,
                    'condition': 'bullish' if macd_current > macd_signal_current else 'bearish'
                }

            # 스토캐스틱 모멘텀
            if 'stoch_k' in data.columns:
                stoch_k = data['stoch_k'].iloc[-1]
                analysis['stochastic'] = {
                    'value': stoch_k,
                    'condition': 'overbought' if stoch_k > 80 else 'oversold' if stoch_k < 20 else 'neutral'
                }

            return analysis

        except Exception as e:
            self.logger.error(f"Momentum analysis error: {e}")
            return {}

    def _create_overall_assessment(self, timeframe_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """종합 평가 생성"""
        try:
            assessment = {
                'overall_trend': 'neutral',
                'confidence_score': 0,
                'key_insights': [],
                'risk_assessment': 'medium',
                'time_horizon': 'medium-term'
            }

            # 각 시간대별 트렌드 수집
            trends = []
            confidences = []

            for timeframe, analysis in timeframe_analysis.items():
                if 'market_structure' in analysis:
                    trends.append(analysis['market_structure'].trend_direction.value)
                    confidences.append(analysis['market_structure'].trend_strength)

            # 종합 트렌드 결정
            if trends:
                bullish_count = trends.count('bullish')
                bearish_count = trends.count('bearish')

                if bullish_count > bearish_count:
                    assessment['overall_trend'] = 'bullish'
                elif bearish_count > bullish_count:
                    assessment['overall_trend'] = 'bearish'
                else:
                    assessment['overall_trend'] = 'neutral'

                # 신뢰도 점수
                assessment['confidence_score'] = np.mean(confidences) if confidences else 0

            # 주요 인사이트 생성
            assessment['key_insights'] = self._generate_key_insights(timeframe_analysis)

            return assessment

        except Exception as e:
            self.logger.error(f"Overall assessment error: {e}")
            return {'error': str(e)}

    def _generate_key_insights(self, timeframe_analysis: Dict[str, Any]) -> List[str]:
        """주요 인사이트 생성"""
        insights = []

        try:
            for timeframe, analysis in timeframe_analysis.items():
                # 기술적 신호 인사이트
                if 'technical_signals' in analysis and 'summary' in analysis['technical_signals']:
                    summary = analysis['technical_signals']['summary']
                    if summary['signal_confidence'] > 70:
                        insights.append(f"{timeframe} 시간대에서 {summary['dominant_direction']} 신호 강함 (신뢰도: {summary['signal_confidence']:.1f}%)")

                # 거래량 인사이트
                if 'volume_analysis' in analysis:
                    vol_analysis = analysis['volume_analysis']
                    if vol_analysis.get('volume_ratio', 0) > 2:
                        insights.append(f"{timeframe} 시간대에서 거래량 급증 (평균 대비 {vol_analysis['volume_ratio']:.1f}배)")

            return insights[:5]  # 최대 5개 인사이트

        except Exception:
            return []

    def _generate_trading_recommendations(self, analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """거래 추천 생성"""
        recommendations = []

        try:
            overall_assessment = analysis_result.get('overall_assessment', {})
            overall_trend = overall_assessment.get('overall_trend', 'neutral')
            confidence_score = overall_assessment.get('confidence_score', 0)

            if confidence_score > 60:  # 신뢰도가 60% 이상일 때만 추천
                if overall_trend == 'bullish':
                    recommendations.append({
                        'action': 'BUY',
                        'confidence': confidence_score,
                        'reasoning': '다중 시간대에서 상승 신호 확인',
                        'risk_level': 'medium',
                        'time_horizon': 'medium-term'
                    })
                elif overall_trend == 'bearish':
                    recommendations.append({
                        'action': 'SELL',
                        'confidence': confidence_score,
                        'reasoning': '다중 시간대에서 하락 신호 확인',
                        'risk_level': 'medium',
                        'time_horizon': 'medium-term'
                    })

            # 추가적인 조건부 추천들
            # TODO: 더 정교한 추천 로직 구현

            return recommendations

        except Exception as e:
            self.logger.error(f"Trading recommendations error: {e}")
            return []

    def get_agent_status(self) -> Dict[str, Any]:
        """Agent 상태 정보 반환"""
        return {
            'name': 'Chart Analysis AI Agent',
            'version': '1.0.0',
            'capabilities': [
                'Multi-timeframe analysis',
                'Pattern recognition',
                'Support/Resistance detection',
                'Volume analysis',
                'Technical signal analysis',
                'Market structure analysis'
            ],
            'status': 'active',
            'last_update': datetime.now().isoformat()
        }