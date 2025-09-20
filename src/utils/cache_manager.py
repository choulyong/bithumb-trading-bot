"""
캐시 관리자

백테스트 성능 최적화를 위한 지능형 캐싱 시스템
- 과거 데이터 캐싱
- 지표 계산 결과 캐싱
- 백테스트 결과 캐싱
- 메모리 사용량 최적화
"""

import pandas as pd
import numpy as np
import pickle
import hashlib
import time
import os
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple, List
from pathlib import Path
import threading
import json

class CacheManager:
    """지능형 캐시 관리자"""

    def __init__(self, cache_dir: str = None, max_memory_mb: int = 500):
        """
        캐시 관리자 초기화

        Args:
            cache_dir: 캐시 저장 디렉토리
            max_memory_mb: 최대 메모리 사용량 (MB)
        """
        self.cache_dir = Path(cache_dir) if cache_dir else Path("cache")
        self.cache_dir.mkdir(exist_ok=True)

        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.memory_cache = {}
        self.cache_metadata = {}
        self.access_times = {}
        self.cache_sizes = {}

        self._lock = threading.Lock()

        # 캐시 만료 시간 설정 (초)
        self.expiry_times = {
            'historical_data': 300,    # 5분
            'indicators': 600,         # 10분
            'backtest_results': 1800,  # 30분
            'market_data': 60          # 1분
        }

        # 캐시 통계
        self.stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0
        }

        # 캐시 메타데이터 로드
        self._load_metadata()

    def _generate_key(self, prefix: str, **kwargs) -> str:
        """캐시 키 생성"""
        key_data = f"{prefix}_{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(key_data.encode()).hexdigest()

    def _load_metadata(self):
        """캐시 메타데이터 로드"""
        metadata_file = self.cache_dir / "metadata.json"
        if metadata_file.exists():
            try:
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.cache_metadata = data.get('metadata', {})
                    self.stats = data.get('stats', self.stats)
            except Exception as e:
                print(f"메타데이터 로드 오류: {e}")

    def _save_metadata(self):
        """캐시 메타데이터 저장"""
        metadata_file = self.cache_dir / "metadata.json"
        try:
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'metadata': self.cache_metadata,
                    'stats': self.stats
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"메타데이터 저장 오류: {e}")

    def _is_expired(self, cache_type: str, timestamp: float) -> bool:
        """캐시 만료 확인"""
        expiry_time = self.expiry_times.get(cache_type, 300)
        return time.time() - timestamp > expiry_time

    def _get_memory_usage(self) -> int:
        """현재 메모리 사용량 계산"""
        return sum(self.cache_sizes.values())

    def _evict_lru(self):
        """LRU 기반 캐시 제거"""
        if not self.access_times:
            return

        # 가장 오래된 항목 찾기
        oldest_key = min(self.access_times.keys(), key=lambda k: self.access_times[k])

        # 메모리와 디스크에서 제거
        self._remove_from_cache(oldest_key)
        self.stats['evictions'] += 1

    def _remove_from_cache(self, key: str):
        """캐시에서 항목 제거"""
        # 메모리에서 제거
        if key in self.memory_cache:
            del self.memory_cache[key]

        if key in self.cache_sizes:
            del self.cache_sizes[key]

        if key in self.access_times:
            del self.access_times[key]

        if key in self.cache_metadata:
            del self.cache_metadata[key]

        # 디스크에서 제거
        cache_file = self.cache_dir / f"{key}.pkl"
        if cache_file.exists():
            try:
                os.remove(cache_file)
            except Exception as e:
                print(f"캐시 파일 삭제 오류: {e}")

    def _ensure_memory_limit(self):
        """메모리 사용량 제한 확인"""
        while self._get_memory_usage() > self.max_memory_bytes and self.memory_cache:
            self._evict_lru()

    def get(self, cache_type: str, **kwargs) -> Optional[Any]:
        """캐시에서 데이터 조회"""
        with self._lock:
            key = self._generate_key(cache_type, **kwargs)

            # 메모리 캐시 확인
            if key in self.memory_cache:
                metadata = self.cache_metadata.get(key, {})
                if not self._is_expired(cache_type, metadata.get('timestamp', 0)):
                    self.access_times[key] = time.time()
                    self.stats['hits'] += 1
                    return self.memory_cache[key]
                else:
                    # 만료된 캐시 제거
                    self._remove_from_cache(key)

            # 디스크 캐시 확인
            cache_file = self.cache_dir / f"{key}.pkl"
            if cache_file.exists():
                metadata = self.cache_metadata.get(key, {})
                if not self._is_expired(cache_type, metadata.get('timestamp', 0)):
                    try:
                        with open(cache_file, 'rb') as f:
                            data = pickle.load(f)

                        # 메모리로 로드 (메모리 한계 확인)
                        data_size = len(pickle.dumps(data))
                        if self._get_memory_usage() + data_size <= self.max_memory_bytes:
                            self.memory_cache[key] = data
                            self.cache_sizes[key] = data_size
                            self.access_times[key] = time.time()

                        self.stats['hits'] += 1
                        return data

                    except Exception as e:
                        print(f"캐시 로드 오류: {e}")
                        self._remove_from_cache(key)
                else:
                    # 만료된 캐시 제거
                    self._remove_from_cache(key)

            self.stats['misses'] += 1
            return None

    def put(self, cache_type: str, data: Any, **kwargs):
        """캐시에 데이터 저장"""
        with self._lock:
            key = self._generate_key(cache_type, **kwargs)

            try:
                # 데이터 크기 계산
                serialized_data = pickle.dumps(data)
                data_size = len(serialized_data)

                # 메모리 한계 확인 및 정리
                while self._get_memory_usage() + data_size > self.max_memory_bytes and self.memory_cache:
                    self._evict_lru()

                # 메모리에 저장
                if data_size <= self.max_memory_bytes:
                    self.memory_cache[key] = data
                    self.cache_sizes[key] = data_size
                    self.access_times[key] = time.time()

                # 디스크에 저장
                cache_file = self.cache_dir / f"{key}.pkl"
                with open(cache_file, 'wb') as f:
                    f.write(serialized_data)

                # 메타데이터 업데이트
                self.cache_metadata[key] = {
                    'cache_type': cache_type,
                    'timestamp': time.time(),
                    'size': data_size,
                    'params': kwargs
                }

                self._save_metadata()

            except Exception as e:
                print(f"캐시 저장 오류: {e}")

    def invalidate(self, cache_type: str = None, **kwargs):
        """캐시 무효화"""
        with self._lock:
            if cache_type is None:
                # 전체 캐시 삭제
                keys_to_remove = list(self.memory_cache.keys())
                for key in keys_to_remove:
                    self._remove_from_cache(key)
            else:
                # 특정 타입 또는 조건 캐시 삭제
                keys_to_remove = []
                for key, metadata in self.cache_metadata.items():
                    if metadata.get('cache_type') == cache_type:
                        if not kwargs or all(metadata.get('params', {}).get(k) == v for k, v in kwargs.items()):
                            keys_to_remove.append(key)

                for key in keys_to_remove:
                    self._remove_from_cache(key)

            self._save_metadata()

    def cleanup_expired(self):
        """만료된 캐시 정리"""
        with self._lock:
            expired_keys = []
            current_time = time.time()

            for key, metadata in self.cache_metadata.items():
                cache_type = metadata.get('cache_type', 'unknown')
                timestamp = metadata.get('timestamp', 0)

                if self._is_expired(cache_type, timestamp):
                    expired_keys.append(key)

            for key in expired_keys:
                self._remove_from_cache(key)

            if expired_keys:
                self._save_metadata()

            return len(expired_keys)

    def get_cache_stats(self) -> Dict[str, Any]:
        """캐시 통계 반환"""
        with self._lock:
            memory_usage_mb = self._get_memory_usage() / (1024 * 1024)
            cache_count = len(self.memory_cache)
            disk_count = len([f for f in self.cache_dir.glob("*.pkl")])

            hit_rate = 0
            if self.stats['hits'] + self.stats['misses'] > 0:
                hit_rate = self.stats['hits'] / (self.stats['hits'] + self.stats['misses']) * 100

            return {
                'memory_usage_mb': round(memory_usage_mb, 2),
                'memory_cache_count': cache_count,
                'disk_cache_count': disk_count,
                'hit_rate': round(hit_rate, 1),
                'total_hits': self.stats['hits'],
                'total_misses': self.stats['misses'],
                'evictions': self.stats['evictions']
            }

    def get_cached_items_info(self) -> List[Dict[str, Any]]:
        """캐시된 항목 정보 반환"""
        with self._lock:
            items = []
            for key, metadata in self.cache_metadata.items():
                size_mb = metadata.get('size', 0) / (1024 * 1024)
                timestamp = metadata.get('timestamp', 0)
                age_minutes = (time.time() - timestamp) / 60

                items.append({
                    'key': key[:16] + '...',  # 키 축약
                    'type': metadata.get('cache_type', 'unknown'),
                    'size_mb': round(size_mb, 3),
                    'age_minutes': round(age_minutes, 1),
                    'in_memory': key in self.memory_cache
                })

            return sorted(items, key=lambda x: x['age_minutes'])

# 전역 캐시 인스턴스
_cache_manager = None

def get_cache_manager() -> CacheManager:
    """전역 캐시 관리자 인스턴스 반환"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager

def cache_historical_data(symbol: str, timeframe: str, period: int, data: pd.DataFrame):
    """과거 데이터 캐싱"""
    cache_manager = get_cache_manager()
    cache_manager.put('historical_data', data, symbol=symbol, timeframe=timeframe, period=period)

def get_cached_historical_data(symbol: str, timeframe: str, period: int) -> Optional[pd.DataFrame]:
    """캐시된 과거 데이터 조회"""
    cache_manager = get_cache_manager()
    return cache_manager.get('historical_data', symbol=symbol, timeframe=timeframe, period=period)

def cache_indicators(symbol: str, timeframe: str, indicators: Dict[str, Any]):
    """지표 계산 결과 캐싱"""
    cache_manager = get_cache_manager()
    cache_manager.put('indicators', indicators, symbol=symbol, timeframe=timeframe)

def get_cached_indicators(symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
    """캐시된 지표 조회"""
    cache_manager = get_cache_manager()
    return cache_manager.get('indicators', symbol=symbol, timeframe=timeframe)

def cache_backtest_result(symbol: str, strategy: str, days: int, params: Dict[str, Any], result: Dict[str, Any]):
    """백테스트 결과 캐싱"""
    cache_manager = get_cache_manager()
    cache_manager.put('backtest_results', result, symbol=symbol, strategy=strategy, days=days, params=params)

def get_cached_backtest_result(symbol: str, strategy: str, days: int, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """캐시된 백테스트 결과 조회"""
    cache_manager = get_cache_manager()
    return cache_manager.get('backtest_results', symbol=symbol, strategy=strategy, days=days, params=params)

def invalidate_cache(cache_type: str = None, **kwargs):
    """캐시 무효화"""
    cache_manager = get_cache_manager()
    cache_manager.invalidate(cache_type, **kwargs)

def cleanup_expired_cache():
    """만료된 캐시 정리"""
    cache_manager = get_cache_manager()
    return cache_manager.cleanup_expired()

def get_cache_stats() -> Dict[str, Any]:
    """캐시 통계 조회"""
    cache_manager = get_cache_manager()
    return cache_manager.get_cache_stats()