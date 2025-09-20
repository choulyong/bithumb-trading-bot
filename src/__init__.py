"""
빗썸 자동매매 봇 - 메인 패키지

이 패키지는 빗썸 거래소를 위한 완전한 자동매매 솔루션을 제공합니다.

주요 모듈:
- api: 빗썸 API 클라이언트
- utils: 유틸리티 및 데이터 처리
- strategies: 트레이딩 전략
- indicators: 기술적 지표
- backtesting: 백테스팅 엔진
- trading: 포트폴리오 관리
- dashboard: 대시보드 컴포넌트
"""

__version__ = "2.0.0"
__author__ = "Bithumb Trading Bot Team"

# 주요 클래스들을 패키지 레벨에서 임포트
try:
    from .api.bithumb_client import BithumbClient
    from .utils.korean_names import KoreanNames
    from .utils.data_fetcher import DataFetcher
    from .utils.config import ConfigManager
    from .strategies.trading_strategies import CombinedStrategy
    from .indicators.technical_analysis import TechnicalAnalysis
    from .backtesting.backtest_engine import BacktestEngine
    from .trading.portfolio_manager import PortfolioManager
except ImportError:
    # 개발 중일 때는 임포트 에러를 무시
    pass

__all__ = [
    'BithumbClient',
    'KoreanNames',
    'DataFetcher',
    'ConfigManager',
    'CombinedStrategy',
    'TechnicalAnalysis',
    'BacktestEngine',
    'PortfolioManager'
]