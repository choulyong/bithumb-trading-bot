"""
실시간 성과 추적 시스템

트레이딩 전략의 실시간 성과를 추적하고 분석합니다.
- 실시간 수익률 계산
- 리스크 조정 수익률 (샤프, 소르티노 비율)
- 최대 손실(MDD) 추적
- 성과 벤치마크 비교
- 실시간 알림 시스템
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import threading
import time
from collections import deque

@dataclass
class PerformanceMetrics:
    """성과 지표"""
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    trades_count: int
    avg_trade_duration: float
    best_trade: float
    worst_trade: float
    current_drawdown: float
    recovery_factor: float
    calmar_ratio: float

@dataclass
class RealTimePerformance:
    """실시간 성과 데이터"""
    timestamp: datetime
    portfolio_value: float
    daily_return: float
    cumulative_return: float
    drawdown: float
    position_size: float
    active_trades: int
    cash_ratio: float

@dataclass
class TradeRecord:
    """거래 기록"""
    entry_time: datetime
    exit_time: Optional[datetime]
    symbol: str
    strategy: str
    entry_price: float
    exit_price: Optional[float]
    quantity: float
    side: str  # 'buy' or 'sell'
    return_pct: Optional[float]
    duration: Optional[timedelta]
    status: str  # 'open', 'closed', 'cancelled'

class PerformanceTracker:
    """실시간 성과 추적기"""

    def __init__(self, initial_capital: float = 1000000, benchmark_symbol: str = 'BTC'):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.benchmark_symbol = benchmark_symbol

        # 성과 데이터 저장
        self.performance_history: deque = deque(maxlen=10000)  # 최근 10,000개 기록
        self.trade_records: List[TradeRecord] = []
        self.strategy_performances: Dict[str, List[float]] = {}

        # 벤치마크 데이터
        self.benchmark_history: deque = deque(maxlen=1000)
        self.benchmark_start_price = None

        # 실시간 추적용
        self.last_update = datetime.now()
        self.update_interval = 60  # 60초마다 업데이트
        self.is_tracking = False
        self.tracking_thread = None

        # 알림 설정
        self.alert_thresholds = {
            'max_drawdown': -10.0,  # -10% 이하 시 알림
            'daily_loss': -5.0,     # 일일 -5% 이하 시 알림
            'win_rate_low': 30.0    # 승률 30% 이하 시 알림
        }

        # 데이터 파일 경로
        self.data_path = "data/performance_tracking"
        Path(self.data_path).mkdir(parents=True, exist_ok=True)

    def start_tracking(self):
        """실시간 추적 시작"""
        if not self.is_tracking:
            self.is_tracking = True
            self.tracking_thread = threading.Thread(target=self._tracking_loop, daemon=True)
            self.tracking_thread.start()
            print("실시간 성과 추적 시작")

    def stop_tracking(self):
        """실시간 추적 중지"""
        self.is_tracking = False
        if self.tracking_thread:
            self.tracking_thread.join()
        print("실시간 성과 추적 중지")

    def _tracking_loop(self):
        """추적 루프"""
        while self.is_tracking:
            try:
                self._update_performance()
                time.sleep(self.update_interval)
            except Exception as e:
                print(f"성과 추적 오류: {e}")
                time.sleep(5)

    def _update_performance(self):
        """성과 데이터 업데이트"""
        try:
            current_time = datetime.now()

            # 현재 포트폴리오 가치 계산
            portfolio_value = self._calculate_portfolio_value()

            # 일일 수익률 계산
            daily_return = self._calculate_daily_return(portfolio_value)

            # 누적 수익률 계산
            cumulative_return = (portfolio_value - self.initial_capital) / self.initial_capital * 100

            # 현재 손실폭 계산
            current_drawdown = self._calculate_current_drawdown(portfolio_value)

            # 활성 거래 수 계산
            active_trades = len([t for t in self.trade_records if t.status == 'open'])

            # 현금 비율 계산
            cash_ratio = self._calculate_cash_ratio()

            # 실시간 성과 기록
            performance_record = RealTimePerformance(
                timestamp=current_time,
                portfolio_value=portfolio_value,
                daily_return=daily_return,
                cumulative_return=cumulative_return,
                drawdown=current_drawdown,
                position_size=100 - cash_ratio,
                active_trades=active_trades,
                cash_ratio=cash_ratio
            )

            self.performance_history.append(performance_record)

            # 벤치마크 업데이트
            self._update_benchmark()

            # 알림 확인
            self._check_alerts(performance_record)

            # 주기적 데이터 저장
            if current_time.minute % 10 == 0:  # 10분마다 저장
                self._save_performance_data()

        except Exception as e:
            print(f"성과 업데이트 오류: {e}")

    def record_trade(self, symbol: str, strategy: str, side: str,
                    entry_price: float, quantity: float) -> str:
        """거래 기록"""
        trade_id = f"{symbol}_{strategy}_{datetime.now().timestamp()}"

        trade = TradeRecord(
            entry_time=datetime.now(),
            exit_time=None,
            symbol=symbol,
            strategy=strategy,
            entry_price=entry_price,
            exit_price=None,
            quantity=quantity,
            side=side,
            return_pct=None,
            duration=None,
            status='open'
        )

        self.trade_records.append(trade)
        print(f"거래 기록됨: {symbol} {side} {quantity} @ {entry_price}")

        return trade_id

    def close_trade(self, symbol: str, strategy: str, exit_price: float):
        """거래 종료"""
        # 가장 최근의 열린 거래 찾기
        open_trade = None
        for trade in reversed(self.trade_records):
            if (trade.symbol == symbol and
                trade.strategy == strategy and
                trade.status == 'open'):
                open_trade = trade
                break

        if open_trade:
            open_trade.exit_time = datetime.now()
            open_trade.exit_price = exit_price
            open_trade.duration = open_trade.exit_time - open_trade.entry_time

            # 수익률 계산
            if open_trade.side == 'buy':
                open_trade.return_pct = (exit_price - open_trade.entry_price) / open_trade.entry_price * 100
            else:  # sell (공매도)
                open_trade.return_pct = (open_trade.entry_price - exit_price) / open_trade.entry_price * 100

            open_trade.status = 'closed'

            # 전략별 성과 기록
            if strategy not in self.strategy_performances:
                self.strategy_performances[strategy] = []
            self.strategy_performances[strategy].append(open_trade.return_pct)

            print(f"거래 종료: {symbol} {open_trade.return_pct:.2f}% 수익")

            return open_trade.return_pct
        else:
            print(f"종료할 거래를 찾을 수 없음: {symbol} {strategy}")
            return None

    def calculate_performance_metrics(self, days: int = 30) -> PerformanceMetrics:
        """성과 지표 계산"""
        try:
            # 지정된 기간의 데이터만 사용
            cutoff_date = datetime.now() - timedelta(days=days)
            recent_performance = [p for p in self.performance_history if p.timestamp >= cutoff_date]
            recent_trades = [t for t in self.trade_records if t.entry_time >= cutoff_date and t.status == 'closed']

            if not recent_performance or not recent_trades:
                return self._get_default_metrics()

            # 수익률 계산
            returns = [p.daily_return for p in recent_performance if p.daily_return is not None]
            portfolio_values = [p.portfolio_value for p in recent_performance]

            total_return = (portfolio_values[-1] - portfolio_values[0]) / portfolio_values[0] * 100
            annualized_return = total_return * (365 / days)

            # 변동성 계산
            volatility = np.std(returns) * np.sqrt(252) if returns else 0

            # 샤프 비율 계산 (무위험 이자율 3% 가정)
            risk_free_rate = 3.0
            excess_return = annualized_return - risk_free_rate
            sharpe_ratio = excess_return / volatility if volatility > 0 else 0

            # 소르티노 비율 계산
            negative_returns = [r for r in returns if r < 0]
            downside_deviation = np.std(negative_returns) * np.sqrt(252) if negative_returns else 0.1
            sortino_ratio = excess_return / downside_deviation if downside_deviation > 0 else 0

            # 최대 손실 계산
            drawdowns = [p.drawdown for p in recent_performance]
            max_drawdown = min(drawdowns) if drawdowns else 0

            # 거래 관련 지표
            trade_returns = [t.return_pct for t in recent_trades if t.return_pct is not None]
            win_rate = len([r for r in trade_returns if r > 0]) / len(trade_returns) * 100 if trade_returns else 0

            # 수익 팩터 계산
            winning_trades = [r for r in trade_returns if r > 0]
            losing_trades = [abs(r) for r in trade_returns if r < 0]
            avg_win = np.mean(winning_trades) if winning_trades else 0
            avg_loss = np.mean(losing_trades) if losing_trades else 0.1
            profit_factor = avg_win / avg_loss if avg_loss > 0 else 0

            # 거래 기간 계산
            durations = [t.duration.total_seconds() / 3600 for t in recent_trades if t.duration]  # 시간 단위
            avg_trade_duration = np.mean(durations) if durations else 0

            # 현재 손실폭
            current_drawdown = recent_performance[-1].drawdown if recent_performance else 0

            # 회복 팩터 (총 수익 / 최대 손실)
            recovery_factor = total_return / abs(max_drawdown) if max_drawdown < 0 else 0

            # 칼마 비율 (연간 수익률 / 최대 손실)
            calmar_ratio = annualized_return / abs(max_drawdown) if max_drawdown < 0 else 0

            return PerformanceMetrics(
                total_return=round(total_return, 2),
                annualized_return=round(annualized_return, 2),
                volatility=round(volatility, 2),
                sharpe_ratio=round(sharpe_ratio, 2),
                sortino_ratio=round(sortino_ratio, 2),
                max_drawdown=round(max_drawdown, 2),
                win_rate=round(win_rate, 1),
                profit_factor=round(profit_factor, 2),
                trades_count=len(recent_trades),
                avg_trade_duration=round(avg_trade_duration, 1),
                best_trade=round(max(trade_returns), 2) if trade_returns else 0,
                worst_trade=round(min(trade_returns), 2) if trade_returns else 0,
                current_drawdown=round(current_drawdown, 2),
                recovery_factor=round(recovery_factor, 2),
                calmar_ratio=round(calmar_ratio, 2)
            )

        except Exception as e:
            print(f"성과 지표 계산 오류: {e}")
            return self._get_default_metrics()

    def compare_with_benchmark(self, days: int = 30) -> Dict[str, float]:
        """벤치마크와 비교"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            recent_benchmark = [b for b in self.benchmark_history if b['timestamp'] >= cutoff_date]
            recent_performance = [p for p in self.performance_history if p.timestamp >= cutoff_date]

            if not recent_benchmark or not recent_performance:
                return {'alpha': 0, 'beta': 0, 'correlation': 0}

            # 벤치마크 수익률 계산
            benchmark_returns = []
            for i in range(1, len(recent_benchmark)):
                prev_price = recent_benchmark[i-1]['price']
                curr_price = recent_benchmark[i]['price']
                benchmark_return = (curr_price - prev_price) / prev_price * 100
                benchmark_returns.append(benchmark_return)

            # 포트폴리오 수익률
            portfolio_returns = [p.daily_return for p in recent_performance if p.daily_return is not None]

            # 데이터 길이 맞추기
            min_length = min(len(benchmark_returns), len(portfolio_returns))
            benchmark_returns = benchmark_returns[:min_length]
            portfolio_returns = portfolio_returns[:min_length]

            if min_length < 5:  # 최소 5개 데이터 필요
                return {'alpha': 0, 'beta': 0, 'correlation': 0}

            # 베타 계산
            benchmark_var = np.var(benchmark_returns)
            covariance = np.cov(portfolio_returns, benchmark_returns)[0][1]
            beta = covariance / benchmark_var if benchmark_var > 0 else 0

            # 알파 계산 (CAPM)
            portfolio_avg = np.mean(portfolio_returns)
            benchmark_avg = np.mean(benchmark_returns)
            risk_free_rate = 3.0 / 365  # 일일 무위험 이자율
            alpha = portfolio_avg - (risk_free_rate + beta * (benchmark_avg - risk_free_rate))

            # 상관계수 계산
            correlation = np.corrcoef(portfolio_returns, benchmark_returns)[0][1]

            return {
                'alpha': round(alpha * 365, 2),  # 연환산
                'beta': round(beta, 2),
                'correlation': round(correlation, 2)
            }

        except Exception as e:
            print(f"벤치마크 비교 오류: {e}")
            return {'alpha': 0, 'beta': 0, 'correlation': 0}

    def get_strategy_performance_summary(self) -> Dict[str, Dict]:
        """전략별 성과 요약"""
        summary = {}

        for strategy, returns in self.strategy_performances.items():
            if not returns:
                continue

            strategy_trades = [t for t in self.trade_records if t.strategy == strategy and t.status == 'closed']

            win_rate = len([r for r in returns if r > 0]) / len(returns) * 100
            avg_return = np.mean(returns)
            max_return = max(returns)
            min_return = min(returns)
            volatility = np.std(returns)

            # 샤프 비율 (전략별)
            sharpe = avg_return / volatility if volatility > 0 else 0

            summary[strategy] = {
                'total_trades': len(returns),
                'win_rate': round(win_rate, 1),
                'avg_return': round(avg_return, 2),
                'max_return': round(max_return, 2),
                'min_return': round(min_return, 2),
                'volatility': round(volatility, 2),
                'sharpe_ratio': round(sharpe, 2),
                'total_return': round(sum(returns), 2)
            }

        return summary

    def _calculate_portfolio_value(self) -> float:
        """현재 포트폴리오 가치 계산"""
        try:
            # 실제 구현에서는 현재 보유 포지션의 시가 평가액을 계산해야 함
            # 여기서는 단순화된 버전으로 구현
            open_trades = [t for t in self.trade_records if t.status == 'open']

            if not open_trades:
                return self.current_capital

            # 열린 거래들의 미실현 손익 계산 (실제로는 현재 가격을 가져와야 함)
            unrealized_pnl = 0
            for trade in open_trades:
                # 여기서는 임시로 0으로 설정 (실제로는 현재 가격 - 진입 가격)
                unrealized_pnl += 0

            return self.current_capital + unrealized_pnl

        except Exception:
            return self.current_capital

    def _calculate_daily_return(self, current_value: float) -> float:
        """일일 수익률 계산"""
        try:
            if len(self.performance_history) == 0:
                return 0.0

            yesterday_value = self.performance_history[-1].portfolio_value
            return (current_value - yesterday_value) / yesterday_value * 100

        except Exception:
            return 0.0

    def _calculate_current_drawdown(self, current_value: float) -> float:
        """현재 손실폭 계산"""
        try:
            if not self.performance_history:
                peak_value = self.initial_capital
            else:
                peak_value = max([p.portfolio_value for p in self.performance_history] + [current_value])

            drawdown = (current_value - peak_value) / peak_value * 100
            return min(0, drawdown)  # 음수만 반환

        except Exception:
            return 0.0

    def _calculate_cash_ratio(self) -> float:
        """현금 비율 계산"""
        try:
            open_trades = [t for t in self.trade_records if t.status == 'open']
            total_position_value = sum([t.entry_price * t.quantity for t in open_trades])
            cash_ratio = (1 - total_position_value / self.current_capital) * 100
            return max(0, min(100, cash_ratio))

        except Exception:
            return 100.0

    def _update_benchmark(self):
        """벤치마크 데이터 업데이트"""
        try:
            # 실제 구현에서는 벤치마크 가격을 API에서 가져와야 함
            # 여기서는 임시 구현
            current_time = datetime.now()
            fake_price = 50000  # 임시 가격

            if self.benchmark_start_price is None:
                self.benchmark_start_price = fake_price

            self.benchmark_history.append({
                'timestamp': current_time,
                'price': fake_price
            })

        except Exception as e:
            print(f"벤치마크 업데이트 오류: {e}")

    def _check_alerts(self, performance: RealTimePerformance):
        """알림 확인"""
        try:
            alerts = []

            # 최대 손실 알림
            if performance.drawdown <= self.alert_thresholds['max_drawdown']:
                alerts.append(f"최대 손실 경고: {performance.drawdown:.1f}%")

            # 일일 손실 알림
            if performance.daily_return <= self.alert_thresholds['daily_loss']:
                alerts.append(f"일일 손실 경고: {performance.daily_return:.1f}%")

            # 승률 저조 알림
            if len(self.trade_records) >= 10:
                recent_trades = self.trade_records[-10:]
                closed_trades = [t for t in recent_trades if t.status == 'closed']
                if closed_trades:
                    win_rate = len([t for t in closed_trades if t.return_pct > 0]) / len(closed_trades) * 100
                    if win_rate <= self.alert_thresholds['win_rate_low']:
                        alerts.append(f"승률 저조 경고: {win_rate:.1f}%")

            # 알림 출력
            for alert in alerts:
                print(f"⚠️ {alert}")

        except Exception as e:
            print(f"알림 확인 오류: {e}")

    def _save_performance_data(self):
        """성과 데이터 저장"""
        try:
            # 성과 이력 저장
            performance_data = []
            for p in self.performance_history:
                performance_data.append(asdict(p))

            with open(f"{self.data_path}/performance_history.json", 'w', encoding='utf-8') as f:
                json.dump(performance_data, f, default=str, ensure_ascii=False, indent=2)

            # 거래 기록 저장
            trade_data = []
            for t in self.trade_records:
                trade_data.append(asdict(t))

            with open(f"{self.data_path}/trade_records.json", 'w', encoding='utf-8') as f:
                json.dump(trade_data, f, default=str, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"데이터 저장 오류: {e}")

    def _get_default_metrics(self) -> PerformanceMetrics:
        """기본 메트릭 반환"""
        return PerformanceMetrics(
            total_return=0.0,
            annualized_return=0.0,
            volatility=0.0,
            sharpe_ratio=0.0,
            sortino_ratio=0.0,
            max_drawdown=0.0,
            win_rate=0.0,
            profit_factor=0.0,
            trades_count=0,
            avg_trade_duration=0.0,
            best_trade=0.0,
            worst_trade=0.0,
            current_drawdown=0.0,
            recovery_factor=0.0,
            calmar_ratio=0.0
        )

    def get_performance_dashboard_data(self) -> Dict[str, Any]:
        """대시보드용 성과 데이터 반환"""
        try:
            current_metrics = self.calculate_performance_metrics()
            benchmark_comparison = self.compare_with_benchmark()
            strategy_summary = self.get_strategy_performance_summary()

            # 최근 성과 이력 (차트용)
            recent_performance = list(self.performance_history)[-100:]  # 최근 100개
            chart_data = {
                'timestamps': [p.timestamp.isoformat() for p in recent_performance],
                'portfolio_values': [p.portfolio_value for p in recent_performance],
                'cumulative_returns': [p.cumulative_return for p in recent_performance],
                'drawdowns': [p.drawdown for p in recent_performance]
            }

            return {
                'current_metrics': asdict(current_metrics),
                'benchmark_comparison': benchmark_comparison,
                'strategy_summary': strategy_summary,
                'chart_data': chart_data,
                'last_update': datetime.now().isoformat()
            }

        except Exception as e:
            print(f"대시보드 데이터 생성 오류: {e}")
            return {}

# 전역 인스턴스
_global_tracker = None

def get_performance_tracker() -> PerformanceTracker:
    """전역 성과 추적기 반환"""
    global _global_tracker
    if _global_tracker is None:
        _global_tracker = PerformanceTracker()
    return _global_tracker

# 편의 함수들
def start_performance_tracking():
    """성과 추적 시작"""
    tracker = get_performance_tracker()
    tracker.start_tracking()

def stop_performance_tracking():
    """성과 추적 중지"""
    tracker = get_performance_tracker()
    tracker.stop_tracking()

def record_trade(symbol: str, strategy: str, side: str, entry_price: float, quantity: float) -> str:
    """거래 기록"""
    tracker = get_performance_tracker()
    return tracker.record_trade(symbol, strategy, side, entry_price, quantity)

def close_trade(symbol: str, strategy: str, exit_price: float) -> Optional[float]:
    """거래 종료"""
    tracker = get_performance_tracker()
    return tracker.close_trade(symbol, strategy, exit_price)

def get_current_performance_metrics(days: int = 30) -> PerformanceMetrics:
    """현재 성과 지표 조회"""
    tracker = get_performance_tracker()
    return tracker.calculate_performance_metrics(days)

def get_performance_dashboard_data() -> Dict[str, Any]:
    """대시보드용 성과 데이터 조회"""
    tracker = get_performance_tracker()
    return tracker.get_performance_dashboard_data()