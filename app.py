#!/usr/bin/env python3
"""
빗썸 자동매매 봇 - 완전 통합 대시보드

이 애플리케이션은 빗썸 거래소를 위한 완전한 자동매매 솔루션입니다.
- 8개 Trading Dashboard 탭
- 3개 Admin Dashboard 탭
- 실시간 데이터 업데이트
- 한국어 완전 지원
- 모든 기술적 지표 및 전략 지원
"""

# 인코딩 설정 (cp949 오류 방지)
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

# 원도우 한국어 환경에서 cp949 인코딩 문제 해결
try:
    import sys
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
except:
    pass

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import asyncio
from datetime import datetime, timedelta
import time
import json
from pathlib import Path
from dotenv import load_dotenv
import base64
from io import BytesIO
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# .env 파일 로드
load_dotenv()

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 모듈 임포트
try:
    from src.api.bithumb_client import BithumbClient, get_real_ticker_data, get_historical_data, get_all_available_coins
    from src.api.api_config import APIConfig
    from src.utils.korean_names import KoreanNames, get_display_coin_name, fetch_bithumb_korean_names
    from src.utils.data_fetcher import DataFetcher
    from src.utils.optimized_data_fetcher import get_optimized_fetcher
    from src.utils.config import ConfigManager
    from src.utils.price_formatter import format_price, format_change_rate, format_volume
    from src.indicators.technical_analysis import TechnicalAnalysis, add_all_indicators
    from src.strategies.trading_strategies import TradingStrategies, analyze_trading_signal
    from src.backtesting.backtest_engine import BacktestEngine, ProperBacktester
    from src.backtesting.enhanced_backtest_engine import get_enhanced_backtest_engine
    from src.trading.portfolio_manager import PortfolioManager
    from src.trading.auto_trading_bot import AutoTradingBot, BotConfig, BotManager, TradingMode
    from src.trading.risk_manager import RiskManager
    from src.trading.strategy_optimizer import get_strategy_optimizer, OptimizationMode
    from src.dashboard.components import DashboardComponents
    from src.dashboard.agent_components import AgentDashboardComponents
    from src.dashboard.indicator_tuning_ui import indicator_tuning_ui
    from src.analysis.ena_analyzer import get_ena_analyzer
except ImportError as e:
    st.error(f"모듈 임포트 오류: {e}")
    st.error("src/ 디렉토리와 모든 모듈이 올바르게 설치되었는지 확인해주세요.")
    st.stop()

# 전역 변수
ADMIN_CREDENTIALS = {
    "choulyong": "gksrnr82^^"
}

# 안전 출력 함수들
def safe_print(message):
    """인코딩 안전 print 함수"""
    try:
        print(message)
    except UnicodeEncodeError:
        safe_message = message.replace('⚠️', 'WARNING').replace('❌', 'ERROR').replace('✅', 'SUCCESS')
        safe_message = safe_message.replace('🔍', 'SEARCH').replace('📊', 'CHART').replace('💡', 'INFO')
        safe_message = safe_message.replace('🚀', 'ROCKET').replace('📈', 'UP').replace('📉', 'DOWN')
        print(safe_message.encode('utf-8', 'replace').decode('utf-8'))
    except Exception:
        print("[메시지 인코딩 오류]")

def safe_streamlit_message(func, message, *args, **kwargs):
    """Streamlit 메시지 출력 안전 함수"""
    try:
        return func(message, *args, **kwargs)
    except UnicodeEncodeError:
        safe_message = message.replace('⚠️', 'WARNING').replace('❌', 'ERROR').replace('✅', 'SUCCESS')
        safe_message = safe_message.replace('🔍', 'SEARCH').replace('📊', 'CHART').replace('💡', 'INFO')
        safe_message = safe_message.replace('🚀', 'ROCKET').replace('📈', 'UP').replace('📉', 'DOWN')
        safe_message = safe_message.replace('ℹ️', 'INFO')
        return func(safe_message.encode('utf-8', 'replace').decode('utf-8'), *args, **kwargs)
    except Exception as e:
        return func(f"메시지 표시 중 오류 발생: {str(e)}", *args, **kwargs)

# Streamlit 설정
st.set_page_config(
    page_title="빗썸 자동매매 봇",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 다크모드 토글
if 'dark_mode' not in st.session_state:
    st.session_state.dark_mode = False

# 커스텀 CSS
def apply_theme():
    if st.session_state.dark_mode:
        # 프로페셔널 다크모드 트레이딩 테마
        st.markdown("""
        <style>
            /* 폰트 임포트 */
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

            /* 전역 루트 변수 */
            :root {
                --primary-bg: #0A0E27;
                --secondary-bg: #141B3C;
                --tertiary-bg: #1E2749;
                --card-bg: #253053;
                --sidebar-bg: #0F1629;
                --text-primary: #FFFFFF;
                --text-secondary: #B8BCC8;
                --text-muted: #9CA3AF;
                --accent-blue: #3B82F6;
                --accent-green: #10B981;
                --accent-red: #EF4444;
                --accent-orange: #F59E0B;
                --accent-purple: #8B5CF6;
                --border-color: #374151;
                --border-subtle: #1F2937;
                --shadow-sm: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06);
                --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
                --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
                --radius-sm: 6px;
                --radius-md: 8px;
                --radius-lg: 12px;
                --radius-xl: 16px;
            }

            /* 메인 앱 컨테이너 */
            .stApp {
                background: linear-gradient(135deg, var(--primary-bg) 0%, var(--secondary-bg) 100%);
                color: var(--text-primary);
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
                min-height: 100vh;
            }

            /* 메인 콘텐츠 */
            .main > div {
                padding-top: 1.5rem;
                padding-bottom: 2rem;
                background: transparent;
            }

            /* 헤더 스타일링 */
            h1, h2, h3, h4, h5, h6 {
                color: var(--text-primary) !important;
                font-family: 'Inter', sans-serif;
                font-weight: 600;
                letter-spacing: -0.025em;
                line-height: 1.2;
            }

            h1 {
                font-size: 2.25rem;
                background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
                margin-bottom: 1.5rem;
            }

            h2 {
                font-size: 1.875rem;
                color: var(--text-primary) !important;
                margin-bottom: 1.25rem;
                border-bottom: 2px solid var(--border-subtle);
                padding-bottom: 0.5rem;
            }

            h3 {
                font-size: 1.5rem;
                color: var(--text-primary) !important;
                margin-bottom: 1rem;
            }

            /* 사이드바 */
            .stSidebar {
                background: var(--sidebar-bg) !important;
                border-right: 1px solid var(--border-color);
            }

            .stSidebar > div {
                background: var(--sidebar-bg) !important;
                padding-top: 2rem;
            }

            .stSidebar .stSelectbox label,
            .stSidebar .stRadio label,
            .stSidebar .stCheckbox label {
                color: var(--text-primary) !important;
                font-weight: 500;
            }

            .stSidebar hr {
                border-color: var(--border-color) !important;
                margin: 1.5rem 0;
            }

            /* 메트릭 카드 */
            .stMetric {
                background: var(--card-bg) !important;
                border: 1px solid var(--border-color) !important;
                border-radius: var(--radius-lg) !important;
                padding: 1.25rem !important;
                margin: 0.75rem 0 !important;
                box-shadow: var(--shadow-md);
                transition: all 0.3s ease;
                position: relative;
                overflow: hidden;
            }

            .stMetric::before {
                content: '';
                position: absolute;
                top: 0;
                left: 0;
                right: 0;
                height: 3px;
                background: linear-gradient(90deg, var(--accent-blue), var(--accent-purple));
            }

            .stMetric:hover {
                transform: translateY(-2px);
                box-shadow: var(--shadow-lg);
                border-color: var(--accent-blue);
            }

            .stMetric label {
                color: var(--text-secondary) !important;
                font-size: 0.875rem !important;
                font-weight: 500 !important;
                text-transform: uppercase !important;
                letter-spacing: 0.05em !important;
                margin-bottom: 0.5rem !important;
            }

            .stMetric [data-testid="metric-value"] {
                color: var(--text-primary) !important;
                font-size: 1.75rem !important;
                font-weight: 700 !important;
                font-family: 'JetBrains Mono', monospace !important;
                line-height: 1.2 !important;
            }

            .stMetric [data-testid="metric-delta"] {
                font-size: 0.875rem !important;
                font-weight: 600 !important;
                margin-top: 0.25rem !important;
            }

            /* 입력 컨트롤 */
            .stSelectbox label,
            .stMultiselect label,
            .stSlider label,
            .stNumberInput label,
            .stTextInput label {
                color: var(--text-primary) !important;
                font-weight: 500 !important;
                font-size: 0.875rem !important;
                margin-bottom: 0.5rem !important;
            }

            .stSelectbox > div > div,
            .stMultiselect > div > div,
            .stTextInput > div > div > input,
            .stNumberInput > div > div > input {
                background-color: var(--card-bg) !important;
                border: 1px solid var(--border-color) !important;
                border-radius: var(--radius-md) !important;
                color: var(--text-primary) !important;
                transition: all 0.3s ease;
            }

            .stSelectbox > div > div:hover,
            .stTextInput > div > div > input:hover,
            .stNumberInput > div > div > input:hover {
                border-color: var(--accent-blue) !important;
            }

            .stSelectbox > div > div:focus-within,
            .stTextInput > div > div > input:focus,
            .stNumberInput > div > div > input:focus {
                border-color: var(--accent-blue) !important;
                box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1) !important;
            }

            /* 버튼 */
            .stButton > button {
                background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
                border: none;
                border-radius: var(--radius-md);
                color: white;
                font-weight: 600;
                padding: 0.75rem 1.5rem;
                transition: all 0.3s ease;
                box-shadow: var(--shadow-md);
            }

            .stButton > button:hover {
                transform: translateY(-2px);
                box-shadow: var(--shadow-lg);
                background: linear-gradient(135deg, #2563EB, #7C3AED);
            }

            .stButton > button:active {
                transform: translateY(0);
            }

            /* 데이터프레임 */
            .stDataFrame {
                background-color: var(--card-bg) !important;
                border-radius: var(--radius-lg) !important;
                overflow: hidden;
                box-shadow: var(--shadow-md);
                border: 1px solid var(--border-color);
            }

            .stDataFrame table {
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.875rem;
            }

            .stDataFrame thead th {
                background-color: var(--tertiary-bg) !important;
                color: var(--text-primary) !important;
                font-weight: 600 !important;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                padding: 1rem !important;
                border-bottom: 2px solid var(--border-color) !important;
            }

            .stDataFrame tbody td {
                background-color: var(--card-bg) !important;
                color: var(--text-primary) !important;
                padding: 0.875rem 1rem !important;
                border-bottom: 1px solid var(--border-subtle) !important;
            }

            .stDataFrame tbody tr:hover td {
                background-color: var(--tertiary-bg) !important;
            }

            /* 탭 */
            .stTabs [data-baseweb="tab-list"] {
                gap: 0.5rem;
                background-color: var(--secondary-bg);
                border-radius: var(--radius-lg);
                padding: 0.5rem;
                margin-bottom: 2rem;
            }

            .stTabs [data-baseweb="tab"] {
                background-color: transparent;
                border-radius: var(--radius-md);
                color: var(--text-secondary);
                font-weight: 500;
                padding: 0.75rem 1.25rem;
                transition: all 0.3s ease;
                border: none;
            }

            .stTabs [data-baseweb="tab"]:hover {
                background-color: var(--tertiary-bg);
                color: var(--text-primary);
            }

            .stTabs [aria-selected="true"] {
                background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple)) !important;
                color: white !important;
                box-shadow: var(--shadow-md);
            }

            /* 익스팬더 */
            .stExpander {
                border: 1px solid var(--border-color) !important;
                border-radius: var(--radius-lg) !important;
                background-color: var(--card-bg) !important;
                margin: 1rem 0 !important;
                box-shadow: var(--shadow-sm);
            }

            .stExpander > div:first-child {
                background-color: var(--tertiary-bg) !important;
                border-bottom: 1px solid var(--border-color) !important;
                border-radius: var(--radius-lg) var(--radius-lg) 0 0 !important;
                padding: 1rem !important;
            }

            .stExpander label {
                color: var(--text-primary) !important;
                font-weight: 600 !important;
            }

            /* 알림 메시지 */
            .stAlert {
                border-radius: var(--radius-lg) !important;
                border: none !important;
                padding: 1rem 1.25rem !important;
                margin: 1rem 0 !important;
                font-weight: 500;
            }

            .stSuccess {
                background: linear-gradient(135deg, rgba(16, 185, 129, 0.1), rgba(5, 150, 105, 0.1)) !important;
                border-left: 4px solid var(--accent-green) !important;
                color: var(--accent-green) !important;
            }

            .stError {
                background: linear-gradient(135deg, rgba(239, 68, 68, 0.1), rgba(220, 38, 38, 0.1)) !important;
                border-left: 4px solid var(--accent-red) !important;
                color: var(--accent-red) !important;
            }

            .stWarning {
                background: linear-gradient(135deg, rgba(245, 158, 11, 0.1), rgba(217, 119, 6, 0.1)) !important;
                border-left: 4px solid var(--accent-orange) !important;
                color: var(--accent-orange) !important;
            }

            .stInfo {
                background: linear-gradient(135deg, rgba(59, 130, 246, 0.1), rgba(37, 99, 235, 0.1)) !important;
                border-left: 4px solid var(--accent-blue) !important;
                color: var(--accent-blue) !important;
            }

            /* 커스텀 박스 */
            .success-box {
                background: linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(5, 150, 105, 0.1));
                border: 1px solid rgba(16, 185, 129, 0.3);
                border-radius: var(--radius-lg);
                padding: 1.25rem;
                margin: 1.5rem 0;
                color: var(--accent-green);
                position: relative;
                overflow: hidden;
            }

            .error-box {
                background: linear-gradient(135deg, rgba(239, 68, 68, 0.15), rgba(220, 38, 38, 0.1));
                border: 1px solid rgba(239, 68, 68, 0.3);
                border-radius: var(--radius-lg);
                padding: 1.25rem;
                margin: 1.5rem 0;
                color: var(--accent-red);
                position: relative;
                overflow: hidden;
            }

            .info-box {
                background: linear-gradient(135deg, rgba(59, 130, 246, 0.15), rgba(37, 99, 235, 0.1));
                border: 1px solid rgba(59, 130, 246, 0.3);
                border-radius: var(--radius-lg);
                padding: 1.25rem;
                margin: 1.5rem 0;
                color: var(--accent-blue);
                position: relative;
                overflow: hidden;
            }

            /* 스피너 */
            .stSpinner > div {
                border-color: var(--accent-blue) !important;
            }

            /* 체크박스 */
            .stCheckbox > label > div:first-child {
                background-color: var(--card-bg) !important;
                border-color: var(--border-color) !important;
            }

            .stCheckbox > label > div:first-child[data-checked="true"] {
                background-color: var(--accent-blue) !important;
                border-color: var(--accent-blue) !important;
            }

            /* 슬라이더 */
            .stSlider > div > div > div > div {
                background-color: var(--accent-blue) !important;
            }

            /* 마크다운 */
            .stMarkdown {
                color: var(--text-primary);
                line-height: 1.6;
            }

            .stMarkdown a {
                color: var(--accent-blue);
                text-decoration: none;
                transition: color 0.3s ease;
            }

            .stMarkdown a:hover {
                color: var(--accent-purple);
                text-decoration: underline;
            }

            /* 반응형 디자인 */
            @media (max-width: 768px) {
                .main > div {
                    padding-left: 1rem;
                    padding-right: 1rem;
                }

                h1 {
                    font-size: 1.875rem;
                }

                h2 {
                    font-size: 1.5rem;
                }

                .stMetric {
                    padding: 1rem !important;
                }

                .stMetric [data-testid="metric-value"] {
                    font-size: 1.5rem !important;
                }

                .stTabs [data-baseweb="tab"] {
                    padding: 0.5rem 0.75rem;
                    font-size: 0.875rem;
                }
            }

            /* 로딩 상태 */
            .stSpinner {
                color: var(--accent-blue) !important;
            }

            /* 커스텀 스크롤바 */
            ::-webkit-scrollbar {
                width: 8px;
                height: 8px;
            }

            ::-webkit-scrollbar-track {
                background: var(--secondary-bg);
                border-radius: 4px;
            }

            ::-webkit-scrollbar-thumb {
                background: var(--border-color);
                border-radius: 4px;
                transition: background 0.3s ease;
            }

            ::-webkit-scrollbar-thumb:hover {
                background: var(--accent-blue);
            }
        </style>
        """, unsafe_allow_html=True)
    else:
        # 프로페셔널 라이트모드 트레이딩 테마
        st.markdown("""
        <style>
            /* 폰트 임포트 */
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

            /* 전역 루트 변수 */
            :root {
                --primary-bg: #FFFFFF;
                --secondary-bg: #F8FAFC;
                --tertiary-bg: #F1F5F9;
                --card-bg: #FFFFFF;
                --sidebar-bg: #F8FAFC;
                --text-primary: #1E293B;
                --text-secondary: #475569;
                --text-muted: #64748B;
                --accent-blue: #3B82F6;
                --accent-green: #10B981;
                --accent-red: #EF4444;
                --accent-orange: #F59E0B;
                --accent-purple: #8B5CF6;
                --border-color: #E2E8F0;
                --border-subtle: #F1F5F9;
                --shadow-sm: 0 1px 3px 0 rgba(0, 0, 0, 0.05), 0 1px 2px 0 rgba(0, 0, 0, 0.03);
                --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
                --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
                --radius-sm: 6px;
                --radius-md: 8px;
                --radius-lg: 12px;
                --radius-xl: 16px;
            }

            /* 메인 앱 컨테이너 */
            .stApp {
                background: linear-gradient(135deg, var(--primary-bg) 0%, var(--secondary-bg) 100%);
                color: var(--text-primary);
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
                min-height: 100vh;
            }

            /* 메인 콘텐츠 */
            .main > div {
                padding-top: 1.5rem;
                padding-bottom: 2rem;
                background: transparent;
            }

            /* 헤더 스타일링 */
            h1, h2, h3, h4, h5, h6 {
                color: var(--text-primary) !important;
                font-family: 'Inter', sans-serif;
                font-weight: 600;
                letter-spacing: -0.025em;
                line-height: 1.2;
            }

            h1 {
                font-size: 2.25rem;
                background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
                margin-bottom: 1.5rem;
            }

            h2 {
                font-size: 1.875rem;
                color: var(--text-primary) !important;
                margin-bottom: 1.25rem;
                border-bottom: 2px solid var(--border-subtle);
                padding-bottom: 0.5rem;
            }

            h3 {
                font-size: 1.5rem;
                color: var(--text-primary) !important;
                margin-bottom: 1rem;
            }

            /* 사이드바 */
            .stSidebar {
                background: var(--sidebar-bg) !important;
                border-right: 1px solid var(--border-color);
            }

            .stSidebar > div {
                background: var(--sidebar-bg) !important;
                padding-top: 2rem;
            }

            .stSidebar .stSelectbox label,
            .stSidebar .stRadio label,
            .stSidebar .stCheckbox label {
                color: var(--text-primary) !important;
                font-weight: 500;
            }

            .stSidebar hr {
                border-color: var(--border-color) !important;
                margin: 1.5rem 0;
            }

            /* 메트릭 카드 */
            .stMetric {
                background: var(--card-bg) !important;
                border: 1px solid var(--border-color) !important;
                border-radius: var(--radius-lg) !important;
                padding: 1.25rem !important;
                margin: 0.75rem 0 !important;
                box-shadow: var(--shadow-md);
                transition: all 0.3s ease;
                position: relative;
                overflow: hidden;
            }

            .stMetric::before {
                content: '';
                position: absolute;
                top: 0;
                left: 0;
                right: 0;
                height: 3px;
                background: linear-gradient(90deg, var(--accent-blue), var(--accent-purple));
            }

            .stMetric:hover {
                transform: translateY(-2px);
                box-shadow: var(--shadow-lg);
                border-color: var(--accent-blue);
            }

            .stMetric label {
                color: var(--text-secondary) !important;
                font-size: 0.875rem !important;
                font-weight: 500 !important;
                text-transform: uppercase !important;
                letter-spacing: 0.05em !important;
                margin-bottom: 0.5rem !important;
            }

            .stMetric [data-testid="metric-value"] {
                color: var(--text-primary) !important;
                font-size: 1.75rem !important;
                font-weight: 700 !important;
                font-family: 'JetBrains Mono', monospace !important;
                line-height: 1.2 !important;
            }

            .stMetric [data-testid="metric-delta"] {
                font-size: 0.875rem !important;
                font-weight: 600 !important;
                margin-top: 0.25rem !important;
            }

            /* 입력 컨트롤 */
            .stSelectbox label,
            .stMultiselect label,
            .stSlider label,
            .stNumberInput label,
            .stTextInput label {
                color: var(--text-primary) !important;
                font-weight: 500 !important;
                font-size: 0.875rem !important;
                margin-bottom: 0.5rem !important;
            }

            .stSelectbox > div > div,
            .stMultiselect > div > div,
            .stTextInput > div > div > input,
            .stNumberInput > div > div > input {
                background-color: var(--card-bg) !important;
                border: 1px solid var(--border-color) !important;
                border-radius: var(--radius-md) !important;
                color: var(--text-primary) !important;
                transition: all 0.3s ease;
            }

            .stSelectbox > div > div:hover,
            .stTextInput > div > div > input:hover,
            .stNumberInput > div > div > input:hover {
                border-color: var(--accent-blue) !important;
            }

            .stSelectbox > div > div:focus-within,
            .stTextInput > div > div > input:focus,
            .stNumberInput > div > div > input:focus {
                border-color: var(--accent-blue) !important;
                box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1) !important;
            }

            /* 버튼 */
            .stButton > button {
                background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
                border: none;
                border-radius: var(--radius-md);
                color: white;
                font-weight: 600;
                padding: 0.75rem 1.5rem;
                transition: all 0.3s ease;
                box-shadow: var(--shadow-md);
            }

            .stButton > button:hover {
                transform: translateY(-2px);
                box-shadow: var(--shadow-lg);
                background: linear-gradient(135deg, #2563EB, #7C3AED);
            }

            .stButton > button:active {
                transform: translateY(0);
            }

            /* 데이터프레임 */
            .stDataFrame {
                background-color: var(--card-bg) !important;
                border-radius: var(--radius-lg) !important;
                overflow: hidden;
                box-shadow: var(--shadow-md);
                border: 1px solid var(--border-color);
            }

            .stDataFrame table {
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.875rem;
            }

            .stDataFrame thead th {
                background-color: var(--tertiary-bg) !important;
                color: var(--text-primary) !important;
                font-weight: 600 !important;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                padding: 1rem !important;
                border-bottom: 2px solid var(--border-color) !important;
            }

            .stDataFrame tbody td {
                background-color: var(--card-bg) !important;
                color: var(--text-primary) !important;
                padding: 0.875rem 1rem !important;
                border-bottom: 1px solid var(--border-subtle) !important;
            }

            .stDataFrame tbody tr:hover td {
                background-color: var(--tertiary-bg) !important;
            }

            /* 탭 */
            .stTabs [data-baseweb="tab-list"] {
                gap: 0.5rem;
                background-color: var(--secondary-bg);
                border-radius: var(--radius-lg);
                padding: 0.5rem;
                margin-bottom: 2rem;
            }

            .stTabs [data-baseweb="tab"] {
                background-color: transparent;
                border-radius: var(--radius-md);
                color: var(--text-secondary);
                font-weight: 500;
                padding: 0.75rem 1.25rem;
                transition: all 0.3s ease;
                border: none;
            }

            .stTabs [data-baseweb="tab"]:hover {
                background-color: var(--tertiary-bg);
                color: var(--text-primary);
            }

            .stTabs [aria-selected="true"] {
                background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple)) !important;
                color: white !important;
                box-shadow: var(--shadow-md);
            }

            /* 익스팬더 */
            .stExpander {
                border: 1px solid var(--border-color) !important;
                border-radius: var(--radius-lg) !important;
                background-color: var(--card-bg) !important;
                margin: 1rem 0 !important;
                box-shadow: var(--shadow-sm);
            }

            .stExpander > div:first-child {
                background-color: var(--tertiary-bg) !important;
                border-bottom: 1px solid var(--border-color) !important;
                border-radius: var(--radius-lg) var(--radius-lg) 0 0 !important;
                padding: 1rem !important;
            }

            .stExpander label {
                color: var(--text-primary) !important;
                font-weight: 600 !important;
            }

            /* 알림 메시지 */
            .stAlert {
                border-radius: var(--radius-lg) !important;
                border: none !important;
                padding: 1rem 1.25rem !important;
                margin: 1rem 0 !important;
                font-weight: 500;
            }

            .stSuccess {
                background: linear-gradient(135deg, rgba(16, 185, 129, 0.1), rgba(5, 150, 105, 0.1)) !important;
                border-left: 4px solid var(--accent-green) !important;
                color: var(--accent-green) !important;
            }

            .stError {
                background: linear-gradient(135deg, rgba(239, 68, 68, 0.1), rgba(220, 38, 38, 0.1)) !important;
                border-left: 4px solid var(--accent-red) !important;
                color: var(--accent-red) !important;
            }

            .stWarning {
                background: linear-gradient(135deg, rgba(245, 158, 11, 0.1), rgba(217, 119, 6, 0.1)) !important;
                border-left: 4px solid var(--accent-orange) !important;
                color: var(--accent-orange) !important;
            }

            .stInfo {
                background: linear-gradient(135deg, rgba(59, 130, 246, 0.1), rgba(37, 99, 235, 0.1)) !important;
                border-left: 4px solid var(--accent-blue) !important;
                color: var(--accent-blue) !important;
            }

            /* 커스텀 박스 */
            .success-box {
                background: linear-gradient(135deg, rgba(16, 185, 129, 0.1), rgba(5, 150, 105, 0.05));
                border: 1px solid rgba(16, 185, 129, 0.2);
                border-radius: var(--radius-lg);
                padding: 1.25rem;
                margin: 1.5rem 0;
                color: var(--accent-green);
                position: relative;
                overflow: hidden;
            }

            .error-box {
                background: linear-gradient(135deg, rgba(239, 68, 68, 0.1), rgba(220, 38, 38, 0.05));
                border: 1px solid rgba(239, 68, 68, 0.2);
                border-radius: var(--radius-lg);
                padding: 1.25rem;
                margin: 1.5rem 0;
                color: var(--accent-red);
                position: relative;
                overflow: hidden;
            }

            .info-box {
                background: linear-gradient(135deg, rgba(59, 130, 246, 0.1), rgba(37, 99, 235, 0.05));
                border: 1px solid rgba(59, 130, 246, 0.2);
                border-radius: var(--radius-lg);
                padding: 1.25rem;
                margin: 1.5rem 0;
                color: var(--accent-blue);
                position: relative;
                overflow: hidden;
            }

            /* 스피너 */
            .stSpinner > div {
                border-color: var(--accent-blue) !important;
            }

            /* 체크박스 */
            .stCheckbox > label > div:first-child {
                background-color: var(--card-bg) !important;
                border-color: var(--border-color) !important;
            }

            .stCheckbox > label > div:first-child[data-checked="true"] {
                background-color: var(--accent-blue) !important;
                border-color: var(--accent-blue) !important;
            }

            /* 슬라이더 */
            .stSlider > div > div > div > div {
                background-color: var(--accent-blue) !important;
            }

            /* 마크다운 */
            .stMarkdown {
                color: var(--text-primary);
                line-height: 1.6;
            }

            .stMarkdown a {
                color: var(--accent-blue);
                text-decoration: none;
                transition: color 0.3s ease;
            }

            .stMarkdown a:hover {
                color: var(--accent-purple);
                text-decoration: underline;
            }

            /* 커스텀 스크롤바 */
            ::-webkit-scrollbar {
                width: 8px;
                height: 8px;
            }

            ::-webkit-scrollbar-track {
                background: var(--secondary-bg);
                border-radius: 4px;
            }

            ::-webkit-scrollbar-thumb {
                background: var(--border-color);
                border-radius: 4px;
                transition: background 0.3s ease;
            }

            ::-webkit-scrollbar-thumb:hover {
                background: var(--accent-blue);
            }

            /* 반응형 디자인 */
            @media (max-width: 768px) {
                .main > div {
                    padding-left: 1rem;
                    padding-right: 1rem;
                }

                h1 {
                    font-size: 1.875rem;
                }

                h2 {
                    font-size: 1.5rem;
                }

                .stMetric {
                    padding: 1rem !important;
                }

                .stMetric [data-testid="metric-value"] {
                    font-size: 1.5rem !important;
                }

                .stTabs [data-baseweb="tab"] {
                    padding: 0.5rem 0.75rem;
                    font-size: 0.875rem;
                }
            }
        </style>
        """, unsafe_allow_html=True)

apply_theme()

# 모바일 감지 함수
def detect_mobile():
    """모바일 디바이스 감지"""
    # JavaScript로 화면 크기 확인
    mobile_js = """
    <script>
    function checkMobile() {
        const isMobile = window.innerWidth <= 768;
        window.parent.postMessage({type: 'streamlit:setComponentValue', value: isMobile}, '*');
    }
    checkMobile();
    window.addEventListener('resize', checkMobile);
    </script>
    """
    # 간단한 방법으로 모바일 체크 (User-Agent 기반)
    try:
        import streamlit.web.server.server as server
        from streamlit.web.server.websocket_headers import _get_websocket_headers

        # 기본값은 데스크톱으로 가정
        return False
    except:
        return False

# 세션 상태 초기화
def initialize_session_state():
    """세션 상태 초기화"""
    if 'bot_status' not in st.session_state:
        st.session_state.bot_status = {}

    if 'selected_coins' not in st.session_state:
        st.session_state.selected_coins = ['BTC', 'ETH', 'XRP']

    if 'manual_positions' not in st.session_state:
        st.session_state.manual_positions = {}

    if 'realtime_logs' not in st.session_state:
        st.session_state.realtime_logs = []

    if 'custom_korean_names' not in st.session_state:
        st.session_state.custom_korean_names = {}

    if 'admin_authenticated' not in st.session_state:
        st.session_state.admin_authenticated = False

    if 'config_manager' not in st.session_state:
        st.session_state.config_manager = ConfigManager()

    if 'portfolio_manager' not in st.session_state:
        st.session_state.portfolio_manager = PortfolioManager()

    if 'korean_names' not in st.session_state:
        st.session_state.korean_names = KoreanNames()

    if 'bot_manager' not in st.session_state:
        st.session_state.bot_manager = BotManager()

    if 'risk_manager' not in st.session_state:
        st.session_state.risk_manager = RiskManager()

    if 'is_mobile' not in st.session_state:
        st.session_state.is_mobile = detect_mobile()

# 캡처 기능 함수들
def create_capture_button(section_name: str, data_dict: dict = None):
    """섹션별 캡처 버튼 생성"""
    col1, col2, col3 = st.columns([6, 1, 1])

    with col2:
        if st.button("📸", key=f"capture_{section_name}", help="현재 섹션 이미지 캡처"):
            capture_section_as_image(section_name, data_dict)

    with col3:
        if st.button("💾", key=f"download_{section_name}", help="데이터 다운로드"):
            download_section_data(section_name, data_dict)

def capture_section_as_image(section_name: str, data_dict: dict = None):
    """섹션을 이미지로 캡처"""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.success(f"📸 {section_name} 섹션 캡처 완료!")

        # 이미지 캡처를 위한 JavaScript 코드
        st.markdown(f"""
        <script>
        // 현재 섹션을 이미지로 캡처
        function captureSection() {{
            const mainContainer = document.querySelector('[data-testid="main-content-area"]');
            if (mainContainer && typeof html2canvas !== 'undefined') {{
                html2canvas(mainContainer, {{
                    backgroundColor: '#ffffff',
                    scale: 2,
                    logging: false,
                    useCORS: true,
                    scrollX: 0,
                    scrollY: 0
                }}).then(function(canvas) {{
                    const link = document.createElement('a');
                    link.download = '{section_name}_{timestamp}.png';
                    link.href = canvas.toDataURL('image/png', 1.0);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }});
            }} else {{
                // html2canvas 라이브러리 로드 후 재시도
                const script = document.createElement('script');
                script.src = 'https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js';
                script.onload = function() {{
                    captureSection();
                }};
                document.head.appendChild(script);
            }}
        }}

        // 즉시 실행
        setTimeout(captureSection, 100);
        </script>
        """, unsafe_allow_html=True)

    except Exception as e:
        st.error(f"이미지 캡처 중 오류 발생: {e}")

def capture_current_section(section_name: str, data_dict: dict = None):
    """현재 섹션 데이터를 캡처하여 저장"""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{section_name}_{timestamp}"

        # 캡처 데이터 생성
        capture_data = {
            'timestamp': timestamp,
            'section': section_name,
            'data': data_dict if data_dict else {},
            'url': 'localhost:8503'
        }

        # JSON 파일로 저장
        captures_dir = Path("captures")
        captures_dir.mkdir(exist_ok=True)

        with open(captures_dir / f"{filename}.json", 'w', encoding='utf-8') as f:
            json.dump(capture_data, f, ensure_ascii=False, indent=2, default=str)

        st.success(f"✅ {section_name} 데이터가 캡처되었습니다! (파일: {filename}.json)")

        # 다운로드 링크 제공
        json_str = json.dumps(capture_data, ensure_ascii=False, indent=2, default=str)
        b64 = base64.b64encode(json_str.encode('utf-8')).decode()
        href = f'<a href="data:application/json;base64,{b64}" download="{filename}.json">📥 JSON 파일 다운로드</a>'
        st.markdown(href, unsafe_allow_html=True)

    except Exception as e:
        st.error(f"캡처 중 오류 발생: {e}")

def download_section_data(section_name: str, data_dict: dict = None):
    """섹션 데이터를 CSV/Excel로 다운로드"""
    try:
        if not data_dict:
            st.warning("다운로드할 데이터가 없습니다.")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # DataFrame으로 변환 가능한 데이터 찾기
        for key, value in data_dict.items():
            if isinstance(value, pd.DataFrame) and not value.empty:
                csv = value.to_csv(index=False, encoding='utf-8-sig')
                b64 = base64.b64encode(csv.encode('utf-8-sig')).decode()
                filename = f"{section_name}_{key}_{timestamp}.csv"
                href = f'<a href="data:text/csv;base64,{b64}" download="{filename}">📊 {key} CSV 다운로드</a>'
                st.markdown(href, unsafe_allow_html=True)

    except Exception as e:
        st.error(f"다운로드 중 오류 발생: {e}")

def create_screenshot_button():
    """개선된 스크린샷 버튼"""
    if st.button("📷 전체 화면 캡처", help="현재 화면을 이미지로 저장"):
        # Streamlit 기본 이미지 캡처 방법 사용
        try:
            # 현재 페이지 상태를 이미지로 변환
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            st.success(f"📸 화면 캡처 완료! (시간: {timestamp})")
            st.info("💡 브라우저의 개발자 도구(F12) → Elements → body 우클릭 → 'Capture node screenshot'을 사용하여 전체 화면을 캡처할 수 있습니다.")

            # JavaScript를 통한 캡처 시도
            st.markdown(f"""
            <script>
            // html2canvas 라이브러리 동적 로드 및 캡처
            if (typeof html2canvas === 'undefined') {{
                const script = document.createElement('script');
                script.src = 'https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js';
                script.onload = function() {{
                    captureAndDownload();
                }};
                document.head.appendChild(script);
            }} else {{
                captureAndDownload();
            }}

            function captureAndDownload() {{
                html2canvas(document.body, {{
                    backgroundColor: '#ffffff',
                    scale: 1,
                    logging: false,
                    useCORS: true
                }}).then(function(canvas) {{
                    const link = document.createElement('a');
                    link.download = 'bithumb_dashboard_{timestamp}.png';
                    link.href = canvas.toDataURL('image/png');
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }}).catch(function(error) {{
                    console.log('캡처 오류:', error);
                }});
            }}
            </script>
            """, unsafe_allow_html=True)

        except Exception as e:
            st.error(f"캡처 중 오류 발생: {e}")
            st.info("수동 캡처: Ctrl+Shift+P (Windows) 또는 Cmd+Shift+P (Mac)을 눌러 스크린샷을 찍어보세요.")

# 메인 애플리케이션
def main():
    """메인 애플리케이션"""
    initialize_session_state()

    # 사이드바 - 서비스 선택
    st.sidebar.title("🚀 빗썸 자동매매 봇")
    st.sidebar.markdown("---")

    service_type = st.sidebar.radio(
        "서비스 선택",
        ["Trading Dashboard", "Admin Dashboard"],
        help="사용할 서비스를 선택하세요"
    )

    st.sidebar.markdown("---")

    # 캡처 기능
    st.sidebar.subheader("📸 캡처 & 다운로드")
    create_screenshot_button()
    st.sidebar.markdown("---")

    # 다크모드 토글
    dark_mode_toggle = st.sidebar.checkbox(
        "🌙 다크모드",
        value=st.session_state.dark_mode,
        help="다크모드를 켜거나 끕니다"
    )

    if dark_mode_toggle != st.session_state.dark_mode:
        st.session_state.dark_mode = dark_mode_toggle
        apply_theme()
        st.rerun()

    st.sidebar.markdown("---")

    # API 연결 상태 표시
    api_config = APIConfig()
    if api_config.is_configured():
        client = BithumbClient()
        if client.test_connection():
            st.sidebar.success("✅ API 연결 정상")
        else:
            st.sidebar.warning("⚠️ API 연결 실패")
    else:
        st.sidebar.error("❌ API 미설정")

    # 현재 시간 표시
    st.sidebar.info(f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 서비스별 라우팅
    if service_type == "Trading Dashboard":
        show_trading_dashboard()
    else:
        show_admin_dashboard()

def show_trading_dashboard():
    """Trading Dashboard 표시"""
    # 헤더 섹션
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
        padding: 1.5rem 2rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        box-shadow: var(--shadow-lg);
        color: white;
    ">
        <h1 style="
            margin: 0;
            font-size: 2.5rem;
            font-weight: 700;
            text-align: center;
            text-shadow: 0 2px 4px rgba(0,0,0,0.3);
            color: white !important;
            -webkit-text-fill-color: white !important;
        ">🚀 Professional Trading Dashboard</h1>
        <p style="
            text-align: center;
            margin: 0.5rem 0 0 0;
            font-size: 1.1rem;
            opacity: 0.9;
            font-weight: 400;
        ">전문적인 암호화폐 자동매매 대시보드</p>
    </div>
    """, unsafe_allow_html=True)

    # 탭 구성 (모바일 친화적)
    tab_names = [
        ("📊", "시장 현황"),
        ("🔤", "한글명"),
        ("💼", "포트폴리오"),
        ("📈", "차트 분석"),
        ("🎯", "전략 신호"),
        ("🏆", "추천 코인"),
        ("📋", "백테스팅"),
        ("🎛️", "지표 조정"),
        ("🚀", "실전투자"),
        ("🤖", "AI Agent"),
        ("❓", "도움말"),
        ("📜", "로그")
    ]

    # 모바일 체크
    is_mobile = st.session_state.get('is_mobile', False)

    if is_mobile:
        # 모바일에서는 간단한 탭 이름
        tab_labels = [f"{icon}" for icon, name in tab_names]
    else:
        # 데스크톱에서는 아이콘 + 이름
        tab_labels = [f"{icon} {name}" for icon, name in tab_names]

    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10, tab11, tab12 = st.tabs(tab_labels)

    with tab1:
        show_market_status()

    with tab2:
        show_korean_name_management()

    with tab3:
        show_portfolio_status()

    with tab4:
        show_chart_analysis()

    with tab5:
        show_strategy_signals()

    with tab6:
        show_recommended_coins()

    with tab7:
        show_backtesting()

    with tab8:
        show_indicator_tuning()

    with tab9:
        show_live_trading()

    with tab10:
        show_ai_agent()

    with tab11:
        show_help_manual()

    with tab12:
        show_realtime_logs()

def show_admin_dashboard():
    """Admin Dashboard 표시"""
    # 관리자 헤더
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, var(--accent-orange), var(--accent-red));
        padding: 1.5rem 2rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        box-shadow: var(--shadow-lg);
        color: white;
    ">
        <h1 style="
            margin: 0;
            font-size: 2.25rem;
            font-weight: 700;
            text-align: center;
            text-shadow: 0 2px 4px rgba(0,0,0,0.3);
            color: white !important;
            -webkit-text-fill-color: white !important;
        ">⚙️ Admin Dashboard</h1>
        <p style="
            text-align: center;
            margin: 0.5rem 0 0 0;
            font-size: 1.1rem;
            opacity: 0.9;
            font-weight: 400;
        ">시스템 관리 및 설정</p>
    </div>
    """, unsafe_allow_html=True)

    # 관리자 인증 확인
    if not st.session_state.admin_authenticated:
        show_admin_login()
        return

    # 탭 구성
    tab1, tab2, tab3 = st.tabs([
        "🔧 API 설정", "⚙️ 거래 설정", "📊 시스템 상태"
    ])

    with tab1:
        show_api_settings()

    with tab2:
        show_trading_settings()

    with tab3:
        show_system_status()

def show_admin_login():
    """관리자 로그인"""
    st.subheader("🔐 관리자 로그인")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        with st.form("admin_login"):
            username = st.text_input("사용자명", placeholder="관리자 ID를 입력하세요")
            password = st.text_input("비밀번호", type="password", placeholder="비밀번호를 입력하세요")

            submitted = st.form_submit_button("로그인", width='stretch')

            if submitted:
                if username in ADMIN_CREDENTIALS and ADMIN_CREDENTIALS[username] == password:
                    st.session_state.admin_authenticated = True
                    st.success("✅ 로그인 성공!")
                    st.rerun()
                else:
                    st.error("❌ 잘못된 인증 정보입니다.")

def show_market_status():
    """시장 현황 탭"""
    # 시장 데이터 준비
    market_data = {}
    if hasattr(st.session_state, 'cached_ticker_data') and st.session_state.cached_ticker_data:
        market_data = {
            'ticker_data': st.session_state.cached_ticker_data.to_dict() if hasattr(st.session_state.cached_ticker_data, 'to_dict') else st.session_state.cached_ticker_data,
            'last_update': str(getattr(st.session_state, 'ticker_last_updated', ''))
        }

    # 캡처 버튼
    create_capture_button("시장현황", market_data)

    # 섹션 헤더
    st.markdown("""
    <div style="
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: var(--shadow-sm);
    ">
        <h2 style="
            margin: 0 0 0.5rem 0;
            color: var(--text-primary) !important;
            font-size: 1.75rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        ">
            <span style="font-size: 1.5rem;">📊</span>
            마켓 대시보드
        </h2>
        <p style="
            margin: 0;
            color: var(--text-secondary);
            font-size: 0.95rem;
        ">실시간 시장 데이터와 상위 상승 코인 현황</p>
    </div>
    """, unsafe_allow_html=True)

    # 컨트롤 패널
    col1, col2, col3 = st.columns([2, 2, 6])
    with col1:
        if st.button("🔄 새로고침", key="market_refresh", use_container_width=True):
            st.rerun()

    with col2:
        auto_refresh = st.checkbox("자동 새로고침 (30초)", key="market_auto_refresh")

    # 효율적인 자동 새로고침 구현
    if auto_refresh:
        # 메타 태그를 사용한 자동 새로고침
        st.markdown("""
        <meta http-equiv="refresh" content="30">
        <div style="background-color: #f0f2f6; padding: 10px; border-radius: 5px; margin: 10px 0;">
            🔄 <strong>자동 새로고침 활성화</strong> - 30초마다 페이지가 자동으로 새로고침됩니다.
        </div>
        """, unsafe_allow_html=True)

    try:
        with st.spinner("시장 데이터 조회 중..."):
            # 최적화된 데이터 수집기 사용
            optimized_fetcher = get_optimized_fetcher()

            # 백그라운드 프리로딩 시작 (첫 로드시) - Streamlit 환경에서 안전하게 처리
            if 'preloader_started' not in st.session_state:
                try:
                    # Streamlit에서는 직접 asyncio.create_task 사용 불가
                    # 대신 성능 최적화를 위한 캐시 준비만 수행
                    optimized_fetcher.clear_cache("expired")  # 만료된 캐시 정리
                    st.session_state.preloader_started = True
                except Exception as e:
                    print(f"최적화 준비 실패: {e}")
                    st.session_state.preloader_started = True

            # 상위 상승 코인 조회 (캐시 활용)
            data_fetcher = DataFetcher()
            top_gainers = data_fetcher.fetch_top_gainers(10)

            if top_gainers:
                st.subheader("🔥 Top 10 상승 코인")

                # Top 5 메트릭 카드
                col1, col2, col3, col4, col5 = st.columns(5)
                cols = [col1, col2, col3, col4, col5]

                for i, coin in enumerate(top_gainers[:5]):
                    symbol = coin['symbol']
                    display_name = get_display_coin_name(symbol)
                    price = coin['closing_price']
                    change_rate = coin['change_rate_24h']

                    with cols[i]:
                        # 메트릭 표시
                        st.metric(
                            label=f"#{i+1} {display_name}",
                            value=f"{price:,.0f}원",
                            delta=f"{change_rate:+.2f}%"
                        )

                # 나머지 6-10위도 표시
                if len(top_gainers) > 5:
                    st.write("---")
                    col1, col2, col3, col4, col5 = st.columns(5)
                    cols = [col1, col2, col3, col4, col5]

                    for i, coin in enumerate(top_gainers[5:10]):
                        symbol = coin['symbol']
                        display_name = get_display_coin_name(symbol)
                        price = coin['closing_price']
                        change_rate = coin['change_rate_24h']

                        with cols[i]:
                            st.metric(
                                label=f"#{i+6} {display_name}",
                                value=f"{price:,.0f}원",
                                delta=f"{change_rate:+.2f}%"
                            )

                # 상세 테이블
                st.subheader("📈 상승 코인 상세")
                display_data = []

                for coin in top_gainers:
                    symbol = coin['symbol']
                    display_name = get_display_coin_name(symbol)

                    display_data.append({
                        '순위': len(display_data) + 1,
                        '코인': display_name,
                        '현재가': format_price(coin['closing_price']),
                        '24시간 변동률': f"{coin['change_rate_24h']:+.2f}%",
                        '24시간 거래량': f"{coin['volume_24h']:,.0f}원",
                        '심볼': symbol
                    })

                df = pd.DataFrame(display_data)

                # 변동률에 따른 스타일링
                def color_change_rate(val):
                    if val.startswith('+'):
                        return 'color: green'
                    elif val.startswith('-'):
                        return 'color: red'
                    return ''

                styled_df = df.style.map(color_change_rate, subset=['24시간 변동률'])
                st.dataframe(styled_df, width='stretch')

            else:
                st.warning("시장 데이터를 가져올 수 없습니다.")

    except Exception as e:
        st.error(f"시장 현황 조회 오류: {e}")

def show_korean_name_management():
    """한글명 관리 탭"""
    st.header("🔤 한글명 관리")

    korean_names = st.session_state.korean_names

    # 빗썸 API 자동 불러오기
    col1, col2 = st.columns([1, 3])

    with col1:
        if st.button("🔄 빗썸 API에서 자동 불러오기", type="primary"):
            with st.spinner("빗썸 API에서 한글명 가져오는 중..."):
                korean_names.clear_api_cache()
                api_names = korean_names.fetch_api_korean_names()

                if api_names:
                    st.success(f"✅ 빗썸 API에서 {len(api_names)}개 한글명을 성공적으로 가져왔습니다!")
                else:
                    st.error("❌ 빗썸 API에서 한글명을 가져오지 못했습니다.")

    with col2:
        st.info("💡 빗썸 API에서 대부분의 한글명이 자동으로 제공됩니다!")

    # 전체 코인 목록 조회
    try:
        with st.spinner("코인 목록 조회 중..."):
            all_coins = get_all_available_coins()

            if all_coins:
                # 통계 계산
                stats = korean_names.get_statistics(all_coins)

                # 통계 표시
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("전체 코인", stats['total'])
                with col2:
                    st.metric("API 자동", stats['api'], f"{stats['api']/stats['total']*100:.0f}%")
                with col3:
                    st.metric("한글명 완료", stats['total'] - stats['missing'])
                with col4:
                    st.metric("한글명 필요", stats['missing'])

                st.markdown("---")

                # 한글명이 없는 코인들 관리
                missing_names = korean_names.get_missing_korean_names(all_coins)

                if missing_names:
                    st.subheader(f"📝 한글명이 없는 코인 ({len(missing_names)}개)")

                    # 10개씩 나누어서 표시
                    chunks = [missing_names[i:i+10] for i in range(0, len(missing_names), 10)]

                    for chunk_idx, chunk in enumerate(chunks):
                        st.markdown(f"#### 📋 그룹 {chunk_idx + 1}")

                        for coin in chunk:
                            col1, col2, col3 = st.columns([2, 4, 1])

                            with col1:
                                st.text(coin)

                            with col2:
                                korean_input = st.text_input(
                                    "한글명",
                                    value="",
                                    placeholder="예: 비트코인, 이더리움...",
                                    key=f"korean_input_{coin}",
                                    label_visibility="collapsed"
                                )

                            with col3:
                                if st.button("💾", key=f"save_{coin}", help="저장"):
                                    if korean_input.strip():
                                        korean_names.add_custom_name(coin, korean_input.strip())
                                        st.success(f"✅ {coin} → {korean_input.strip()}")
                                        st.rerun()
                                    else:
                                        st.error("한글명을 입력하세요")

                # 저장된 커스텀 한글명 관리
                custom_names = korean_names.get_all_custom_names()
                if custom_names:
                    st.subheader("📝 저장된 커스텀 한글명")

                    for coin, name in custom_names.items():
                        col1, col2, col3 = st.columns([2, 4, 1])
                        with col1:
                            st.text(coin)
                        with col2:
                            st.text(f"→ {name}")
                        with col3:
                            if st.button("🗑️", key=f"del_custom_{coin}", help="삭제"):
                                korean_names.remove_custom_name(coin)
                                st.rerun()

            else:
                st.warning("코인 목록을 가져올 수 없습니다.")

    except Exception as e:
        st.error(f"한글명 관리 오류: {e}")

def show_portfolio_status():
    """포트폴리오 현황 탭"""
    # 포트폴리오 데이터 준비
    portfolio_data = {}
    if hasattr(st.session_state, 'cached_portfolio_data') and st.session_state.cached_portfolio_data:
        portfolio_data = {
            'krw_balance': st.session_state.cached_portfolio_data.get('krw_balance', 0),
            'total_portfolio_value': st.session_state.cached_portfolio_data.get('total_portfolio_value', 0),
            'total_coin_value': st.session_state.cached_portfolio_data.get('total_coin_value', 0),
            'coin_balances': st.session_state.cached_portfolio_data.get('coin_balances', {}),
            'update_time': str(st.session_state.cached_portfolio_data.get('update_time', '')),
            'api_success': st.session_state.cached_portfolio_data.get('api_success', False)
        }

    # 캡처 버튼
    create_capture_button("포트폴리오", portfolio_data)

    # 포트폴리오 헤더
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, var(--accent-green), var(--accent-blue));
        padding: 1.25rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        box-shadow: var(--shadow-md);
        color: white;
    ">
        <h2 style="
            margin: 0;
            color: white !important;
            font-size: 1.75rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        ">
            <span style="font-size: 1.5rem;">💼</span>
            포트폴리오 대시보드
        </h2>
        <p style="
            margin: 0.25rem 0 0 0;
            opacity: 0.9;
            font-size: 0.95rem;
        ">자산 현황 및 수익률 분석</p>
    </div>
    """, unsafe_allow_html=True)

    portfolio_manager = st.session_state.portfolio_manager

    # 포트폴리오 새로고침 버튼
    if st.button("🔄 포트폴리오 새로고침", key="portfolio_refresh"):
        st.cache_data.clear()
        st.rerun()

    try:
        # 현재 잔고 조회
        with st.spinner("포트폴리오 데이터 조회 중..."):
            balance_data = portfolio_manager.get_current_balance()
            performance_data = portfolio_manager.calculate_portfolio_performance()
            position_summary = portfolio_manager.get_position_summary()

        # 데모 모드 경고 표시
        if balance_data.get('demo_mode', False):
            st.warning(f"🎭 {balance_data.get('demo_note', '데모 포트폴리오')}")
        elif balance_data.get('fallback_mode', False):
            st.error(f"⚠️ {balance_data.get('error_note', '포트폴리오 로드 실패')}")
        elif not balance_data.get('api_success', False):
            st.info("📊 실시간 시세 기반 데모 포트폴리오가 표시됩니다.")

        # 성과 메트릭
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "총 자산",
                f"{balance_data['total_portfolio_value']:,.0f}원",
                f"{performance_data['total_return']:+,.0f}원"
            )

        with col2:
            st.metric(
                "수익률",
                f"{performance_data['total_return_pct']:+.2f}%",
                help="초기 자본 대비 총 수익률"
            )

        with col3:
            st.metric(
                "현금 잔고",
                f"{balance_data['krw_balance']:,.0f}원",
                help="사용 가능한 KRW 잔고"
            )

        with col4:
            st.metric(
                "보유 종목",
                f"{performance_data['active_positions']}개",
                help="현재 보유 중인 코인 종목 수"
            )

        st.markdown("---")

        # 포트폴리오 구성 차트
        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader("📊 포트폴리오 구성")
            pie_chart = DashboardComponents.create_portfolio_pie_chart(balance_data)
            st.plotly_chart(pie_chart, width='stretch')

        with col2:
            st.subheader("📈 성과 추이")
            trade_history = portfolio_manager.get_trade_history(50)
            performance_chart = DashboardComponents.create_performance_chart(trade_history)
            st.plotly_chart(performance_chart, width='stretch')

        # 포지션 상세
        if position_summary:
            st.subheader("📋 보유 포지션")
            DashboardComponents.display_position_table(position_summary)
        else:
            st.info("현재 보유 중인 포지션이 없습니다.")

        # 거래 내역 (실시간 업데이트)
        col1, col2 = st.columns([3, 1])
        with col1:
            st.subheader("📜 실시간 거래 내역")
        with col2:
            auto_refresh = st.checkbox("🔄 실시간 갱신", value=True)

        if trade_history:
            # 최신 거래 강조
            if len(trade_history) > 0:
                latest_trade = trade_history[-1]
                time_diff = (datetime.now() - latest_trade['timestamp']).total_seconds()

                if time_diff < 300:  # 5분 이내 거래
                    trade_type = "매수" if latest_trade['side'] == 'buy' else "매도"
                    st.success(f"🔥 최신 {trade_type}: {latest_trade['symbol']} {latest_trade['quantity']:.6f} @ {latest_trade['price']:,.0f}원 ({int(time_diff)}초 전)")

            DashboardComponents.display_trade_table(trade_history, limit=10)

            # 자동 새로고침
            if auto_refresh:
                time.sleep(2)
                st.rerun()
        else:
            st.info("아직 거래 내역이 없습니다.")

    except Exception as e:
        st.error(f"포트폴리오 조회 오류: {e}")

def show_chart_analysis():
    """차트 분석 탭"""
    # 차트 분석 헤더
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, var(--accent-purple), var(--accent-blue));
        padding: 1.25rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        box-shadow: var(--shadow-md);
        color: white;
    ">
        <h2 style="
            margin: 0;
            color: white !important;
            font-size: 1.75rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        ">
            <span style="font-size: 1.5rem;">📈</span>
            차트 분석 & 기술적 지표
        </h2>
        <p style="
            margin: 0.25rem 0 0 0;
            opacity: 0.9;
            font-size: 0.95rem;
        ">전문적인 차트 분석과 다양한 기술적 지표</p>
    </div>
    """, unsafe_allow_html=True)

    # 코인 선택 (포트폴리오 보유 코인만)
    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        try:
            # 포트폴리오에서 보유 중인 코인들 가져오기
            portfolio_manager = st.session_state.portfolio_manager
            portfolio_coins = []

            try:
                balance_data = portfolio_manager.get_current_balance()
                if balance_data and 'coin_balances' in balance_data:
                    # 다양한 필드명에 대응하여 보유 코인 추출
                    portfolio_coins = []
                    for coin, data in balance_data['coin_balances'].items():
                        # 여러 가능한 수량 필드명 확인
                        quantity = data.get('quantity', 0) or data.get('total_amount', 0) or data.get('amount', 0)
                        if quantity > 0:
                            portfolio_coins.append(coin)
            except Exception as e:
                st.warning(f"포트폴리오 데이터 조회 실패: {e}")

            if portfolio_coins:
                # 보유 코인이 있는 경우
                st.info(f"💼 포트폴리오 보유 코인 ({len(portfolio_coins)}개)")

                # ENA가 있으면 최우선으로 표시
                sorted_coins = portfolio_coins.copy()
                if 'ENA' in sorted_coins:
                    sorted_coins.remove('ENA')
                    sorted_coins.insert(0, 'ENA')

                selected_coin = st.selectbox(
                    "보유 코인 선택",
                    sorted_coins,
                    index=0,  # ENA가 있으면 ENA가 첫 번째
                    format_func=lambda x: f"⭐ {get_display_coin_name(x)} ({x})" if x == 'ENA' else f"{get_display_coin_name(x)} ({x})",
                    help="포트폴리오 보유 코인만 표시 (ENA 우선)"
                )
            else:
                # 보유 코인이 없는 경우 - 전체 코인 목록 제공
                st.warning("⚠️ 포트폴리오에 보유 중인 코인이 없습니다. 전체 코인 목록을 표시합니다.")
                available_coins = get_all_available_coins()
                if available_coins:
                    selected_coin = st.selectbox(
                        "코인 선택",
                        available_coins,
                        index=0 if 'BTC' not in available_coins else available_coins.index('BTC'),
                        format_func=lambda x: get_display_coin_name(x)
                    )
                else:
                    st.error("코인 목록을 가져올 수 없습니다.")
                    return
        except Exception as e:
            st.error(f"코인 목록 조회 오류: {e}")
            return

    with col2:
        timeframe = st.selectbox(
            "시간대",
            ["1m", "5m", "15m", "1h", "4h"],
            index=3  # 1h 기본 선택
        )

    with col3:
        period = st.number_input(
            "조회 기간",
            min_value=50,
            max_value=1000,
            value=200,
            step=50,
            help="조회할 캔들 개수"
        )

    # 지표 선택
    st.subheader("📊 표시할 지표 선택")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        show_rsi = st.checkbox("RSI", value=True)
        show_macd = st.checkbox("MACD", value=True)

    with col2:
        show_bollinger = st.checkbox("볼린저 밴드", value=True)
        show_ma = st.checkbox("이동평균선", value=True)

    with col3:
        show_volume = st.checkbox("거래량", value=True)
        show_stochastic = st.checkbox("스토캐스틱", value=True)

    with col4:
        show_obv = st.checkbox("OBV", value=False)
        show_vwap = st.checkbox("VWAP", value=False)

    # 데이터 조회 및 차트 생성
    try:
        with st.spinner(f"{get_display_coin_name(selected_coin)} 차트 데이터 조회 중..."):
            # 과거 데이터 조회
            chart_data = get_historical_data(selected_coin, timeframe, period)

            if chart_data is not None and not chart_data.empty:
                # 기술적 지표 추가
                chart_data_with_indicators = add_all_indicators(chart_data)

                # 지표 표시 옵션
                indicators = {
                    'rsi': show_rsi,
                    'macd': show_macd,
                    'bollinger': show_bollinger,
                    'moving_averages': show_ma,
                    'volume': show_volume,
                    'stochastic': show_stochastic,
                    'obv': show_obv,
                    'vwap': show_vwap
                }

                # 캔들스틱 차트 생성
                chart_title = f"{get_display_coin_name(selected_coin)} - {timeframe}"
                candlestick_chart = DashboardComponents.create_candlestick_chart(
                    chart_data_with_indicators,
                    title=chart_title,
                    indicators=indicators
                )

                st.plotly_chart(candlestick_chart, width='stretch')

                # 현재 지표 값 표시
                if len(chart_data_with_indicators) > 0:
                    st.subheader("📊 현재 지표 값")

                    latest_data = chart_data_with_indicators.iloc[-1]

                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        if 'rsi' in latest_data and not pd.isna(latest_data['rsi']):
                            rsi_value = latest_data['rsi']
                            rsi_status = "과매수" if rsi_value > 70 else "과매도" if rsi_value < 30 else "보통"
                            st.metric("RSI", f"{rsi_value:.2f}", rsi_status)

                    with col2:
                        if 'macd' in latest_data and not pd.isna(latest_data['macd']):
                            macd_value = latest_data['macd']
                            macd_signal = latest_data.get('macd_signal', 0)
                            macd_status = "상승" if macd_value > macd_signal else "하락"
                            st.metric("MACD", f"{macd_value:.6f}", macd_status)

                    with col3:
                        current_price = latest_data['close']
                        if 'bb_upper' in latest_data and 'bb_lower' in latest_data:
                            bb_upper = latest_data['bb_upper']
                            bb_lower = latest_data['bb_lower']
                            bb_position = (current_price - bb_lower) / (bb_upper - bb_lower) * 100
                            st.metric("BB 위치", f"{bb_position:.1f}%", "상단 근처" if bb_position > 80 else "하단 근처" if bb_position < 20 else "중간")

                    with col4:
                        if 'stoch_k' in latest_data and not pd.isna(latest_data['stoch_k']):
                            stoch_k = latest_data['stoch_k']
                            stoch_d = latest_data.get('stoch_d', 0)
                            if stoch_k > 80 or stoch_d > 80:
                                stoch_status = "과매수"
                            elif stoch_k < 20 or stoch_d < 20:
                                stoch_status = "과매도"
                            else:
                                stoch_status = "보통"
                            st.metric("스토캐스틱 %K", f"{stoch_k:.2f}", stoch_status)

            else:
                st.warning(f"{selected_coin} 데이터를 가져올 수 없습니다.")

    except Exception as e:
        st.error(f"차트 분석 오류: {e}")

def show_strategy_signals():
    """전략 신호 탭"""
    # 전략 신호 헤더
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, var(--accent-green), var(--accent-blue));
        padding: 1.25rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        box-shadow: var(--shadow-md);
        color: white;
    ">
        <h2 style="
            margin: 0;
            color: white !important;
            font-size: 1.75rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        ">
            <span style="font-size: 1.5rem;">🎯</span>
            포트폴리오 전략 신호
        </h2>
        <p style="
            margin: 0.25rem 0 0 0;
            opacity: 0.9;
            font-size: 0.95rem;
        ">보유 코인 중심의 매매 신호 분석</p>
    </div>
    """, unsafe_allow_html=True)

    # 포트폴리오 기반 코인 선택
    try:
        # 포트폴리오에서 보유 중인 코인들 가져오기
        portfolio_manager = st.session_state.portfolio_manager
        portfolio_coins = []

        try:
            balance_data = portfolio_manager.get_current_balance()
            if balance_data and 'coin_balances' in balance_data:
                # 디버그: 실제 포트폴리오 데이터 구조 확인
                print(f"포트폴리오 디버그 - 전체 데이터: {balance_data}")
                print(f"포트폴리오 디버그 - 코인 데이터 키들: {list(balance_data['coin_balances'].keys())}")

                # 다양한 필드명에 대응하여 보유 코인 추출
                portfolio_coins = []
                for coin, data in balance_data['coin_balances'].items():
                    # 여러 가능한 수량 필드명 확인
                    quantity = data.get('quantity', 0) or data.get('total_amount', 0) or data.get('amount', 0)
                    if quantity > 0:
                        portfolio_coins.append(coin)
                        print(f"포트폴리오 디버그 - {coin}: 수량={quantity}")

                print(f"포트폴리오 디버그 - 추출된 코인들: {portfolio_coins}")
        except Exception as e:
            st.warning(f"포트폴리오 데이터 조회 실패: {e}")
            print(f"포트폴리오 조회 오류 상세: {e}")

        if portfolio_coins:
            # 보유 코인이 있는 경우
            st.info(f"💼 포트폴리오 보유 코인 기반 분석 ({len(portfolio_coins)}개)")

            # ENA가 있으면 최우선으로 표시
            sorted_coins = portfolio_coins.copy()
            if 'ENA' in sorted_coins:
                sorted_coins.remove('ENA')
                sorted_coins.insert(0, 'ENA')

            # 모든 보유 코인을 기본 선택
            selected_coins = st.multiselect(
                "분석할 보유 코인 선택",
                sorted_coins,
                default=sorted_coins,  # 모든 보유 코인을 기본 선택 (ENA 우선)
                format_func=lambda x: f"⭐ {get_display_coin_name(x)} ({x})" if x == 'ENA' else f"{get_display_coin_name(x)} ({x})",
                help="포트폴리오에서 보유 중인 코인들을 분석합니다 (ENA 우선 표시)"
            )
        else:
            # 보유 코인이 없는 경우
            st.warning("⚠️ 포트폴리오에 보유 중인 코인이 없습니다. 인기 코인으로 분석합니다.")
            available_coins = get_all_available_coins()
            if not available_coins:
                st.error("코인 목록을 가져올 수 없습니다.")
                return

            default_coins = ['BTC', 'ETH', 'XRP'] if all(coin in available_coins for coin in ['BTC', 'ETH', 'XRP']) else available_coins[:3]
            selected_coins = st.multiselect(
                "분석할 코인 선택",
                available_coins,
                default=default_coins,
                format_func=lambda x: get_display_coin_name(x),
                help="포트폴리오가 비어있어 인기 코인들을 기본 선택했습니다"
            )

        if not selected_coins:
            st.warning("분석할 코인을 선택해주세요.")
            return

        # 시간대 선택
        timeframe = st.selectbox(
            "분석 시간대",
            ["1h", "4h"],
            index=0,
            help="신호 분석에 사용할 시간대"
        )

        # 향상된 전략별 신호 분석 (신뢰성 시스템 통합)
        try:
            from src.core.enhanced_trading_system import get_enhanced_trading_system
            enhanced_system = get_enhanced_trading_system()
            st.success("🔒 향상된 신뢰성 시스템 활성화됨")
        except ImportError:
            # 기존 시스템으로 폴백
            strategies = TradingStrategies()
            enhanced_system = None
            st.info("기본 전략 시스템 사용 중")

        with st.spinner("고신뢰도 전략 신호 분석 중..."):
            signal_results = {}
            reliability_scores = {}

            for coin in selected_coins:
                try:
                    # 과거 데이터 조회
                    data = get_historical_data(coin, timeframe, 100)

                    if data is not None and not data.empty:
                        if enhanced_system:
                            # 향상된 시스템 사용
                            decision = enhanced_system.analyze_trading_opportunity(coin, data)

                            # decision이 올바른 객체인지 확인
                            if hasattr(decision, 'confidence') and hasattr(decision, 'strategy_weights'):
                                signal_results[coin] = {
                                    'decision': decision,
                                    'confidence': decision.confidence,
                                    'strategy_weights': decision.strategy_weights,
                                    'technical_signals': getattr(decision, 'technical_signals', {}),
                                    'risk_assessment': getattr(decision, 'risk_assessment', {})
                                }
                            else:
                                # fallback to basic system
                                all_signals = strategies.get_all_strategy_signals(data)
                                signal_results[coin] = all_signals
                        else:
                            # 기존 전략 시스템 사용
                            all_signals = strategies.get_all_strategy_signals(data)
                            signal_results[coin] = all_signals

                except Exception as e:
                    st.warning(f"{coin} 신호 분석 오류: {e}")

            if signal_results:
                # 향상된 신호 요약 테이블
                st.subheader("📊 고신뢰도 전략 신호 요약")

                summary_data = []

                for coin, result in signal_results.items():
                    display_name = get_display_coin_name(coin)

                    if enhanced_system and 'decision' in result and hasattr(result['decision'], 'action'):
                        # 향상된 시스템 결과
                        decision = result['decision']
                        try:
                            row = {
                                '코인': f"⭐ {display_name}" if coin == 'ENA' else display_name,
                                '추천': getattr(decision, 'action', 'HOLD'),
                                '신뢰도': f"{getattr(decision, 'confidence', 0):.1f}%",
                                '예상수익': f"{decision.expected_return:+.1f}%" if hasattr(decision, 'expected_return') and decision.expected_return and not pd.isna(decision.expected_return) else "정보없음",
                                '리스크': getattr(decision, 'risk_level', '중간'),
                                '주요전략': getattr(decision, 'main_strategy', '복합전략'),
                                '포지션크기': f"{getattr(decision, 'position_size', 0):.1f}%"
                            }
                        except Exception as e:
                            # fallback to basic display
                            row = {
                                '코인': f"⭐ {display_name}" if coin == 'ENA' else display_name,
                                '추천': 'HOLD',
                                '신뢰도': '0.0%',
                                '예상수익': '정보없음',
                                '리스크': '중간',
                                '주요전략': '오류',
                                '포지션크기': '0.0%'
                            }
                    else:
                        # 기존 시스템 결과 - 종합 추천 계산
                        total_signal_score = 0
                        valid_signals = 0
                        strategy_details = {}

                        for strategy_name, signal_info in result.items():
                            # signal_info가 딕셔너리인지 확인
                            if isinstance(signal_info, dict):
                                signal = signal_info.get('signal', 0)
                            elif isinstance(signal_info, (int, float)):
                                signal = signal_info
                            else:
                                signal = 0

                            if signal > 0:
                                signal_text = "🟢 매수"
                                total_signal_score += 1
                            elif signal < 0:
                                signal_text = "🔴 매도"
                                total_signal_score -= 1
                            else:
                                signal_text = "⚪ 중립"

                            strategy_details[strategy_name] = signal_text
                            valid_signals += 1

                        # 종합 추천 결정 (개선된 로직)
                        if valid_signals > 0:
                            avg_signal = total_signal_score / valid_signals
                            signal_strength = abs(avg_signal)
                            signal_consensus = signal_strength  # 신호 일치도

                            # 더 민감하고 현실적인 임계값 적용
                            if avg_signal > 0.2:  # 20% 이상 매수 신호
                                recommendation = "🟢 매수"
                                confidence = min(90, 65 + signal_strength * 30)
                            elif avg_signal < -0.2:  # 20% 이상 매도 신호
                                recommendation = "🔴 매도"
                                confidence = min(90, 65 + signal_strength * 30)
                            elif avg_signal > 0:  # 약한 매수 신호
                                recommendation = "🟡 약매수"
                                confidence = 45 + signal_strength * 15
                            elif avg_signal < 0:  # 약한 매도 신호
                                recommendation = "🟠 약매도"
                                confidence = 45 + signal_strength * 15
                            else:
                                recommendation = "⚪ 보유"
                                confidence = 40

                            # 신호 합의도가 높으면 신뢰도 증가
                            if signal_consensus > 0.8:
                                confidence = min(95, confidence + 10)
                        else:
                            recommendation = "⚪ 보유"
                            confidence = 0

                        # 주요 전략 찾기 (더 구체적으로)
                        buy_signals = sum(1 for details in strategy_details.values() if "매수" in details)
                        sell_signals = sum(1 for details in strategy_details.values() if "매도" in details)

                        # 가장 강한 신호를 보이는 전략 찾기
                        strong_strategies = []
                        for strategy_name, signal_text in strategy_details.items():
                            if "매수" in signal_text or "매도" in signal_text:
                                strong_strategies.append(strategy_name)

                        if strong_strategies:
                            main_strategy = ", ".join(strong_strategies[:2])  # 최대 2개 표시
                        elif buy_signals > sell_signals:
                            main_strategy = "매수 우세"
                        elif sell_signals > buy_signals:
                            main_strategy = "매도 우세"
                        else:
                            main_strategy = "관망"

                        # 리스크 평가
                        if signal_strength > 0.8:
                            risk_level = "높음"
                        elif signal_strength > 0.4:
                            risk_level = "보통"
                        else:
                            risk_level = "낮음"

                        # 예상 수익 추정
                        if avg_signal > 0.5:
                            expected_return = "3-5%"
                        elif avg_signal > 0.2:
                            expected_return = "1-3%"
                        elif avg_signal < -0.5:
                            expected_return = "-3~-5%"
                        elif avg_signal < -0.2:
                            expected_return = "-1~-3%"
                        else:
                            expected_return = "±1%"

                        row = {
                            '코인': f"⭐ {display_name}" if coin == 'ENA' else display_name,
                            '추천': recommendation,
                            '신뢰도': f"{confidence:.1f}%",
                            '예상수익': expected_return,
                            '리스크': risk_level,
                            '주요전략': main_strategy,
                            '포지션크기': f"{max(0, avg_signal * 25):.1f}%" if avg_signal > 0 else "0.0%"
                        }

                        # 전략별 상세 정보도 추가
                        row.update(strategy_details)

                    summary_data.append(row)

                df = pd.DataFrame(summary_data)
                st.dataframe(df, width='stretch')

                # 개별 코인 상세 분석
                st.subheader("📈 개별 코인 상세 분석")

                for coin in selected_coins:
                    if coin in signal_results:
                        with st.expander(f"{get_display_coin_name(coin)} 상세 신호"):
                            signals = signal_results[coin]

                            for strategy_name, signal_info in signals.items():
                                st.write(f"**{strategy_name}**")

                                # signal_info가 딕셔너리인지 확인
                                if isinstance(signal_info, dict):
                                    signal = signal_info.get('signal', 0)
                                    reason = signal_info.get('reason', '정보 없음')
                                elif isinstance(signal_info, (int, float)):
                                    signal = signal_info
                                    reason = '기본 신호'
                                else:
                                    signal = 0
                                    reason = '정보 없음'

                                if signal > 0:
                                    st.success(f"매수 신호: {reason}")
                                elif signal < 0:
                                    st.error(f"매도 신호: {reason}")
                                else:
                                    st.info(f"중립: {reason}")

                                # 복합 전략 상세 정보
                                if strategy_name == '복합 전략' and isinstance(signal_info, dict):
                                    confidence = signal_info.get('confidence', 0)
                                    signal_details = signal_info.get('signal_details', {})

                                    if confidence > 0:
                                        st.write(f"신뢰도: {confidence:.1f}%")

                                    if signal_details:
                                        st.write("개별 지표:")
                                        for indicator, status in signal_details.items():
                                            st.write(f"- {indicator}: {status}")

                                st.markdown("---")

            else:
                st.warning("분석할 수 있는 신호가 없습니다.")

    except Exception as e:
        st.error(f"전략 신호 분석 오류: {e}")

def show_recommended_coins():
    """향상된 AI 추천 코인 탭"""
    # AI 추천 데이터 준비
    recommendation_data = {}
    if hasattr(st.session_state, 'recommendation_results') and st.session_state.recommendation_results:
        recommendation_data = {
            'results': st.session_state.recommendation_results,
            'last_analysis': str(getattr(st.session_state, 'last_recommendation_time', ''))
        }

    # 캡처 버튼
    create_capture_button("AI추천코인", recommendation_data)

    # AI 추천 헤더
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, var(--accent-gold), var(--accent-orange));
        padding: 1.25rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        box-shadow: var(--shadow-md);
        color: white;
    ">
        <h2 style="
            margin: 0;
            color: white !important;
            font-size: 1.75rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        ">
            <span style="font-size: 1.5rem;">🏆</span>
            AI 고신뢰도 추천 코인
        </h2>
        <p style="
            margin: 0.25rem 0 0 0;
            opacity: 0.9;
            font-size: 0.95rem;
        ">다중 지표 분석과 신뢰도 검증 기반 추천</p>
    </div>
    """, unsafe_allow_html=True)

    # 분석 타입 선택 버튼들
    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        if st.button("📈 장기 투자 추천 TOP10", key="long_term", help="모멘텀과 트렌드 중심 분석 (1-6개월)"):
            analyze_recommendations("long_term")

    with col2:
        if st.button("⚡ 단기 투자 추천 TOP10", key="short_term", help="기술적 분석과 거래량 중심 (1-4주)"):
            analyze_recommendations("short_term")

    with col3:
        if st.button("🎯 종합 추천 분석", key="general", help="균형잡힌 종합 분석"):
            analyze_recommendations("general")

    # 추천 결과 표시
    if 'recommendation_results' in st.session_state and st.session_state.recommendation_results:
        display_recommendation_results(st.session_state.recommendation_results)

def analyze_recommendations(analysis_type: str):
    """추천 분석 실행"""
    with st.spinner(f"🔍 {'장기' if analysis_type == 'long_term' else '단기' if analysis_type == 'short_term' else '종합'} 투자 관점으로 AI가 시장을 분석하고 있습니다..."):
        try:
            # Enhanced Coin Recommender 직접 사용
            from src.agents.enhanced_coin_recommender import EnhancedCoinRecommender
            recommender = EnhancedCoinRecommender()
            enhanced_system = True  # 플래그로 사용
            st.success("✅ Enhanced AI 추천 시스템 활성화!")
        except ImportError as e:
            st.warning(f"Enhanced 추천 시스템을 로드할 수 없습니다: {e}")
            st.info("💡 해결책: `pip install scipy` 실행 후 페이지를 새로고침하세요")
            enhanced_system = False

        data_fetcher = DataFetcher()
        # 상위 거래량 코인들 분석
        top_coins = data_fetcher.fetch_top_coins_by_volume(30)

        if not top_coins:
            st.error("추천할 코인 데이터를 가져올 수 없습니다.")
            return

        try:
            if enhanced_system:
                # 향상된 AI 시스템 사용
                coin_symbols = [coin['symbol'] for coin in top_coins]
                market_data = {}

                for coin_data in top_coins:
                    symbol = coin_data['symbol']
                    try:
                        historical_data = get_historical_data(symbol, "1h", 100)
                        if historical_data is not None and not historical_data.empty:
                            market_data[symbol] = historical_data
                    except:
                        continue

                # 이미 위에서 import됨
                if analysis_type == "long_term":
                    coin_scores = recommender.get_long_term_recommendations(coin_symbols, market_data, 10)
                elif analysis_type == "short_term":
                    coin_scores = recommender.get_short_term_recommendations(coin_symbols, market_data, 10)
                else:  # general
                    coin_scores, _ = recommender.analyze_and_recommend_coins(coin_symbols, market_data)
                    coin_scores = coin_scores[:10]

                st.session_state.recommendation_results = {
                    'type': analysis_type,
                    'coins': coin_scores,
                    'timestamp': time.time()
                }

            else:
                # 기본 시스템 fallback
                st.warning("Enhanced AI 시스템을 사용할 수 없어 기본 분석을 사용합니다.")
                recommendations = []
                strategies = TradingStrategies()
                analyzed_count = 0
                error_count = 0

                for coin_data in top_coins[:20]:  # 더 많은 코인 분석
                    symbol = coin_data['symbol']
                    try:
                        historical_data = get_historical_data(symbol, "1h", 100)
                        if historical_data is not None and not historical_data.empty:
                            analysis = strategies.analyze_symbol(symbol, historical_data)
                            analyzed_count += 1

                            # 기준 완화: BUY 신호가 없어도 중립적인 경우 포함
                            if analysis:
                                recommendation = analysis.get('recommendation', 'NEUTRAL')
                                confidence = analysis.get('confidence', 50)

                                # BUY 신호이거나 중립에서 confidence가 45 이상인 경우 추천
                                if recommendation == 'BUY' or (recommendation in ['NEUTRAL', 'HOLD'] and confidence >= 45):
                                    recommendations.append({
                                        'symbol': symbol,
                                        'display_name': get_display_coin_name(symbol),
                                        'score': confidence,
                                        'reason': analysis.get('reason', '기술적 분석'),
                                        'recommendation': recommendation
                                    })
                    except Exception as e:
                        error_count += 1
                        continue

                # 분석 결과 정보 표시
                st.info(f"분석 완료: {analyzed_count}개 코인 분석, {len(recommendations)}개 추천, {error_count}개 오류")

                st.session_state.recommendation_results = {
                    'type': analysis_type,
                    'basic_recommendations': recommendations,
                    'timestamp': time.time()
                }

        except Exception as e:
            st.error(f"추천 분석 중 오류 발생: {e}")

def display_recommendation_results(results):
    """추천 결과 표시"""
    import time

    analysis_type = results.get('type', 'general')
    type_labels = {
        'long_term': '📈 장기 투자 추천',
        'short_term': '⚡ 단기 투자 추천',
        'general': '🎯 종합 추천'
    }

    st.subheader(f"{type_labels.get(analysis_type, '🎯 추천')} 결과")

    # 결과 표시 시간
    if 'timestamp' in results:
        analysis_time = time.strftime('%H:%M:%S', time.localtime(results['timestamp']))
        st.caption(f"분석 시간: {analysis_time}")

    if 'coins' in results:
        # Enhanced 결과 표시
        coins = results['coins']
        if coins:
            for i, coin in enumerate(coins):
                with st.expander(f"#{i+1} {coin.symbol} - {get_display_coin_name(coin.symbol)} (점수: {coin.total_score:.1f})", expanded=(i < 3)):
                    col1, col2 = st.columns([1, 1])

                    with col1:
                        st.metric("총점", f"{coin.total_score:.1f}")
                        st.metric("기술적 분석", f"{coin.technical_score:.1f}")
                        st.metric("거래량", f"{coin.volume_score:.1f}")

                    with col2:
                        st.metric("모멘텀", f"{coin.momentum_score:.1f}")
                        st.metric("리스크", f"{coin.risk_score:.1f}")
                        st.metric("신뢰도", f"{coin.reliability_score:.1f}")

                    if hasattr(coin, 'bullish_factors') and coin.bullish_factors:
                        st.write("**긍정 요인:**")
                        for factor in coin.bullish_factors[:3]:
                            st.write(f"• {factor}")

                    if hasattr(coin, 'bearish_factors') and coin.bearish_factors:
                        st.write("**주의 요인:**")
                        for factor in coin.bearish_factors[:2]:
                            st.write(f"• {factor}")
        else:
            st.info("추천할 만한 코인을 찾지 못했습니다.")

    elif 'basic_recommendations' in results:
        # 기본 결과 표시
        recommendations = results['basic_recommendations']
        if recommendations:
            for i, rec in enumerate(recommendations):
                st.write(f"#{i+1} **{rec['display_name']}** ({rec['symbol']}) - 점수: {rec['score']:.1f}")
                st.caption(f"근거: {rec['reason']}")
        else:
            st.info("추천할 만한 코인을 찾지 못했습니다.")

def show_indicator_tuning():
    """지표 조정 탭"""
    # 코인 선택
    try:
        portfolio_manager = st.session_state.portfolio_manager
        portfolio_coins = []

        try:
            balance_data = portfolio_manager.get_current_balance()
            if balance_data and 'coin_balances' in balance_data:
                for coin, data in balance_data['coin_balances'].items():
                    quantity = data.get('quantity', 0) or data.get('total_amount', 0) or data.get('amount', 0)
                    if quantity > 0:
                        portfolio_coins.append(coin)
        except Exception as e:
            st.warning(f"포트폴리오 조회 중 오류: {e}")

        # 코인 선택 UI
        if portfolio_coins:
            # ENA 우선 정렬
            sorted_coins = portfolio_coins.copy()
            if 'ENA' in sorted_coins:
                sorted_coins.remove('ENA')
                sorted_coins.insert(0, 'ENA')

            selected_coin = st.selectbox(
                "조정할 코인 선택",
                sorted_coins,
                index=0,
                format_func=lambda x: f"⭐ {get_display_coin_name(x)} ({x})" if x == 'ENA' else f"{get_display_coin_name(x)} ({x})",
                help="포트폴리오 보유 코인에서 지표를 조정할 코인을 선택하세요"
            )
        else:
            # 포트폴리오가 비어있으면 기본 코인들
            available_coins = get_all_available_coins()
            if available_coins:
                default_coins = ['BTC', 'ETH', 'ENA', 'XRP', 'ADA']
                coin_options = [coin for coin in default_coins if coin in available_coins]
                if not coin_options:
                    coin_options = available_coins[:5]

                selected_coin = st.selectbox(
                    "조정할 코인 선택",
                    coin_options,
                    format_func=lambda x: get_display_coin_name(x)
                )
            else:
                st.error("코인 목록을 가져올 수 없습니다.")
                return

        # 데이터 조회
        if selected_coin:
            with st.spinner(f"{selected_coin} 데이터 조회 중..."):
                data = get_historical_data(selected_coin, "1h", 500)  # 최근 500시간 데이터

                if data is not None and not data.empty:
                    # 세션 상태 초기화
                    indicator_tuning_ui.initialize_session_state()
                    # 지표 조정 UI 표시
                    indicator_tuning_ui.show_indicator_tuning_interface(data, selected_coin)
                else:
                    st.error(f"{selected_coin} 데이터를 가져올 수 없습니다.")

    except Exception as e:
        st.error(f"지표 조정 화면 로드 오류: {e}")

def show_backtesting():
    """백테스팅 탭"""
    st.header("📋 백테스팅")

    # 백테스팅 설정
    col1, col2 = st.columns([1, 1])

    with col1:
        try:
            available_coins = get_all_available_coins()
            if available_coins:
                selected_coin = st.selectbox(
                    "백테스팅 코인",
                    available_coins,
                    index=0 if 'BTC' not in available_coins else available_coins.index('BTC'),
                    format_func=lambda x: get_display_coin_name(x)
                )
            else:
                st.error("코인 목록을 가져올 수 없습니다.")
                return
        except Exception as e:
            st.error(f"코인 목록 조회 오류: {e}")
            return

    with col2:
        test_period = st.selectbox(
            "백테스팅 기간",
            [7, 14, 30, 60, 90],
            index=2,
            format_func=lambda x: f"{x}일"
        )

    # 초기 자본 설정
    col1, col2 = st.columns([1, 1])

    with col1:
        initial_capital = st.number_input(
            "초기 자본 (원)",
            min_value=1000000,
            max_value=100000000,
            value=10000000,
            step=1000000,
            format="%d"
        )

    with col2:
        strategy_to_test = st.selectbox(
            "테스트할 전략",
            ["전체 전략 비교", "Buy & Hold", "RSI 전략", "MACD 전략", "Bollinger Bands 전략", "복합 전략", "변동성 돌파 전략"]
        )

    # 백테스팅 실행
    if st.button("백테스팅 실행", type="primary"):
        with st.spinner(f"{selected_coin} {strategy_to_test} 백테스팅 실행 중..."):
            try:
                # 데이터 가져오기
                backtest_data = get_historical_data(selected_coin, "1h", test_period * 24)

                if backtest_data is None or backtest_data.empty:
                    st.error(f"{selected_coin} 백테스팅 데이터를 가져올 수 없습니다.")
                    return

                # 백테스팅 엔진
                backtest_engine = BacktestEngine(initial_capital=initial_capital)

                if strategy_to_test == "전체 전략 비교":
                    # 모든 전략 비교
                    strategies = ["RSI 전략", "MACD 전략", "Bollinger Bands 전략", "복합 전략", "변동성 돌파 전략"]

                    results = {}
                    for strategy in strategies:
                        try:
                            result = backtest_engine.run_strategy_backtest(backtest_data, strategy, test_period * 24, symbol=selected_coin)
                            results[strategy] = result
                        except Exception as e:
                            results[strategy] = {'error': str(e)}

                    # 결과 표시
                    if results:
                        st.subheader("📈 전략별 백테스팅 결과")

                        # 성과 요약 테이블
                        summary_data = []
                        for strategy_name, result in results.items():
                            if not result.get('error'):
                                summary_data.append({
                                    '전략': strategy_name,
                                    '수익률': f"{result.get('return_pct', 0):+.2f}%",
                                    '최종자본': f"{result.get('final_capital', 0):,.0f}원",
                                    '거래횟수': result.get('trades', 0),
                                    '승률': f"{result.get('win_rate', 0):.1f}%",
                                    '최대낙폭': f"{result.get('max_drawdown', 0):.2f}%"
                                })

                        if summary_data:
                            st.dataframe(pd.DataFrame(summary_data), use_container_width=True)
                else:
                    # 단일 전략 백테스팅
                    result = backtest_engine.run_strategy_backtest(backtest_data, strategy_to_test, test_period * 24, symbol=selected_coin)

                    if result.get('return_pct') is not None:
                        st.subheader(f"📈 {strategy_to_test} 백테스팅 결과")

                        # 성과 메트릭
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("총 수익률", f"{result['return_pct']:+.2f}%")
                        with col2:
                            st.metric("최종 자본", f"{result['final_capital']:,.0f}원")
                        with col3:
                            st.metric("거래 횟수", result.get('trades', 0))
                        with col4:
                            st.metric("승률", f"{result.get('win_rate', 0):.1f}%")

            except Exception as e:
                st.error(f"백테스팅 실행 오류: {e}")

def show_trading_signals():
    """트레이딩 신호 탭"""
    st.header("📊 트레이딩 신호")
    st.info("트레이딩 신호 기능을 구현 중입니다.")

# 중복 함수 제거됨

def show_portfolio():
    """포트폴리오 탭"""
    st.header("💼 포트폴리오")
    st.info("포트폴리오 기능을 구현 중입니다.")

def show_admin():
    """관리자 탭"""
    st.header("⚙️ 관리자 설정")
    st.info("관리자 기능을 구현 중입니다.")


# 다음 함수는 이미 위에 정의되어 있으므로 제거됨
# def show_backtesting():
    """백테스팅 탭"""
    st.header("📋 백테스팅")

    # 백테스팅 설정
    col1, col2 = st.columns([1, 1])

    with col1:
        try:
            available_coins = get_all_available_coins()
            if available_coins:
                selected_coin = st.selectbox(
                    "백테스팅 코인",
                    available_coins,
                    index=0 if 'BTC' not in available_coins else available_coins.index('BTC'),
                    format_func=lambda x: get_display_coin_name(x)
                )
            else:
                st.error("코인 목록을 가져올 수 없습니다.")
                return
        except Exception as e:
            st.error(f"코인 목록 조회 오류: {e}")
            return

    with col2:
        test_period = st.slider(
            "백테스팅 기간 (일)",
            min_value=7,
            max_value=365,
            value=30,
            step=7
        )

    col1, col2 = st.columns([1, 1])

    with col1:
        initial_capital = st.number_input(
            "초기 자본 (원)",
            min_value=1000000,
            max_value=100000000,
            value=10000000,
            step=1000000,
            format="%d"
        )

    with col2:
        strategy_to_test = st.selectbox(
            "테스트할 전략",
            ["전체 전략 비교", "Buy & Hold", "RSI 전략", "MACD 전략", "Bollinger Bands 전략", "복합 전략", "변동성 돌파 전략"]
        )

    # AI 강화 백테스팅 옵션
    col1, col2 = st.columns([2, 1])

    with col1:
        use_ai_analysis = st.checkbox(
            "🤖 AI 차트 분석 사용",
            value=True,
            help="차트 패턴 인식 및 AI 분석을 포함한 고도화된 백테스팅"
        )

    with col2:
        if st.button("캐시 정리", help="백테스트 결과 캐시를 정리하여 메모리를 확보합니다"):
            try:
                backtest_engine = BacktestEngine()
                cleaned = backtest_engine.cleanup_cache('backtest')
                if cleaned:
                    st.success("캐시가 정리되었습니다!")
                    st.rerun()
            except Exception as e:
                st.error(f"캐시 정리 오류: {e}")

    # 캐시 상태 표시
    try:
        backtest_engine = BacktestEngine()
        cache_info = backtest_engine.get_cache_info()
        if cache_info.get('memory_usage_mb', 0) > 0:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("캐시 메모리", f"{cache_info['memory_usage_mb']:.1f}MB")
            with col2:
                st.metric("캐시 히트율", f"{cache_info['hit_rate']:.1f}%")
            with col3:
                cache_count = cache_info.get('memory_cache_count', 0) + cache_info.get('disk_cache_count', 0)
                st.metric("캐시 항목", f"{cache_count}개")
    except:
        pass

    # 백테스팅 실행
    if st.button("백테스팅 실행", type="primary"):
        start_time = time.time()
        try:
            with st.spinner("백테스팅 실행 중... (캐싱 최적화 적용)"):
                # 성능 최적화: 데이터 양 제한
                max_periods = min(test_period * 24 + 200, 2000)  # 최대 2000개 데이터 포인트
                backtest_data = get_historical_data(selected_coin, "1h", max_periods)

                if max_periods < test_period * 24:
                    st.info(f"[OPTIMIZE] 성능 최적화를 위해 데이터가 {max_periods}개 포인트로 제한되었습니다.")

                if backtest_data is None or backtest_data.empty:
                    st.error(f"{selected_coin} 백테스팅 데이터를 가져올 수 없습니다.")
                    return

                # 향상된 백테스팅 엔진 사용
                enhanced_engine = get_enhanced_backtest_engine()
                backtest_engine = BacktestEngine(initial_capital=initial_capital)

                # 만료된 캐시 정리 (백그라운드에서)
                try:
                    cleaned_count = backtest_engine.cleanup_cache('expired')
                    if cleaned_count > 0:
                        st.info(f"[CACHE_CLEAN] 만료된 캐시 {cleaned_count}개 자동 정리됨")
                except:
                    pass

                if strategy_to_test == "전체 전략 비교":
                    # 향상된 병렬 백테스팅 실행
                    st.info("[PARALLEL] 병렬 처리로 백테스팅 속도를 최적화합니다...")

                    configs = enhanced_engine.create_strategy_configs(selected_coin, backtest_data)

                    # 비동기 병렬 실행
                    import asyncio
                    try:
                        if hasattr(asyncio, 'run'):
                            enhanced_results = asyncio.run(enhanced_engine.run_multiple_backtests(configs, backtest_data))
                        else:
                            # 이전 파이썬 버전 호환성
                            loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(loop)
                            enhanced_results = loop.run_until_complete(enhanced_engine.run_multiple_backtests(configs, backtest_data))
                            loop.close()
                    except RuntimeError as e:
                        if "no running event loop" in str(e):
                            # Streamlit 환경에서 새 이벤트 루프 생성
                            loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(loop)
                            try:
                                enhanced_results = loop.run_until_complete(enhanced_engine.run_multiple_backtests(configs, backtest_data))
                            finally:
                                loop.close()
                        else:
                            raise

                    # 기존 포맷으로 결과 변환
                    st.write(f"[DEBUG] enhanced_results 키들: {list(enhanced_results.keys())}")

                    results = {}
                    for strategy_name, enhanced_result in enhanced_results.items():
                        # final_capital 계산 (초기 자본 + 수익률 적용)
                        initial_capital = 1000000  # 기본 초기 자본
                        final_capital = initial_capital * (1 + enhanced_result.total_return / 100)

                        # 디버깅: 개별 결과 내용 확인
                        st.write(f"[DEBUG] {strategy_name}: return={enhanced_result.total_return:.2f}%, trades={enhanced_result.total_trades}")

                        results[strategy_name] = {
                            'return_pct': enhanced_result.total_return,
                            'final_capital': final_capital,
                            'trades': enhanced_result.total_trades,
                            'win_rate': enhanced_result.win_rate,
                            'max_drawdown': enhanced_result.max_drawdown,
                            'sharpe_ratio': enhanced_result.sharpe_ratio,
                            'avg_trade_return': getattr(enhanced_result, 'avg_trade_return', 0),
                            'volatility': getattr(enhanced_result, 'volatility', 0),
                            'annual_return': getattr(enhanced_result, 'annual_return', enhanced_result.total_return),
                            'cache_hit': enhanced_result.cache_hit,
                            'execution_time': enhanced_result.execution_time,
                            'monthly_returns': {}  # 월별 수익률은 별도 계산 필요
                        }

                    # 성능 통계 표시
                    perf_stats = enhanced_engine.get_performance_stats()
                    if perf_stats['parallel_speedup'] > 1:
                        st.success(f"[SPEEDUP] 병렬 처리로 {perf_stats['parallel_speedup']:.1f}x 속도 향상!")

                    st.write(f"[DEBUG] results 딕셔너리 크기: {len(results)}")
                    st.write(f"[DEBUG] results 내용: {list(results.keys()) if results else '비어있음'}")

                    if results:
                        st.subheader("📊 전략 비교 결과")

                        # 비교 차트
                        comparison_chart = DashboardComponents.create_strategy_comparison_chart(results)
                        st.plotly_chart(comparison_chart, width='stretch')

                        # 비교 테이블
                        comparison_df = backtest_engine.compare_strategies(results)
                        st.dataframe(comparison_df, width='stretch')

                        # 개별 전략 상세
                        st.subheader("📈 개별 전략 상세")

                        for strategy_name, result in results.items():
                            if result.get('error'):
                                with st.expander(f"❌ {strategy_name} - 오류"):
                                    st.error(f"오류: {result['error']}")
                                continue
                            elif result.get('return_pct') is not None:
                                with st.expander(f"{strategy_name} 상세 결과"):
                                    col1, col2, col3, col4 = st.columns(4)

                                    with col1:
                                        st.metric("총 수익률", f"{result['return_pct']:+.2f}%")
                                    with col2:
                                        st.metric("거래 횟수", result.get('trades', 0))
                                    with col3:
                                        st.metric("승률", f"{result.get('win_rate', 0):.1f}%")
                                    with col4:
                                        st.metric("최대 낙폭", f"{result.get('max_drawdown', 0):.2f}%")

                                    # 거래 내역
                                    if result.get('trade_details'):
                                        st.write("**거래 내역:**")
                                        trade_df = pd.DataFrame(result['trade_details'])
                                        st.dataframe(trade_df, width='stretch')

                else:
                    # 개별 전략 테스트 (AI 분석 사용 여부에 따라, 캐싱 지원)
                    if use_ai_analysis:
                        result = backtest_engine.run_ai_enhanced_backtest(backtest_data, strategy_to_test, test_period * 24, symbol=selected_coin)
                    else:
                        result = backtest_engine.run_strategy_backtest(backtest_data, strategy_to_test, test_period * 24, symbol=selected_coin)

                    if result.get('return_pct') is not None:
                        st.subheader(f"📈 {strategy_to_test} 백테스팅 결과")

                        # 성과 메트릭
                        col1, col2, col3, col4 = st.columns(4)

                        with col1:
                            st.metric("총 수익률", f"{result['return_pct']:+.2f}%")
                        with col2:
                            st.metric("최종 자본", f"{result['final_capital']:,.0f}원")
                        with col3:
                            st.metric("거래 횟수", result.get('trades', 0))
                        with col4:
                            st.metric("승률", f"{result.get('win_rate', 0):.1f}%")

                        # 추가 지표
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("최대 낙폭", f"{result.get('max_drawdown', 0):.2f}%")
                        with col2:
                            st.metric("샤프 비율", f"{result.get('sharpe_ratio', 0):.2f}")

                        # 월별 수익률 히트맵
                        monthly_returns = result.get('monthly_returns', {})
                        if monthly_returns:
                            st.subheader("📅 월별 수익률")
                            heatmap = DashboardComponents.create_monthly_heatmap(monthly_returns)
                            st.plotly_chart(heatmap, width='stretch')

                        # AI 분석 결과 표시 (AI 강화 백테스팅인 경우)
                        if use_ai_analysis and 'ai_insights' in result:
                            st.subheader("🤖 AI 차트 분석 인사이트")
                            for insight in result['ai_insights']:
                                st.write(f"• {insight}")

                            # 리스크 평가
                            if 'risk_assessment' in result:
                                risk = result['risk_assessment']
                                st.subheader("⚠️ AI 리스크 평가")

                                col1, col2 = st.columns(2)
                                with col1:
                                    st.metric("리스크 레벨", risk['risk_level'])
                                    st.metric("리스크 점수", f"{risk['risk_score']}/100")

                                with col2:
                                    st.write("**리스크 요인:**")
                                    for factor in risk['risk_factors']:
                                        st.write(f"• {factor}")

                                st.info(f"**AI 추천:** {risk['recommendation']}")

                        # 전략 근거 정보 및 분석
                        st.subheader("📊 전략 분석 및 근거")

                        # 전략별 근거 정보 제공
                        strategy_insights = {
                            'Buy & Hold': {
                                'description': '단순 매수 후 보유하는 장기 투자 전략',
                                'logic': '시장의 장기적 상승 추세를 믿고 보유',
                                'pros': ['단순하고 수수료 절약', '장기 상승장에서 유리'],
                                'cons': ['하락장에서 손실 큼', '단기 변동성 무시']
                            },
                            'RSI 전략': {
                                'description': 'RSI 지표를 이용한 과매도/과매수 전략',
                                'logic': 'RSI 30 이하에서 매수, 70 이상에서 매도',
                                'pros': ['과매도/과매수 구간 포착', '단기 반등 기대'],
                                'cons': ['강한 트렌드에서 손실', '횡보장에서 유리']
                            },
                            'MACD 전략': {
                                'description': 'MACD 골든크로스/데드크로스 전략',
                                'logic': 'MACD 선이 시그널 선을 상향 돌파시 매수',
                                'pros': ['트렌드 변화 포착', '중장기 추세 추종'],
                                'cons': ['지연 신호', '횡보장에서 가짜 신호']
                            },
                            'Bollinger Bands 전략': {
                                'description': '볼린저 밴드를 이용한 밴드 터치 전략',
                                'logic': '하단 밴드 터치시 매수, 상단 밴드 터치시 매도',
                                'pros': ['변동성 기반 매매', '횡보장에서 유리'],
                                'cons': ['강한 트렌드에서 조기 매도', '브레이크아웃 놓침']
                            },
                            '변동성 돌파 전략': {
                                'description': 'Larry Williams의 변동성 돌파 전략 (개선된 버전)',
                                'logic': '전일 변동폭 × 0.5 돌파시 매수, 손절(-5%)/익절(+10%)/시간(3일) 기준 매도',
                                'pros': ['브레이크아웃 포착', '명확한 손절/익절라인', '최소 24시간 보유로 거래빈도 제어'],
                                'cons': ['가짜 돌파 신호', '변동성 큰 시장에서 빈번한 거래']
                            },
                            '복합 전략': {
                                'description': '여러 지표를 조합한 종합 전략',
                                'logic': '2개 이상 지표가 동시에 신호를 보낼 때 매매',
                                'pros': ['신호 신뢰도 향상', '가짜 신호 감소'],
                                'cons': ['기회 놓침', '복잡한 로직']
                            }
                        }

                        if strategy_to_test in strategy_insights:
                            insight = strategy_insights[strategy_to_test]

                            col1, col2 = st.columns(2)

                            with col1:
                                st.markdown(f"**📝 전략 설명:**")
                                st.info(insight['description'])

                                st.markdown(f"**⚙️ 매매 로직:**")
                                st.info(insight['logic'])

                            with col2:
                                st.markdown(f"**✅ 장점:**")
                                for pro in insight['pros']:
                                    st.success(f"• {pro}")

                                st.markdown(f"**⚠️ 단점:**")
                                for con in insight['cons']:
                                    st.warning(f"• {con}")

                        # 거래 빈도 분석
                        trade_count = result.get('trades', 0)
                        if trade_count > 0:
                            st.subheader("📈 거래 빈도 분석")

                            daily_trades = trade_count / test_period

                            col1, col2, col3 = st.columns(3)

                            with col1:
                                st.metric("총 거래횟수", f"{trade_count}회")
                            with col2:
                                st.metric("일평균 거래", f"{daily_trades:.1f}회/일")
                            with col3:
                                frequency_assessment = "정상" if daily_trades <= 2 else "높음" if daily_trades <= 5 else "과도함"
                                st.metric("거래빈도 평가", frequency_assessment)

                            if frequency_assessment == "과도함":
                                st.error("⚠️ 과도한 거래빈도로 수수료 부담이 클 수 있습니다")
                            elif frequency_assessment == "높음":
                                st.warning("⚠️ 거래빈도가 높아 수수료를 고려해야 합니다")
                            else:
                                st.success("✅ 적절한 거래빈도입니다")

                        # 거래 내역
                        if result.get('trade_details'):
                            st.subheader("📋 거래 내역")
                            trade_df = pd.DataFrame(result['trade_details'])

                            # 거래 내역 요약
                            if len(trade_df) > 0:
                                buy_trades = trade_df[trade_df['action'] == '매수']
                                sell_trades = trade_df[trade_df['action'] == '매도']

                                st.markdown(f"**총 {len(trade_df)}회 거래** (매수: {len(buy_trades)}회, 매도: {len(sell_trades)}회)")

                            st.dataframe(trade_df, width='stretch')

                    else:
                        st.error("백테스팅 실행 중 오류가 발생했습니다.")

                # 실행 시간 및 성능 정보 표시
                execution_time = time.time() - start_time
                st.success(f"✅ 백테스팅 완료! (실행 시간: {execution_time:.2f}초)")

                # 최종 캐시 통계 표시
                final_cache_info = backtest_engine.get_cache_info()
                if final_cache_info.get('hit_rate', 0) > 0:
                    st.info(f"📊 캐시 성능 - 히트율: {final_cache_info['hit_rate']:.1f}%, "
                           f"메모리 사용: {final_cache_info['memory_usage_mb']:.1f}MB")

        except Exception as e:
            st.error(f"백테스팅 실행 오류: {e}")

def show_live_trading():
    """실전투자 탭"""
    st.header("🚀 실전투자")

    bot_manager = st.session_state.bot_manager
    risk_manager = st.session_state.risk_manager
    strategy_optimizer = get_strategy_optimizer()

    # 🎯 백테스팅 기반 전략 최적화 섹션
    st.markdown("---")
    st.subheader("🎯 백테스팅 기반 전략 최적화")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.info("""
        **스마트 투자 워크플로우:**
        1. 포트폴리오 보유 코인의 백테스팅 실행
        2. AI가 최적 전략과 포지션 사이즈 계산
        3. 실전투자 봇에 자동 적용
        4. 실시간 성과 모니터링 및 조정
        """)

        # 포트폴리오 기반 최적화
        try:
            portfolio_manager = st.session_state.portfolio_manager
            balance_data = portfolio_manager.get_current_balance()
            portfolio_coins = []

            if balance_data and 'coin_balances' in balance_data:
                for coin, data in balance_data['coin_balances'].items():
                    quantity = data.get('quantity', 0) or data.get('total_amount', 0) or data.get('amount', 0)
                    if quantity > 0:
                        portfolio_coins.append(coin)

            if portfolio_coins:
                # ENA 우선 정렬
                sorted_coins = portfolio_coins.copy()
                if 'ENA' in sorted_coins:
                    sorted_coins.remove('ENA')
                    sorted_coins.insert(0, 'ENA')

                selected_coin = st.selectbox(
                    "최적화할 코인 선택",
                    sorted_coins,
                    format_func=lambda x: f"⭐ {get_display_coin_name(x)} ({x})" if x == 'ENA' else f"{get_display_coin_name(x)} ({x})",
                    help="포트폴리오 보유 코인 중 전략을 최적화할 코인을 선택하세요"
                )

                optimization_mode = st.selectbox(
                    "최적화 모드",
                    [mode.value for mode in OptimizationMode],
                    format_func=lambda x: {
                        'profit_max': '📈 수익률 최대화',
                        'risk_min': '🛡️ 리스크 최소화',
                        'sharpe_max': '⚖️ 샤프 비율 최대화',
                        'balanced': '🎯 균형형 (추천)'
                    }.get(x, x),
                    index=3  # 기본값: balanced
                )

                if st.button("🚀 전략 최적화 및 봇 생성", type="primary"):
                    with st.spinner(f"{selected_coin} 전략 최적화 중..."):
                        try:
                            # 데이터 조회
                            data = get_historical_data(selected_coin, "1h", 720)  # 30일 데이터

                            if data is not None and not data.empty:
                                # 비동기 최적화 실행
                                import asyncio
                                try:
                                    if hasattr(asyncio, 'run'):
                                        optimization_result = asyncio.run(
                                            strategy_optimizer.optimize_strategy_for_symbol(
                                                selected_coin, data, OptimizationMode(optimization_mode)
                                            )
                                        )
                                    else:
                                        loop = asyncio.new_event_loop()
                                        asyncio.set_event_loop(loop)
                                        optimization_result = loop.run_until_complete(
                                            strategy_optimizer.optimize_strategy_for_symbol(
                                                selected_coin, data, OptimizationMode(optimization_mode)
                                            )
                                        )
                                        loop.close()
                                except RuntimeError as e:
                                    if "no running event loop" in str(e):
                                        # Streamlit 환경에서 새 이벤트 루프 생성
                                        loop = asyncio.new_event_loop()
                                        asyncio.set_event_loop(loop)
                                        try:
                                            optimization_result = loop.run_until_complete(
                                                strategy_optimizer.optimize_strategy_for_symbol(
                                                    selected_coin, data, OptimizationMode(optimization_mode)
                                                )
                                            )
                                        finally:
                                            loop.close()
                                    else:
                                        raise

                                # 결과 표시
                                st.success("✅ 전략 최적화 완료!")

                                col1, col2, col3, col4 = st.columns(4)
                                with col1:
                                    st.metric("추천 전략", optimization_result.recommended_strategy)
                                with col2:
                                    st.metric("신뢰도", f"{optimization_result.confidence:.1f}%")
                                with col3:
                                    st.metric("예상 수익률", f"{optimization_result.expected_return:+.1f}%")
                                with col4:
                                    st.metric("리스크 레벨", optimization_result.risk_level)

                                # 포지션 사이징 정보
                                st.info(f"""
                                **📊 최적화된 포지션 설정:**
                                - 포지션 크기: {optimization_result.position_size}%
                                - 손절 기준: {optimization_result.stop_loss}%
                                - 익절 기준: {optimization_result.take_profit}%
                                """)

                                # 봇 생성 또는 업데이트 (Streamlit 환경에서 안전한 비동기 처리)
                                try:
                                    if hasattr(asyncio, 'run'):
                                        asyncio.run(strategy_optimizer.apply_optimization_to_bot(
                                            selected_coin, optimization_result, bot_manager
                                        ))
                                    else:
                                        loop = asyncio.new_event_loop()
                                        asyncio.set_event_loop(loop)
                                        loop.run_until_complete(strategy_optimizer.apply_optimization_to_bot(
                                            selected_coin, optimization_result, bot_manager
                                        ))
                                        loop.close()
                                except RuntimeError as e:
                                    if "no running event loop" in str(e):
                                        loop = asyncio.new_event_loop()
                                        asyncio.set_event_loop(loop)
                                        loop.run_until_complete(strategy_optimizer.apply_optimization_to_bot(
                                            selected_coin, optimization_result, bot_manager
                                        ))
                                        loop.close()
                                    else:
                                        raise e

                                st.success(f"🤖 {selected_coin} 최적화 봇이 생성되었습니다!")

                            else:
                                st.error(f"{selected_coin} 데이터를 가져올 수 없습니다.")

                        except Exception as e:
                            st.error(f"최적화 오류: {e}")

            else:
                st.warning("포트폴리오에 보유 코인이 없습니다. 먼저 코인을 보유하거나 백테스팅 탭에서 전략을 테스트해보세요.")

        except Exception as e:
            st.error(f"포트폴리오 조회 오류: {e}")

    with col2:
        # 최근 최적화 결과
        st.write("### 📈 최근 최적화 결과")
        recent_recommendations = strategy_optimizer.get_current_recommendations()

        if recent_recommendations:
            for rec in recent_recommendations[-3:]:  # 최근 3개
                with st.container():
                    st.markdown(f"""
                    **{rec['symbol']}** ({rec['strategy']})
                    - 신뢰도: {rec['confidence']:.1f}%
                    - 예상수익: {f"{rec['expected_return']:+.1f}%" if 'expected_return' in rec and rec['expected_return'] and not pd.isna(rec['expected_return']) else "정보없음"}
                    - 포지션: {rec['position_size']:.1f}%
                    """)
                    st.markdown("---")
        else:
            st.info("아직 최적화 기록이 없습니다.")

    # 봇 상태 개요
    st.subheader("📊 봇 상태 개요")

    all_statuses = bot_manager.get_all_statuses()

    if all_statuses:
        # 전체 통계
        total_bots = len(all_statuses)
        running_bots = sum(1 for status in all_statuses.values() if status.is_running)
        total_capital = sum(status.current_capital for status in all_statuses.values())
        total_pnl = sum(status.total_pnl for status in all_statuses.values())

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("전체 봇", total_bots)
        with col2:
            st.metric("실행 중", running_bots, f"{running_bots}/{total_bots}")
        with col3:
            st.metric("총 자본", f"{total_capital:,.0f}원")
        with col4:
            st.metric("총 손익", f"{total_pnl:+,.0f}원", f"{total_pnl/sum(status.initial_capital for status in all_statuses.values())*100:+.2f}%")

        # 개별 봇 상태
        st.subheader("🤖 개별 봇 상태")
        for name, status in all_statuses.items():
            with st.expander(f"{'🟢' if status.is_running else '🔴'} {name}"):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("현재 자본", f"{status.current_capital:,.0f}원")
                    st.metric("총 손익", f"{status.total_pnl:+,.0f}원")

                with col2:
                    st.metric("수익률", f"{status.total_pnl_pct:+.2f}%")
                    st.metric("거래 횟수", status.total_trades)

                with col3:
                    st.metric("승률", f"{status.win_rate:.1f}%")
                    st.metric("포지션", f"{status.positions_count}개")

                # 봇 제어 버튼
                col1, col2, col3 = st.columns(3)
                bot = bot_manager.get_bot(name)

                # 봇 설정 정보
                if hasattr(bot, 'config') and bot.config:
                    config_info = []
                    config_info.append(f"**모드**: {'🎯 단일코인' if bot.config.single_coin_mode else '📊 다중자산'}")
                    config_info.append(f"**대상코인**: {', '.join(bot.config.target_coins) if bot.config.target_coins else 'N/A'}")
                    config_info.append(f"**투자비중**: {bot.config.position_size_pct}%")

                    st.markdown("  \n".join(config_info))

                with col1:
                    if status.is_running:
                        if st.button(f"⏹️ 중지", key=f"stop_{name}"):
                            if bot and bot.stop():
                                st.success(f"봇 '{name}' 중지됨")
                                st.rerun()
                    else:
                        if st.button(f"▶️ 시작", key=f"start_{name}"):
                            if bot and bot.start():
                                st.success(f"봇 '{name}' 시작됨")
                                st.rerun()

                with col2:
                    if st.button(f"📊 상세보기", key=f"detail_{name}"):
                        st.session_state.selected_bot = name
                        st.rerun()

                with col3:
                    if st.button(f"🗑️ 삭제", key=f"delete_{name}"):
                        with st.spinner(f"봇 '{name}' 삭제 중..."):
                            try:
                                if bot_manager.remove_bot(name):
                                    st.success(f"✅ 봇 '{name}' 삭제 완료!")
                                    # 세션 상태에서도 제거
                                    if hasattr(st.session_state, 'selected_bot') and st.session_state.selected_bot == name:
                                        del st.session_state.selected_bot
                                    st.rerun()
                                else:
                                    st.error(f"❌ 봇 '{name}' 삭제 실패")
                            except Exception as e:
                                st.error(f"❌ 삭제 중 오류: {e}")
                                st.rerun()
    else:
        st.info("생성된 봇이 없습니다. 새 봇을 생성해보세요!")

    st.markdown("---")

    # 새 봇 생성
    st.subheader("➕ 새 봇 생성")

    with st.form("create_bot"):
        col1, col2 = st.columns(2)

        with col1:
            bot_name = st.text_input("봇 이름", value=f"자동매매봇_{len(all_statuses)+1}")
            initial_capital = st.number_input(
                "초기 자본 (원)",
                min_value=100000,
                max_value=100000000,
                value=1000000,
                step=100000,
                format="%d"
            )

            trading_mode = st.selectbox(
                "거래 모드",
                [TradingMode.SIMULATION, TradingMode.LIVE],
                format_func=lambda x: "시뮬레이션" if x == TradingMode.SIMULATION else "실전거래"
            )

        with col2:
            # 매매 모드 선택
            single_coin_mode = st.checkbox("🎯 단일 코인 전용 모드", value=False,
                                         help="하나의 코인만 100% 자본으로 매매합니다")

            if single_coin_mode:
                st.info("💡 단일 코인 모드: 선택한 코인을 전체 자본(100%)으로 매매합니다")
                max_positions = 1
                position_size_pct = 100
            else:
                max_positions = st.slider("최대 보유 종목", 1, 20, 5)
                position_size_pct = st.slider("종목당 투자 비중 (%)", 5, 50, 20)

            available_coins = get_all_available_coins()
            if available_coins:
                if single_coin_mode:
                    target_coin = st.selectbox(
                        "🎯 매매할 코인 (단일 선택)",
                        available_coins,
                        index=available_coins.index('ENA') if 'ENA' in available_coins else 0,
                        format_func=lambda x: get_display_coin_name(x),
                        help="이 코인 하나만 100% 자본으로 매매합니다"
                    )
                    target_coins = [target_coin]
                else:
                    target_coins = st.multiselect(
                        "투자 대상 코인 (다중 선택)",
                        available_coins,
                        default=['BTC', 'ETH', 'XRP', 'ADA', 'DOT'][:min(5, len(available_coins))],
                        format_func=lambda x: get_display_coin_name(x)
                    )
            else:
                target_coins = ['BTC', 'ETH', 'XRP']

        # 리스크 관리 설정
        st.subheader("⚠️ 리스크 관리")
        col1, col2, col3 = st.columns(3)

        with col1:
            max_daily_loss = st.slider("일일 최대 손실 (%)", 1, 20, 5)
        with col2:
            stop_loss_pct = st.slider("손절 비율 (%)", 1, 15, 5)
        with col3:
            take_profit_pct = st.slider("익절 비율 (%)", 5, 50, 15)

        if st.form_submit_button("🚀 봇 생성", type="primary"):
            try:
                config = BotConfig(
                    name=bot_name,
                    initial_capital=initial_capital,
                    mode=trading_mode,
                    max_positions=max_positions,
                    position_size_pct=position_size_pct,
                    single_coin_mode=single_coin_mode,
                    max_daily_loss_pct=max_daily_loss,
                    stop_loss_pct=stop_loss_pct,
                    take_profit_pct=take_profit_pct,
                    target_coins=target_coins
                )

                if bot_manager.create_bot(config):
                    st.success(f"봇 '{bot_name}' 생성 완료!")
                    st.rerun()
                else:
                    st.error("봇 생성 실패")

            except Exception as e:
                st.error(f"봇 생성 오류: {e}")

    # 선택된 봇 상세 정보
    if hasattr(st.session_state, 'selected_bot') and st.session_state.selected_bot:
        selected_bot = bot_manager.get_bot(st.session_state.selected_bot)

        if selected_bot:
            st.markdown("---")
            st.subheader(f"📊 {st.session_state.selected_bot} 상세 정보")

            # 포지션 정보
            positions = selected_bot.get_positions()
            if positions:
                st.subheader("📋 현재 포지션")

                position_data = []
                for pos in positions:
                    position_data.append({
                        '코인': get_display_coin_name(pos['symbol']),
                        '수량': f"{pos['quantity']:.6f}",
                        '평균가': f"{pos['avg_price']:,.0f}원",
                        '현재가': f"{pos['current_price']:,.0f}원",
                        '손익': f"{pos['pnl']:+,.0f}원",
                        '손익률': f"{pos['pnl_pct']:+.2f}%",
                        '전략': pos['strategy']
                    })

                df = pd.DataFrame(position_data)
                st.dataframe(df, width='stretch')

            # 거래 내역
            trades = selected_bot.get_trade_history(20)
            if trades:
                st.subheader("📜 최근 거래 내역")

                trade_data = []
                for trade in trades[-10:]:  # 최근 10개만
                    trade_data.append({
                        '코인': get_display_coin_name(trade['symbol']),
                        '진입시간': trade['entry_time'].strftime('%m-%d %H:%M'),
                        '청산시간': trade['exit_time'].strftime('%m-%d %H:%M'),
                        '진입가': f"{trade['entry_price']:,.0f}원",
                        '청산가': f"{trade['exit_price']:,.0f}원",
                        '손익': f"{trade['pnl']:+,.0f}원",
                        '수익률': f"{trade['pnl_pct']:+.2f}%",
                        '사유': trade['reason']
                    })

                df = pd.DataFrame(trade_data)
                st.dataframe(df, width='stretch')

            # 알림 내역
            notifications = selected_bot.get_notifications(10)
            if notifications:
                st.subheader("🔔 최근 알림")

                for notif in notifications[-5:]:  # 최근 5개만
                    time_str = notif['timestamp'].strftime('%H:%M:%S')
                    msg_type = notif['type']

                    if msg_type == 'profit':
                        st.success(f"[{time_str}] {notif['message']}")
                    elif msg_type == 'loss':
                        st.error(f"[{time_str}] {notif['message']}")
                    elif msg_type == 'error':
                        st.error(f"[{time_str}] {notif['message']}")
                    else:
                        st.info(f"[{time_str}] {notif['message']}")

    # 리스크 분석
    st.markdown("---")
    st.subheader("⚠️ 포트폴리오 리스크 분석")

    if all_statuses:
        # 모든 활성 봇의 포지션 수집
        all_positions = {}
        all_market_data = {}

        for name, status in all_statuses.items():
            if status.is_running:
                bot = bot_manager.get_bot(name)
                if bot:
                    positions = bot.get_positions()
                    for pos in positions:
                        symbol = pos['symbol']
                        if symbol not in all_positions:
                            all_positions[symbol] = {'value': 0, 'quantity': 0}
                        all_positions[symbol]['value'] += pos['pnl'] + (pos['avg_price'] * pos['quantity'])
                        all_positions[symbol]['quantity'] += pos['quantity']

        if all_positions:
            # 리스크 지표 계산
            risk_metrics = risk_manager.analyze_portfolio_risk(all_positions, all_market_data)

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("전체 리스크", f"{risk_metrics.overall_risk_score:.2f}")
            with col2:
                st.metric("집중도 리스크", f"{risk_metrics.concentration_risk:.2f}")
            with col3:
                st.metric("변동성 리스크", f"{risk_metrics.volatility_risk:.2f}")
            with col4:
                risk_color = {
                    'low': '🟢',
                    'medium': '🟡',
                    'high': '🟠',
                    'critical': '🔴'
                }.get(risk_metrics.risk_level.value, '⚪')
                st.metric("리스크 레벨", f"{risk_color} {risk_metrics.risk_level.value.upper()}")

            # 추천사항
            recommendations = risk_manager.get_risk_recommendations(risk_metrics)
            if recommendations:
                st.subheader("💡 리스크 관리 추천")
                for rec in recommendations:
                    st.write(f"• {rec}")

        else:
            st.info("활성화된 포지션이 없어 리스크 분석을 수행할 수 없습니다.")
    else:
        st.info("생성된 봇이 없어 리스크 분석을 수행할 수 없습니다.")

def show_ai_agent():
    """AI Agent 탭"""
    st.header("🤖 AI Agent")

    # ENA 전용 분석 섹션 추가
    st.subheader("⭐ ENA 전용 고정밀 분석")

    ena_analyzer = get_ena_analyzer()

    col1, col2 = st.columns([2, 1])

    with col1:
        if st.button("🔍 ENA 정밀 분석 실행", type="primary"):
            with st.spinner("ENA 종합 분석 중... 정확한 가격 추적 및 전용 지표 계산"):
                try:
                    import asyncio
                    if hasattr(asyncio, 'run'):
                        ena_result = asyncio.run(ena_analyzer.analyze_ena_comprehensive())
                    else:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        ena_result = loop.run_until_complete(ena_analyzer.analyze_ena_comprehensive())
                        loop.close()

                    # 결과 표시
                    st.success("✅ ENA 정밀 분석 완료!")

                    # 핵심 지표
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        signal_emoji = {
                            "강력_매수": "🟢",
                            "매수": "🔵",
                            "보유": "⚪",
                            "매도": "🟠",
                            "강력_매도": "🔴"
                        }.get(ena_result.signal.value, "⚪")
                        st.metric("신호", f"{signal_emoji} {ena_result.signal.value}")

                    with col2:
                        st.metric("신뢰도", f"{ena_result.confidence:.1f}%")

                    with col3:
                        st.metric("정확한 현재가", f"{ena_result.accurate_price:,.0f}원")

                    with col4:
                        st.metric("1차 목표가", f"{ena_result.target_price_1:,.0f}원")

                    # 상세 분석
                    st.subheader("📊 상세 분석 결과")

                    col1, col2 = st.columns(2)

                    with col1:
                        st.write("**기술적 분석**")
                        st.write(f"• RSI: {ena_result.rsi:.1f}")
                        st.write(f"• MACD: {ena_result.macd_signal}")
                        st.write(f"• 볼린저 위치: {ena_result.bollinger_position:.1f}%")
                        st.write(f"• 추세 강도: {ena_result.trend_strength:.1f}")

                        st.write("**ENA 특화 지표**")
                        st.write(f"• ENA 모멘텀: {ena_result.ena_momentum:.2f}%")
                        st.write(f"• ENA 변동성: {ena_result.ena_volatility:.2f}%")
                        st.write(f"• 지지선: {ena_result.ena_support_level:,.0f}원")
                        st.write(f"• 저항선: {ena_result.ena_resistance_level:,.0f}원")

                    with col2:
                        st.write("**시장 분석**")
                        st.write(f"• 시장 심리: {ena_result.market_sentiment}")
                        st.write(f"• 거래량 분석: {ena_result.volume_analysis}")
                        st.write(f"• 가격 액션: {ena_result.price_action}")

                        st.write("**가격 목표**")
                        st.write(f"• 1차 목표가: {ena_result.target_price_1:,.0f}원")
                        st.write(f"• 2차 목표가: {ena_result.target_price_2:,.0f}원")
                        st.write(f"• 손절가: {ena_result.stop_loss_price:,.0f}원")

                    # 분석 근거
                    st.subheader("🎯 분석 근거")
                    for i, reason in enumerate(ena_result.analysis_reasons, 1):
                        st.write(f"{i}. {reason}")

                    # 권장사항
                    st.subheader("💡 투자 권장사항")

                    if ena_result.signal.value in ["강력_매수", "매수"]:
                        st.success(f"**{ena_result.recommended_action}**")
                        st.info(f"리스크 평가: {ena_result.risk_assessment}")
                    elif ena_result.signal.value in ["강력_매도", "매도"]:
                        st.error(f"**{ena_result.recommended_action}**")
                        st.warning(f"리스크 평가: {ena_result.risk_assessment}")
                    else:
                        st.info(f"**{ena_result.recommended_action}**")

                except Exception as e:
                    st.error(f"ENA 분석 오류: {e}")
                    st.warning("분석 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.")

    with col2:
        # ENA 빠른 요약
        st.write("### ⚡ ENA 빠른 현황")
        quick_summary = ena_analyzer.get_ena_quick_summary()

        if quick_summary:
            st.metric("현재가", f"{quick_summary['current_price']:,.0f}원")
            st.write(f"• 추세: {quick_summary['price_trend']}")
            st.write(f"• 데이터 품질: {quick_summary['data_quality']}")
            st.write(f"• 업데이트: {quick_summary['last_update']}초 전")
        else:
            st.info("ENA 데이터 수집 중...")

        # 사용자 주의사항
        st.markdown("---")
        st.warning("""
        **⚠️ 투자 주의사항**

        ENA는 상대적으로 새로운 코인으로 변동성이 클 수 있습니다.

        • 분산 투자 필수
        • 손절가 준수
        • 소액 투자 권장
        • 실시간 모니터링
        """)

    # 기존 AI Agent 컴포넌트
    st.markdown("---")
    st.subheader("🤖 종합 AI 분석")

    try:
        AgentDashboardComponents.create_agent_analysis_tab()
    except Exception as e:
        st.error(f"AI Agent 탭 오류: {e}")
        st.error("AgentDashboardComponents 모듈이 올바르게 로드되지 않았습니다.")

def show_help_manual():
    """도움말 및 매뉴얼 탭"""
    st.header("❓ 도움말 및 사용법")

    # 메뉴 선택
    help_section = st.selectbox(
        "📋 도움말 카테고리",
        ["📊 차트 지표 해설", "🎯 매매 전략 가이드", "⚙️ 시스템 사용법", "⚠️ 주의사항"],
        index=0
    )

    if help_section == "📊 차트 지표 해설":
        show_indicator_guide()
    elif help_section == "🎯 매매 전략 가이드":
        show_strategy_guide()
    elif help_section == "⚙️ 시스템 사용법":
        show_system_guide()
    elif help_section == "⚠️ 주의사항":
        show_warning_guide()

def show_indicator_guide():
    """차트 지표 해설"""
    st.subheader("📊 기술적 지표 완전 가이드")

    # 지표별 탭
    indicator_tabs = st.tabs(["📈 RSI", "📉 MACD", "📊 볼린저밴드", "📋 이동평균", "⚡ 스토캐스틱"])

    with indicator_tabs[0]:  # RSI
        st.markdown("""
        ### 📈 RSI (Relative Strength Index)

        **🔍 무엇인가요?**
        - 가격의 상승/하락 강도를 측정하는 지표
        - 0~100 사이의 값으로 표시

        **📊 해석법**
        - **🟢 30 이하**: 과매도 → **매수 신호**
        - **🔴 70 이상**: 과매수 → **매도 신호**
        - **🟡 30~70**: 중립 구간

        **✅ 좋은 신호**
        - RSI가 30 아래에서 반등할 때
        - RSI가 70 위에서 하락할 때

        **❌ 주의할 점**
        - 강한 추세에서는 과매수/과매도가 지속될 수 있음
        - 다른 지표와 함께 확인 필수
        """)

    with indicator_tabs[1]:  # MACD
        st.markdown("""
        ### 📉 MACD (Moving Average Convergence Divergence)

        **🔍 무엇인가요?**
        - 두 이동평균선의 차이를 나타내는 지표
        - MACD선, 신호선, 히스토그램으로 구성

        **📊 해석법**
        - **🟢 골든크로스**: MACD선이 신호선을 위로 돌파 → **매수 신호**
        - **🔴 데드크로스**: MACD선이 신호선을 아래로 돌파 → **매도 신호**

        **✅ 강한 신호**
        - 히스토그램이 0선 위에서 골든크로스
        - 히스토그램이 0선 아래에서 데드크로스

        **❌ 주의할 점**
        - 횡보장에서는 잘못된 신호 많음
        - 신호가 늦게 나오는 특성
        """)

    with indicator_tabs[2]:  # 볼린저밴드
        st.markdown("""
        ### 📊 볼린저 밴드 (Bollinger Bands)

        **🔍 무엇인가요?**
        - 이동평균선을 중심으로 표준편차만큼 위아래 밴드 형성
        - 상단밴드, 중간선(이동평균), 하단밴드로 구성

        **📊 해석법**
        - **🟢 하단밴드 터치**: 과매도 → **매수 고려**
        - **🔴 상단밴드 터치**: 과매수 → **매도 고려**
        - **🎯 중간선 회귀**: 평균 회귀 성향

        **✅ 효과적인 사용**
        - 밴드 폭이 좁을 때: 큰 움직임 예상
        - 밴드 폭이 넓을 때: 변동성 큰 상황

        **❌ 주의할 점**
        - 강한 추세에서는 밴드를 따라 움직일 수 있음
        """)

    with indicator_tabs[3]:  # 이동평균
        st.markdown("""
        ### 📋 이동평균선 (Moving Average)

        **🔍 무엇인가요?**
        - 일정 기간의 평균 가격을 연결한 선
        - 단순이동평균(SMA), 지수이동평균(EMA) 등

        **📊 해석법**
        - **🟢 가격이 이평선 위**: 상승 추세
        - **🔴 가격이 이평선 아래**: 하락 추세
        - **🎯 이평선 교차**: 추세 변화 신호

        **✅ 활용법**
        - **단기선(5일) > 중기선(20일) > 장기선(60일)**: 강한 상승세
        - **지지/저항**: 이평선이 가격 지지/저항 역할

        **❌ 주의할 점**
        - 횡보장에서는 신호 신뢰도 낮음
        - 후행지표의 특성
        """)

    with indicator_tabs[4]:  # 스토캐스틱
        st.markdown("""
        ### ⚡ 스토캐스틱 (Stochastic)

        **🔍 무엇인가요?**
        - 일정 기간 내 고가-저가 범위에서 현재가의 위치
        - %K선과 %D선으로 구성

        **📊 해석법**
        - **🟢 20 이하**: 과매도 → **매수 신호**
        - **🔴 80 이상**: 과매수 → **매도 신호**

        **✅ 강한 신호**
        - %K가 %D를 아래에서 위로 돌파 (골든크로스)
        - %K가 %D를 위에서 아래로 돌파 (데드크로스)

        **❌ 주의할 점**
        - RSI보다 민감하여 잦은 신호 발생
        - 강한 추세에서는 과매수/과매도 지속
        """)

def show_strategy_guide():
    """매매 전략 가이드"""
    st.subheader("🎯 매매 전략 완전 가이드")

    strategy_tabs = st.tabs(["🎪 RSI 전략", "⚡ MACD 전략", "🎯 볼린저밴드", "🚀 복합전략", "💥 변동성돌파"])

    with strategy_tabs[0]:
        st.markdown("""
        ### 🎪 RSI 전략

        **📋 기본 원리**
        - RSI 30 이하에서 매수, 70 이상에서 매도
        - 과매도/과매수 구간을 이용한 역추세 전략

        **✅ 언제 잘 작동하나요?**
        - 횡보장이나 박스권에서 효과적
        - 변동성이 일정한 시장에서 유리

        **⚠️ 주의사항**
        - 강한 상승/하락 추세에서는 손실 위험
        - 30 이하에서도 계속 하락할 수 있음
        """)

    with strategy_tabs[4]:  # 변동성 돌파
        st.markdown("""
        ### 💥 변동성 돌파 전략 (Larry Williams)

        **📋 기본 원리**
        - 목표가 = 당일 시가 + (전일 변동폭 × k계수)
        - 가격이 목표가를 돌파하면 매수 신호

        **🔧 개선된 로직**
        - 목표가가 현재가보다 낮으면 자동 조정
        - 모멘텀 평가로 신호 정확도 향상

        **✅ 장점**
        - 강한 추세 시작을 포착 가능
        - 변동성에 따라 목표가 자동 조정

        **⚠️ 주의사항**
        - 가격이 이미 많이 오른 후에는 위험
        - k계수 조정 필요 (보통 0.3~0.7)
        """)

def show_system_guide():
    """시스템 사용법"""
    st.subheader("⚙️ 시스템 사용법")

    st.markdown("""
    ### 🚀 자동매매봇 사용법

    #### 1️⃣ 봇 생성
    1. **실전투자** 탭 이동
    2. **새 봇 생성** 섹션에서 설정
    3. **🎯 단일 코인 전용 모드** 체크 (추천)
    4. 코인 선택 (예: ENA)
    5. 거래 모드 선택 (시뮬레이션/실전거래)

    #### 2️⃣ 봇 관리
    - **▶️ 시작**: 봇 가동
    - **📊 상세보기**: 포지션 및 거래내역 확인
    - **🗑️ 삭제**: 봇 제거

    #### 3️⃣ 실시간 모니터링
    - **포트폴리오** 탭에서 실시간 거래내역 확인
    - **🔄 실시간 갱신** 체크하면 자동 업데이트

    ### 💡 팁
    - 서버 재시작해도 봇 설정 자동 복원
    - 시뮬레이션으로 충분히 테스트 후 실전거래 진행
    - 단일 코인 모드가 초보자에게 더 안전
    """)

def show_warning_guide():
    """주의사항"""
    st.subheader("⚠️ 중요 주의사항")

    st.error("""
    ### 🚨 실전거래 경고

    **실전거래는 실제 돈을 사용합니다!**
    - 빗썸 계좌의 실제 KRW 잔고로 거래 실행
    - 손실 발생 시 실제 손해 발생
    - 충분한 테스트 없이 실전거래 금지
    """)

    st.warning("""
    ### ⚠️ 투자 위험 알림

    1. **과도한 투자 금지**
       - 투자 가능한 여유 자금만 사용
       - 생활비나 비상금 투자 절대 금지

    2. **기술적 분석의 한계**
       - 모든 지표가 100% 정확하지 않음
       - 예상과 다른 움직임 발생 가능

    3. **시장 리스크**
       - 암호화폐는 변동성이 매우 큼
       - 급격한 가격 변동 가능
    """)

    st.info("""
    ### 💡 안전한 사용법

    1. **시뮬레이션부터 시작**
       - 최소 1주일 이상 시뮬레이션 테스트
       - 전략별 성과 확인 후 실전 진행

    2. **단일 코인 모드 활용**
       - 초보자는 단일 코인으로 시작
       - 위험 분산보다는 집중 투자

    3. **손절/익절 설정**
       - 반드시 손절가 설정
       - 감정에 휘둘리지 말고 규칙 준수
    """)

def show_realtime_logs():
    """실시간 로그 탭"""
    st.header("📜 실시간 로그")

    # 로그 필터
    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        log_level = st.selectbox(
            "로그 레벨",
            ["전체", "INFO", "WARNING", "ERROR", "SUCCESS"],
            index=0
        )

    with col2:
        log_limit = st.number_input(
            "표시할 로그 수",
            min_value=10,
            max_value=1000,
            value=100,
            step=10
        )

    with col3:
        if st.button("🔄 새로고침"):
            st.rerun()

    # 자동 새로고침
    auto_refresh = st.checkbox("자동 새로고침 (10초)")

    # 효율적인 자동 새로고침 구현
    if auto_refresh:
        # 메타 태그를 사용한 자동 새로고침
        st.markdown("""
        <meta http-equiv="refresh" content="10">
        <div style="background-color: #f0f2f6; padding: 8px; border-radius: 5px; margin: 5px 0;">
            🔄 <small><strong>자동 새로고침 활성화</strong> - 10초마다 새로고침됩니다.</small>
        </div>
        """, unsafe_allow_html=True)

    # 실시간 로그 표시
    logs = st.session_state.realtime_logs

    if logs:
        # 로그 레벨별 필터링
        if log_level != "전체":
            filtered_logs = [log for log in logs if log.get('level') == log_level]
        else:
            filtered_logs = logs

        # 최신 로그부터 표시
        recent_logs = list(reversed(filtered_logs[-log_limit:]))

        # 로그 표시
        for log in recent_logs:
            timestamp = log.get('timestamp', datetime.now())
            level = log.get('level', 'INFO')
            message = log.get('message', '')

            # 레벨별 색상
            if level == 'ERROR':
                st.error(f"[{timestamp.strftime('%H:%M:%S')}] {message}")
            elif level == 'WARNING':
                st.warning(f"[{timestamp.strftime('%H:%M:%S')}] {message}")
            elif level == 'SUCCESS':
                st.success(f"[{timestamp.strftime('%H:%M:%S')}] {message}")
            else:
                st.info(f"[{timestamp.strftime('%H:%M:%S')}] {message}")

    else:
        st.info("표시할 로그가 없습니다.")

def show_api_settings():
    """API 설정 탭"""
    st.header("🔧 API 설정")

    config_manager = st.session_state.config_manager

    # 현재 API 상태
    api_config = APIConfig()
    current_status = api_config.get_api_status()

    col1, col2, col3 = st.columns(3)

    with col1:
        status_color = "🟢" if current_status['configured'] else "🔴"
        st.metric("API 상태", f"{status_color} {'설정됨' if current_status['configured'] else '미설정'}")

    with col2:
        if current_status['configured']:
            client = BithumbClient()
            connection_ok = client.test_connection()
            conn_color = "🟢" if connection_ok else "🔴"
            st.metric("연결 상태", f"{conn_color} {'연결됨' if connection_ok else '연결실패'}")
        else:
            st.metric("연결 상태", "🔴 미확인")

    with col3:
        st.metric("API 키 길이", current_status['api_key_length'])

    st.markdown("---")

    # API 설정 폼
    with st.form("api_settings"):
        st.subheader("API 자격증명 설정")

        current_api_key = config_manager.get('api.bithumb_api_key', '')
        current_secret_key = config_manager.get('api.bithumb_secret_key', '')

        api_key = st.text_input(
            "Bithumb API Key",
            value=current_api_key,
            type="password",
            help="빗썸에서 발급받은 API 키를 입력하세요"
        )

        secret_key = st.text_input(
            "Bithumb Secret Key",
            value=current_secret_key,
            type="password",
            help="빗썸에서 발급받은 Secret 키를 입력하세요"
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.form_submit_button("💾 설정 저장", type="primary"):
                try:
                    config_manager.update_api_credentials(api_key, secret_key)
                    st.success("✅ API 설정이 저장되었습니다!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ API 설정 저장 오류: {e}")

        with col2:
            if st.form_submit_button("🧪 연결 테스트"):
                if api_key and secret_key:
                    try:
                        test_client = BithumbClient(api_key, secret_key)
                        if test_client.test_connection():
                            st.success("✅ API 연결 테스트 성공!")
                        else:
                            st.error("❌ API 연결 테스트 실패!")
                    except Exception as e:
                        st.error(f"❌ 연결 테스트 오류: {e}")
                else:
                    st.warning("⚠️ API 키와 Secret 키를 모두 입력해주세요.")

def show_trading_settings():
    """거래 설정 탭"""
    st.header("⚙️ 거래 설정")

    config_manager = st.session_state.config_manager

    # 현재 설정 로드
    trading_config = config_manager.get_trading_config()

    with st.form("trading_settings"):
        st.subheader("기본 거래 설정")

        col1, col2 = st.columns(2)

        with col1:
            default_strategy = st.selectbox(
                "기본 전략",
                ["RSI 전략", "MACD 전략", "Bollinger Bands 전략", "복합 전략", "변동성 돌파 전략"],
                index=["RSI 전략", "MACD 전략", "Bollinger Bands 전략", "복합 전략", "변동성 돌파 전략"].index(
                    trading_config.get('default_strategy', '복합 전략')
                )
            )

            default_capital = st.number_input(
                "기본 자본 (원)",
                min_value=100000,
                max_value=1000000000,
                value=trading_config.get('default_capital', 1000000),
                step=100000,
                format="%d"
            )

        with col2:
            trading_mode = st.selectbox(
                "거래 모드",
                ["시뮬레이션", "실전"],
                index=0 if trading_config.get('trading_mode', '시뮬레이션') == '시뮬레이션' else 1
            )

            position_size_pct = st.slider(
                "포지션 크기 (%)",
                min_value=1,
                max_value=50,
                value=trading_config.get('position_size_percent', 10),
                help="총 자본 대비 개별 포지션 크기"
            )

        st.subheader("리스크 관리")

        col1, col2, col3 = st.columns(3)

        with col1:
            stop_loss_pct = st.slider(
                "손절 비율 (%)",
                min_value=1,
                max_value=20,
                value=trading_config.get('stop_loss_percent', 5)
            )

        with col2:
            take_profit_pct = st.slider(
                "익절 비율 (%)",
                min_value=5,
                max_value=50,
                value=trading_config.get('take_profit_percent', 20)
            )

        with col3:
            max_positions = st.number_input(
                "최대 보유 종목",
                min_value=1,
                max_value=20,
                value=trading_config.get('max_positions', 10)
            )

        st.subheader("자동거래 설정")

        auto_trading = st.checkbox(
            "자동거래 활성화",
            value=trading_config.get('auto_trading', False),
            help="체크 시 설정된 전략에 따라 자동으로 거래를 실행합니다"
        )

        if auto_trading:
            st.warning("⚠️ 자동거래는 실제 자금 손실의 위험이 있습니다. 신중하게 사용하세요.")

        # 설정 저장
        if st.form_submit_button("💾 설정 저장", type="primary"):
            try:
                # 거래 설정 업데이트
                config_manager.set('trading.default_strategy', default_strategy)
                config_manager.set('trading.default_capital', default_capital)
                config_manager.set('trading.trading_mode', trading_mode)
                config_manager.set('trading.position_size_percent', position_size_pct)
                config_manager.set('trading.stop_loss_percent', stop_loss_pct)
                config_manager.set('trading.take_profit_percent', take_profit_pct)
                config_manager.set('trading.max_positions', max_positions)
                config_manager.set('trading.auto_trading', auto_trading)

                st.success("✅ 거래 설정이 저장되었습니다!")

            except Exception as e:
                st.error(f"❌ 설정 저장 오류: {e}")

def show_system_status():
    """시스템 상태 탭"""
    st.header("📊 시스템 상태")

    # 시스템 정보
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Python 버전", f"{sys.version_info.major}.{sys.version_info.minor}")

    with col2:
        st.metric("Streamlit 버전", st.__version__)

    with col3:
        uptime = datetime.now() - datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        st.metric("가동 시간", f"{uptime.seconds // 3600}시간")

    with col4:
        session_count = len([key for key in st.session_state.keys() if not key.startswith('_')])
        st.metric("세션 변수", f"{session_count}개")

    st.markdown("---")

    # 모듈 상태
    st.subheader("📦 모듈 상태")

    modules_status = [
        ("API 클라이언트", "src.api.bithumb_client"),
        ("데이터 수집기", "src.utils.data_fetcher"),
        ("기술적 분석", "src.indicators.technical_analysis"),
        ("트레이딩 전략", "src.strategies.trading_strategies"),
        ("백테스팅 엔진", "src.backtesting.backtest_engine"),
        ("포트폴리오 관리", "src.trading.portfolio_manager"),
    ]

    for module_name, module_path in modules_status:
        try:
            __import__(module_path)
            st.success(f"✅ {module_name}: 정상")
        except ImportError as e:
            st.error(f"❌ {module_name}: 오류 - {e}")

    st.markdown("---")

    # 설정 상태
    st.subheader("⚙️ 설정 상태")

    config_manager = st.session_state.config_manager

    config_status = [
        ("API 설정", config_manager.is_api_configured()),
        ("거래 설정", True),  # 항상 기본값이 있음
        ("지표 설정", True),  # 항상 기본값이 있음
    ]

    for config_name, is_configured in config_status:
        if is_configured:
            st.success(f"✅ {config_name}: 설정됨")
        else:
            st.warning(f"⚠️ {config_name}: 미설정")

    st.markdown("---")

    # 캐시 상태
    st.subheader("💾 캐시 상태")

    # Streamlit 캐시 정리 버튼
    if st.button("🗑️ 캐시 정리"):
        st.cache_data.clear()
        st.cache_resource.clear()
        st.success("✅ 캐시가 정리되었습니다!")

    # 세션 상태 초기화 버튼
    if st.button("🔄 세션 초기화", type="secondary"):
        for key in list(st.session_state.keys()):
            if not key.startswith('_'):
                del st.session_state[key]
        st.success("✅ 세션이 초기화되었습니다!")
        st.rerun()

if __name__ == "__main__":
    main()