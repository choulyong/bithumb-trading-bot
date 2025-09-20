"""
향상된 AI 코인 추천 시스템

다중 지표와 AI 분석을 통한 투명하고 검증된 코인 추천 시스템:
- 기술적 분석 기반 점수 시스템
- 거래량과 유동성 분석
- 시장 심리 및 모멘텀 분석
- 리스크 조정 수익률 예측
- 투명한 추천 근거 제시
- 신뢰도 점수 계산
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, asdict
import json
from pathlib import Path

from .trading_signal_generator import TradingSignalGenerator, SignalType
from .chart_analysis_agent import ChartAnalysisAgent
from ..strategies.strategy_reliability_system import StrategyReliabilitySystem
from ..analytics.risk_metrics import RiskAnalytics

@dataclass
class CoinScore:
    """코인 점수 정보"""
    symbol: str
    total_score: float
    technical_score: float
    volume_score: float
    momentum_score: float
    risk_score: float
    reliability_score: float

    # 세부 점수
    trend_strength: float
    pattern_quality: float
    liquidity_level: float
    volatility_rating: float

    # 추천 정보
    recommendation: str  # 'STRONG_BUY', 'BUY', 'HOLD', 'SELL', 'STRONG_SELL'
    confidence_level: float
    risk_level: str
    expected_return: float
    time_horizon: str

    # 근거
    bullish_factors: List[str]
    bearish_factors: List[str]
    key_levels: Dict[str, float]

    # 메타 정보
    last_updated: datetime
    data_quality: float

@dataclass
class MarketOverview:
    """시장 전체 현황"""
    total_coins_analyzed: int
    market_sentiment: str
    dominant_trends: List[str]
    risk_environment: str
    recommended_portfolio_allocation: Dict[str, float]
    sector_performance: Dict[str, float]

class EnhancedCoinRecommender:
    """향상된 AI 코인 추천 시스템"""

    def __init__(self):
        self.signal_generator = TradingSignalGenerator()
        self.chart_agent = ChartAnalysisAgent()
        self.reliability_system = StrategyReliabilitySystem()
        self.risk_analytics = RiskAnalytics()

        # 가중치 설정
        self.score_weights = {
            'technical': 0.30,
            'volume': 0.20,
            'momentum': 0.20,
            'risk': 0.15,
            'reliability': 0.15
        }

        # 필터링 기준
        self.min_volume_usd = 1000000  # 최소 일일 거래량 (USD)
        self.min_data_quality = 70  # 최소 데이터 품질 점수
        self.min_confidence = 60  # 최소 신뢰도

        # 추천 개수 제한
        self.max_recommendations = 10

        # 캐시
        self.cache_duration = timedelta(minutes=30)
        self.cached_scores: Dict[str, CoinScore] = {}
        self.last_cache_update = None

    def analyze_and_recommend_coins(self, coin_list: List[str],
                                  market_data_dict: Dict[str, pd.DataFrame]) -> Tuple[List[CoinScore], MarketOverview]:
        """코인 분석 및 추천"""
        try:
            print(f"🔍 {len(coin_list)}개 코인 분석 시작...")

            # 1. 각 코인별 점수 계산
            coin_scores = []
            failed_analyses = 0

            for i, symbol in enumerate(coin_list):
                try:
                    if symbol in market_data_dict and not market_data_dict[symbol].empty:
                        score = self._analyze_single_coin(symbol, market_data_dict[symbol])
                        if score:
                            coin_scores.append(score)
                        else:
                            failed_analyses += 1
                    else:
                        failed_analyses += 1

                    # 진행률 표시
                    if (i + 1) % 5 == 0:
                        print(f"📊 진행률: {i + 1}/{len(coin_list)} ({(i + 1)/len(coin_list)*100:.1f}%)")

                except Exception as e:
                    print(f"❌ {symbol} 분석 오류: {e}")
                    failed_analyses += 1
                    continue

            print(f"✅ 분석 완료: {len(coin_scores)}개 성공, {failed_analyses}개 실패")

            # 2. 필터링 및 정렬
            filtered_scores = self._filter_and_rank_coins(coin_scores)

            # 3. 시장 전체 분석
            market_overview = self._generate_market_overview(filtered_scores, coin_scores)

            # 4. 상위 추천 코인 선별
            top_recommendations = filtered_scores[:self.max_recommendations]

            print(f"🎯 최종 추천: {len(top_recommendations)}개 코인")

            return top_recommendations, market_overview

        except Exception as e:
            print(f"❌ 코인 추천 시스템 오류: {e}")
            return [], self._get_default_market_overview()

    def get_long_term_recommendations(self, coin_list: List[str],
                                    market_data_dict: Dict[str, pd.DataFrame],
                                    top_n: int = 10) -> List[CoinScore]:
        """장기 투자 관점 추천 (트렌드와 모멘텀 중심)"""
        try:
            print(f"📈 장기 투자 관점으로 {len(coin_list)}개 코인 분석 중...")

            # 장기 투자용 가중치 조정
            original_weights = self.score_weights.copy()
            self.score_weights = {
                'technical': 0.25,  # 기술적 분석 비중 감소
                'volume': 0.15,     # 거래량 비중 감소
                'momentum': 0.35,   # 모멘텀 비중 증가 (장기 트렌드)
                'risk': 0.10,       # 리스크 비중 감소
                'reliability': 0.15 # 신뢰도 유지
            }

            coin_scores = []
            for symbol in coin_list:
                if symbol in market_data_dict and not market_data_dict[symbol].empty:
                    score = self._analyze_single_coin(symbol, market_data_dict[symbol])
                    if score and score.total_score >= 60:  # 장기 투자는 더 높은 기준
                        coin_scores.append(score)

            # 원래 가중치 복원
            self.score_weights = original_weights

            # 모멘텀과 총점으로 정렬
            coin_scores.sort(key=lambda x: (x.momentum_score * 0.6 + x.total_score * 0.4), reverse=True)

            return coin_scores[:top_n]

        except Exception as e:
            print(f"장기 추천 분석 오류: {e}")
            self.score_weights = original_weights  # 오류시에도 복원
            return []

    def get_short_term_recommendations(self, coin_list: List[str],
                                     market_data_dict: Dict[str, pd.DataFrame],
                                     top_n: int = 10) -> List[CoinScore]:
        """단기 투자 관점 추천 (기술적 분석과 거래량 중심)"""
        try:
            print(f"⚡ 단기 투자 관점으로 {len(coin_list)}개 코인 분석 중...")

            # 단기 투자용 가중치 조정
            original_weights = self.score_weights.copy()
            self.score_weights = {
                'technical': 0.40,  # 기술적 분석 비중 증가
                'volume': 0.30,     # 거래량 비중 증가 (유동성 중요)
                'momentum': 0.15,   # 모멘텀 비중 감소
                'risk': 0.10,       # 리스크 비중 감소 (빠른 진입/청산)
                'reliability': 0.05 # 신뢰도 비중 감소
            }

            coin_scores = []
            for symbol in coin_list:
                if symbol in market_data_dict and not market_data_dict[symbol].empty:
                    score = self._analyze_single_coin(symbol, market_data_dict[symbol])
                    # 단기는 RSI 과매도 상황도 기회로 봄
                    if score and (score.total_score >= 45 or self._is_oversold_opportunity(market_data_dict[symbol])):
                        coin_scores.append(score)

            # 원래 가중치 복원
            self.score_weights = original_weights

            # 기술적 분석과 거래량으로 정렬
            coin_scores.sort(key=lambda x: (x.technical_score * 0.6 + x.volume_score * 0.4), reverse=True)

            return coin_scores[:top_n]

        except Exception as e:
            print(f"단기 추천 분석 오류: {e}")
            self.score_weights = original_weights  # 오류시에도 복원
            return []

    def _is_oversold_opportunity(self, market_data: pd.DataFrame) -> bool:
        """과매도 상황에서의 기회 판단"""
        try:
            from ..indicators.technical_analysis import TechnicalAnalysis
            ta = TechnicalAnalysis()

            rsi = ta.calculate_rsi(market_data['close'])
            if not rsi.empty:
                current_rsi = rsi.iloc[-1]
                # RSI 30 이하이고 최근 급락한 경우
                if current_rsi <= 30:
                    recent_change = (market_data['close'].iloc[-1] / market_data['close'].iloc[-5] - 1) * 100
                    return recent_change < -10  # 최근 5일간 10% 이상 하락
            return False
        except:
            return False

    def _analyze_single_coin(self, symbol: str, market_data: pd.DataFrame) -> Optional[CoinScore]:
        """단일 코인 분석"""
        try:
            if len(market_data) < 10:  # 최근 상장 코인도 포함하기 위해 완화된 데이터 요구사항
                return None

            # 데이터 품질 확인
            data_quality = self._assess_data_quality(market_data)
            if data_quality < self.min_data_quality:
                return None

            # 1. 기술적 분석 점수
            technical_score = self._calculate_technical_score(symbol, market_data)

            # 2. 거래량 점수
            volume_score = self._calculate_volume_score(market_data)

            # 3. 모멘텀 점수
            momentum_score = self._calculate_momentum_score(market_data)

            # 4. 리스크 점수
            risk_score = self._calculate_risk_score(market_data)

            # 5. 신뢰도 점수
            reliability_score = self._calculate_reliability_score(symbol, market_data)

            # 6. 종합 점수 계산
            total_score = (
                technical_score * self.score_weights['technical'] +
                volume_score * self.score_weights['volume'] +
                momentum_score * self.score_weights['momentum'] +
                risk_score * self.score_weights['risk'] +
                reliability_score * self.score_weights['reliability']
            )

            # 7. 추천 등급 결정
            recommendation, confidence = self._determine_recommendation(total_score, technical_score)

            # 8. 근거 생성
            bullish_factors, bearish_factors = self._generate_reasoning(
                symbol, market_data, technical_score, volume_score, momentum_score
            )

            # 9. 주요 레벨 계산
            key_levels = self._calculate_key_levels(market_data)

            # 10. 예상 수익률 및 기간
            expected_return, time_horizon = self._estimate_return_and_timeframe(
                total_score, technical_score, momentum_score
            )

            return CoinScore(
                symbol=symbol,
                total_score=round(total_score, 1),
                technical_score=round(technical_score, 1),
                volume_score=round(volume_score, 1),
                momentum_score=round(momentum_score, 1),
                risk_score=round(risk_score, 1),
                reliability_score=round(reliability_score, 1),

                trend_strength=round(technical_score * 0.4, 1),
                pattern_quality=round(technical_score * 0.6, 1),
                liquidity_level=round(volume_score, 1),
                volatility_rating=round(100 - risk_score, 1),

                recommendation=recommendation,
                confidence_level=round(confidence, 1),
                risk_level=self._assess_risk_level(risk_score),
                expected_return=round(expected_return, 1),
                time_horizon=time_horizon,

                bullish_factors=bullish_factors,
                bearish_factors=bearish_factors,
                key_levels=key_levels,

                last_updated=datetime.now(),
                data_quality=round(data_quality, 1)
            )

        except Exception as e:
            print(f"❌ {symbol} 단일 분석 오류: {e}")
            return None

    def _calculate_technical_score(self, symbol: str, market_data: pd.DataFrame) -> float:
        """기술적 분석 점수"""
        try:
            score = 0
            total_weight = 0

            # 1. 트렌드 분석 (30%)
            trend_score = self._analyze_trend_strength(market_data)
            score += trend_score * 0.3
            total_weight += 0.3

            # 2. 패턴 분석 (25%)
            pattern_score = self._analyze_chart_patterns(symbol, market_data)
            score += pattern_score * 0.25
            total_weight += 0.25

            # 3. 지지/저항 분석 (20%)
            support_resistance_score = self._analyze_support_resistance(market_data)
            score += support_resistance_score * 0.2
            total_weight += 0.2

            # 4. 오실레이터 분석 (25%)
            oscillator_score = self._analyze_oscillators(market_data)
            score += oscillator_score * 0.25
            total_weight += 0.25

            return score / total_weight * 100 if total_weight > 0 else 50

        except Exception:
            return 50

    def _analyze_trend_strength(self, market_data: pd.DataFrame) -> float:
        """트렌드 강도 분석"""
        try:
            # 이동평균선 배열
            sma_5 = market_data['close'].rolling(5).mean()
            sma_20 = market_data['close'].rolling(20).mean()
            sma_50 = market_data['close'].rolling(50).mean()

            current_price = market_data['close'].iloc[-1]
            current_sma5 = sma_5.iloc[-1]
            current_sma20 = sma_20.iloc[-1]
            current_sma50 = sma_50.iloc[-1]

            score = 50  # 중립 시작

            # 이동평균선 정렬 점수
            if current_price > current_sma5 > current_sma20 > current_sma50:
                score += 30  # 강한 상승 트렌드
            elif current_price > current_sma5 > current_sma20:
                score += 20  # 상승 트렌드
            elif current_price > current_sma20:
                score += 10  # 약한 상승
            elif current_price < current_sma5 < current_sma20 < current_sma50:
                score -= 30  # 강한 하락 트렌드
            elif current_price < current_sma5 < current_sma20:
                score -= 20  # 하락 트렌드
            elif current_price < current_sma20:
                score -= 10  # 약한 하락

            # 트렌드 지속성 확인
            sma20_slope = (current_sma20 - sma_20.iloc[-10]) / sma_20.iloc[-10]
            if abs(sma20_slope) > 0.02:  # 2% 이상 기울기
                score += 10 if sma20_slope > 0 else -10

            return max(0, min(100, score))

        except Exception:
            return 50

    def _analyze_chart_patterns(self, symbol: str, market_data: pd.DataFrame) -> float:
        """차트 패턴 분석"""
        try:
            # AI 차트 분석 에이전트 활용
            analysis_result = self.chart_agent.analyze_comprehensive_chart(symbol, ['1h'])

            if 'error' in analysis_result:
                return 50

            pattern_score = 50
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})

            for tf, data in timeframe_analysis.items():
                patterns = data.get('pattern_analysis', [])

                for pattern in patterns:
                    if hasattr(pattern, 'confidence') and hasattr(pattern, 'pattern_type'):
                        confidence = pattern.confidence

                        # 강세 패턴들
                        bullish_patterns = [
                            'INVERSE_HEAD_AND_SHOULDERS',
                            'DOUBLE_BOTTOM',
                            'CUP_AND_HANDLE',
                            'TRIANGLE_ASCENDING',
                            'FLAG_BULLISH'
                        ]

                        # 약세 패턴들
                        bearish_patterns = [
                            'HEAD_AND_SHOULDERS',
                            'DOUBLE_TOP',
                            'TRIANGLE_DESCENDING',
                            'FLAG_BEARISH'
                        ]

                        pattern_name = str(pattern.pattern_type)

                        if any(bp in pattern_name for bp in bullish_patterns):
                            pattern_score += confidence * 0.3
                        elif any(bp in pattern_name for bp in bearish_patterns):
                            pattern_score -= confidence * 0.3

            return max(0, min(100, pattern_score))

        except Exception:
            return 50

    def _analyze_support_resistance(self, market_data: pd.DataFrame) -> float:
        """지지/저항선 분석"""
        try:
            high_prices = market_data['high'].rolling(20).max()
            low_prices = market_data['low'].rolling(20).min()
            current_price = market_data['close'].iloc[-1]

            # 현재 가격의 위치 분석
            recent_high = high_prices.iloc[-1]
            recent_low = low_prices.iloc[-1]

            price_position = (current_price - recent_low) / (recent_high - recent_low)

            score = 50

            # 가격 위치에 따른 점수 (0.3-0.7 구간이 이상적)
            if 0.3 <= price_position <= 0.7:
                score += 20  # 좋은 위치
            elif price_position > 0.8:
                score -= 10  # 고점 근처 위험
            elif price_position < 0.2:
                score += 10  # 저점 근처 기회

            # 볼린저 밴드 위치
            bb_upper = market_data['close'].rolling(20).mean() + market_data['close'].rolling(20).std() * 2
            bb_lower = market_data['close'].rolling(20).mean() - market_data['close'].rolling(20).std() * 2

            bb_position = (current_price - bb_lower.iloc[-1]) / (bb_upper.iloc[-1] - bb_lower.iloc[-1])

            if 0.2 <= bb_position <= 0.8:
                score += 10
            elif bb_position < 0.1:
                score += 15  # 과매도
            elif bb_position > 0.9:
                score -= 15  # 과매수

            return max(0, min(100, score))

        except Exception:
            return 50

    def _analyze_oscillators(self, market_data: pd.DataFrame) -> float:
        """오실레이터 분석"""
        try:
            from ..indicators.technical_analysis import TechnicalAnalysis
            ta = TechnicalAnalysis()

            score = 50
            indicator_count = 0

            # RSI 분석
            try:
                rsi = ta.calculate_rsi(market_data['close'])
                if not rsi.empty:
                    current_rsi = rsi.iloc[-1]

                    if 30 <= current_rsi <= 70:
                        score += 10  # 정상 범위
                    elif current_rsi < 30:
                        score += 20  # 과매도 기회
                    elif current_rsi > 70:
                        score -= 15  # 과매수 위험

                    indicator_count += 1
            except:
                pass

            # MACD 분석
            try:
                macd_data = ta.calculate_macd(market_data['close'])
                macd_line = macd_data['macd']
                signal_line = macd_data['signal']

                if len(macd_line) >= 2 and len(signal_line) >= 2:
                    current_macd = macd_line.iloc[-1]
                    current_signal = signal_line.iloc[-1]
                    prev_macd = macd_line.iloc[-2]
                    prev_signal = signal_line.iloc[-2]

                    # 골든크로스
                    if current_macd > current_signal and prev_macd <= prev_signal:
                        score += 15
                    # 데드크로스
                    elif current_macd < current_signal and prev_macd >= prev_signal:
                        score -= 15

                    indicator_count += 1
            except:
                pass

            # 스토캐스틱 분석
            try:
                stoch_data = ta.calculate_stochastic(
                    market_data['high'], market_data['low'], market_data['close']
                )

                if not stoch_data['k_percent'].empty:
                    current_k = stoch_data['k_percent'].iloc[-1]

                    if current_k < 20:
                        score += 10  # 과매도
                    elif current_k > 80:
                        score -= 10  # 과매수

                    indicator_count += 1
            except:
                pass

            return max(0, min(100, score))

        except Exception:
            return 50

    def _calculate_volume_score(self, market_data: pd.DataFrame) -> float:
        """거래량 점수"""
        try:
            if 'volume' not in market_data.columns:
                return 50

            current_volume = market_data['volume'].iloc[-1]
            avg_volume_20 = market_data['volume'].rolling(20).mean().iloc[-1]

            score = 50

            # 거래량 비율
            volume_ratio = current_volume / avg_volume_20 if avg_volume_20 > 0 else 1

            if volume_ratio > 2.0:
                score += 25  # 거래량 급증
            elif volume_ratio > 1.5:
                score += 15  # 거래량 증가
            elif volume_ratio < 0.5:
                score -= 10  # 거래량 감소

            # 거래량 트렌드
            volume_trend = market_data['volume'].rolling(5).mean().iloc[-1] / market_data['volume'].rolling(20).mean().iloc[-1]

            if volume_trend > 1.2:
                score += 10  # 상승 트렌드
            elif volume_trend < 0.8:
                score -= 5  # 하락 트렌드

            # 가격-거래량 관계
            price_change = (market_data['close'].iloc[-1] - market_data['close'].iloc[-5]) / market_data['close'].iloc[-5]
            volume_change = volume_ratio

            # 가격 상승 + 거래량 증가 = 긍정적
            if price_change > 0 and volume_change > 1.2:
                score += 15
            # 가격 하락 + 거래량 증가 = 부정적
            elif price_change < 0 and volume_change > 1.2:
                score -= 10

            return max(0, min(100, score))

        except Exception:
            return 50

    def _calculate_momentum_score(self, market_data: pd.DataFrame) -> float:
        """모멘텀 점수"""
        try:
            score = 50

            # 단기 모멘텀 (5일)
            short_momentum = (market_data['close'].iloc[-1] - market_data['close'].iloc[-5]) / market_data['close'].iloc[-5]

            # 중기 모멘텀 (20일)
            medium_momentum = (market_data['close'].iloc[-1] - market_data['close'].iloc[-20]) / market_data['close'].iloc[-20]

            # 모멘텀 점수 계산
            if short_momentum > 0.05:  # 5% 이상 상승
                score += 20
            elif short_momentum > 0.02:  # 2% 이상 상승
                score += 10
            elif short_momentum < -0.05:  # 5% 이상 하락
                score -= 20
            elif short_momentum < -0.02:  # 2% 이상 하락
                score -= 10

            if medium_momentum > 0.1:  # 10% 이상 상승
                score += 15
            elif medium_momentum > 0.05:  # 5% 이상 상승
                score += 8
            elif medium_momentum < -0.1:  # 10% 이상 하락
                score -= 15
            elif medium_momentum < -0.05:  # 5% 이상 하락
                score -= 8

            # 모멘텀 일관성 확인
            if (short_momentum > 0 and medium_momentum > 0) or (short_momentum < 0 and medium_momentum < 0):
                score += 5  # 일관된 방향성

            # 가속도 확인
            recent_momentum = (market_data['close'].iloc[-1] - market_data['close'].iloc[-3]) / market_data['close'].iloc[-3]
            if abs(recent_momentum) > abs(short_momentum):
                score += 5 if recent_momentum > 0 else -5  # 모멘텀 가속

            return max(0, min(100, score))

        except Exception:
            return 50

    def _calculate_risk_score(self, market_data: pd.DataFrame) -> float:
        """리스크 점수 (높을수록 안전)"""
        try:
            returns = market_data['close'].pct_change()

            # 변동성 계산
            volatility = returns.rolling(20).std().iloc[-1] * np.sqrt(252)

            score = 50

            # 변동성 기준 점수 (암호화폐 기준 조정)
            if volatility < 0.3:  # 30% 미만
                score += 25  # 낮은 변동성
            elif volatility < 0.5:  # 50% 미만
                score += 10
            elif volatility > 1.0:  # 100% 이상
                score -= 25  # 매우 높은 변동성
            elif volatility > 0.7:  # 70% 이상
                score -= 15

            # 최대 손실 확인
            cumulative_returns = (1 + returns).cumprod()
            rolling_max = cumulative_returns.expanding().max()
            drawdowns = (cumulative_returns - rolling_max) / rolling_max
            max_drawdown = drawdowns.min()

            if max_drawdown > -0.2:  # 20% 미만 손실
                score += 15
            elif max_drawdown > -0.3:  # 30% 미만 손실
                score += 5
            elif max_drawdown < -0.5:  # 50% 이상 손실
                score -= 15

            # 안정성 확인 (연속 하락일 수)
            negative_days = 0
            for ret in returns.iloc[-10:]:
                if ret < 0:
                    negative_days += 1
                else:
                    break

            if negative_days > 5:
                score -= 10
            elif negative_days == 0:
                score += 5

            return max(0, min(100, score))

        except Exception:
            return 50

    def _calculate_reliability_score(self, symbol: str, market_data: pd.DataFrame) -> float:
        """신뢰도 점수"""
        try:
            # 전략 신뢰성 시스템 활용
            reliability = self.reliability_system.evaluate_strategy_reliability(
                'AI 추천', market_data
            )

            return reliability.final_score

        except Exception:
            return 50

    def _assess_data_quality(self, market_data: pd.DataFrame) -> float:
        """데이터 품질 평가"""
        try:
            score = 100

            # 데이터 완정성
            missing_ratio = market_data.isnull().sum().sum() / (len(market_data) * len(market_data.columns))
            score -= missing_ratio * 100

            # 가격 연속성 (갭 확인)
            price_changes = market_data['close'].pct_change()
            large_gaps = len(price_changes[abs(price_changes) > 0.2])  # 20% 이상 갭
            score -= large_gaps * 5

            # 거래량 데이터 존재
            if 'volume' in market_data.columns and market_data['volume'].sum() > 0:
                score += 10
            else:
                score -= 20

            # 데이터 기간 충분성
            if len(market_data) >= 100:
                score += 10
            elif len(market_data) < 10:
                score -= 20

            return max(0, min(100, score))

        except Exception:
            return 50

    def _determine_recommendation(self, total_score: float, technical_score: float) -> Tuple[str, float]:
        """추천 등급 및 신뢰도 결정"""
        confidence = min(95, max(5, (technical_score + total_score) / 2))

        if total_score >= 80:
            return 'STRONG_BUY', confidence
        elif total_score >= 65:
            return 'BUY', confidence
        elif total_score >= 35:
            return 'HOLD', confidence
        elif total_score >= 20:
            return 'SELL', confidence
        else:
            return 'STRONG_SELL', confidence

    def _assess_risk_level(self, risk_score: float) -> str:
        """리스크 레벨 평가"""
        if risk_score >= 80:
            return "매우 낮음"
        elif risk_score >= 60:
            return "낮음"
        elif risk_score >= 40:
            return "보통"
        elif risk_score >= 20:
            return "높음"
        else:
            return "매우 높음"

    def _generate_reasoning(self, symbol: str, market_data: pd.DataFrame,
                          technical_score: float, volume_score: float,
                          momentum_score: float) -> Tuple[List[str], List[str]]:
        """추천 근거 생성"""
        bullish_factors = []
        bearish_factors = []

        # 기술적 분석 기반
        if technical_score > 70:
            bullish_factors.append("강한 기술적 신호 - 상승 패턴 확인")
        elif technical_score < 30:
            bearish_factors.append("약한 기술적 신호 - 하락 패턴 우세")

        # 거래량 기반
        if volume_score > 70:
            bullish_factors.append("거래량 급증 - 강한 관심도")
        elif volume_score < 30:
            bearish_factors.append("거래량 부족 - 관심도 저조")

        # 모멘텀 기반
        if momentum_score > 70:
            bullish_factors.append("강한 상승 모멘텀 지속")
        elif momentum_score < 30:
            bearish_factors.append("하락 모멘텀 지속")

        # 가격 위치 기반
        try:
            current_price = market_data['close'].iloc[-1]
            sma_20 = market_data['close'].rolling(20).mean().iloc[-1]

            if current_price > sma_20 * 1.05:
                bullish_factors.append("20일 이평선 상회 - 상승 트렌드")
            elif current_price < sma_20 * 0.95:
                bearish_factors.append("20일 이평선 하회 - 하락 트렌드")
        except:
            pass

        return bullish_factors, bearish_factors

    def _calculate_key_levels(self, market_data: pd.DataFrame) -> Dict[str, float]:
        """주요 레벨 계산"""
        try:
            current_price = market_data['close'].iloc[-1]

            # 최근 20일 고점/저점
            recent_high = market_data['high'].rolling(20).max().iloc[-1]
            recent_low = market_data['low'].rolling(20).min().iloc[-1]

            # 단순 이동평균
            sma_20 = market_data['close'].rolling(20).mean().iloc[-1]
            sma_50 = market_data['close'].rolling(50).mean().iloc[-1]

            return {
                'current_price': round(current_price, 0),
                'resistance_1': round(recent_high, 0),
                'support_1': round(recent_low, 0),
                'sma_20': round(sma_20, 0),
                'sma_50': round(sma_50, 0)
            }
        except:
            return {}

    def _estimate_return_and_timeframe(self, total_score: float,
                                     technical_score: float,
                                     momentum_score: float) -> Tuple[float, str]:
        """예상 수익률 및 기간 추정"""
        try:
            # 점수 기반 수익률 추정
            base_return = (total_score - 50) / 10  # 50점 기준으로 10점당 1%

            # 기술적 분석과 모멘텀 가중치 적용
            technical_weight = technical_score / 100
            momentum_weight = momentum_score / 100

            expected_return = base_return * (technical_weight + momentum_weight) / 2

            # 수익률 범위 제한
            expected_return = max(-15, min(25, expected_return))

            # 기간 추정
            if abs(expected_return) > 10:
                timeframe = "1-2주"
            elif abs(expected_return) > 5:
                timeframe = "2-4주"
            else:
                timeframe = "1-2개월"

            return expected_return, timeframe

        except:
            return 0.0, "1개월"

    def _filter_and_rank_coins(self, coin_scores: List[CoinScore]) -> List[CoinScore]:
        """코인 필터링 및 순위 매기기"""
        try:
            # 1. 기본 필터링
            filtered = [
                coin for coin in coin_scores
                if (coin.confidence_level >= self.min_confidence and
                    coin.data_quality >= self.min_data_quality)
            ]

            # 2. 점수순 정렬
            filtered.sort(key=lambda x: x.total_score, reverse=True)

            return filtered

        except Exception:
            return coin_scores

    def _generate_market_overview(self, filtered_scores: List[CoinScore],
                                all_scores: List[CoinScore]) -> MarketOverview:
        """시장 전체 분석"""
        try:
            if not all_scores:
                return self._get_default_market_overview()

            # 전체 시장 심리
            total_scores = [coin.total_score for coin in all_scores]
            avg_score = sum(total_scores) / len(total_scores)

            if avg_score > 70:
                sentiment = "매우 긍정적"
            elif avg_score > 55:
                sentiment = "긍정적"
            elif avg_score > 45:
                sentiment = "중립"
            elif avg_score > 30:
                sentiment = "부정적"
            else:
                sentiment = "매우 부정적"

            # 지배적 트렌드
            buy_count = len([c for c in all_scores if c.recommendation in ['BUY', 'STRONG_BUY']])
            sell_count = len([c for c in all_scores if c.recommendation in ['SELL', 'STRONG_SELL']])

            dominant_trends = []
            if buy_count > len(all_scores) * 0.6:
                dominant_trends.append("강한 상승 신호")
            elif buy_count > len(all_scores) * 0.4:
                dominant_trends.append("상승 편향")

            if sell_count > len(all_scores) * 0.3:
                dominant_trends.append("조정 압력")

            if not dominant_trends:
                dominant_trends.append("혼조세")

            # 리스크 환경
            avg_risk = sum([coin.risk_score for coin in all_scores]) / len(all_scores)
            if avg_risk > 70:
                risk_env = "낮은 리스크"
            elif avg_risk > 50:
                risk_env = "보통 리스크"
            else:
                risk_env = "높은 리스크"

            # 포트폴리오 할당 (상위 5개 균등 배분)
            top_5 = filtered_scores[:5]
            if top_5:
                allocation = {coin.symbol: 20.0 for coin in top_5}
            else:
                allocation = {"현금": 100.0}

            return MarketOverview(
                total_coins_analyzed=len(all_scores),
                market_sentiment=sentiment,
                dominant_trends=dominant_trends,
                risk_environment=risk_env,
                recommended_portfolio_allocation=allocation,
                sector_performance={}  # 추후 구현
            )

        except Exception:
            return self._get_default_market_overview()

    def _get_default_market_overview(self) -> MarketOverview:
        """기본 시장 개요"""
        return MarketOverview(
            total_coins_analyzed=0,
            market_sentiment="분석 불가",
            dominant_trends=["데이터 부족"],
            risk_environment="불확실",
            recommended_portfolio_allocation={"현금": 100.0},
            sector_performance={}
        )

    def get_recommendation_summary(self, recommendations: List[CoinScore]) -> Dict[str, Any]:
        """추천 요약 정보"""
        try:
            if not recommendations:
                return {"message": "추천할 코인이 없습니다."}

            summary = {
                "total_recommendations": len(recommendations),
                "by_recommendation": {},
                "by_risk_level": {},
                "top_3": [],
                "avg_expected_return": 0,
                "avg_confidence": 0
            }

            # 추천 등급별 분류
            for rec_type in ['STRONG_BUY', 'BUY', 'HOLD', 'SELL', 'STRONG_SELL']:
                count = len([r for r in recommendations if r.recommendation == rec_type])
                summary["by_recommendation"][rec_type] = count

            # 리스크 레벨별 분류
            for risk in ["매우 낮음", "낮음", "보통", "높음", "매우 높음"]:
                count = len([r for r in recommendations if r.risk_level == risk])
                summary["by_risk_level"][risk] = count

            # 상위 3개
            summary["top_3"] = [
                {
                    "symbol": coin.symbol,
                    "score": coin.total_score,
                    "recommendation": coin.recommendation,
                    "expected_return": coin.expected_return
                }
                for coin in recommendations[:3]
            ]

            # 평균값
            summary["avg_expected_return"] = round(
                sum([r.expected_return for r in recommendations]) / len(recommendations), 1
            )
            summary["avg_confidence"] = round(
                sum([r.confidence_level for r in recommendations]) / len(recommendations), 1
            )

            return summary

        except Exception:
            return {"message": "요약 생성 중 오류 발생"}

# 편의 함수들
def get_ai_coin_recommendations(coin_list: List[str],
                              market_data_dict: Dict[str, pd.DataFrame]) -> Tuple[List[CoinScore], MarketOverview]:
    """AI 코인 추천 조회 (전역 함수)"""
    recommender = EnhancedCoinRecommender()
    return recommender.analyze_and_recommend_coins(coin_list, market_data_dict)

def get_single_coin_analysis(symbol: str, market_data: pd.DataFrame) -> Optional[CoinScore]:
    """단일 코인 분석 (전역 함수)"""
    recommender = EnhancedCoinRecommender()
    return recommender._analyze_single_coin(symbol, market_data)