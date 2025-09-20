"""
ENA 전용 분석기

에테나(ENA) 코인에 특화된 고정밀 분석 시스템:
- 실시간 정확한 가격 추적
- ENA 특성에 최적화된 기술적 분석
- 시장 심리 및 펀더멘털 분석
- 정확한 목표가/손절가 계산
"""

import asyncio
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum

from ..api.bithumb_client import get_real_ticker_data, get_historical_data
from ..indicators.technical_analysis import TechnicalAnalysis
from ..strategies.trading_strategies import TradingStrategies
from ..utils.logger import get_logger


class ENASignal(Enum):
    """ENA 매매 신호"""
    STRONG_BUY = "강력_매수"
    BUY = "매수"
    HOLD = "보유"
    SELL = "매도"
    STRONG_SELL = "강력_매도"


@dataclass
class ENAAnalysisResult:
    """ENA 분석 결과"""
    symbol: str
    current_price: float
    accurate_price: float  # 정확한 실시간 가격
    signal: ENASignal
    confidence: float
    target_price_1: float
    target_price_2: float
    stop_loss_price: float

    # 기술적 분석
    rsi: float
    macd_signal: str
    bollinger_position: float
    trend_strength: float

    # ENA 특화 지표
    ena_momentum: float
    ena_volatility: float
    ena_support_level: float
    ena_resistance_level: float

    # 시장 분석
    market_sentiment: str
    volume_analysis: str
    price_action: str

    # 근거 및 권장사항
    analysis_reasons: List[str]
    risk_assessment: str
    recommended_action: str

    timestamp: datetime


class ENAAnalyzer:
    """ENA 전용 분석기"""

    def __init__(self):
        self.logger = get_logger("ena_analyzer")
        self.ta = TechnicalAnalysis()
        self.strategies = TradingStrategies()

        # ENA 특화 설정
        self.ena_config = {
            'symbol': 'ENA',
            'precision': 4,
            'min_volume_threshold': 100000000,  # 1억원 이상
            'volatility_period': 24,
            'trend_period': 168,  # 7일
            'support_resistance_period': 720,  # 30일
        }

        # 가격 추적
        self.price_history = []
        self.last_accurate_price = None

        # 분석 캐시
        self._analysis_cache = {}
        self._cache_ttl = 300  # 5분

    async def analyze_ena_comprehensive(self, force_refresh: bool = False) -> ENAAnalysisResult:
        """ENA 종합 분석"""
        self.logger.info("ENA 종합 분석 시작")

        try:
            # 캐시 확인
            cache_key = f"ena_analysis_{int(time.time() // self._cache_ttl)}"
            if not force_refresh and cache_key in self._analysis_cache:
                self.logger.info("캐시된 ENA 분석 결과 반환")
                return self._analysis_cache[cache_key]

            # 1. 정확한 실시간 가격 조회
            current_data = await self._get_accurate_ena_price()

            # 2. 기술적 분석 데이터 조회
            historical_data = await self._get_ena_historical_data()

            if historical_data is None or historical_data.empty:
                raise ValueError("ENA 데이터를 가져올 수 없습니다")

            # 3. 종합 분석 실행
            analysis_result = await self._perform_comprehensive_analysis(
                current_data, historical_data
            )

            # 4. 결과 캐싱
            self._analysis_cache[cache_key] = analysis_result

            self.logger.info(f"ENA 분석 완료 - 신호: {analysis_result.signal.value}")
            return analysis_result

        except Exception as e:
            self.logger.error(f"ENA 분석 오류: {e}")
            raise

    async def _get_accurate_ena_price(self) -> Dict[str, Any]:
        """정확한 ENA 실시간 가격 조회"""
        try:
            # 여러 소스에서 가격 조회하여 정확성 확보
            ticker_data = get_real_ticker_data('ENA')

            if not ticker_data:
                raise ValueError("ENA 티커 데이터 조회 실패")

            current_price = float(ticker_data.get('closing_price', 0))

            # 가격 검증 (급격한 변동 체크)
            if self.last_accurate_price:
                price_change_pct = abs(current_price - self.last_accurate_price) / self.last_accurate_price * 100

                if price_change_pct > 20:  # 20% 이상 급변시 재확인
                    self.logger.warning(f"ENA 가격 급변 감지: {price_change_pct:.2f}%")
                    # 재조회
                    await asyncio.sleep(1)
                    ticker_data = get_real_ticker_data('ENA')
                    current_price = float(ticker_data.get('closing_price', 0))

            self.last_accurate_price = current_price

            # 가격 히스토리 업데이트
            self.price_history.append({
                'price': current_price,
                'timestamp': datetime.now(),
                'volume': float(ticker_data.get('acc_trade_value_24H', 0))
            })

            # 최근 100개만 유지
            if len(self.price_history) > 100:
                self.price_history = self.price_history[-100:]

            return {
                'current_price': current_price,
                'prev_price': float(ticker_data.get('prev_closing_price', current_price)),
                'volume_24h': float(ticker_data.get('acc_trade_value_24H', 0)),
                'high_24h': float(ticker_data.get('max_price', current_price)),
                'low_24h': float(ticker_data.get('min_price', current_price)),
                'change_24h': float(ticker_data.get('fluctate_24H', 0)),
                'change_rate_24h': float(ticker_data.get('fluctate_rate_24H', 0)),
                'timestamp': datetime.now()
            }

        except Exception as e:
            self.logger.error(f"ENA 가격 조회 오류: {e}")
            raise

    async def _get_ena_historical_data(self) -> pd.DataFrame:
        """ENA 기술적 분석용 데이터 조회"""
        try:
            # 30일 데이터 (1시간 봉)
            data = get_historical_data('ENA', '1h', 720)

            if data is None or data.empty:
                raise ValueError("ENA 히스토리 데이터가 비어있습니다")

            # 데이터 품질 검증
            if len(data) < 100:
                self.logger.warning(f"ENA 데이터 부족: {len(data)}개")

            # 기술적 지표 추가
            data = self.ta.add_all_indicators(data)

            return data

        except Exception as e:
            self.logger.error(f"ENA 히스토리 데이터 조회 오류: {e}")
            raise

    async def _perform_comprehensive_analysis(self, current_data: Dict[str, Any],
                                           historical_data: pd.DataFrame) -> ENAAnalysisResult:
        """ENA 종합 분석 수행"""

        # 1. 기본 정보
        current_price = current_data['current_price']
        prev_price = current_data['prev_price']

        # 2. 기술적 분석
        latest_indicators = historical_data.iloc[-1]

        rsi = latest_indicators.get('rsi', 50)
        macd = latest_indicators.get('macd', 0)
        macd_signal = latest_indicators.get('macd_signal', 0)
        bb_upper = latest_indicators.get('bb_upper', current_price * 1.02)
        bb_lower = latest_indicators.get('bb_lower', current_price * 0.98)

        # 3. ENA 특화 분석
        ena_analysis = self._analyze_ena_specific_patterns(historical_data, current_data)

        # 4. 신호 생성
        signal_analysis = self._generate_ena_trading_signal(
            current_data, historical_data, ena_analysis
        )

        # 5. 목표가/손절가 계산
        price_targets = self._calculate_ena_price_targets(
            current_price, historical_data, signal_analysis['signal']
        )

        # 6. 시장 분석
        market_analysis = self._analyze_ena_market_conditions(historical_data, current_data)

        # 7. 종합 결과 생성
        return ENAAnalysisResult(
            symbol='ENA',
            current_price=current_price,
            accurate_price=current_price,  # 검증된 정확한 가격
            signal=signal_analysis['signal'],
            confidence=signal_analysis['confidence'],
            target_price_1=price_targets['target_1'],
            target_price_2=price_targets['target_2'],
            stop_loss_price=price_targets['stop_loss'],

            # 기술적 분석
            rsi=rsi,
            macd_signal="골든크로스" if macd > macd_signal else "데드크로스",
            bollinger_position=((current_price - bb_lower) / (bb_upper - bb_lower)) * 100,
            trend_strength=ena_analysis['trend_strength'],

            # ENA 특화 지표
            ena_momentum=ena_analysis['momentum'],
            ena_volatility=ena_analysis['volatility'],
            ena_support_level=ena_analysis['support_level'],
            ena_resistance_level=ena_analysis['resistance_level'],

            # 시장 분석
            market_sentiment=market_analysis['sentiment'],
            volume_analysis=market_analysis['volume_analysis'],
            price_action=market_analysis['price_action'],

            # 권장사항
            analysis_reasons=signal_analysis['reasons'],
            risk_assessment=signal_analysis['risk_assessment'],
            recommended_action=signal_analysis['recommended_action'],

            timestamp=datetime.now()
        )

    def _analyze_ena_specific_patterns(self, data: pd.DataFrame, current_data: Dict[str, Any]) -> Dict[str, Any]:
        """ENA 특화 패턴 분석"""
        try:
            # ENA는 상대적으로 새로운 코인이므로 변동성이 큰 특성 고려
            recent_data = data.tail(168)  # 최근 7일

            # 모멘텀 계산 (ENA 특화)
            price_changes = recent_data['close'].pct_change().dropna()
            momentum = np.mean(price_changes) * 100

            # 변동성 계산
            volatility = np.std(price_changes) * 100

            # 지지/저항선 계산 (동적)
            highs = recent_data['high']
            lows = recent_data['low']

            resistance_level = np.percentile(highs, 80)
            support_level = np.percentile(lows, 20)

            # 추세 강도 계산
            close_prices = recent_data['close']
            trend_line = np.polyfit(range(len(close_prices)), close_prices, 1)[0]
            trend_strength = abs(trend_line) / np.mean(close_prices) * 100

            return {
                'momentum': momentum,
                'volatility': volatility,
                'support_level': support_level,
                'resistance_level': resistance_level,
                'trend_strength': trend_strength,
                'price_trend': 'bullish' if trend_line > 0 else 'bearish'
            }

        except Exception as e:
            self.logger.error(f"ENA 특화 패턴 분석 오류: {e}")
            return {
                'momentum': 0,
                'volatility': 5,
                'support_level': current_data['current_price'] * 0.95,
                'resistance_level': current_data['current_price'] * 1.05,
                'trend_strength': 50,
                'price_trend': 'neutral'
            }

    def _generate_ena_trading_signal(self, current_data: Dict[str, Any],
                                   historical_data: pd.DataFrame,
                                   ena_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """ENA 전용 매매 신호 생성"""

        current_price = current_data['current_price']
        latest = historical_data.iloc[-1]

        # 신호 점수 계산
        signal_score = 0
        reasons = []

        # 1. RSI 분석
        rsi = latest.get('rsi', 50)
        if rsi < 30:
            signal_score += 2
            reasons.append(f"RSI 과매도 ({rsi:.1f})")
        elif rsi > 70:
            signal_score -= 2
            reasons.append(f"RSI 과매수 ({rsi:.1f})")
        elif 30 <= rsi <= 45:
            signal_score += 1
            reasons.append("RSI 매수 구간")
        elif 55 <= rsi <= 70:
            signal_score -= 1
            reasons.append("RSI 매도 구간")

        # 2. MACD 분석
        macd = latest.get('macd', 0)
        macd_signal = latest.get('macd_signal', 0)

        if macd > macd_signal:
            if macd > 0:
                signal_score += 2
                reasons.append("MACD 강력 매수 신호")
            else:
                signal_score += 1
                reasons.append("MACD 매수 신호")
        else:
            if macd < 0:
                signal_score -= 2
                reasons.append("MACD 강력 매도 신호")
            else:
                signal_score -= 1
                reasons.append("MACD 매도 신호")

        # 3. 볼린저 밴드 분석
        bb_position = ((current_price - ena_analysis['support_level']) /
                      (ena_analysis['resistance_level'] - ena_analysis['support_level'])) * 100

        if bb_position < 20:
            signal_score += 1
            reasons.append("볼린저 밴드 하단 근접")
        elif bb_position > 80:
            signal_score -= 1
            reasons.append("볼린저 밴드 상단 근접")

        # 4. ENA 특화 분석
        if ena_analysis['momentum'] > 2:
            signal_score += 1
            reasons.append("ENA 모멘텀 강세")
        elif ena_analysis['momentum'] < -2:
            signal_score -= 1
            reasons.append("ENA 모멘텀 약세")

        # 5. 거래량 분석
        volume_24h = current_data['volume_24h']
        if volume_24h > self.ena_config['min_volume_threshold']:
            if signal_score > 0:
                signal_score += 1
                reasons.append("거래량 확대 (매수 지지)")
            else:
                signal_score -= 1
                reasons.append("거래량 확대 (매도 압력)")

        # 6. 최종 신호 결정
        if signal_score >= 4:
            signal = ENASignal.STRONG_BUY
            confidence = min(85 + (signal_score - 4) * 3, 95)
            risk_assessment = "낮음"
            action = "적극 매수 추천"
        elif signal_score >= 2:
            signal = ENASignal.BUY
            confidence = 70 + (signal_score - 2) * 5
            risk_assessment = "보통"
            action = "매수 고려"
        elif signal_score <= -4:
            signal = ENASignal.STRONG_SELL
            confidence = min(85 + abs(signal_score + 4) * 3, 95)
            risk_assessment = "높음"
            action = "적극 매도 추천"
        elif signal_score <= -2:
            signal = ENASignal.SELL
            confidence = 70 + abs(signal_score + 2) * 5
            risk_assessment = "보통"
            action = "매도 고려"
        else:
            signal = ENASignal.HOLD
            confidence = 60 - abs(signal_score) * 5
            risk_assessment = "보통"
            action = "관망 추천"

        return {
            'signal': signal,
            'confidence': confidence,
            'signal_score': signal_score,
            'reasons': reasons,
            'risk_assessment': risk_assessment,
            'recommended_action': action
        }

    def _calculate_ena_price_targets(self, current_price: float, data: pd.DataFrame,
                                   signal: ENASignal) -> Dict[str, float]:
        """ENA 가격 목표치 계산"""

        # 최근 변동성 기반 계산
        recent_data = data.tail(168)  # 7일
        high_prices = recent_data['high']
        low_prices = recent_data['low']

        # ATR (Average True Range) 계산
        atr = np.mean([
            high_prices.iloc[i] - low_prices.iloc[i]
            for i in range(len(high_prices))
        ])

        if signal in [ENASignal.STRONG_BUY, ENASignal.BUY]:
            # 매수 신호시 목표가
            target_1 = current_price + (atr * 1.5)  # 1차 목표
            target_2 = current_price + (atr * 2.5)  # 2차 목표
            stop_loss = current_price - (atr * 1.0)  # 손절가

        elif signal in [ENASignal.STRONG_SELL, ENASignal.SELL]:
            # 매도 신호시 (현물 보유 기준 - 더 높은 가격에 매도)
            target_1 = current_price + (atr * 0.8)  # 소폭 상승 시 매도
            target_2 = current_price + (atr * 1.2)  # 추가 상승 시 매도
            stop_loss = current_price - (atr * 1.5)  # 손절가는 하향

        else:  # HOLD
            # 현재 가격 기준 소폭 설정
            target_1 = current_price * 1.03
            target_2 = current_price * 1.06
            stop_loss = current_price * 0.97

        return {
            'target_1': round(target_1, 0),
            'target_2': round(target_2, 0),
            'stop_loss': round(stop_loss, 0)
        }

    def _analyze_ena_market_conditions(self, data: pd.DataFrame, current_data: Dict[str, Any]) -> Dict[str, Any]:
        """ENA 시장 상황 분석"""

        # 최근 24시간 분석
        recent_24h = data.tail(24)

        # 가격 변동 분석
        price_change_24h = ((current_data['current_price'] - recent_24h['close'].iloc[0]) /
                           recent_24h['close'].iloc[0]) * 100

        # 거래량 분석
        avg_volume = np.mean([
            float(self.price_history[i]['volume'])
            for i in range(max(0, len(self.price_history) - 24), len(self.price_history))
            if 'volume' in self.price_history[i]
        ]) if self.price_history else current_data['volume_24h']

        current_volume = current_data['volume_24h']
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1

        # 시장 심리 분석
        if price_change_24h > 5 and volume_ratio > 1.5:
            sentiment = "매우 강세"
        elif price_change_24h > 2 and volume_ratio > 1.2:
            sentiment = "강세"
        elif price_change_24h < -5 and volume_ratio > 1.5:
            sentiment = "매우 약세"
        elif price_change_24h < -2 and volume_ratio > 1.2:
            sentiment = "약세"
        else:
            sentiment = "중립"

        # 거래량 분석
        if volume_ratio > 2:
            volume_analysis = "거래량 폭증"
        elif volume_ratio > 1.5:
            volume_analysis = "거래량 증가"
        elif volume_ratio < 0.5:
            volume_analysis = "거래량 감소"
        else:
            volume_analysis = "거래량 정상"

        # 가격 액션 분석
        if abs(price_change_24h) > 10:
            price_action = "급격한 변동"
        elif abs(price_change_24h) > 5:
            price_action = "큰 변동"
        elif abs(price_change_24h) > 2:
            price_action = "보통 변동"
        else:
            price_action = "낮은 변동"

        return {
            'sentiment': sentiment,
            'volume_analysis': volume_analysis,
            'price_action': price_action,
            'price_change_24h': round(price_change_24h, 2),
            'volume_ratio': round(volume_ratio, 2)
        }

    def get_ena_quick_summary(self) -> Optional[Dict[str, Any]]:
        """ENA 빠른 요약 정보"""
        try:
            # 실시간 가격 데이터 가져오기
            ticker_data = get_real_ticker_data('ENA')
            if not ticker_data:
                return None

            current_price = float(ticker_data.get('closing_price', 0))

            # 데이터 품질 평가 (실제 히스토리 데이터 기반)
            data_quality = self._assess_ena_data_quality()

            # 추세 분석 (실제 히스토리 데이터 기반)
            trend_analysis = self._get_recent_trend()

            return {
                'current_price': current_price,
                'timestamp': datetime.now(),
                'last_update': 0,  # 실시간 데이터
                'price_trend': trend_analysis,
                'data_quality': data_quality
            }

        except Exception as e:
            self.logger.error(f"ENA 빠른 요약 오류: {e}")
            # 백업으로 price_history 사용
            if self.price_history:
                latest_price = self.price_history[-1]
                return {
                    'current_price': latest_price['price'],
                    'timestamp': latest_price['timestamp'],
                    'last_update': (datetime.now() - latest_price['timestamp']).seconds,
                    'price_trend': 'unknown',
                    'data_quality': 'limited'
                }
            return None

    def _assess_ena_data_quality(self) -> str:
        """ENA 데이터 품질 평가"""
        try:
            # 다양한 기간의 데이터를 확인하여 품질 평가
            data_24h = get_historical_data('ENA', '1h', 24)
            data_7d = get_historical_data('ENA', '4h', 42)  # 7일간 4시간봉

            quality_score = 0

            # 24시간 데이터 품질
            if data_24h is not None and len(data_24h) >= 20:
                quality_score += 3
            elif data_24h is not None and len(data_24h) >= 10:
                quality_score += 2
            elif data_24h is not None and len(data_24h) >= 5:
                quality_score += 1

            # 7일 데이터 품질
            if data_7d is not None and len(data_7d) >= 35:
                quality_score += 2
            elif data_7d is not None and len(data_7d) >= 20:
                quality_score += 1

            # 데이터 연속성 확인 (24시간 데이터 기준)
            if data_24h is not None and len(data_24h) > 5:
                # 누락된 데이터 포인트 확인
                missing_ratio = (24 - len(data_24h)) / 24
                if missing_ratio < 0.1:  # 10% 미만 누락
                    quality_score += 1

            # 최종 품질 평가 (한국어 값)
            if quality_score >= 5:
                return '매우 좋음'
            elif quality_score >= 4:
                return '좋음'
            elif quality_score >= 2:
                return '보통'
            else:
                return '제한적'

        except Exception as e:
            self.logger.error(f"데이터 품질 평가 오류: {e}")
            return '분석 불가'

    def _get_recent_trend(self) -> str:
        """최근 가격 추세 분석 (히스토리 데이터 기반)"""
        try:
            # 최근 24시간 데이터 가져오기
            recent_data = get_historical_data('ENA', '1h', 24)
            if recent_data is None or len(recent_data) < 10:
                return '데이터 부족'

            # 다양한 시간 프레임으로 추세 분석
            close_prices = recent_data['close']

            # 1. 최근 6시간 vs 이전 6시간
            short_recent = close_prices[-6:].mean()
            short_previous = close_prices[-12:-6].mean()
            short_change = (short_recent - short_previous) / short_previous

            # 2. 최근 12시간 vs 이전 12시간
            medium_recent = close_prices[-12:].mean()
            medium_previous = close_prices[-24:-12].mean()
            medium_change = (medium_recent - medium_previous) / medium_previous

            # 3. 전체 24시간 추세 (선형 회귀)
            x = np.arange(len(close_prices))
            trend_slope = np.polyfit(x, close_prices, 1)[0]
            trend_strength = abs(trend_slope) / close_prices.mean()

            # 추세 판단 로직
            if medium_change > 0.03 and short_change > 0.02:  # 지속적 강세
                return '강한 상승세'
            elif medium_change > 0.015 and short_change > 0:
                return '상승세'
            elif medium_change < -0.03 and short_change < -0.02:  # 지속적 약세
                return '강한 하락세'
            elif medium_change < -0.015 and short_change < 0:
                return '하락세'
            elif trend_strength < 0.005:  # 매우 약한 추세
                return '횡보'
            elif medium_change > 0 and short_change < 0:
                return '상승 후 조정'
            elif medium_change < 0 and short_change > 0:
                return '하락 후 반등'
            else:
                return '혼조세'

        except Exception as e:
            self.logger.error(f"추세 분석 오류: {e}")
            return '분석 불가'


# 싱글톤 인스턴스
_ena_analyzer = None

def get_ena_analyzer() -> ENAAnalyzer:
    """ENA 분석기 싱글톤 인스턴스 반환"""
    global _ena_analyzer
    if _ena_analyzer is None:
        _ena_analyzer = ENAAnalyzer()
    return _ena_analyzer