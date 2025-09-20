"""
향상된 백테스팅 엔진

기존 백테스팅 시스템의 성능 문제를 해결하는 고급 백테스트 엔진:
- 멀티스레딩 기반 병렬 처리
- 지능형 캐싱으로 초기화 지연 최소화
- 메모리 최적화된 데이터 구조
- 점진적 결과 로딩
"""

import asyncio
import threading
import time
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
import pickle
import hashlib
import weakref
from pathlib import Path

from ..indicators.technical_analysis import TechnicalAnalysis
from ..strategies.trading_strategies import TradingStrategies
from .backtest_engine import BacktestEngine


@dataclass
class EnhancedBacktestConfig:
    """향상된 백테스트 설정"""
    symbol: str
    strategy: str
    initial_capital: float = 1000000
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    interval: str = "1h"
    commission_rate: float = 0.0005
    slippage_rate: float = 0.001
    max_position_size: float = 1.0
    enable_caching: bool = True
    parallel_processing: bool = True


@dataclass
class BacktestResult:
    """백테스트 결과"""
    config: EnhancedBacktestConfig
    total_return: float
    annual_return: float
    max_drawdown: float
    sharpe_ratio: float
    win_rate: float
    total_trades: int
    avg_trade_return: float
    volatility: float
    execution_time: float
    cache_hit: bool = False


class EnhancedBacktestEngine:
    """향상된 백테스트 엔진"""

    def __init__(self, cache_dir: str = "cache/backtest"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # 성능 최적화 설정
        self.max_workers = min(8, (os.cpu_count() or 1) * 2)
        self.executor = ThreadPoolExecutor(max_workers=self.max_workers)

        # 캐시 시스템
        self._result_cache = {}
        self._data_cache = {}
        self._cache_lock = threading.RLock()

        # 백테스트 엔진 풀
        self._engine_pool = weakref.WeakSet()
        self._create_engine_pool()

        # 성능 통계
        self.stats = {
            'total_backtests': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'avg_execution_time': 0,
            'parallel_speedup': 0
        }

    def _create_engine_pool(self):
        """백테스트 엔진 풀 생성"""
        for _ in range(self.max_workers):
            engine = BacktestEngine()
            self._engine_pool.add(engine)

    def _get_cache_key(self, config: EnhancedBacktestConfig, data_hash: str) -> str:
        """캐시 키 생성"""
        config_str = f"{config.symbol}_{config.strategy}_{config.initial_capital}"
        config_str += f"_{config.interval}_{config.commission_rate}_{config.slippage_rate}"
        if config.start_date:
            config_str += f"_{config.start_date.strftime('%Y%m%d')}"
        if config.end_date:
            config_str += f"_{config.end_date.strftime('%Y%m%d')}"

        cache_input = f"{config_str}_{data_hash}"
        return hashlib.md5(cache_input.encode()).hexdigest()

    def _calculate_data_hash(self, data: pd.DataFrame) -> str:
        """데이터 해시 계산"""
        if data.empty:
            return "empty"

        # 데이터의 첫 10행과 마지막 10행, 그리고 크기를 이용해 해시 생성
        sample_data = pd.concat([data.head(10), data.tail(10)]) if len(data) > 20 else data
        data_str = f"{len(data)}_{sample_data.to_string()}"
        return hashlib.md5(data_str.encode()).hexdigest()[:16]

    def _save_cache(self, cache_key: str, result: BacktestResult):
        """캐시 저장"""
        try:
            cache_file = self.cache_dir / f"{cache_key}.pkl"
            with open(cache_file, 'wb') as f:
                pickle.dump(result, f)
        except Exception as e:
            print(f"캐시 저장 오류: {e}")

    def _load_cache(self, cache_key: str) -> Optional[BacktestResult]:
        """캐시 로드"""
        try:
            cache_file = self.cache_dir / f"{cache_key}.pkl"
            if cache_file.exists():
                # 캐시 파일이 24시간 이내인지 확인
                if time.time() - cache_file.stat().st_mtime < 86400:  # 24시간
                    with open(cache_file, 'rb') as f:
                        result = pickle.load(f)
                        result.cache_hit = True
                        return result
        except Exception as e:
            print(f"캐시 로드 오류: {e}")
        return None

    async def run_backtest_async(self, config: EnhancedBacktestConfig,
                                data: pd.DataFrame) -> BacktestResult:
        """비동기 백테스트 실행"""
        start_time = time.time()

        # 데이터 검증
        if data.empty:
            raise ValueError("백테스트 데이터가 비어있습니다")

        # 캐시 확인
        data_hash = self._calculate_data_hash(data)
        cache_key = self._get_cache_key(config, data_hash)

        if config.enable_caching:
            cached_result = self._load_cache(cache_key)
            if cached_result:
                self.stats['cache_hits'] += 1
                return cached_result

        self.stats['cache_misses'] += 1

        # 백테스트 실행
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self.executor,
            self._run_backtest_sync,
            config, data
        )

        # 실행 시간 기록
        execution_time = time.time() - start_time
        result.execution_time = execution_time

        # 캐시 저장
        if config.enable_caching:
            self._save_cache(cache_key, result)

        # 통계 업데이트
        self.stats['total_backtests'] += 1
        self.stats['avg_execution_time'] = (
            (self.stats['avg_execution_time'] * (self.stats['total_backtests'] - 1) + execution_time)
            / self.stats['total_backtests']
        )

        return result

    def _run_backtest_sync(self, config: EnhancedBacktestConfig, data: pd.DataFrame) -> BacktestResult:
        """동기 백테스트 실행"""
        try:
            # 기존 백테스트 엔진 사용
            engine = BacktestEngine()

            # 올바른 메서드명으로 백테스트 실행
            # 최신 BacktestEngine 사용
            engine.initial_capital = config.initial_capital
            engine.commission = config.commission_rate

            # 통합된 메서드 사용
            result = engine.run_strategy_backtest(data, config.strategy, days=30)

            # 결과를 EnhancedBacktestResult로 변환
            # 백테스트 엔진의 실제 키들과 매핑
            return_pct = result.get('return_pct', 0)

            return BacktestResult(
                config=config,
                total_return=return_pct,  # return_pct를 total_return으로 매핑
                annual_return=return_pct * (365 / 30) if return_pct else 0,  # 연환산 계산
                max_drawdown=result.get('max_drawdown', 0),
                sharpe_ratio=result.get('sharpe_ratio', 0),
                win_rate=result.get('win_rate', 0),
                total_trades=result.get('trades', 0),  # trades 키 사용
                avg_trade_return=return_pct / max(result.get('trades', 1), 1) if return_pct else 0,
                volatility=result.get('volatility', 0),
                execution_time=0  # 나중에 설정됨
            )

        except Exception as e:
            print(f"백테스트 실행 오류: {e}")
            # 기본 실패 결과 반환
            return BacktestResult(
                config=config,
                total_return=0,
                annual_return=0,
                max_drawdown=0,
                sharpe_ratio=0,
                win_rate=0,
                total_trades=0,
                avg_trade_return=0,
                volatility=0,
                execution_time=0
            )

    async def run_multiple_backtests(self, configs: List[EnhancedBacktestConfig],
                                   data: pd.DataFrame) -> Dict[str, BacktestResult]:
        """여러 백테스트 병렬 실행"""
        start_time = time.time()

        # 병렬 실행
        tasks = []
        for config in configs:
            task = self.run_backtest_async(config, data)
            tasks.append((config.strategy, task))

        results = {}
        completed_tasks = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)

        for i, (strategy, _) in enumerate(tasks):
            result = completed_tasks[i]
            if isinstance(result, Exception):
                print(f"{strategy} 백테스트 오류: {result}")
                results[strategy] = BacktestResult(
                    config=configs[i],
                    total_return=0, annual_return=0, max_drawdown=0,
                    sharpe_ratio=0, win_rate=0, total_trades=0,
                    avg_trade_return=0, volatility=0, execution_time=0
                )
            else:
                results[strategy] = result

        # 병렬 처리 성능 향상 계산
        total_time = time.time() - start_time
        sequential_time = sum(r.execution_time for r in results.values())
        if sequential_time > 0:
            self.stats['parallel_speedup'] = sequential_time / total_time

        return results

    def create_strategy_configs(self, symbol: str, data: pd.DataFrame) -> List[EnhancedBacktestConfig]:
        """전략별 백테스트 설정 생성"""
        strategies = [
            "Buy & Hold",
            "RSI 전략",
            "MACD 전략",
            "Bollinger Bands 전략",
            "복합 전략",
            "변동성 돌파 전략"
        ]

        configs = []
        for strategy in strategies:
            config = EnhancedBacktestConfig(
                symbol=symbol,
                strategy=strategy,
                initial_capital=1000000,
                interval="1h",
                enable_caching=True,
                parallel_processing=True
            )
            configs.append(config)

        return configs

    def get_performance_stats(self) -> Dict[str, Any]:
        """성능 통계 조회"""
        cache_hit_rate = 0
        if self.stats['total_backtests'] > 0:
            cache_hit_rate = (self.stats['cache_hits'] /
                            (self.stats['cache_hits'] + self.stats['cache_misses']) * 100)

        return {
            **self.stats,
            'cache_hit_rate': cache_hit_rate,
            'active_workers': self.max_workers,
            'cache_size': len(list(self.cache_dir.glob('*.pkl')))
        }

    def clear_cache(self, older_than_hours: int = 24):
        """오래된 캐시 정리"""
        cleared_count = 0
        cutoff_time = time.time() - (older_than_hours * 3600)

        for cache_file in self.cache_dir.glob('*.pkl'):
            try:
                if cache_file.stat().st_mtime < cutoff_time:
                    cache_file.unlink()
                    cleared_count += 1
            except Exception as e:
                print(f"캐시 파일 삭제 오류 ({cache_file}): {e}")

        return cleared_count

    def __del__(self):
        """리소스 정리"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)


# 싱글톤 인스턴스
_enhanced_engine = None

def get_enhanced_backtest_engine() -> EnhancedBacktestEngine:
    """향상된 백테스트 엔진 싱글톤 인스턴스 반환"""
    global _enhanced_engine
    if _enhanced_engine is None:
        _enhanced_engine = EnhancedBacktestEngine()
    return _enhanced_engine