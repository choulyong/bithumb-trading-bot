"""
설정 관리자

애플리케이션의 모든 설정을 중앙 집중식으로 관리합니다.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

class ConfigManager:
    """설정 관리 클래스"""

    def __init__(self, config_file: str = "config/settings.json"):
        self.config_file = Path(config_file)
        self.config_dir = self.config_file.parent
        self._config = {}
        self._load_default_config()
        self._load_config_file()

    def _load_default_config(self) -> None:
        """기본 설정 로드"""
        self._config = {
            # API 설정
            'api': {
                'bithumb_api_key': os.getenv('BITHUMB_API_KEY', ''),
                'bithumb_secret_key': os.getenv('BITHUMB_SECRET_KEY', ''),
                'timeout': 30,
                'retry_attempts': 3,
                'retry_delay': 1
            },

            # 트레이딩 설정
            'trading': {
                'default_strategy': '복합 전략',
                'default_capital': 1000000,  # 100만원
                'max_positions': 10,
                'position_size_percent': 10,  # 자본의 10%
                'stop_loss_percent': 5,      # 5% 손절
                'take_profit_percent': 20,   # 20% 익절
                'trading_mode': '시뮬레이션',
                'auto_trading': False
            },

            # 지표 파라미터
            'indicators': {
                'rsi': {
                    'period': 14,
                    'overbought': 70,
                    'oversold': 30
                },
                'macd': {
                    'fast_period': 12,
                    'slow_period': 26,
                    'signal_period': 9
                },
                'bollinger_bands': {
                    'period': 20,
                    'std_dev': 2
                },
                'moving_averages': {
                    'short': 5,
                    'medium': 20,
                    'long': 60
                }
            },

            # 백테스팅 설정
            'backtest': {
                'default_period_days': 30,
                'initial_capital': 1000000,
                'commission_rate': 0.0025,  # 0.25%
                'slippage_rate': 0.001      # 0.1%
            },

            # 캐시 설정
            'cache': {
                'ticker_ttl': 60,           # 1분
                'candlestick_ttl': 300,     # 5분
                'orderbook_ttl': 30,        # 30초
                'portfolio_ttl': 30,        # 30초
                'korean_names_ttl': 3600    # 1시간
            },

            # UI 설정
            'ui': {
                'default_timeframe': '1h',
                'chart_height': 600,
                'table_page_size': 50,
                'auto_refresh_interval': 60,  # 60초
                'theme': 'light'
            },

            # 로그 설정
            'logging': {
                'level': 'INFO',
                'file_logging': True,
                'console_logging': True,
                'max_log_files': 10,
                'max_log_size_mb': 10
            },

            # 알림 설정
            'notifications': {
                'enabled': True,
                'signal_notifications': True,
                'trade_notifications': True,
                'error_notifications': True
            },

            # 모니터링할 기본 코인들
            'default_coins': [
                'BTC', 'ETH', 'XRP', 'ADA', 'DOT', 'LINK', 'LTC', 'BCH', 'EOS', 'TRX'
            ],

            # 지원하는 시간 간격
            'timeframes': {
                '1m': '1분',
                '5m': '5분',
                '15m': '15분',
                '1h': '1시간',
                '4h': '4시간',
                '1d': '1일'
            },

            # 전략 설정
            'strategies': {
                'available': [
                    'RSI 전략',
                    'MACD 전략',
                    'Bollinger Bands 전략',
                    '복합 전략',
                    '변동성 돌파 전략'
                ],
                'default_params': {
                    'RSI 전략': {
                        'period': 14,
                        'overbought': 70,
                        'oversold': 30
                    },
                    'MACD 전략': {
                        'fast': 12,
                        'slow': 26,
                        'signal': 9
                    },
                    'Bollinger Bands 전략': {
                        'period': 20,
                        'std_dev': 2
                    },
                    '복합 전략': {
                        'min_signals': 2,
                        'signal_weight': 'equal'
                    },
                    '변동성 돌파 전략': {
                        'period': 20,
                        'breakout_ratio': 0.5
                    }
                }
            }
        }

    def _load_config_file(self) -> None:
        """설정 파일에서 설정 로드"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    file_config = json.load(f)
                    self._merge_config(file_config)
        except Exception as e:
            print(f"설정 파일 로드 오류: {e}")

    def _merge_config(self, new_config: Dict[str, Any]) -> None:
        """설정 병합 (재귀적으로 딕셔너리 업데이트)"""
        def deep_update(target: dict, source: dict):
            for key, value in source.items():
                if isinstance(value, dict) and key in target and isinstance(target[key], dict):
                    deep_update(target[key], value)
                else:
                    target[key] = value

        deep_update(self._config, new_config)

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        설정 값 조회 (점 표기법 지원)

        Args:
            key_path: 'api.timeout' 형태의 키 경로
            default: 기본값

        Returns:
            설정 값
        """
        try:
            keys = key_path.split('.')
            value = self._config

            for key in keys:
                value = value[key]

            return value
        except (KeyError, TypeError):
            return default

    def set(self, key_path: str, value: Any, save: bool = True) -> None:
        """
        설정 값 업데이트

        Args:
            key_path: 'api.timeout' 형태의 키 경로
            value: 설정할 값
            save: 파일에 저장 여부
        """
        try:
            keys = key_path.split('.')
            target = self._config

            # 마지막 키를 제외하고 딕셔너리 생성
            for key in keys[:-1]:
                if key not in target:
                    target[key] = {}
                target = target[key]

            # 값 설정
            target[keys[-1]] = value

            if save:
                self.save()

        except Exception as e:
            print(f"설정 업데이트 오류: {e}")

    def save(self) -> bool:
        """
        설정을 파일에 저장

        Returns:
            성공 여부
        """
        try:
            # 디렉토리 생성
            self.config_dir.mkdir(parents=True, exist_ok=True)

            # 설정 파일 저장
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)

            return True
        except Exception as e:
            print(f"설정 저장 오류: {e}")
            return False

    def reset_to_default(self, section: str = None) -> None:
        """
        설정을 기본값으로 초기화

        Args:
            section: 특정 섹션만 초기화 (None이면 전체 초기화)
        """
        if section is None:
            self._load_default_config()
        else:
            default_config = {}
            temp_config = self._config.copy()
            self._load_default_config()
            if section in self._config:
                temp_config[section] = self._config[section]
            self._config = temp_config

        self.save()

    def get_api_config(self) -> Dict[str, Any]:
        """API 설정 조회"""
        return self.get('api', {})

    def get_trading_config(self) -> Dict[str, Any]:
        """트레이딩 설정 조회"""
        return self.get('trading', {})

    def get_indicator_config(self, indicator: str = None) -> Dict[str, Any]:
        """
        지표 설정 조회

        Args:
            indicator: 특정 지표명 (None이면 전체)

        Returns:
            지표 설정 딕셔너리
        """
        if indicator:
            return self.get(f'indicators.{indicator}', {})
        return self.get('indicators', {})

    def get_strategy_config(self, strategy: str = None) -> Dict[str, Any]:
        """
        전략 설정 조회

        Args:
            strategy: 특정 전략명 (None이면 전체)

        Returns:
            전략 설정 딕셔너리
        """
        if strategy:
            return self.get(f'strategies.default_params.{strategy}', {})
        return self.get('strategies', {})

    def update_api_credentials(self, api_key: str, secret_key: str) -> None:
        """
        API 자격증명 업데이트

        Args:
            api_key: API 키
            secret_key: Secret 키
        """
        self.set('api.bithumb_api_key', api_key, save=False)
        self.set('api.bithumb_secret_key', secret_key, save=True)

        # 환경변수도 업데이트
        os.environ['BITHUMB_API_KEY'] = api_key
        os.environ['BITHUMB_SECRET_KEY'] = secret_key

    def is_api_configured(self) -> bool:
        """API가 설정되어 있는지 확인"""
        api_key = self.get('api.bithumb_api_key', '')
        secret_key = self.get('api.bithumb_secret_key', '')
        return bool(api_key and secret_key)

    def get_all_settings(self) -> Dict[str, Any]:
        """모든 설정 반환 (읽기 전용)"""
        return self._config.copy()

    def export_settings(self, file_path: str) -> bool:
        """
        설정을 파일로 내보내기

        Args:
            file_path: 내보낼 파일 경로

        Returns:
            성공 여부
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"설정 내보내기 오류: {e}")
            return False

    def import_settings(self, file_path: str) -> bool:
        """
        파일에서 설정 가져오기

        Args:
            file_path: 가져올 파일 경로

        Returns:
            성공 여부
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                imported_config = json.load(f)
                self._merge_config(imported_config)
                self.save()
                return True
        except Exception as e:
            print(f"설정 가져오기 오류: {e}")
            return False

# 전역 설정 인스턴스
_config_manager = ConfigManager()

def get_config(key_path: str, default: Any = None) -> Any:
    """
    설정 값 조회 (전역 함수)

    Args:
        key_path: 설정 키 경로
        default: 기본값

    Returns:
        설정 값
    """
    return _config_manager.get(key_path, default)

def set_config(key_path: str, value: Any, save: bool = True) -> None:
    """
    설정 값 업데이트 (전역 함수)

    Args:
        key_path: 설정 키 경로
        value: 설정할 값
        save: 파일에 저장 여부
    """
    _config_manager.set(key_path, value, save)

def get_trading_settings() -> Dict[str, Any]:
    """트레이딩 설정 조회 (전역 함수)"""
    return _config_manager.get_trading_config()

def get_indicator_settings(indicator: str = None) -> Dict[str, Any]:
    """지표 설정 조회 (전역 함수)"""
    return _config_manager.get_indicator_config(indicator)