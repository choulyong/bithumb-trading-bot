"""
향상된 트레이딩 시스템 통합 모듈

모든 개선된 신뢰성 시스템을 통합하여 제공하는 메인 인터페이스:
- 전략 신뢰성 평가 시스템
- 실시간 성과 추적
- 리스크 조정 수익률 계산
- 적응형 전략 가중치 관리
- 향상된 AI 코인 추천
- 투명한 의사결정 과정
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, asdict
import json
from pathlib import Path

from ..strategies.strategy_reliability_system import StrategyReliabilitySystem, SignalReliability
from ..trading.performance_tracker import PerformanceTracker, PerformanceMetrics
from ..analytics.risk_metrics import RiskAnalytics, RiskMetrics
from ..strategies.adaptive_strategy_manager import AdaptiveStrategyManager, MarketState
from ..agents.enhanced_coin_recommender import EnhancedCoinRecommender, CoinScore, MarketOverview

@dataclass
class TradingDecision:
    """거래 의사결정 정보"""
    symbol: str
    action: str  # 'BUY', 'SELL', 'HOLD'
    confidence: float
    expected_return: float
    risk_level: str
    position_size: float

    # 근거
    main_strategy: str
    strategy_weights: Dict[str, float]
    technical_signals: Dict[str, Any]
    risk_assessment: Dict[str, float]

    # 가격 정보
    entry_price: float
    target_prices: List[float]
    stop_loss: float

    # 시간 정보
    decision_time: datetime
    expected_duration: str

    # 신뢰성 정보
    reliability_score: float
    market_alignment: float
    data_quality: float

    def get(self, key: str, default=None):
        """딕셔너리 스타일 접근을 위한 get 메서드"""
        return getattr(self, key, default)

@dataclass
class SystemStatus:
    """시스템 상태 정보"""
    system_health: str
    active_strategies: List[str]
    market_condition: str
    overall_confidence: float
    risk_environment: str

    performance_summary: Dict[str, float]
    recent_decisions: List[str]
    alerts: List[str]

    last_update: datetime

class EnhancedTradingSystem:
    """향상된 트레이딩 시스템"""

    def __init__(self):
        # 하위 시스템 초기화
        self.reliability_system = StrategyReliabilitySystem()
        self.performance_tracker = PerformanceTracker()
        self.risk_analytics = RiskAnalytics()
        self.strategy_manager = AdaptiveStrategyManager()
        self.coin_recommender = EnhancedCoinRecommender()

        # 시스템 설정
        self.confidence_threshold = 60  # 최소 신뢰도
        self.risk_tolerance = "medium"  # low, medium, high
        self.max_position_size = 10.0  # 최대 포지션 크기 (%)

        # 의사결정 이력
        self.decision_history: List[TradingDecision] = []
        self.system_alerts: List[str] = []

        # 데이터 저장 경로
        self.data_path = "data/enhanced_trading_system"
        Path(self.data_path).mkdir(parents=True, exist_ok=True)

        print("🚀 향상된 트레이딩 시스템 초기화 완료")

    def analyze_trading_opportunity(self, symbol: str, market_data: pd.DataFrame,
                                  strategy_name: str = None) -> TradingDecision:
        """종합적인 거래 기회 분석"""
        try:
            print(f"🔍 {symbol} 거래 기회 분석 시작...")

            # 1. 시장 상태 분석
            market_state = self.strategy_manager.analyze_market_state(market_data)
            print(f"📊 시장 상태: {market_state.regime.value}")

            # 2. 전략 가중치 업데이트
            strategy_weights = self.strategy_manager.update_strategy_weights(market_data)
            main_strategy = max(strategy_weights.items(), key=lambda x: x[1])[0]

            if strategy_name:
                main_strategy = strategy_name
                print(f"🎯 지정된 전략 사용: {main_strategy}")
            else:
                print(f"🎯 최적 전략 선택: {main_strategy}")

            # 3. 신호 신뢰성 평가
            signal_reliability = self.reliability_system.evaluate_strategy_reliability(
                main_strategy, market_data
            )
            print(f"✅ 신호 신뢰도: {signal_reliability.final_score:.1f}%")

            # 4. 리스크 분석
            returns = market_data['close'].pct_change()
            risk_metrics = self.risk_analytics.calculate_comprehensive_risk_metrics(returns)
            risk_score = self.risk_analytics.calculate_risk_adjusted_performance_score(returns)

            # 5. 기술적 신호 계산
            technical_signals = self._get_technical_signals(main_strategy, market_data)

            # 6. 의사결정 생성
            decision = self._make_trading_decision(
                symbol, market_data, main_strategy, strategy_weights,
                signal_reliability, risk_metrics, technical_signals, market_state
            )

            # 7. 의사결정 이력 저장
            self.decision_history.append(decision)
            if len(self.decision_history) > 100:  # 최근 100개만 유지
                self.decision_history = self.decision_history[-100:]

            print(f"💡 최종 결정: {decision.action} (신뢰도: {decision.confidence:.1f}%)")

            return decision

        except Exception as e:
            error_msg = f"거래 기회 분석 오류: {e}"
            print(f"❌ {error_msg}")
            return self._create_error_decision(symbol, error_msg)

    def get_portfolio_recommendations(self, coin_list: List[str],
                                    market_data_dict: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """포트폴리오 추천"""
        try:
            print(f"📈 포트폴리오 분석 시작 ({len(coin_list)}개 코인)...")

            # 1. AI 코인 추천
            coin_recommendations, market_overview = self.coin_recommender.analyze_and_recommend_coins(
                coin_list, market_data_dict
            )

            # 2. 각 추천 코인에 대한 상세 분석
            detailed_analysis = {}
            for coin_score in coin_recommendations[:5]:  # 상위 5개만
                if coin_score.symbol in market_data_dict:
                    decision = self.analyze_trading_opportunity(
                        coin_score.symbol,
                        market_data_dict[coin_score.symbol]
                    )
                    detailed_analysis[coin_score.symbol] = decision

            # 3. 포트폴리오 최적화
            portfolio_allocation = self._optimize_portfolio_allocation(
                coin_recommendations, detailed_analysis, market_overview
            )

            # 4. 리스크 분석
            portfolio_risk = self._assess_portfolio_risk(detailed_analysis)

            # 5. 종합 추천
            portfolio_recommendation = {
                'market_overview': asdict(market_overview),
                'top_coins': [asdict(coin) for coin in coin_recommendations[:10]],
                'detailed_analysis': {k: asdict(v) for k, v in detailed_analysis.items()},
                'portfolio_allocation': portfolio_allocation,
                'portfolio_risk': portfolio_risk,
                'recommendation_summary': self.coin_recommender.get_recommendation_summary(coin_recommendations),
                'timestamp': datetime.now().isoformat()
            }

            print(f"✅ 포트폴리오 추천 완료 (상위 {len(coin_recommendations)}개 코인)")

            return portfolio_recommendation

        except Exception as e:
            error_msg = f"포트폴리오 추천 오류: {e}"
            print(f"❌ {error_msg}")
            return {'error': error_msg}

    def get_system_dashboard(self) -> Dict[str, Any]:
        """시스템 대시보드 데이터"""
        try:
            # 1. 현재 성과 지표
            performance_metrics = self.performance_tracker.calculate_performance_metrics()

            # 2. 전략별 신뢰도 순위
            strategy_rankings = self.reliability_system.get_strategy_rankings()

            # 3. 시스템 상태
            system_status = self._get_system_status()

            # 4. 최근 의사결정
            recent_decisions = self.decision_history[-10:] if self.decision_history else []

            # 5. 알림 및 경고
            alerts = self._generate_system_alerts()

            dashboard_data = {
                'system_status': asdict(system_status),
                'performance_metrics': asdict(performance_metrics),
                'strategy_rankings': strategy_rankings,
                'recent_decisions': [asdict(d) for d in recent_decisions],
                'alerts': alerts,
                'timestamp': datetime.now().isoformat()
            }

            return dashboard_data

        except Exception as e:
            return {'error': f"대시보드 데이터 생성 오류: {e}"}

    def _get_technical_signals(self, strategy_name: str, market_data: pd.DataFrame) -> Dict[str, Any]:
        """기술적 신호 계산"""
        try:
            from ..strategies.trading_strategies import TradingStrategies
            strategies = TradingStrategies()

            signals = {}

            # RSI 신호
            rsi_signal = strategies.analyze_rsi_signal(market_data)
            signals['rsi'] = {
                'signal': rsi_signal,
                'strength': abs(rsi_signal) * 50 + 50
            }

            # MACD 신호
            macd_signal = strategies.analyze_macd_signal(market_data)
            signals['macd'] = {
                'signal': macd_signal,
                'strength': abs(macd_signal) * 50 + 50
            }

            # 볼린저 밴드 신호
            bb_signal = strategies.analyze_bollinger_bands_signal(market_data)
            signals['bollinger_bands'] = {
                'signal': bb_signal,
                'strength': abs(bb_signal) * 50 + 50
            }

            # 복합 신호
            combined_signal = strategies.analyze_combined_signal(market_data)
            signals['combined'] = combined_signal

            # 변동성 돌파 신호
            volatility_signal = strategies.analyze_volatility_breakout_signal(market_data)
            signals['volatility_breakout'] = volatility_signal

            return signals

        except Exception as e:
            print(f"기술적 신호 계산 오류: {e}")
            return {}

    def _make_trading_decision(self, symbol: str, market_data: pd.DataFrame,
                             main_strategy: str, strategy_weights: Dict[str, float],
                             signal_reliability: SignalReliability,
                             risk_metrics: RiskMetrics,
                             technical_signals: Dict[str, Any],
                             market_state: MarketState) -> TradingDecision:
        """거래 의사결정"""
        try:
            current_price = market_data['close'].iloc[-1]

            # 1. 신호 종합
            overall_signal = self._combine_signals(technical_signals, strategy_weights)

            # 2. 신뢰도 계산
            final_confidence = signal_reliability.final_score

            # 3. 행동 결정
            if overall_signal > 0.6 and final_confidence > self.confidence_threshold:
                action = "BUY"
            elif overall_signal < -0.6 and final_confidence > self.confidence_threshold:
                action = "SELL"
            else:
                action = "HOLD"

            # 4. 포지션 크기 계산
            position_size = signal_reliability.position_size_recommendation

            # 5. 가격 목표 설정
            target_prices, stop_loss = self._calculate_price_targets(
                current_price, action, signal_reliability, risk_metrics
            )

            # 6. 예상 수익률 계산
            if target_prices:
                expected_return = (target_prices[0] - current_price) / current_price * 100
            else:
                expected_return = 0

            return TradingDecision(
                symbol=symbol,
                action=action,
                confidence=final_confidence,
                expected_return=round(expected_return, 2),
                risk_level=self._assess_trade_risk_level(risk_metrics, signal_reliability),
                position_size=position_size,

                main_strategy=main_strategy,
                strategy_weights=strategy_weights,
                technical_signals=technical_signals,
                risk_assessment={
                    'sharpe_ratio': risk_metrics.sharpe_ratio,
                    'max_drawdown': risk_metrics.max_drawdown,
                    'volatility': risk_metrics.volatility
                },

                entry_price=round(current_price, 0),
                target_prices=[round(tp, 0) for tp in target_prices],
                stop_loss=round(stop_loss, 0),

                decision_time=datetime.now(),
                expected_duration=self._estimate_trade_duration(market_state, final_confidence),

                reliability_score=signal_reliability.final_score,
                market_alignment=signal_reliability.market_alignment,
                data_quality=95.0  # 기본값
            )

        except Exception as e:
            print(f"의사결정 생성 오류: {e}")
            return self._create_error_decision(symbol, str(e))

    def _combine_signals(self, technical_signals: Dict[str, Any],
                        strategy_weights: Dict[str, float]) -> float:
        """신호 종합"""
        try:
            weighted_signal = 0
            total_weight = 0

            signal_mapping = {
                'rsi': 'RSI 전략',
                'macd': 'MACD 전략',
                'bollinger_bands': 'Bollinger Bands 전략',
                'combined': '복합 전략',
                'volatility_breakout': '변동성 돌파 전략'
            }

            for signal_key, strategy_name in signal_mapping.items():
                if signal_key in technical_signals and strategy_name in strategy_weights:
                    signal_data = technical_signals[signal_key]

                    if isinstance(signal_data, dict):
                        signal_value = signal_data.get('signal', 0)
                    else:
                        signal_value = signal_data

                    weight = strategy_weights[strategy_name]
                    weighted_signal += signal_value * weight
                    total_weight += weight

            return weighted_signal / total_weight if total_weight > 0 else 0

        except Exception:
            return 0

    def _calculate_price_targets(self, current_price: float, action: str,
                               signal_reliability: SignalReliability,
                               risk_metrics: RiskMetrics) -> Tuple[List[float], float]:
        """가격 목표 계산"""
        try:
            targets = []
            stop_loss = current_price

            if action == "BUY":
                # 상승 목표
                confidence_factor = signal_reliability.final_score / 100
                volatility_factor = min(2.0, risk_metrics.volatility / 50)

                target1 = current_price * (1 + 0.03 * confidence_factor)
                target2 = current_price * (1 + 0.07 * confidence_factor)
                target3 = current_price * (1 + 0.12 * confidence_factor)

                targets = [target1, target2, target3]
                stop_loss = current_price * (1 - 0.05 * volatility_factor)

            elif action == "SELL":
                # 하락 목표 (공매도)
                confidence_factor = signal_reliability.final_score / 100

                target1 = current_price * (1 - 0.03 * confidence_factor)
                target2 = current_price * (1 - 0.07 * confidence_factor)
                target3 = current_price * (1 - 0.12 * confidence_factor)

                targets = [target1, target2, target3]
                stop_loss = current_price * 1.05

            return targets, stop_loss

        except Exception:
            return [current_price], current_price

    def _assess_trade_risk_level(self, risk_metrics: RiskMetrics,
                               signal_reliability: SignalReliability) -> str:
        """거래 리스크 레벨 평가"""
        try:
            # 변동성 기반
            if risk_metrics.volatility > 80:
                vol_risk = "높음"
            elif risk_metrics.volatility > 50:
                vol_risk = "보통"
            else:
                vol_risk = "낮음"

            # 신뢰도 기반
            if signal_reliability.final_score > 80:
                confidence_risk = "낮음"
            elif signal_reliability.final_score > 60:
                confidence_risk = "보통"
            else:
                confidence_risk = "높음"

            # 종합 평가
            if vol_risk == "높음" or confidence_risk == "높음":
                return "높음"
            elif vol_risk == "보통" or confidence_risk == "보통":
                return "보통"
            else:
                return "낮음"

        except Exception:
            return "보통"

    def _estimate_trade_duration(self, market_state: MarketState, confidence: float) -> str:
        """거래 예상 기간"""
        try:
            if confidence > 80 and market_state.volatility_level > 0.3:
                return "1-3일"
            elif confidence > 60:
                return "3-7일"
            else:
                return "1-2주"
        except:
            return "1주"

    def _optimize_portfolio_allocation(self, coin_recommendations: List[CoinScore],
                                     detailed_analysis: Dict[str, TradingDecision],
                                     market_overview: MarketOverview) -> Dict[str, float]:
        """포트폴리오 배분 최적화"""
        try:
            # 구매 추천 코인만 필터링
            buy_recommendations = [
                coin for coin in coin_recommendations
                if coin.recommendation in ['BUY', 'STRONG_BUY'] and coin.symbol in detailed_analysis
            ]

            if not buy_recommendations:
                return {"현금": 100.0}

            # 점수 기반 가중치 계산
            total_score = sum(coin.total_score for coin in buy_recommendations)
            allocation = {}

            for coin in buy_recommendations:
                # 기본 배분 비율
                base_allocation = (coin.total_score / total_score) * 80  # 최대 80% 투자

                # 리스크 조정
                decision = detailed_analysis[coin.symbol]
                if decision.risk_level == "높음":
                    base_allocation *= 0.7
                elif decision.risk_level == "낮음":
                    base_allocation *= 1.2

                # 신뢰도 조정
                base_allocation *= (coin.confidence_level / 100)

                allocation[coin.symbol] = round(min(20, max(5, base_allocation)), 1)

            # 정규화
            total_allocated = sum(allocation.values())
            if total_allocated > 0:
                for symbol in allocation:
                    allocation[symbol] = round(allocation[symbol] / total_allocated * 80, 1)

                # 현금 비율
                allocation["현금"] = round(100 - sum(allocation.values()), 1)

            return allocation

        except Exception:
            return {"현금": 100.0}

    def _assess_portfolio_risk(self, detailed_analysis: Dict[str, TradingDecision]) -> Dict[str, Any]:
        """포트폴리오 리스크 평가"""
        try:
            if not detailed_analysis:
                return {"overall_risk": "불확실", "risk_factors": []}

            risk_levels = [decision.risk_level for decision in detailed_analysis.values()]
            high_risk_count = len([r for r in risk_levels if r == "높음"])
            medium_risk_count = len([r for r in risk_levels if r == "보통"])

            if high_risk_count > len(risk_levels) * 0.5:
                overall_risk = "높음"
            elif medium_risk_count > len(risk_levels) * 0.5:
                overall_risk = "보통"
            else:
                overall_risk = "낮음"

            # 리스크 요인 분석
            risk_factors = []
            avg_volatility = np.mean([
                decision.risk_assessment.get('volatility', 0)
                for decision in detailed_analysis.values()
            ])

            if avg_volatility > 60:
                risk_factors.append("높은 변동성")

            if high_risk_count > 2:
                risk_factors.append("고위험 자산 비중 높음")

            correlation_risk = len(detailed_analysis) < 3
            if correlation_risk:
                risk_factors.append("분산 부족")

            return {
                "overall_risk": overall_risk,
                "risk_factors": risk_factors,
                "high_risk_assets": high_risk_count,
                "average_volatility": round(avg_volatility, 1)
            }

        except Exception:
            return {"overall_risk": "불확실", "risk_factors": ["분석 오류"]}

    def _get_system_status(self) -> SystemStatus:
        """시스템 상태 조회"""
        try:
            # 성과 요약
            performance_metrics = self.performance_tracker.calculate_performance_metrics()
            performance_summary = {
                'total_return': performance_metrics.total_return,
                'win_rate': performance_metrics.win_rate,
                'sharpe_ratio': performance_metrics.sharpe_ratio
            }

            # 최근 의사결정
            recent_decisions = [
                f"{d.symbol}: {d.action}" for d in self.decision_history[-5:]
            ]

            return SystemStatus(
                system_health="정상",
                active_strategies=list(self.strategy_manager.base_weights.keys()),
                market_condition="분석 중",
                overall_confidence=75.0,
                risk_environment="보통",
                performance_summary=performance_summary,
                recent_decisions=recent_decisions,
                alerts=self.system_alerts[-5:],
                last_update=datetime.now()
            )

        except Exception:
            return SystemStatus(
                system_health="오류",
                active_strategies=[],
                market_condition="불확실",
                overall_confidence=0,
                risk_environment="불확실",
                performance_summary={},
                recent_decisions=[],
                alerts=["시스템 오류"],
                last_update=datetime.now()
            )

    def _generate_system_alerts(self) -> List[str]:
        """시스템 알림 생성"""
        alerts = []

        try:
            # 성과 기반 알림
            performance = self.performance_tracker.calculate_performance_metrics()

            if performance.max_drawdown < -15:
                alerts.append(f"⚠️ 높은 손실: {performance.max_drawdown:.1f}%")

            if performance.win_rate < 40 and performance.trades_count > 10:
                alerts.append(f"⚠️ 낮은 승률: {performance.win_rate:.1f}%")

            # 신뢰도 기반 알림
            strategy_rankings = self.reliability_system.get_strategy_rankings()
            if strategy_rankings:
                top_strategy_score = strategy_rankings[0][1]
                if top_strategy_score < 60:
                    alerts.append("⚠️ 전반적인 전략 신뢰도 저하")

            # 의사결정 기반 알림
            if len(self.decision_history) > 0:
                recent_decisions = self.decision_history[-10:]
                low_confidence_count = len([d for d in recent_decisions if d.confidence < 60])

                if low_confidence_count > 5:
                    alerts.append("⚠️ 최근 의사결정 신뢰도 저하")

            if not alerts:
                alerts.append("✅ 시스템 정상 작동 중")

        except Exception as e:
            alerts.append(f"❌ 알림 생성 오류: {e}")

        return alerts

    def _create_error_decision(self, symbol: str, error_msg: str) -> TradingDecision:
        """오류 의사결정 생성"""
        return TradingDecision(
            symbol=symbol,
            action="HOLD",
            confidence=0,
            expected_return=0,
            risk_level="높음",
            position_size=0,
            main_strategy="오류",
            strategy_weights={},
            technical_signals={},
            risk_assessment={},
            entry_price=0,
            target_prices=[],
            stop_loss=0,
            decision_time=datetime.now(),
            expected_duration="N/A",
            reliability_score=0,
            market_alignment=0,
            data_quality=0
        )

    def start_real_time_monitoring(self):
        """실시간 모니터링 시작"""
        try:
            self.performance_tracker.start_tracking()
            print("📊 실시간 성과 추적 시작")
        except Exception as e:
            print(f"❌ 실시간 모니터링 시작 오류: {e}")

    def stop_real_time_monitoring(self):
        """실시간 모니터링 중지"""
        try:
            self.performance_tracker.stop_tracking()
            print("📊 실시간 성과 추적 중지")
        except Exception as e:
            print(f"❌ 실시간 모니터링 중지 오류: {e}")

# 전역 인스턴스
_global_trading_system = None

def get_enhanced_trading_system() -> EnhancedTradingSystem:
    """전역 향상된 트레이딩 시스템 반환"""
    global _global_trading_system
    if _global_trading_system is None:
        _global_trading_system = EnhancedTradingSystem()
    return _global_trading_system

# 편의 함수들
def analyze_trading_opportunity(symbol: str, market_data: pd.DataFrame,
                              strategy_name: str = None) -> TradingDecision:
    """거래 기회 분석 (전역 함수)"""
    system = get_enhanced_trading_system()
    return system.analyze_trading_opportunity(symbol, market_data, strategy_name)

def get_portfolio_recommendations(coin_list: List[str],
                                market_data_dict: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """포트폴리오 추천 (전역 함수)"""
    system = get_enhanced_trading_system()
    return system.get_portfolio_recommendations(coin_list, market_data_dict)

def get_system_dashboard() -> Dict[str, Any]:
    """시스템 대시보드 (전역 함수)"""
    system = get_enhanced_trading_system()
    return system.get_system_dashboard()