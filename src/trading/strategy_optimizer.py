"""
전략 최적화기 - 백테스팅과 실전투자 연계

백테스팅 결과를 기반으로 실전투자 전략을 최적화하고 자동으로 적용:
- 백테스팅 결과 분석 및 전략 선택
- 실시간 성과 모니터링
- 동적 전략 전환
- 리스크 기반 포지션 조정
"""

import asyncio
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import json
from pathlib import Path

from ..backtesting.enhanced_backtest_engine import get_enhanced_backtest_engine, EnhancedBacktestConfig, BacktestResult
from ..trading.auto_trading_bot import BotManager, BotConfig, TradingMode
from ..trading.risk_manager import RiskManager
from ..utils.logger import get_logger


class OptimizationMode(Enum):
    """최적화 모드"""
    PROFIT_MAX = "profit_max"           # 수익률 최대화
    RISK_MIN = "risk_min"              # 리스크 최소화
    SHARPE_MAX = "sharpe_max"          # 샤프 비율 최대화
    BALANCED = "balanced"               # 균형형


@dataclass
class StrategyPerformance:
    """전략 성능"""
    strategy_name: str
    backtest_score: float
    live_score: float
    consistency_score: float
    total_score: float
    last_update: datetime
    trades_count: int
    win_rate: float
    avg_return: float
    max_drawdown: float
    confidence_level: float


@dataclass
class OptimizationResult:
    """최적화 결과"""
    recommended_strategy: str
    confidence: float
    expected_return: float
    risk_level: str
    position_size: float
    stop_loss: float
    take_profit: float
    optimization_details: Dict[str, Any]
    timestamp: datetime


class StrategyOptimizer:
    """전략 최적화기"""

    def __init__(self):
        self.logger = get_logger("strategy_optimizer")
        self.enhanced_engine = get_enhanced_backtest_engine()
        self.risk_manager = RiskManager()

        # 최적화 설정
        self.optimization_config = {
            'min_trades': 10,               # 최소 거래 횟수
            'min_win_rate': 40,            # 최소 승률 (%)
            'max_drawdown': 15,            # 최대 낙폭 (%)
            'lookback_days': 30,           # 분석 기간
            'confidence_threshold': 70,     # 신뢰도 임계값
            'rebalance_hours': 24          # 재조정 주기
        }

        # 전략 성능 추적
        self.strategy_performance = {}
        self.optimization_history = []

        # 실시간 모니터링
        self.last_optimization = None
        self.active_strategy = None

    async def optimize_strategy_for_symbol(self, symbol: str, data: pd.DataFrame,
                                         mode: OptimizationMode = OptimizationMode.BALANCED) -> OptimizationResult:
        """특정 코인에 대한 전략 최적화"""
        self.logger.info(f"{symbol} 전략 최적화 시작 - 모드: {mode.value}")

        try:
            # 1. 백테스팅 실행
            backtest_results = await self._run_comprehensive_backtest(symbol, data)

            # 2. 전략 성능 평가
            performance_scores = self._evaluate_strategy_performance(backtest_results, mode)

            # 3. 최적 전략 선택
            best_strategy = self._select_best_strategy(performance_scores, mode)

            # 4. 리스크 조정 포지션 사이징
            position_sizing = self._calculate_optimal_position_size(
                symbol, best_strategy, backtest_results[best_strategy['name']]
            )

            # 5. 최적화 결과 생성
            optimization_result = OptimizationResult(
                recommended_strategy=best_strategy['name'],
                confidence=best_strategy['confidence'],
                expected_return=best_strategy['expected_return'],
                risk_level=best_strategy['risk_level'],
                position_size=position_sizing['position_size'],
                stop_loss=position_sizing['stop_loss'],
                take_profit=position_sizing['take_profit'],
                optimization_details={
                    'backtest_results': {k: asdict(v) for k, v in backtest_results.items()},
                    'performance_scores': performance_scores,
                    'optimization_mode': mode.value,
                    'data_period': len(data),
                    'market_conditions': self._analyze_market_conditions(data)
                },
                timestamp=datetime.now()
            )

            # 6. 결과 저장
            self._save_optimization_result(symbol, optimization_result)

            self.logger.info(f"{symbol} 최적화 완료 - 추천 전략: {best_strategy['name']}")
            return optimization_result

        except Exception as e:
            self.logger.error(f"{symbol} 전략 최적화 오류: {e}")
            raise

    async def _run_comprehensive_backtest(self, symbol: str, data: pd.DataFrame) -> Dict[str, BacktestResult]:
        """종합적인 백테스팅 실행"""
        configs = self.enhanced_engine.create_strategy_configs(symbol, data)

        # 병렬 백테스팅 실행
        results = await self.enhanced_engine.run_multiple_backtests(configs, data)

        # 결과 필터링 (유효하지 않은 결과 제외)
        valid_results = {}
        for strategy_name, result in results.items():
            if (result.total_trades >= self.optimization_config['min_trades'] and
                result.win_rate >= self.optimization_config['min_win_rate'] and
                abs(result.max_drawdown) <= self.optimization_config['max_drawdown']):
                valid_results[strategy_name] = result

        if not valid_results:
            self.logger.warning(f"{symbol}: 유효한 백테스팅 결과가 없음")
            # 기본 전략이라도 포함
            valid_results = dict(list(results.items())[:3])

        return valid_results

    def _evaluate_strategy_performance(self, backtest_results: Dict[str, BacktestResult],
                                     mode: OptimizationMode) -> Dict[str, float]:
        """전략 성능 평가"""
        performance_scores = {}

        for strategy_name, result in backtest_results.items():
            # 기본 성능 지표
            return_score = min(result.total_return / 20, 1.0)  # 20% 수익률을 최대로 정규화
            sharpe_score = min(max(result.sharpe_ratio / 2, 0), 1.0)  # 샤프 비율 2를 최대로
            win_rate_score = result.win_rate / 100
            drawdown_score = max(1 - abs(result.max_drawdown) / 20, 0)  # 20% 낙폭을 최대로

            # 모드별 가중치 적용
            if mode == OptimizationMode.PROFIT_MAX:
                score = (return_score * 0.6 + sharpe_score * 0.2 +
                        win_rate_score * 0.1 + drawdown_score * 0.1)
            elif mode == OptimizationMode.RISK_MIN:
                score = (drawdown_score * 0.5 + sharpe_score * 0.3 +
                        return_score * 0.1 + win_rate_score * 0.1)
            elif mode == OptimizationMode.SHARPE_MAX:
                score = (sharpe_score * 0.5 + return_score * 0.3 +
                        drawdown_score * 0.1 + win_rate_score * 0.1)
            else:  # BALANCED
                score = (return_score * 0.3 + sharpe_score * 0.3 +
                        win_rate_score * 0.2 + drawdown_score * 0.2)

            # 거래 횟수 보정 (너무 적으면 패널티)
            if result.total_trades < 20:
                score *= (result.total_trades / 20)

            # 캐시 히트 보너스 (성능 최적화)
            if result.cache_hit:
                score *= 1.05

            performance_scores[strategy_name] = score

        return performance_scores

    def _select_best_strategy(self, performance_scores: Dict[str, float],
                            mode: OptimizationMode) -> Dict[str, Any]:
        """최적 전략 선택"""
        if not performance_scores:
            raise ValueError("성능 점수가 없습니다")

        # 점수 순으로 정렬
        sorted_strategies = sorted(performance_scores.items(), key=lambda x: x[1], reverse=True)
        best_strategy_name, best_score = sorted_strategies[0]

        # 신뢰도 계산
        confidence = min(best_score * 100, 95)  # 최대 95%

        # 예상 수익률 계산 (보수적)
        expected_return = best_score * 15  # 최대 15% 예상

        # 리스크 레벨 결정
        if best_score >= 0.8:
            risk_level = "낮음"
        elif best_score >= 0.6:
            risk_level = "보통"
        else:
            risk_level = "높음"

        return {
            'name': best_strategy_name,
            'score': best_score,
            'confidence': confidence,
            'expected_return': expected_return,
            'risk_level': risk_level,
            'alternatives': sorted_strategies[1:3]  # 차순위 전략들
        }

    def _calculate_optimal_position_size(self, symbol: str, strategy_info: Dict[str, Any],
                                       backtest_result: BacktestResult) -> Dict[str, float]:
        """최적 포지션 사이징 계산"""
        # 기본 포지션 크기 (Kelly Criterion 기반)
        win_rate = backtest_result.win_rate / 100
        avg_return = backtest_result.avg_trade_return

        if avg_return > 0:
            kelly_fraction = (win_rate * (1 + avg_return) - 1) / avg_return
            kelly_fraction = max(0, min(kelly_fraction, 0.25))  # 최대 25%로 제한
        else:
            kelly_fraction = 0.05  # 기본 5%

        # 리스크 조정
        risk_multiplier = {
            "낮음": 1.2,
            "보통": 1.0,
            "높음": 0.7
        }.get(strategy_info['risk_level'], 1.0)

        position_size = kelly_fraction * risk_multiplier * 100  # 백분율 변환

        # 손절/익절 계산
        max_drawdown = abs(backtest_result.max_drawdown)
        stop_loss = min(max_drawdown * 0.8, 5.0)  # 최대 5%
        take_profit = max(strategy_info['expected_return'] * 0.6, stop_loss * 2)  # 최소 손절의 2배

        return {
            'position_size': round(position_size, 1),
            'stop_loss': round(stop_loss, 1),
            'take_profit': round(take_profit, 1),
            'kelly_fraction': round(kelly_fraction, 3)
        }

    def _analyze_market_conditions(self, data: pd.DataFrame) -> Dict[str, Any]:
        """시장 상황 분석"""
        if data.empty:
            return {}

        recent_data = data.tail(24)  # 최근 24시간
        price_change = (recent_data['close'].iloc[-1] - recent_data['close'].iloc[0]) / recent_data['close'].iloc[0] * 100
        volatility = recent_data['close'].pct_change().std() * 100

        return {
            'price_change_24h': round(price_change, 2),
            'volatility': round(volatility, 2),
            'trend': "상승" if price_change > 1 else "하락" if price_change < -1 else "횡보",
            'market_phase': "고변동성" if volatility > 5 else "저변동성"
        }

    async def apply_optimization_to_bot(self, symbol: str, optimization_result: OptimizationResult,
                                      bot_manager: BotManager) -> bool:
        """최적화 결과를 봇에 적용"""
        try:
            self.logger.info(f"{symbol} 최적화 결과를 봇에 적용")

            # 봇 설정 생성
            bot_config = BotConfig(
                name=f"최적화봇_{symbol}",
                initial_capital=1000000,
                mode=TradingMode.SIMULATION,  # 처음에는 시뮬레이션으로
                max_positions=3,
                position_size_pct=optimization_result.position_size,
                stop_loss_pct=optimization_result.stop_loss,
                take_profit_pct=optimization_result.take_profit,
                target_symbols=[symbol],
                strategy=optimization_result.recommended_strategy
            )

            # 봇 생성 또는 업데이트
            existing_bot = bot_manager.get_bot(bot_config.name)
            if existing_bot:
                # 기존 봇 설정 업데이트
                success = bot_manager.update_bot_config(bot_config.name, bot_config)
            else:
                # 새 봇 생성
                success = bot_manager.create_bot(bot_config)

            if success:
                self.logger.info(f"{symbol} 최적화 봇 설정 완료")
                return True
            else:
                self.logger.error(f"{symbol} 봇 설정 실패")
                return False

        except Exception as e:
            self.logger.error(f"봇 적용 오류: {e}")
            return False

    def _save_optimization_result(self, symbol: str, result: OptimizationResult):
        """최적화 결과 저장"""
        try:
            # 결과 히스토리에 추가
            self.optimization_history.append({
                'symbol': symbol,
                'result': asdict(result),
                'timestamp': datetime.now()
            })

            # 최근 100개만 유지
            if len(self.optimization_history) > 100:
                self.optimization_history = self.optimization_history[-100:]

            # 활성 전략 업데이트
            self.active_strategy = {
                'symbol': symbol,
                'strategy': result.recommended_strategy,
                'timestamp': result.timestamp
            }

        except Exception as e:
            self.logger.error(f"최적화 결과 저장 오류: {e}")

    def get_current_recommendations(self) -> List[Dict[str, Any]]:
        """현재 추천 사항 조회"""
        recent_results = []

        for entry in self.optimization_history[-10:]:  # 최근 10개
            result = entry['result']
            recent_results.append({
                'symbol': entry['symbol'],
                'strategy': result['recommended_strategy'],
                'confidence': result['confidence'],
                'expected_return': result['expected_return'],
                'risk_level': result['risk_level'],
                'timestamp': result['timestamp'],
                'position_size': result['position_size']
            })

        return recent_results

    def should_reoptimize(self, symbol: str) -> bool:
        """재최적화 필요 여부 판단"""
        if not self.active_strategy or self.active_strategy['symbol'] != symbol:
            return True

        # 시간 기반 재최적화
        hours_passed = (datetime.now() - self.active_strategy['timestamp']).total_seconds() / 3600
        if hours_passed >= self.optimization_config['rebalance_hours']:
            return True

        return False

    async def continuous_optimization(self, symbols: List[str], bot_manager: BotManager):
        """지속적인 최적화 모니터링"""
        self.logger.info("지속적 최적화 모니터링 시작")

        while True:
            try:
                for symbol in symbols:
                    if self.should_reoptimize(symbol):
                        self.logger.info(f"{symbol} 재최적화 실행")

                        # 데이터 조회 및 최적화
                        from ..api.bithumb_client import get_historical_data
                        data = get_historical_data(symbol, "1h", 500)

                        if data is not None and not data.empty:
                            optimization_result = await self.optimize_strategy_for_symbol(
                                symbol, data, OptimizationMode.BALANCED
                            )

                            # 봇에 적용
                            await self.apply_optimization_to_bot(symbol, optimization_result, bot_manager)

                # 1시간마다 체크
                await asyncio.sleep(3600)

            except Exception as e:
                self.logger.error(f"지속적 최적화 오류: {e}")
                await asyncio.sleep(600)  # 오류 시 10분 후 재시도


# 싱글톤 인스턴스
_strategy_optimizer = None

def get_strategy_optimizer() -> StrategyOptimizer:
    """전략 최적화기 싱글톤 인스턴스 반환"""
    global _strategy_optimizer
    if _strategy_optimizer is None:
        _strategy_optimizer = StrategyOptimizer()
    return _strategy_optimizer