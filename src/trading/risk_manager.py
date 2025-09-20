"""
리스크 관리 시스템

실전투자의 안전성을 보장하는 포괄적인 리스크 관리 시스템
- 포지션 사이징
- 손절/익절 자동 실행
- 포트폴리오 리스크 분석
- 시장 변동성 대응
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum

from ..utils.logger import get_logger

class RiskLevel(Enum):
    """리스크 레벨"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertType(Enum):
    """알림 타입"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

@dataclass
class RiskMetrics:
    """리스크 지표"""
    portfolio_risk: float  # 포트폴리오 전체 리스크
    concentration_risk: float  # 집중도 리스크
    volatility_risk: float  # 변동성 리스크
    correlation_risk: float  # 상관관계 리스크
    liquidity_risk: float  # 유동성 리스크
    overall_risk_score: float  # 종합 리스크 점수
    risk_level: RiskLevel  # 리스크 레벨

@dataclass
class RiskAlert:
    """리스크 알림"""
    timestamp: datetime
    alert_type: AlertType
    message: str
    symbol: Optional[str] = None
    metric_value: Optional[float] = None
    threshold: Optional[float] = None

class RiskManager:
    """리스크 관리자"""

    def __init__(self,
                 max_portfolio_risk: float = 0.15,  # 15%
                 max_position_size: float = 0.20,   # 20%
                 max_correlation: float = 0.70,     # 70%
                 volatility_threshold: float = 0.30): # 30%
        """
        리스크 관리자 초기화

        Args:
            max_portfolio_risk: 최대 포트폴리오 리스크 (VaR 기준)
            max_position_size: 최대 개별 포지션 크기
            max_correlation: 최대 허용 상관관계
            volatility_threshold: 변동성 임계값
        """
        self.logger = get_logger(__name__)

        # 리스크 한계값 설정
        self.max_portfolio_risk = max_portfolio_risk
        self.max_position_size = max_position_size
        self.max_correlation = max_correlation
        self.volatility_threshold = volatility_threshold

        # 손절/익절 설정
        self.default_stop_loss = 0.05  # 5% 손절
        self.default_take_profit = 0.15  # 15% 익절
        self.trailing_stop_trigger = 0.10  # 10% 수익 시 트레일링 시작
        self.trailing_stop_distance = 0.05  # 5% 트레일링 거리

        # 포지션 사이징 파라미터
        self.kelly_fraction = 0.25  # 켈리 기준의 25% 적용
        self.min_position_size = 0.01  # 1% 최소 포지션
        self.max_leverage = 1.0  # 레버리지 없음

        # 리스크 모니터링
        self.risk_history: List[RiskMetrics] = []
        self.alerts: List[RiskAlert] = []
        self.portfolio_prices: Dict[str, List[float]] = {}

        # VaR 계산을 위한 신뢰구간
        self.var_confidence = 0.95  # 95% VaR
        self.var_period = 30  # 30일 기준

        self.logger.info("리스크 관리자 초기화 완료")

    def calculate_position_size(self,
                              symbol: str,
                              entry_price: float,
                              stop_loss_price: float,
                              portfolio_value: float,
                              win_rate: float = 0.5,
                              avg_win: float = 0.1,
                              avg_loss: float = 0.05) -> float:
        """
        포지션 크기 계산 (켈리 기준 + 리스크 조정)

        Args:
            symbol: 거래 심볼
            entry_price: 진입 가격
            stop_loss_price: 손절 가격
            portfolio_value: 포트폴리오 총 가치
            win_rate: 승률
            avg_win: 평균 수익률
            avg_loss: 평균 손실률

        Returns:
            포지션 크기 (비율)
        """
        try:
            # 1. 기본 리스크 기반 포지션 크기
            risk_per_trade = abs(entry_price - stop_loss_price) / entry_price
            max_risk_amount = portfolio_value * 0.02  # 거래당 최대 2% 리스크
            base_position_size = max_risk_amount / (portfolio_value * risk_per_trade)

            # 2. 켈리 기준 적용
            kelly_f = self._calculate_kelly_fraction(win_rate, avg_win, avg_loss)
            kelly_adjusted_size = base_position_size * kelly_f * self.kelly_fraction

            # 3. 변동성 조정
            volatility = self._get_symbol_volatility(symbol)
            if volatility > 0:
                volatility_adjustment = min(1.0, 0.20 / volatility)  # 기준 변동성 20%
                volatility_adjusted_size = kelly_adjusted_size * volatility_adjustment
            else:
                volatility_adjusted_size = kelly_adjusted_size

            # 4. 최종 포지션 크기 제한 적용
            final_size = max(
                self.min_position_size,
                min(volatility_adjusted_size, self.max_position_size)
            )

            self.logger.info(f"{symbol} 포지션 크기: {final_size:.3f} (기본: {base_position_size:.3f}, 켈리: {kelly_adjusted_size:.3f}, 변동성 조정: {volatility_adjusted_size:.3f})")

            return final_size

        except Exception as e:
            self.logger.error(f"포지션 크기 계산 오류: {e}")
            return self.min_position_size

    def calculate_stop_loss(self,
                          symbol: str,
                          entry_price: float,
                          position_type: str = "long") -> float:
        """
        손절가 계산

        Args:
            symbol: 거래 심볼
            entry_price: 진입 가격
            position_type: 포지션 타입 (long/short)

        Returns:
            손절가
        """
        try:
            # ATR 기반 동적 손절가 계산
            atr_multiple = self._get_atr_multiple(symbol)
            volatility_stop = entry_price * (1 - atr_multiple) if position_type == "long" else entry_price * (1 + atr_multiple)

            # 기본 손절가
            default_stop = entry_price * (1 - self.default_stop_loss) if position_type == "long" else entry_price * (1 + self.default_stop_loss)

            # 더 보수적인 손절가 선택
            if position_type == "long":
                stop_loss = max(volatility_stop, default_stop)
            else:
                stop_loss = min(volatility_stop, default_stop)

            self.logger.debug(f"{symbol} 손절가: {stop_loss:.2f} (진입가: {entry_price:.2f})")

            return stop_loss

        except Exception as e:
            self.logger.error(f"손절가 계산 오류: {e}")
            return entry_price * (1 - self.default_stop_loss) if position_type == "long" else entry_price * (1 + self.default_stop_loss)

    def calculate_take_profit(self,
                            symbol: str,
                            entry_price: float,
                            position_type: str = "long") -> float:
        """
        익절가 계산

        Args:
            symbol: 거래 심볼
            entry_price: 진입 가격
            position_type: 포지션 타입 (long/short)

        Returns:
            익절가
        """
        try:
            # 리스크 대비 보상 비율 계산 (1:2 또는 1:3)
            stop_loss = self.calculate_stop_loss(symbol, entry_price, position_type)
            risk_amount = abs(entry_price - stop_loss)

            # 2:1 리워드 리스크 비율 적용
            reward_risk_ratio = 2.0

            if position_type == "long":
                take_profit = entry_price + (risk_amount * reward_risk_ratio)
            else:
                take_profit = entry_price - (risk_amount * reward_risk_ratio)

            self.logger.debug(f"{symbol} 익절가: {take_profit:.2f} (진입가: {entry_price:.2f})")

            return take_profit

        except Exception as e:
            self.logger.error(f"익절가 계산 오류: {e}")
            return entry_price * (1 + self.default_take_profit) if position_type == "long" else entry_price * (1 - self.default_take_profit)

    def update_trailing_stop(self,
                           symbol: str,
                           entry_price: float,
                           current_price: float,
                           current_stop_loss: float,
                           position_type: str = "long") -> float:
        """
        트레일링 스탑 업데이트

        Args:
            symbol: 거래 심볼
            entry_price: 진입 가격
            current_price: 현재 가격
            current_stop_loss: 현재 손절가
            position_type: 포지션 타입

        Returns:
            업데이트된 손절가
        """
        try:
            if position_type == "long":
                # 수익률 계산
                profit_pct = (current_price - entry_price) / entry_price

                # 트레일링 스탑 트리거 확인
                if profit_pct >= self.trailing_stop_trigger:
                    # 새로운 트레일링 스탑 계산
                    new_stop = current_price * (1 - self.trailing_stop_distance)

                    # 기존 손절가보다 높을 때만 업데이트
                    if new_stop > current_stop_loss:
                        self.logger.info(f"{symbol} 트레일링 스탑 업데이트: {current_stop_loss:.2f} -> {new_stop:.2f}")
                        return new_stop

            else:  # short
                profit_pct = (entry_price - current_price) / entry_price

                if profit_pct >= self.trailing_stop_trigger:
                    new_stop = current_price * (1 + self.trailing_stop_distance)

                    if new_stop < current_stop_loss:
                        self.logger.info(f"{symbol} 트레일링 스탑 업데이트: {current_stop_loss:.2f} -> {new_stop:.2f}")
                        return new_stop

            return current_stop_loss

        except Exception as e:
            self.logger.error(f"트레일링 스탑 업데이트 오류: {e}")
            return current_stop_loss

    def analyze_portfolio_risk(self,
                             positions: Dict[str, Dict[str, Any]],
                             market_data: Dict[str, Dict[str, Any]]) -> RiskMetrics:
        """
        포트폴리오 리스크 분석

        Args:
            positions: 현재 포지션들
            market_data: 시장 데이터

        Returns:
            리스크 지표
        """
        try:
            # 1. 포트폴리오 집중도 리스크
            concentration_risk = self._calculate_concentration_risk(positions)

            # 2. 변동성 리스크
            volatility_risk = self._calculate_volatility_risk(positions, market_data)

            # 3. 상관관계 리스크
            correlation_risk = self._calculate_correlation_risk(positions, market_data)

            # 4. 유동성 리스크
            liquidity_risk = self._calculate_liquidity_risk(positions, market_data)

            # 5. 포트폴리오 VaR
            portfolio_var = self._calculate_portfolio_var(positions, market_data)

            # 6. 종합 리스크 점수
            overall_risk = self._calculate_overall_risk(
                concentration_risk, volatility_risk, correlation_risk,
                liquidity_risk, portfolio_var
            )

            # 7. 리스크 레벨 결정
            risk_level = self._determine_risk_level(overall_risk)

            risk_metrics = RiskMetrics(
                portfolio_risk=portfolio_var,
                concentration_risk=concentration_risk,
                volatility_risk=volatility_risk,
                correlation_risk=correlation_risk,
                liquidity_risk=liquidity_risk,
                overall_risk_score=overall_risk,
                risk_level=risk_level
            )

            # 리스크 히스토리 저장
            self.risk_history.append(risk_metrics)
            if len(self.risk_history) > 100:  # 최근 100개만 유지
                self.risk_history = self.risk_history[-100:]

            # 리스크 알림 생성
            self._generate_risk_alerts(risk_metrics)

            return risk_metrics

        except Exception as e:
            self.logger.error(f"포트폴리오 리스크 분석 오류: {e}")
            return RiskMetrics(0, 0, 0, 0, 0, 0, RiskLevel.LOW)

    def check_position_risk(self,
                          symbol: str,
                          entry_price: float,
                          current_price: float,
                          position_size: float) -> Dict[str, Any]:
        """
        개별 포지션 리스크 체크

        Args:
            symbol: 거래 심볼
            entry_price: 진입 가격
            current_price: 현재 가격
            position_size: 포지션 크기

        Returns:
            포지션 리스크 정보
        """
        try:
            # 현재 손익률
            pnl_pct = (current_price - entry_price) / entry_price

            # 리스크 레벨 결정
            if pnl_pct <= -0.15:  # -15% 이하
                risk_level = RiskLevel.CRITICAL
                action = "즉시 청산 고려"
            elif pnl_pct <= -0.10:  # -10% 이하
                risk_level = RiskLevel.HIGH
                action = "손절 실행 준비"
            elif pnl_pct <= -0.05:  # -5% 이하
                risk_level = RiskLevel.MEDIUM
                action = "주의 깊게 모니터링"
            else:
                risk_level = RiskLevel.LOW
                action = "정상"

            # 변동성 체크
            volatility = self._get_symbol_volatility(symbol)
            if volatility > self.volatility_threshold:
                if risk_level == RiskLevel.LOW:
                    risk_level = RiskLevel.MEDIUM
                action += " (고변동성)"

            return {
                'symbol': symbol,
                'pnl_pct': pnl_pct,
                'risk_level': risk_level,
                'action': action,
                'volatility': volatility,
                'position_size': position_size
            }

        except Exception as e:
            self.logger.error(f"포지션 리스크 체크 오류: {e}")
            return {'symbol': symbol, 'risk_level': RiskLevel.LOW, 'action': '알 수 없음'}

    def _calculate_kelly_fraction(self, win_rate: float, avg_win: float, avg_loss: float) -> float:
        """켈리 기준 계산"""
        try:
            if avg_loss <= 0:
                return 0

            kelly_f = (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_win
            return max(0, min(kelly_f, 1))  # 0~1 사이로 제한

        except Exception:
            return 0.25  # 기본값

    def _get_symbol_volatility(self, symbol: str) -> float:
        """심볼 변동성 조회"""
        try:
            if symbol in self.portfolio_prices and len(self.portfolio_prices[symbol]) > 1:
                prices = np.array(self.portfolio_prices[symbol])
                returns = np.diff(np.log(prices))
                return np.std(returns) * np.sqrt(24)  # 일일 변동성으로 변환
            else:
                return 0.20  # 기본 변동성 20%

        except Exception:
            return 0.20

    def _get_atr_multiple(self, symbol: str) -> float:
        """ATR 기반 손절 배수 계산"""
        volatility = self._get_symbol_volatility(symbol)
        return min(0.10, max(0.03, volatility * 1.5))  # 3%~10% 범위

    def _calculate_concentration_risk(self, positions: Dict[str, Dict[str, Any]]) -> float:
        """집중도 리스크 계산"""
        try:
            if not positions:
                return 0

            total_value = sum(pos.get('value', 0) for pos in positions.values())
            if total_value == 0:
                return 0

            # 허핀달 지수 계산
            herfindahl_index = sum((pos.get('value', 0) / total_value) ** 2 for pos in positions.values())

            # 0~1 범위로 정규화
            return min(1.0, herfindahl_index * len(positions))

        except Exception:
            return 0

    def _calculate_volatility_risk(self, positions: Dict[str, Dict[str, Any]], market_data: Dict[str, Dict[str, Any]]) -> float:
        """변동성 리스크 계산"""
        try:
            if not positions:
                return 0

            volatilities = []
            weights = []

            for symbol, position in positions.items():
                volatility = self._get_symbol_volatility(symbol)
                weight = position.get('value', 0)

                volatilities.append(volatility)
                weights.append(weight)

            if not weights or sum(weights) == 0:
                return 0

            # 가중 평균 변동성
            weights = np.array(weights) / sum(weights)
            weighted_volatility = np.average(volatilities, weights=weights)

            return min(1.0, weighted_volatility / self.volatility_threshold)

        except Exception:
            return 0

    def _calculate_correlation_risk(self, positions: Dict[str, Dict[str, Any]], market_data: Dict[str, Dict[str, Any]]) -> float:
        """상관관계 리스크 계산"""
        try:
            symbols = list(positions.keys())
            if len(symbols) < 2:
                return 0

            # 상관관계 매트릭스 계산 (간단한 방법)
            correlations = []
            for i, symbol1 in enumerate(symbols):
                for j, symbol2 in enumerate(symbols[i+1:], i+1):
                    # 실제로는 가격 데이터를 사용하여 상관관계 계산
                    # 여기서는 간단한 추정값 사용
                    if symbol1 == symbol2:
                        corr = 1.0
                    elif 'BTC' in symbol1 and 'BTC' in symbol2:
                        corr = 0.8  # 비트코인 관련 코인들은 높은 상관관계
                    else:
                        corr = 0.6  # 일반적인 암호화폐 간 상관관계

                    correlations.append(abs(corr))

            avg_correlation = np.mean(correlations) if correlations else 0
            return min(1.0, avg_correlation / self.max_correlation)

        except Exception:
            return 0

    def _calculate_liquidity_risk(self, positions: Dict[str, Dict[str, Any]], market_data: Dict[str, Dict[str, Any]]) -> float:
        """유동성 리스크 계산"""
        try:
            if not positions:
                return 0

            liquidity_scores = []
            for symbol, position in positions.items():
                # 거래량 기반 유동성 점수 (간단한 방법)
                if symbol in market_data:
                    volume = market_data[symbol].get('ticker', {}).get('volume_24h', 0)
                    # 거래량이 높을수록 유동성이 좋음
                    liquidity_score = min(1.0, volume / 1000000000)  # 10억원 기준
                else:
                    liquidity_score = 0.5  # 기본값

                liquidity_scores.append(1 - liquidity_score)  # 리스크는 유동성의 반대

            return np.mean(liquidity_scores) if liquidity_scores else 0

        except Exception:
            return 0

    def _calculate_portfolio_var(self, positions: Dict[str, Dict[str, Any]], market_data: Dict[str, Dict[str, Any]]) -> float:
        """포트폴리오 VaR 계산"""
        try:
            if not positions:
                return 0

            # 간단한 VaR 계산 (정규분포 가정)
            portfolio_volatility = self._calculate_volatility_risk(positions, market_data)
            z_score = 1.645  # 95% 신뢰구간

            var = portfolio_volatility * z_score
            return min(1.0, var)

        except Exception:
            return 0

    def _calculate_overall_risk(self, concentration: float, volatility: float, correlation: float, liquidity: float, var: float) -> float:
        """종합 리스크 점수 계산"""
        try:
            # 가중 평균으로 종합 리스크 계산
            weights = [0.2, 0.3, 0.2, 0.1, 0.2]  # 각 리스크 요소의 가중치
            risks = [concentration, volatility, correlation, liquidity, var]

            overall_risk = sum(w * r for w, r in zip(weights, risks))
            return min(1.0, overall_risk)

        except Exception:
            return 0

    def _determine_risk_level(self, overall_risk: float) -> RiskLevel:
        """리스크 레벨 결정"""
        if overall_risk >= 0.8:
            return RiskLevel.CRITICAL
        elif overall_risk >= 0.6:
            return RiskLevel.HIGH
        elif overall_risk >= 0.4:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW

    def _generate_risk_alerts(self, risk_metrics: RiskMetrics):
        """리스크 알림 생성"""
        try:
            alerts = []

            # 종합 리스크 체크
            if risk_metrics.risk_level == RiskLevel.CRITICAL:
                alerts.append(RiskAlert(
                    datetime.now(),
                    AlertType.EMERGENCY,
                    f"포트폴리오 리스크가 매우 높습니다 (점수: {risk_metrics.overall_risk_score:.2f})"
                ))

            elif risk_metrics.risk_level == RiskLevel.HIGH:
                alerts.append(RiskAlert(
                    datetime.now(),
                    AlertType.CRITICAL,
                    f"포트폴리오 리스크가 높습니다 (점수: {risk_metrics.overall_risk_score:.2f})"
                ))

            # 개별 리스크 체크
            if risk_metrics.concentration_risk > 0.8:
                alerts.append(RiskAlert(
                    datetime.now(),
                    AlertType.WARNING,
                    f"포트폴리오 집중도가 높습니다 (집중도: {risk_metrics.concentration_risk:.2f})"
                ))

            if risk_metrics.volatility_risk > 0.8:
                alerts.append(RiskAlert(
                    datetime.now(),
                    AlertType.WARNING,
                    f"포트폴리오 변동성이 높습니다 (변동성: {risk_metrics.volatility_risk:.2f})"
                ))

            # 알림 저장
            self.alerts.extend(alerts)

            # 알림 개수 제한
            if len(self.alerts) > 500:
                self.alerts = self.alerts[-400:]

        except Exception as e:
            self.logger.error(f"리스크 알림 생성 오류: {e}")

    def get_risk_recommendations(self, risk_metrics: RiskMetrics) -> List[str]:
        """리스크 기반 추천사항"""
        recommendations = []

        try:
            if risk_metrics.risk_level == RiskLevel.CRITICAL:
                recommendations.append("🚨 즉시 포지션 축소를 고려하세요")
                recommendations.append("💰 현금 비중을 늘리세요")
                recommendations.append("🛑 새로운 포지션 진입을 중단하세요")

            elif risk_metrics.risk_level == RiskLevel.HIGH:
                recommendations.append("⚠️ 포지션 크기를 줄이는 것을 고려하세요")
                recommendations.append("📊 리스크 모니터링을 강화하세요")

            if risk_metrics.concentration_risk > 0.7:
                recommendations.append("🎯 포트폴리오를 더 분산하세요")

            if risk_metrics.volatility_risk > 0.7:
                recommendations.append("📈 변동성이 낮은 자산으로 교체를 고려하세요")

            if risk_metrics.correlation_risk > 0.7:
                recommendations.append("🔀 상관관계가 낮은 자산을 추가하세요")

            if not recommendations:
                recommendations.append("✅ 현재 리스크 수준이 적절합니다")

        except Exception as e:
            self.logger.error(f"추천사항 생성 오류: {e}")
            recommendations.append("❓ 추천사항 생성 중 오류가 발생했습니다")

        return recommendations

    def get_recent_alerts(self, limit: int = 50) -> List[RiskAlert]:
        """최근 알림 조회"""
        return self.alerts[-limit:] if self.alerts else []

    def clear_alerts(self):
        """알림 내역 삭제"""
        self.alerts.clear()
        self.logger.info("리스크 알림 내역 삭제됨")