"""
빗썸 API 클라이언트

빗썸 거래소와의 모든 API 통신을 담당하는 클라이언트 클래스입니다.
실시간 데이터 조회, 거래 실행, 잔고 조회 등 모든 기능을 포함합니다.
"""

import os
import sys
import time
import hashlib
import hmac
import base64
import json
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any
import urllib.parse

# 인코딩 안전 처리
os.environ['PYTHONIOENCODING'] = 'utf-8'

class BithumbClient:
    """빗썸 API 클라이언트 클래스"""

    def __init__(self, api_key: str = None, secret_key: str = None):
        """
        빗썸 클라이언트 초기화

        Args:
            api_key: API 키 (환경변수에서 자동 로드)
            secret_key: Secret 키 (환경변수에서 자동 로드)
        """
        # API 키 로딩 우선순위: 파라미터 > Streamlit Secrets > 환경변수 > 설정파일
        self.api_key = api_key or self._get_api_key()
        self.secret_key = secret_key or self._get_secret_key()
        self.base_url = "https://api.bithumb.com"
        self.timeout = 30

    def _get_api_key(self) -> str:
        """API 키 로딩 (여러 소스 지원)"""
        try:
            # 1. Streamlit Secrets (클라우드 배포용)
            import streamlit as st
            if hasattr(st, 'secrets') and 'api' in st.secrets:
                return st.secrets['api'].get('bithumb_api_key', '')
        except:
            pass

        # 2. 환경변수
        api_key = os.getenv('BITHUMB_API_KEY', '')
        if api_key:
            return api_key

        # 3. 설정 파일
        try:
            import json
            with open('config/settings.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config.get('api', {}).get('bithumb_api_key', '')
        except:
            pass

        return ''

    def _get_secret_key(self) -> str:
        """Secret 키 로딩 (여러 소스 지원)"""
        try:
            # 1. Streamlit Secrets (클라우드 배포용)
            import streamlit as st
            if hasattr(st, 'secrets') and 'api' in st.secrets:
                return st.secrets['api'].get('bithumb_secret_key', '')
        except:
            pass

        # 2. 환경변수
        secret_key = os.getenv('BITHUMB_API_SECRET', '') or os.getenv('BITHUMB_SECRET_KEY', '')
        if secret_key:
            return secret_key

        # 3. 설정 파일
        try:
            import json
            with open('config/settings.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config.get('api', {}).get('bithumb_secret_key', '')
        except:
            pass

        return ''

    def _get_signature(self, endpoint: str, data: Dict[str, Any], nonce: str) -> str:
        """API 서명 생성 (빗썸 공식 방식)"""
        try:
            # 데이터를 정렬하고 URL 인코딩
            encoded_data = urllib.parse.urlencode(sorted(data.items()))

            # 빗썸 서명 메시지 형식: endpoint + "\0" + encoded_data + "\0" + nonce
            message = endpoint + chr(0) + encoded_data + chr(0) + nonce

            # HMAC-SHA512 서명 생성 후 Base64 인코딩
            signature = hmac.new(
                self.secret_key.encode('utf-8'),
                message.encode('utf-8'),
                hashlib.sha512
            ).hexdigest()

            return base64.b64encode(signature.encode()).decode()
        except Exception as e:
            print(f"서명 생성 오류: {e}")
            return ""

    def _make_request(self, method: str, endpoint: str, params: Dict = None, auth: bool = False) -> Dict:
        """API 요청 실행"""
        try:
            url = f"{self.base_url}{endpoint}"
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json'
            }

            if auth and self.api_key and self.secret_key:
                # 인증이 필요한 요청
                nonce = str(int(time.time() * 1000))
                data = params or {}
                data['endpoint'] = endpoint

                signature = self._get_signature(endpoint, data, nonce)

                headers.update({
                    'Api-Key': self.api_key,
                    'Api-Sign': signature,
                    'Api-Nonce': nonce
                })

            if method.upper() == 'GET':
                response = requests.get(url, params=params, headers=headers, timeout=self.timeout)
            else:
                response = requests.post(url, data=params, headers=headers, timeout=self.timeout)

            response.raise_for_status()
            return response.json()

        except requests.RequestException as e:
            print(f"API 요청 오류: {e}")
            return {'status': 'error', 'message': str(e)}
        except Exception as e:
            print(f"예상치 못한 오류: {e}")
            return {'status': 'error', 'message': str(e)}

    def get_ticker(self, order_currency: str = "ALL") -> Dict:
        """
        현재가 정보 조회

        Args:
            order_currency: 조회할 코인 (ALL: 전체, BTC, ETH 등)

        Returns:
            현재가 정보 딕셔너리
        """
        endpoint = f"/public/ticker/{order_currency}_KRW"
        return self._make_request('GET', endpoint)

    def get_candlestick(self, order_currency: str, chart_intervals: str = "1h") -> Dict:
        """
        캔들스틱 데이터 조회

        Args:
            order_currency: 조회할 코인 (BTC, ETH 등)
            chart_intervals: 시간 간격 (1m, 3m, 5m, 10m, 30m, 1h, 6h, 12h, 24h)

        Returns:
            캔들스틱 데이터
        """
        endpoint = f"/public/candlestick/{order_currency}_KRW/{chart_intervals}"
        return self._make_request('GET', endpoint)

    def get_orderbook(self, order_currency: str, count: int = 20) -> Dict:
        """
        호가 정보 조회

        Args:
            order_currency: 조회할 코인
            count: 조회할 호가 개수 (기본: 20)

        Returns:
            호가 정보
        """
        endpoint = f"/public/orderbook/{order_currency}_KRW"
        params = {'count': count}
        return self._make_request('GET', endpoint, params)

    def get_transaction_history(self, order_currency: str, count: int = 20) -> Dict:
        """
        거래 내역 조회

        Args:
            order_currency: 조회할 코인
            count: 조회할 거래 내역 개수

        Returns:
            거래 내역
        """
        endpoint = f"/public/transaction_history/{order_currency}_KRW"
        params = {'count': count}
        return self._make_request('GET', endpoint, params)

    def get_balance(self, currency: str = "ALL") -> Dict:
        """
        잔고 조회 (인증 필요)

        Args:
            currency: 조회할 통화 (ALL: 전체)

        Returns:
            잔고 정보
        """
        endpoint = "/info/balance"
        params = {'currency': currency}
        return self._make_request('POST', endpoint, params, auth=True)

    def place_order(self, order_currency: str, payment_currency: str,
                   units: float, price: int, type: str) -> Dict:
        """
        지정가 주문

        Args:
            order_currency: 주문 통화 (BTC, ETH 등)
            payment_currency: 결제 통화 (KRW)
            units: 주문 수량
            price: 주문 가격
            type: 주문 타입 (bid: 매수, ask: 매도)

        Returns:
            주문 결과
        """
        endpoint = "/trade/place"
        params = {
            'order_currency': order_currency,
            'payment_currency': payment_currency,
            'units': str(units),
            'price': str(price),
            'type': type
        }
        return self._make_request('POST', endpoint, params, auth=True)

    def buy_market_order(self, order_currency: str, units: float) -> Dict:
        """
        시장가 매수 주문

        Args:
            order_currency: 주문 통화
            units: 매수할 KRW 금액

        Returns:
            주문 결과
        """
        endpoint = "/trade/market_buy"
        params = {
            'order_currency': order_currency,
            'payment_currency': 'KRW',
            'units': str(units)
        }
        return self._make_request('POST', endpoint, params, auth=True)

    def sell_market_order(self, order_currency: str, units: float) -> Dict:
        """
        시장가 매도 주문

        Args:
            order_currency: 주문 통화
            units: 매도할 코인 수량

        Returns:
            주문 결과
        """
        endpoint = "/trade/market_sell"
        params = {
            'order_currency': order_currency,
            'payment_currency': 'KRW',
            'units': str(units)
        }
        return self._make_request('POST', endpoint, params, auth=True)

    def cancel_order(self, type: str, order_id: str, order_currency: str) -> Dict:
        """
        주문 취소

        Args:
            type: 주문 타입 (bid, ask)
            order_id: 주문 ID
            order_currency: 주문 통화

        Returns:
            취소 결과
        """
        endpoint = "/trade/cancel"
        params = {
            'type': type,
            'order_id': order_id,
            'order_currency': order_currency,
            'payment_currency': 'KRW'
        }
        return self._make_request('POST', endpoint, params, auth=True)

    def get_orders(self, order_currency: str, type: str = "bid",
                  count: int = 100, after: str = None) -> Dict:
        """
        거래 중인 주문 조회

        Args:
            order_currency: 조회할 통화
            type: 주문 타입 (bid, ask)
            count: 조회할 주문 개수
            after: 특정 시점 이후 주문 조회

        Returns:
            주문 목록
        """
        endpoint = "/info/orders"
        params = {
            'order_currency': order_currency,
            'payment_currency': 'KRW',
            'type': type,
            'count': count
        }
        if after:
            params['after'] = after

        return self._make_request('POST', endpoint, params, auth=True)

    def get_user_transactions(self, order_currency: str, count: int = 20) -> Dict:
        """
        거래 완료 내역 조회

        Args:
            order_currency: 조회할 통화
            count: 조회할 거래 개수

        Returns:
            거래 완료 내역
        """
        endpoint = "/info/user_transactions"
        params = {
            'order_currency': order_currency,
            'payment_currency': 'KRW',
            'count': count
        }
        return self._make_request('POST', endpoint, params, auth=True)

    def test_connection(self) -> bool:
        """API 연결 테스트"""
        try:
            result = self.get_ticker("BTC")
            return 'status' not in result or result.get('status') != 'error'
        except:
            return False

    def get_available_currencies(self) -> List[str]:
        """사용 가능한 통화 목록 조회"""
        try:
            result = self.get_ticker("ALL")
            if 'data' in result:
                return list(result['data'].keys())
            return []
        except:
            return []

# 전역 함수들 (기존 코드와의 호환성을 위해)

def get_real_ticker_data(symbol: str) -> Optional[Dict]:
    """
    실시간 티커 데이터 조회 (전역 함수)

    Args:
        symbol: 조회할 코인 심볼

    Returns:
        티커 데이터 또는 None
    """
    try:
        client = BithumbClient()
        result = client.get_ticker(symbol)

        if 'data' in result and symbol in result['data']:
            return result['data'][symbol]
        elif 'data' in result:
            return result['data']

        return None
    except Exception as e:
        print(f"티커 데이터 조회 오류: {e}")
        return None

def get_historical_data(symbol: str, interval: str = "1h", limit: int = 100) -> Optional[pd.DataFrame]:
    """
    과거 데이터 조회 및 DataFrame 변환

    Args:
        symbol: 조회할 코인 심볼
        interval: 시간 간격
        limit: 조회할 개수

    Returns:
        OHLCV 데이터프레임 또는 None
    """
    try:
        client = BithumbClient()
        result = client.get_candlestick(symbol, interval)

        if 'data' not in result:
            return None

        data = result['data']
        if not data:
            return None

        # 데이터프레임 변환
        df = pd.DataFrame(data)
        df.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']

        # 데이터 타입 변환
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df[['open', 'high', 'low', 'close', 'volume']] = df[['open', 'high', 'low', 'close', 'volume']].astype(float)

        # 시간순 정렬
        df = df.sort_values('timestamp').reset_index(drop=True)

        # 최신 limit개만 반환
        if len(df) > limit:
            df = df.tail(limit).reset_index(drop=True)

        return df

    except Exception as e:
        print(f"과거 데이터 조회 오류: {e}")
        return None

def get_all_available_coins() -> List[str]:
    """
    사용 가능한 모든 코인 목록 조회

    Returns:
        코인 심볼 리스트
    """
    try:
        client = BithumbClient()
        result = client.get_ticker("ALL")

        if 'data' in result:
            # 'date' 키 제외하고 코인 심볼만 반환
            coins = [coin for coin in result['data'].keys() if coin != 'date']
            return sorted(coins)

        return []
    except Exception as e:
        print(f"코인 목록 조회 오류: {e}")
        return []

def format_number(num: Union[int, float], decimals: int = 0) -> str:
    """숫자 포맷팅 (콤마 추가)"""
    try:
        if decimals == 0:
            return f"{int(num):,}"
        else:
            return f"{num:,.{decimals}f}"
    except:
        return str(num)

def safe_float(value: Any, default: float = 0.0) -> float:
    """안전한 float 변환"""
    try:
        return float(value)
    except (ValueError, TypeError):
        return default