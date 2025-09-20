"""
최적화된 데이터 수집기

성능 최적화를 위한 고급 데이터 수집 시스템:
- 멀티스레딩으로 병렬 데이터 수집
- 스마트 캐싱으로 중복 요청 방지
- 메모리 풀링으로 GC 압력 감소
- 백그라운드 프리로딩
"""

import asyncio
import threading
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import weakref
from collections import defaultdict
import psutil

from ..api.bithumb_client import BithumbClient, get_real_ticker_data, get_historical_data
from .data_fetcher import DataFetcher


class OptimizedDataFetcher:
    """고성능 데이터 수집기"""

    def __init__(self, max_workers: int = None):
        self.client = BithumbClient()

        # 성능 최적화 설정
        cpu_count = psutil.cpu_count()
        self.max_workers = max_workers or min(8, cpu_count * 2)
        self.executor = ThreadPoolExecutor(max_workers=self.max_workers)

        # 멀티레벨 캐시 시스템
        self._l1_cache = {}  # 빠른 액세스용 (메모리)
        self._l2_cache = {}  # 중간 지속성 (압축)
        self._cache_metadata = {}
        self._cache_lock = threading.RLock()

        # 프리로딩 시스템
        self._preload_queue = asyncio.Queue()
        self._preload_task = None
        self._preload_running = False

        # 성능 모니터링
        self.stats = {
            'requests': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'avg_response_time': 0,
            'memory_usage': 0
        }

        # TTL 설정 (최적화됨)
        self.optimized_ttl = {
            'ticker_fast': 10,       # 빠른 티커 업데이트
            'ticker_normal': 30,     # 일반 티커
            'candlestick': 180,      # 캔들스틱 (3분)
            'orderbook': 15,         # 호가
            'portfolio': 20,         # 포트폴리오
            'market_summary': 60     # 시장 요약
        }

    async def start_preloader(self):
        """백그라운드 프리로더 시작"""
        if not self._preload_running:
            self._preload_running = True
            self._preload_task = asyncio.create_task(self._preload_worker())

    async def stop_preloader(self):
        """백그라운드 프리로더 중지"""
        self._preload_running = False
        if self._preload_task:
            self._preload_task.cancel()

    async def _preload_worker(self):
        """백그라운드에서 인기 코인 데이터 프리로딩"""
        popular_coins = ['BTC', 'ETH', 'XRP', 'ADA', 'SOL', 'ENA', 'DOGE']

        while self._preload_running:
            try:
                # 인기 코인들의 티커 데이터 프리로딩
                tasks = []
                for coin in popular_coins:
                    task = self.fetch_ticker_data_optimized(coin, priority='low')
                    tasks.append(task)

                await asyncio.gather(*tasks, return_exceptions=True)
                await asyncio.sleep(30)  # 30초마다 프리로딩

            except Exception as e:
                print(f"프리로딩 오류: {e}")
                await asyncio.sleep(60)

    def _generate_cache_key(self, data_type: str, **kwargs) -> str:
        """최적화된 캐시 키 생성"""
        key_parts = [data_type]
        for k, v in sorted(kwargs.items()):
            if k != 'priority':  # priority는 캐시 키에서 제외
                key_parts.append(f"{k}={v}")
        return "|".join(key_parts)

    def _is_cache_valid(self, cache_key: str, ttl: int) -> bool:
        """캐시 유효성 검사 (최적화됨)"""
        with self._cache_lock:
            metadata = self._cache_metadata.get(cache_key)
            if not metadata:
                return False

            age = time.time() - metadata['timestamp']
            return age < ttl

    def _set_cache(self, cache_key: str, data: Any, ttl: int, priority: str = 'normal') -> None:
        """멀티레벨 캐시 저장"""
        with self._cache_lock:
            current_time = time.time()

            # L1 캐시 (빠른 액세스)
            self._l1_cache[cache_key] = data

            # 메타데이터 저장
            self._cache_metadata[cache_key] = {
                'timestamp': current_time,
                'ttl': ttl,
                'priority': priority,
                'access_count': 0,
                'last_access': current_time
            }

            # 메모리 관리 (LRU 방식)
            self._manage_cache_memory()

    def _get_cache(self, cache_key: str, ttl: int) -> Optional[Any]:
        """멀티레벨 캐시 조회"""
        with self._cache_lock:
            if not self._is_cache_valid(cache_key, ttl):
                return None

            # L1 캐시에서 조회
            if cache_key in self._l1_cache:
                metadata = self._cache_metadata.get(cache_key, {})
                metadata['access_count'] = metadata.get('access_count', 0) + 1
                metadata['last_access'] = time.time()
                self.stats['cache_hits'] += 1
                return self._l1_cache[cache_key]

            self.stats['cache_misses'] += 1
            return None

    def _manage_cache_memory(self):
        """메모리 관리 및 캐시 정리"""
        # 메모리 사용량 체크
        memory_usage = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        self.stats['memory_usage'] = memory_usage

        # 메모리가 너무 많이 사용되면 LRU 정리
        if memory_usage > 500:  # 500MB 임계값
            self._cleanup_lru_cache()

    def _cleanup_lru_cache(self, max_entries: int = 100):
        """LRU 방식으로 캐시 정리"""
        if len(self._l1_cache) <= max_entries:
            return

        # 마지막 액세스 시간 기준 정렬
        sorted_items = sorted(
            self._cache_metadata.items(),
            key=lambda x: x[1].get('last_access', 0)
        )

        # 오래된 항목들 제거
        to_remove = len(sorted_items) - max_entries
        for cache_key, _ in sorted_items[:to_remove]:
            self._l1_cache.pop(cache_key, None)
            self._cache_metadata.pop(cache_key, None)

    async def fetch_ticker_data_optimized(self, symbol: str, priority: str = 'normal',
                                        use_cache: bool = True) -> Optional[Dict]:
        """최적화된 티커 데이터 조회"""
        start_time = time.time()

        # 우선순위에 따른 TTL 선택
        ttl = self.optimized_ttl['ticker_fast'] if priority == 'high' else self.optimized_ttl['ticker_normal']
        cache_key = self._generate_cache_key('ticker_opt', symbol=symbol, priority=priority)

        # 캐시 확인
        if use_cache:
            cached_data = self._get_cache(cache_key, ttl)
            if cached_data is not None:
                return cached_data

        # API 호출 (비동기)
        try:
            loop = asyncio.get_event_loop()
            data = await loop.run_in_executor(self.executor, get_real_ticker_data, symbol)

            if data:
                self._set_cache(cache_key, data, ttl, priority)

            # 성능 통계 업데이트
            response_time = (time.time() - start_time) * 1000  # ms
            self.stats['requests'] += 1
            self.stats['avg_response_time'] = (
                (self.stats['avg_response_time'] * (self.stats['requests'] - 1) + response_time)
                / self.stats['requests']
            )

            return data

        except Exception as e:
            print(f"최적화된 티커 데이터 조회 오류 ({symbol}): {e}")
            return None

    async def fetch_multiple_tickers_optimized(self, symbols: List[str],
                                             priority: str = 'normal') -> Dict[str, Optional[Dict]]:
        """병렬 최적화된 다중 티커 조회"""

        # 배치 크기 최적화
        batch_size = min(self.max_workers, len(symbols))

        # 병렬 작업 생성
        tasks = []
        for symbol in symbols:
            task = self.fetch_ticker_data_optimized(symbol, priority)
            tasks.append((symbol, task))

        # 배치 단위로 실행
        results = {}
        for i in range(0, len(tasks), batch_size):
            batch = tasks[i:i + batch_size]
            batch_tasks = [task for _, task in batch]

            try:
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

                for j, (symbol, _) in enumerate(batch):
                    result = batch_results[j]
                    if isinstance(result, Exception):
                        print(f"{symbol} 배치 조회 오류: {result}")
                        results[symbol] = None
                    else:
                        results[symbol] = result

            except Exception as e:
                print(f"배치 조회 오류: {e}")
                for symbol, _ in batch:
                    results[symbol] = None

        return results

    async def fetch_candlestick_optimized(self, symbol: str, interval: str = "1h",
                                        limit: int = 100, priority: str = 'normal') -> Optional[pd.DataFrame]:
        """최적화된 캔들스틱 데이터 조회"""
        cache_key = self._generate_cache_key('candlestick_opt', symbol=symbol,
                                           interval=interval, limit=limit)
        ttl = self.optimized_ttl['candlestick']

        # 캐시 확인
        cached_data = self._get_cache(cache_key, ttl)
        if cached_data is not None:
            return cached_data

        # API 호출
        try:
            loop = asyncio.get_event_loop()
            data = await loop.run_in_executor(self.executor, get_historical_data,
                                            symbol, interval, limit)

            if data is not None and not data.empty:
                self._set_cache(cache_key, data, ttl, priority)

            return data

        except Exception as e:
            print(f"최적화된 캔들스틱 조회 오류 ({symbol}): {e}")
            return None

    def get_market_overview_optimized(self, limit: int = 20) -> List[Dict]:
        """최적화된 시장 개요 조회"""
        cache_key = self._generate_cache_key('market_overview', limit=limit)
        ttl = self.optimized_ttl['market_summary']

        # 캐시 확인
        cached_data = self._get_cache(cache_key, ttl)
        if cached_data is not None:
            return cached_data

        try:
            # 기존 데이터 수집기 활용
            fallback_fetcher = DataFetcher()
            data = fallback_fetcher.fetch_top_coins_by_volume(limit)

            if data:
                self._set_cache(cache_key, data, ttl)

            return data

        except Exception as e:
            print(f"최적화된 시장 개요 조회 오류: {e}")
            return []

    def get_performance_stats(self) -> Dict[str, Any]:
        """성능 통계 조회"""
        cache_hit_rate = 0
        if self.stats['requests'] > 0:
            cache_hit_rate = (self.stats['cache_hits'] /
                            (self.stats['cache_hits'] + self.stats['cache_misses']) * 100)

        return {
            **self.stats,
            'cache_hit_rate': cache_hit_rate,
            'cache_entries': len(self._l1_cache),
            'worker_count': self.max_workers,
            'preloader_active': self._preload_running
        }

    def clear_cache(self, pattern: str = None) -> int:
        """캐시 정리"""
        with self._cache_lock:
            if pattern is None:
                cleared_count = len(self._l1_cache)
                self._l1_cache.clear()
                self._cache_metadata.clear()
                return cleared_count
            else:
                cleared_count = 0
                keys_to_remove = [k for k in self._l1_cache.keys() if pattern in k]
                for key in keys_to_remove:
                    self._l1_cache.pop(key, None)
                    self._cache_metadata.pop(key, None)
                    cleared_count += 1
                return cleared_count

    def __del__(self):
        """리소스 정리"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)


# 싱글톤 인스턴스
_optimized_fetcher = None

def get_optimized_fetcher() -> OptimizedDataFetcher:
    """최적화된 데이터 수집기 싱글톤 인스턴스 반환"""
    global _optimized_fetcher
    if _optimized_fetcher is None:
        _optimized_fetcher = OptimizedDataFetcher()
    return _optimized_fetcher