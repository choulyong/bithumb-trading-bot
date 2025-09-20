"""
리스크 조정 수익률 및 고급 위험 지표 계산 모듈

다양한 위험 조정 지표와 리스크 메트릭을 계산합니다:
- 샤프 비율 (Sharpe Ratio)
- 소르티노 비율 (Sortino Ratio)
- 칼마 비율 (Calmar Ratio)
- 최대 손실 (Maximum Drawdown)
- VaR (Value at Risk)
- CVaR (Conditional Value at Risk)
- 베타, 알파 계산
- 트래킹 에러
- 정보 비율 (Information Ratio)
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

@dataclass
class RiskMetrics:
    """리스크 지표 데이터 클래스"""
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    omega_ratio: float
    max_drawdown: float
    max_drawdown_duration: int
    volatility: float
    downside_deviation: float
    skewness: float
    kurtosis: float
    var_95: float
    var_99: float
    cvar_95: float
    cvar_99: float
    beta: float
    alpha: float
    tracking_error: float
    information_ratio: float
    treynor_ratio: float
    jensen_alpha: float

@dataclass
class DrawdownAnalysis:
    """손실폭 분석"""
    max_drawdown: float
    max_drawdown_duration: int
    avg_drawdown: float
    avg_drawdown_duration: int
    drawdown_count: int
    recovery_time: int
    time_underwater: float  # 손실 상태 비율

class RiskAnalytics:
    """리스크 분석 클래스"""

    def __init__(self, risk_free_rate: float = 0.03):
        """
        Args:
            risk_free_rate: 무위험 이자율 (연율)
        """
        self.risk_free_rate = risk_free_rate

    def calculate_comprehensive_risk_metrics(self,
                                           returns: pd.Series,
                                           benchmark_returns: pd.Series = None) -> RiskMetrics:
        """종합 리스크 지표 계산"""
        try:
            if len(returns) < 10:
                return self._get_default_risk_metrics()

            # 기본 통계
            mean_return = returns.mean()
            volatility = returns.std()
            downside_returns = returns[returns < 0]
            downside_deviation = downside_returns.std() if len(downside_returns) > 0 else 0

            # 연환산 조정
            periods_per_year = self._get_periods_per_year(returns)
            annualized_return = mean_return * periods_per_year
            annualized_volatility = volatility * np.sqrt(periods_per_year)
            annualized_downside_dev = downside_deviation * np.sqrt(periods_per_year)

            # 샤프 비율
            excess_return = annualized_return - self.risk_free_rate
            sharpe_ratio = excess_return / annualized_volatility if annualized_volatility > 0 else 0

            # 소르티노 비율
            sortino_ratio = excess_return / annualized_downside_dev if annualized_downside_dev > 0 else 0

            # 최대 손실 계산
            cumulative_returns = (1 + returns).cumprod()
            rolling_max = cumulative_returns.expanding().max()
            drawdowns = (cumulative_returns - rolling_max) / rolling_max
            max_drawdown = drawdowns.min()

            # 칼마 비율
            calmar_ratio = annualized_return / abs(max_drawdown) if max_drawdown < 0 else 0

            # 오메가 비율
            omega_ratio = self._calculate_omega_ratio(returns)

            # 최대 손실 지속 기간
            max_dd_duration = self._calculate_max_drawdown_duration(drawdowns)

            # 왜도와 첨도
            skewness = returns.skew()
            kurtosis = returns.kurtosis()

            # VaR 계산
            var_95 = self._calculate_var(returns, 0.95)
            var_99 = self._calculate_var(returns, 0.99)

            # CVaR 계산
            cvar_95 = self._calculate_cvar(returns, 0.95)
            cvar_99 = self._calculate_cvar(returns, 0.99)

            # 벤치마크 관련 지표
            beta, alpha, tracking_error, information_ratio = 0, 0, 0, 0
            treynor_ratio, jensen_alpha = 0, 0

            if benchmark_returns is not None and len(benchmark_returns) == len(returns):
                beta, alpha = self._calculate_beta_alpha(returns, benchmark_returns)
                tracking_error = self._calculate_tracking_error(returns, benchmark_returns)
                information_ratio = self._calculate_information_ratio(returns, benchmark_returns)
                treynor_ratio = self._calculate_treynor_ratio(returns, benchmark_returns, beta)
                jensen_alpha = self._calculate_jensen_alpha(returns, benchmark_returns, beta)

            return RiskMetrics(
                sharpe_ratio=round(sharpe_ratio, 3),
                sortino_ratio=round(sortino_ratio, 3),
                calmar_ratio=round(calmar_ratio, 3),
                omega_ratio=round(omega_ratio, 3),
                max_drawdown=round(max_drawdown * 100, 2),
                max_drawdown_duration=max_dd_duration,
                volatility=round(annualized_volatility * 100, 2),
                downside_deviation=round(annualized_downside_dev * 100, 2),
                skewness=round(skewness, 3),
                kurtosis=round(kurtosis, 3),
                var_95=round(var_95 * 100, 2),
                var_99=round(var_99 * 100, 2),
                cvar_95=round(cvar_95 * 100, 2),
                cvar_99=round(cvar_99 * 100, 2),
                beta=round(beta, 3),
                alpha=round(alpha * 100, 2),
                tracking_error=round(tracking_error * 100, 2),
                information_ratio=round(information_ratio, 3),
                treynor_ratio=round(treynor_ratio, 3),
                jensen_alpha=round(jensen_alpha * 100, 2)
            )

        except Exception as e:
            print(f"리스크 지표 계산 오류: {e}")
            return self._get_default_risk_metrics()

    def analyze_drawdown_detailed(self, returns: pd.Series) -> DrawdownAnalysis:
        """상세 손실폭 분석"""
        try:
            cumulative_returns = (1 + returns).cumprod()
            rolling_max = cumulative_returns.expanding().max()
            drawdowns = (cumulative_returns - rolling_max) / rolling_max

            # 손실 기간 식별
            drawdown_periods = []
            start_idx = None
            in_drawdown = False

            for i, dd in enumerate(drawdowns):
                if dd < 0 and not in_drawdown:
                    start_idx = i
                    in_drawdown = True
                elif dd >= 0 and in_drawdown:
                    if start_idx is not None:
                        drawdown_periods.append((start_idx, i - 1))
                    in_drawdown = False

            # 마지막 손실 기간 처리
            if in_drawdown and start_idx is not None:
                drawdown_periods.append((start_idx, len(drawdowns) - 1))

            # 통계 계산
            max_drawdown = drawdowns.min()
            max_dd_duration = self._calculate_max_drawdown_duration(drawdowns)

            if drawdown_periods:
                dd_magnitudes = []
                dd_durations = []

                for start, end in drawdown_periods:
                    period_dd = drawdowns.iloc[start:end+1]
                    dd_magnitudes.append(period_dd.min())
                    dd_durations.append(end - start + 1)

                avg_drawdown = np.mean(dd_magnitudes)
                avg_duration = np.mean(dd_durations)
                drawdown_count = len(drawdown_periods)

                # 회복 시간 계산 (최대 손실에서 회복까지)
                max_dd_idx = drawdowns.idxmin()
                recovery_time = 0
                for i in range(max_dd_idx, len(drawdowns)):
                    if drawdowns.iloc[i] >= 0:
                        recovery_time = i - max_dd_idx
                        break

                # 수중 시간 (손실 상태 비율)
                underwater_count = len([dd for dd in drawdowns if dd < 0])
                time_underwater = underwater_count / len(drawdowns) * 100

            else:
                avg_drawdown = 0
                avg_duration = 0
                drawdown_count = 0
                recovery_time = 0
                time_underwater = 0

            return DrawdownAnalysis(
                max_drawdown=round(max_drawdown * 100, 2),
                max_drawdown_duration=max_dd_duration,
                avg_drawdown=round(avg_drawdown * 100, 2),
                avg_drawdown_duration=int(avg_duration),
                drawdown_count=drawdown_count,
                recovery_time=recovery_time,
                time_underwater=round(time_underwater, 1)
            )

        except Exception as e:
            print(f"손실폭 분석 오류: {e}")
            return DrawdownAnalysis(0, 0, 0, 0, 0, 0, 0)

    def calculate_risk_adjusted_performance_score(self, returns: pd.Series,
                                                benchmark_returns: pd.Series = None) -> float:
        """위험 조정 성과 점수 계산 (0-100점)"""
        try:
            metrics = self.calculate_comprehensive_risk_metrics(returns, benchmark_returns)

            # 각 지표를 0-1 스케일로 정규화
            sharpe_score = min(1, max(0, (metrics.sharpe_ratio + 2) / 4))  # -2~2를 0~1로
            sortino_score = min(1, max(0, (metrics.sortino_ratio + 2) / 4))
            calmar_score = min(1, max(0, metrics.calmar_ratio / 3))  # 0~3을 0~1로

            # 최대 손실 점수 (낮을수록 좋음)
            dd_score = max(0, 1 - abs(metrics.max_drawdown) / 50)  # 50% 손실을 최대로

            # 변동성 점수 (낮을수록 좋음, 암호화폐 기준)
            vol_score = max(0, 1 - metrics.volatility / 100)  # 100% 변동성을 최대로

            # 왜도 점수 (양수일수록 좋음)
            skew_score = min(1, max(0, (metrics.skewness + 2) / 4))

            # 가중 평균 계산
            weights = {
                'sharpe': 0.25,
                'sortino': 0.20,
                'calmar': 0.15,
                'drawdown': 0.20,
                'volatility': 0.10,
                'skewness': 0.10
            }

            total_score = (
                sharpe_score * weights['sharpe'] +
                sortino_score * weights['sortino'] +
                calmar_score * weights['calmar'] +
                dd_score * weights['drawdown'] +
                vol_score * weights['volatility'] +
                skew_score * weights['skewness']
            )

            return round(total_score * 100, 1)

        except Exception as e:
            print(f"위험 조정 성과 점수 계산 오류: {e}")
            return 50.0

    def _calculate_omega_ratio(self, returns: pd.Series, threshold: float = 0) -> float:
        """오메가 비율 계산"""
        try:
            gains = returns[returns > threshold].sum()
            losses = abs(returns[returns <= threshold].sum())
            return gains / losses if losses > 0 else 0
        except:
            return 0

    def _calculate_max_drawdown_duration(self, drawdowns: pd.Series) -> int:
        """최대 손실 지속 기간 계산"""
        try:
            max_duration = 0
            current_duration = 0

            for dd in drawdowns:
                if dd < 0:
                    current_duration += 1
                    max_duration = max(max_duration, current_duration)
                else:
                    current_duration = 0

            return max_duration
        except:
            return 0

    def _calculate_var(self, returns: pd.Series, confidence_level: float) -> float:
        """VaR (Value at Risk) 계산"""
        try:
            return np.percentile(returns, (1 - confidence_level) * 100)
        except:
            return 0

    def _calculate_cvar(self, returns: pd.Series, confidence_level: float) -> float:
        """CVaR (Conditional Value at Risk) 계산"""
        try:
            var = self._calculate_var(returns, confidence_level)
            tail_returns = returns[returns <= var]
            return tail_returns.mean() if len(tail_returns) > 0 else 0
        except:
            return 0

    def _calculate_beta_alpha(self, returns: pd.Series,
                            benchmark_returns: pd.Series) -> Tuple[float, float]:
        """베타와 알파 계산"""
        try:
            # 데이터 길이 맞추기
            min_length = min(len(returns), len(benchmark_returns))
            returns = returns.iloc[:min_length]
            benchmark_returns = benchmark_returns.iloc[:min_length]

            # 베타 계산
            covariance = np.cov(returns, benchmark_returns)[0][1]
            benchmark_variance = np.var(benchmark_returns)
            beta = covariance / benchmark_variance if benchmark_variance > 0 else 0

            # 알파 계산 (연환산)
            periods_per_year = self._get_periods_per_year(returns)
            portfolio_return = returns.mean() * periods_per_year
            benchmark_return = benchmark_returns.mean() * periods_per_year

            alpha = portfolio_return - (self.risk_free_rate + beta * (benchmark_return - self.risk_free_rate))

            return beta, alpha

        except Exception:
            return 0, 0

    def _calculate_tracking_error(self, returns: pd.Series,
                                benchmark_returns: pd.Series) -> float:
        """트래킹 에러 계산"""
        try:
            min_length = min(len(returns), len(benchmark_returns))
            returns = returns.iloc[:min_length]
            benchmark_returns = benchmark_returns.iloc[:min_length]

            excess_returns = returns - benchmark_returns
            periods_per_year = self._get_periods_per_year(returns)
            tracking_error = excess_returns.std() * np.sqrt(periods_per_year)

            return tracking_error

        except Exception:
            return 0

    def _calculate_information_ratio(self, returns: pd.Series,
                                   benchmark_returns: pd.Series) -> float:
        """정보 비율 계산"""
        try:
            min_length = min(len(returns), len(benchmark_returns))
            returns = returns.iloc[:min_length]
            benchmark_returns = benchmark_returns.iloc[:min_length]

            excess_returns = returns - benchmark_returns
            periods_per_year = self._get_periods_per_year(returns)

            active_return = excess_returns.mean() * periods_per_year
            tracking_error = excess_returns.std() * np.sqrt(periods_per_year)

            return active_return / tracking_error if tracking_error > 0 else 0

        except Exception:
            return 0

    def _calculate_treynor_ratio(self, returns: pd.Series,
                               benchmark_returns: pd.Series, beta: float) -> float:
        """트레이너 비율 계산"""
        try:
            periods_per_year = self._get_periods_per_year(returns)
            portfolio_return = returns.mean() * periods_per_year
            excess_return = portfolio_return - self.risk_free_rate

            return excess_return / beta if beta != 0 else 0

        except Exception:
            return 0

    def _calculate_jensen_alpha(self, returns: pd.Series,
                              benchmark_returns: pd.Series, beta: float) -> float:
        """젠센 알파 계산"""
        try:
            periods_per_year = self._get_periods_per_year(returns)
            portfolio_return = returns.mean() * periods_per_year
            benchmark_return = benchmark_returns.mean() * periods_per_year

            expected_return = self.risk_free_rate + beta * (benchmark_return - self.risk_free_rate)
            jensen_alpha = portfolio_return - expected_return

            return jensen_alpha

        except Exception:
            return 0

    def _get_periods_per_year(self, returns: pd.Series) -> int:
        """연간 기간 수 계산"""
        try:
            if hasattr(returns.index, 'freq'):
                freq = returns.index.freq
                if freq:
                    if 'D' in str(freq):
                        return 252  # 거래일
                    elif 'H' in str(freq):
                        return 252 * 24  # 시간별
                    elif 'T' in str(freq) or 'min' in str(freq):
                        return 252 * 24 * 60  # 분별

            # 기본값 (일별 데이터 가정)
            return 252

        except:
            return 252

    def _get_default_risk_metrics(self) -> RiskMetrics:
        """기본 리스크 지표 반환"""
        return RiskMetrics(
            sharpe_ratio=0,
            sortino_ratio=0,
            calmar_ratio=0,
            omega_ratio=0,
            max_drawdown=0,
            max_drawdown_duration=0,
            volatility=0,
            downside_deviation=0,
            skewness=0,
            kurtosis=0,
            var_95=0,
            var_99=0,
            cvar_95=0,
            cvar_99=0,
            beta=0,
            alpha=0,
            tracking_error=0,
            information_ratio=0,
            treynor_ratio=0,
            jensen_alpha=0
        )

    def calculate_portfolio_risk_contribution(self, portfolio_returns: pd.DataFrame,
                                            weights: List[float] = None) -> Dict[str, float]:
        """포트폴리오 리스크 기여도 계산"""
        try:
            if weights is None:
                weights = [1.0 / len(portfolio_returns.columns)] * len(portfolio_returns.columns)

            weights = np.array(weights)
            cov_matrix = portfolio_returns.cov().values
            portfolio_variance = np.dot(weights, np.dot(cov_matrix, weights))
            portfolio_volatility = np.sqrt(portfolio_variance)

            # 각 자산의 리스크 기여도
            marginal_contributions = np.dot(cov_matrix, weights) / portfolio_volatility
            risk_contributions = weights * marginal_contributions / portfolio_volatility

            risk_contrib_dict = {}
            for i, column in enumerate(portfolio_returns.columns):
                risk_contrib_dict[column] = round(risk_contributions[i] * 100, 2)

            return risk_contrib_dict

        except Exception as e:
            print(f"리스크 기여도 계산 오류: {e}")
            return {}

    def stress_test_scenarios(self, returns: pd.Series) -> Dict[str, float]:
        """스트레스 테스트 시나리오"""
        try:
            mean_return = returns.mean()
            std_return = returns.std()

            scenarios = {
                '정상 시장': mean_return,
                '경미한 하락 (-1σ)': mean_return - std_return,
                '보통 하락 (-2σ)': mean_return - 2 * std_return,
                '심각한 하락 (-3σ)': mean_return - 3 * std_return,
                '2008 금융위기 (-50%)': -0.5,
                '코로나 충격 (-30%)': -0.3,
                '암호화폐 폭락 (-80%)': -0.8
            }

            # 백분율로 변환
            for scenario, value in scenarios.items():
                scenarios[scenario] = round(value * 100, 2)

            return scenarios

        except Exception as e:
            print(f"스트레스 테스트 오류: {e}")
            return {}

# 편의 함수들
def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.03) -> float:
    """샤프 비율 계산 (단독 함수)"""
    analytics = RiskAnalytics(risk_free_rate)
    metrics = analytics.calculate_comprehensive_risk_metrics(returns)
    return metrics.sharpe_ratio

def calculate_max_drawdown(returns: pd.Series) -> float:
    """최대 손실 계산 (단독 함수)"""
    analytics = RiskAnalytics()
    metrics = analytics.calculate_comprehensive_risk_metrics(returns)
    return metrics.max_drawdown

def get_risk_score(returns: pd.Series, benchmark_returns: pd.Series = None) -> float:
    """위험 조정 성과 점수 조회 (단독 함수)"""
    analytics = RiskAnalytics()
    return analytics.calculate_risk_adjusted_performance_score(returns, benchmark_returns)

def analyze_strategy_risk(returns: pd.Series, benchmark_returns: pd.Series = None) -> Dict[str, Any]:
    """전략 리스크 종합 분석 (단독 함수)"""
    analytics = RiskAnalytics()

    risk_metrics = analytics.calculate_comprehensive_risk_metrics(returns, benchmark_returns)
    drawdown_analysis = analytics.analyze_drawdown_detailed(returns)
    risk_score = analytics.calculate_risk_adjusted_performance_score(returns, benchmark_returns)
    stress_scenarios = analytics.stress_test_scenarios(returns)

    return {
        'risk_metrics': risk_metrics,
        'drawdown_analysis': drawdown_analysis,
        'risk_score': risk_score,
        'stress_scenarios': stress_scenarios
    }