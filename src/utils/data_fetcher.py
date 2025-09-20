"""
데이터 수집기

비동기 데이터 수집, TTL 캐싱, 여러 시간대 지원 등의 기능을 제공합니다.
"""

import asyncio
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any
import requests
from ..api.bithumb_client import BithumbClient, get_real_ticker_data, get_historical_data

class DataFetcher:
    """비동기 데이터 수집기 클래스"""

    def __init__(self):
        self.client = BithumbClient()
        self._cache = {}
        self._cache_timestamps = {}
        self.default_ttl = {
            'ticker': 60,        # 티커: 1분
            'candlestick': 300,  # 캔들스틱: 5분
            'orderbook': 30,     # 호가: 30초
            'portfolio': 30      # 포트폴리오: 30초
        }

    def _get_cache_key(self, data_type: str, **kwargs) -> str:
        """캐시 키 생성"""
        key_parts = [data_type]
        for k, v in sorted(kwargs.items()):
            key_parts.append(f"{k}={v}")
        return "|".join(key_parts)

    def _is_cache_valid(self, cache_key: str, ttl: int) -> bool:
        """캐시 유효성 확인"""
        if cache_key not in self._cache_timestamps:
            return False

        age = time.time() - self._cache_timestamps[cache_key]
        return age < ttl

    def _set_cache(self, cache_key: str, data: Any, ttl: int = None) -> None:
        """캐시 데이터 저장"""
        self._cache[cache_key] = data
        self._cache_timestamps[cache_key] = time.time()

    def _get_cache(self, cache_key: str, ttl: int) -> Optional[Any]:
        """캐시 데이터 조회"""
        if self._is_cache_valid(cache_key, ttl):
            return self._cache[cache_key]
        return None

    async def fetch_ticker_data(self, symbol: str, use_cache: bool = True) -> Optional[Dict]:
        """
        티커 데이터 비동기 조회

        Args:
            symbol: 코인 심볼
            use_cache: 캐시 사용 여부

        Returns:
            티커 데이터 또는 None
        """
        cache_key = self._get_cache_key('ticker', symbol=symbol)
        ttl = self.default_ttl['ticker']

        # 캐시 확인
        if use_cache:
            cached_data = self._get_cache(cache_key, ttl)
            if cached_data is not None:
                return cached_data

        # API 호출
        try:
            loop = asyncio.get_event_loop()
            data = await loop.run_in_executor(None, get_real_ticker_data, symbol)

            if data:
                self._set_cache(cache_key, data, ttl)

            return data
        except Exception as e:
            print(f"티커 데이터 조회 오류: {e}")
            return None

    async def fetch_candlestick_data(self, symbol: str, interval: str = "1h",
                                   limit: int = 100, use_cache: bool = True) -> Optional[pd.DataFrame]:
        """
        캔들스틱 데이터 비동기 조회

        Args:
            symbol: 코인 심볼
            interval: 시간 간격
            limit: 조회할 개수
            use_cache: 캐시 사용 여부

        Returns:
            OHLCV 데이터프레임 또는 None
        """
        cache_key = self._get_cache_key('candlestick', symbol=symbol, interval=interval, limit=limit)
        ttl = self.default_ttl['candlestick']

        # 캐시 확인
        if use_cache:
            cached_data = self._get_cache(cache_key, ttl)
            if cached_data is not None:
                return cached_data

        # API 호출
        try:
            loop = asyncio.get_event_loop()
            data = await loop.run_in_executor(None, get_historical_data, symbol, interval, limit)

            if data is not None and not data.empty:
                self._set_cache(cache_key, data, ttl)

            return data
        except Exception as e:
            print(f"캔들스틱 데이터 조회 오류: {e}")
            return None

    async def fetch_multiple_tickers(self, symbols: List[str], use_cache: bool = True) -> Dict[str, Optional[Dict]]:
        """
        여러 코인의 티커 데이터 동시 조회

        Args:
            symbols: 코인 심볼 리스트
            use_cache: 캐시 사용 여부

        Returns:
            심볼별 티커 데이터 딕셔너리
        """
        tasks = []
        for symbol in symbols:
            task = self.fetch_ticker_data(symbol, use_cache)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        ticker_data = {}
        for i, symbol in enumerate(symbols):
            if isinstance(results[i], Exception):
                print(f"{symbol} 티커 조회 오류: {results[i]}")
                ticker_data[symbol] = None
            else:
                ticker_data[symbol] = results[i]

        return ticker_data

    async def fetch_multiple_candlesticks(self, symbols: List[str], interval: str = "1h",
                                        limit: int = 100, use_cache: bool = True) -> Dict[str, Optional[pd.DataFrame]]:
        """
        여러 코인의 캔들스틱 데이터 동시 조회

        Args:
            symbols: 코인 심볼 리스트
            interval: 시간 간격
            limit: 조회할 개수
            use_cache: 캐시 사용 여부

        Returns:
            심볼별 캔들스틱 데이터 딕셔너리
        """
        tasks = []
        for symbol in symbols:
            task = self.fetch_candlestick_data(symbol, interval, limit, use_cache)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        candlestick_data = {}
        for i, symbol in enumerate(symbols):
            if isinstance(results[i], Exception):
                print(f"{symbol} 캔들스틱 조회 오류: {results[i]}")
                candlestick_data[symbol] = None
            else:
                candlestick_data[symbol] = results[i]

        return candlestick_data

    def fetch_top_coins_by_volume(self, limit: int = 50) -> List[Dict]:
        """
        거래량 기준 상위 코인 조회

        Args:
            limit: 조회할 개수

        Returns:
            거래량 상위 코인 리스트
        """
        try:
            result = self.client.get_ticker("ALL")
            if 'data' not in result:
                return []

            data = result['data']
            coins_data = []

            for symbol, info in data.items():
                if symbol == 'date':
                    continue

                try:
                    volume_24h = float(info.get('acc_trade_value_24H', 0))
                    closing_price = float(info.get('closing_price', 0))
                    fluctate_24H = float(info.get('fluctate_24H', 0))
                    fluctate_rate_24H = float(info.get('fluctate_rate_24H', 0))
                    prev_closing_price = float(info.get('prev_closing_price', 0))

                    # 정확한 변동률 계산
                    calculated_change_rate = 0
                    if prev_closing_price > 0:
                        calculated_change_rate = ((closing_price - prev_closing_price) / prev_closing_price) * 100

                    if volume_24h > 0 and closing_price > 0:
                        coins_data.append({
                            'symbol': symbol,
                            'closing_price': closing_price,
                            'volume_24h': volume_24h,
                            'change_24h': fluctate_24H,
                            'change_rate_24h': calculated_change_rate,  # 직접 계산한 값
                            'api_change_rate_24h': fluctate_rate_24H,  # API 원본값
                            'prev_closing_price': prev_closing_price,
                            'timestamp': datetime.now()
                        })
                except (ValueError, TypeError):
                    continue

            # 거래량 기준 정렬
            coins_data.sort(key=lambda x: x['volume_24h'], reverse=True)
            return coins_data[:limit]

        except Exception as e:
            print(f"상위 코인 조회 오류: {e}")
            return []

    def fetch_top_gainers(self, limit: int = 10) -> List[Dict]:
        """
        상승률 기준 상위 코인 조회

        Args:
            limit: 조회할 개수

        Returns:
            상승률 상위 코인 리스트
        """
        try:
            # 모든 코인 데이터 직접 조회 (거래량 제한 없이)
            result = self.client.get_ticker("ALL")
            if 'data' not in result:
                return []

            data = result['data']
            all_coins = []

            for symbol, info in data.items():
                if symbol == 'date':
                    continue

                try:
                    volume_24h = float(info.get('acc_trade_value_24H', 0))
                    closing_price = float(info.get('closing_price', 0))
                    fluctate_24H = float(info.get('fluctate_24H', 0))
                    fluctate_rate_24H = float(info.get('fluctate_rate_24H', 0))
                    prev_closing_price = float(info.get('prev_closing_price', 0))

                    # 정확한 변동률 계산 (API 값 대신 직접 계산)
                    calculated_change_rate = 0
                    if prev_closing_price > 0:
                        calculated_change_rate = ((closing_price - prev_closing_price) / prev_closing_price) * 100

                    # 최소 거래량 조건만 확인 (1억원 이상)
                    if volume_24h > 100000000 and closing_price > 0:
                        all_coins.append({
                            'symbol': symbol,
                            'closing_price': closing_price,
                            'volume_24h': volume_24h,
                            'change_24h': fluctate_24H,
                            'change_rate_24h': calculated_change_rate,  # 직접 계산한 값 사용
                            'api_change_rate_24h': fluctate_rate_24H,  # API 원본값도 보관
                            'prev_closing_price': prev_closing_price,
                            'timestamp': datetime.now()
                        })
                except (ValueError, TypeError):
                    continue

            # 상승률 기준 필터링 및 정렬
            gainers = [coin for coin in all_coins if coin['change_rate_24h'] > 0]
            gainers.sort(key=lambda x: x['change_rate_24h'], reverse=True)

            return gainers[:limit]

        except Exception as e:
            print(f"상승 코인 조회 오류: {e}")
            return []

    def get_market_summary(self) -> Dict[str, Any]:
        """
        시장 전체 요약 정보

        Returns:
            시장 요약 딕셔너리
        """
        try:
            coins_data = self.fetch_top_coins_by_volume(100)

            if not coins_data:
                return {}

            total_volume = sum(coin['volume_24h'] for coin in coins_data)
            gainers = len([coin for coin in coins_data if coin['change_rate_24h'] > 0])
            losers = len([coin for coin in coins_data if coin['change_rate_24h'] < 0])
            unchanged = len(coins_data) - gainers - losers

            avg_change = sum(coin['change_rate_24h'] for coin in coins_data) / len(coins_data)

            return {
                'total_coins': len(coins_data),
                'total_volume_24h': total_volume,
                'gainers': gainers,
                'losers': losers,
                'unchanged': unchanged,
                'avg_change_24h': avg_change,
                'timestamp': datetime.now()
            }

        except Exception as e:
            print(f"시장 요약 조회 오류: {e}")
            return {}

    def clear_cache(self, data_type: str = None) -> None:
        """
        캐시 초기화

        Args:
            data_type: 특정 데이터 타입만 초기화 (None이면 전체 초기화)
        """
        if data_type is None:
            self._cache.clear()
            self._cache_timestamps.clear()
        else:
            keys_to_remove = [key for key in self._cache.keys() if key.startswith(data_type)]
            for key in keys_to_remove:
                self._cache.pop(key, None)
                self._cache_timestamps.pop(key, None)

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        캐시 통계 정보

        Returns:
            캐시 통계 딕셔너리
        """
        current_time = time.time()
        cache_stats = {
            'total_entries': len(self._cache),
            'by_type': {},
            'expired_entries': 0
        }

        for cache_key in self._cache.keys():
            data_type = cache_key.split('|')[0]
            if data_type not in cache_stats['by_type']:
                cache_stats['by_type'][data_type] = 0
            cache_stats['by_type'][data_type] += 1

            # 만료된 엔트리 확인
            cache_time = self._cache_timestamps.get(cache_key, 0)
            ttl = self.default_ttl.get(data_type, 300)
            if current_time - cache_time > ttl:
                cache_stats['expired_entries'] += 1

        return cache_stats

# 편의 함수들 (기존 코드와의 호환성)

async def fetch_coin_data(symbol: str, interval: str = "1h", limit: int = 100) -> Optional[pd.DataFrame]:
    """
    코인 데이터 비동기 조회 (전역 함수)

    Args:
        symbol: 코인 심볼
        interval: 시간 간격
        limit: 조회할 개수

    Returns:
        OHLCV 데이터프레임 또는 None
    """
    fetcher = DataFetcher()
    return await fetcher.fetch_candlestick_data(symbol, interval, limit)

async def fetch_multiple_coins_data(symbols: List[str], interval: str = "1h",
                                  limit: int = 100) -> Dict[str, Optional[pd.DataFrame]]:
    """
    여러 코인 데이터 동시 조회 (전역 함수)

    Args:
        symbols: 코인 심볼 리스트
        interval: 시간 간격
        limit: 조회할 개수

    Returns:
        심볼별 데이터 딕셔너리
    """
    fetcher = DataFetcher()
    return await fetcher.fetch_multiple_candlesticks(symbols, interval, limit)

def get_top_coins(limit: int = 10) -> List[Dict]:
    """
    상위 코인 조회 (전역 함수)

    Args:
        limit: 조회할 개수

    Returns:
        상위 코인 리스트
    """
    fetcher = DataFetcher()
    return fetcher.fetch_top_gainers(limit)