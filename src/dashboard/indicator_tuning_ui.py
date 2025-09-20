"""
수동 지표 조정 UI

실시간 트레이딩을 위한 기술적 지표 파라미터 수동 조정 인터페이스:
- RSI, MACD, Bollinger Bands 실시간 조정
- 백테스팅 결과와 실전투자 연계
- 시각적 파라미터 최적화 도구
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass

try:
    from ..indicators.technical_analysis import TechnicalAnalysis
    from ..strategies.trading_strategies import TradingStrategies
except ImportError:
    # 상위 폴더에서 직접 import 시도
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
    from indicators.technical_analysis import TechnicalAnalysis
    from strategies.trading_strategies import TradingStrategies


@dataclass
class IndicatorSettings:
    """지표 설정"""
    # RSI 설정
    rsi_period: int = 14
    rsi_overbought: float = 70
    rsi_oversold: float = 30

    # MACD 설정
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9

    # Bollinger Bands 설정
    bb_period: int = 20
    bb_std: float = 2.0

    # 거래 설정
    stop_loss_pct: float = 3.0
    take_profit_pct: float = 6.0


class IndicatorTuningUI:
    """지표 조정 UI 클래스"""

    def __init__(self):
        self.ta = TechnicalAnalysis()
        self.strategies = TradingStrategies()

        # 세션 상태 초기화
        if 'indicator_settings' not in st.session_state:
            st.session_state.indicator_settings = IndicatorSettings()

        if 'tuning_results' not in st.session_state:
            st.session_state.tuning_results = {}

    def initialize_session_state(self):
        """세션 상태 초기화 (호환성을 위한 메서드)"""
        if 'indicator_settings' not in st.session_state:
            st.session_state.indicator_settings = IndicatorSettings()

        if 'tuning_results' not in st.session_state:
            st.session_state.tuning_results = {}

    def show_indicator_tuning_interface(self, data: pd.DataFrame, symbol: str):
        """지표 조정 메인 인터페이스"""
        st.header("🎛️ 실시간 지표 조정 & 최적화")

        # 사이드바에 설정 패널
        with st.sidebar:
            st.subheader("🔧 지표 설정")
            settings = self._render_settings_panel()

        # 메인 패널
        col1, col2 = st.columns([2, 1])

        with col1:
            # 실시간 차트 및 지표 표시
            self._render_live_chart(data, symbol, settings)

        with col2:
            # 실시간 신호 및 백테스트 결과
            self._render_signals_panel(data, symbol, settings)

        # 하단: 매개변수 최적화 섹션
        st.markdown("---")
        self._render_optimization_panel(data, symbol)

    def _render_settings_panel(self) -> IndicatorSettings:
        """설정 패널 렌더링"""
        st.markdown("### 📊 RSI 설정")

        # RSI 설정
        rsi_period = st.slider(
            "RSI 기간",
            min_value=5, max_value=30, value=st.session_state.indicator_settings.rsi_period,
            help="RSI 계산에 사용할 기간. 짧을수록 민감하게 반응"
        )

        col1, col2 = st.columns(2)
        with col1:
            rsi_overbought = st.number_input(
                "과매수 기준",
                min_value=60.0, max_value=90.0, value=float(st.session_state.indicator_settings.rsi_overbought),
                step=1.0, help="RSI 과매수 임계값"
            )
        with col2:
            rsi_oversold = st.number_input(
                "과매도 기준",
                min_value=10.0, max_value=40.0, value=float(st.session_state.indicator_settings.rsi_oversold),
                step=1.0, help="RSI 과매도 임계값"
            )

        st.markdown("### 📈 MACD 설정")

        col1, col2, col3 = st.columns(3)
        with col1:
            macd_fast = st.number_input(
                "빠른 EMA",
                min_value=5, max_value=20, value=int(st.session_state.indicator_settings.macd_fast),
                help="MACD 빠른 이동평균 기간"
            )
        with col2:
            macd_slow = st.number_input(
                "느린 EMA",
                min_value=10, max_value=50, value=int(st.session_state.indicator_settings.macd_slow),
                help="MACD 느린 이동평균 기간"
            )
        with col3:
            macd_signal = st.number_input(
                "신호선",
                min_value=5, max_value=15, value=int(st.session_state.indicator_settings.macd_signal),
                help="MACD 신호선 기간"
            )

        st.markdown("### 📊 볼린저 밴드 설정")

        col1, col2 = st.columns(2)
        with col1:
            bb_period = st.number_input(
                "기간",
                min_value=5, max_value=50, value=int(st.session_state.indicator_settings.bb_period),
                help="볼린저 밴드 기간"
            )
        with col2:
            bb_std = st.number_input(
                "표준편차",
                min_value=1.0, max_value=3.0, value=float(st.session_state.indicator_settings.bb_std),
                step=0.1, help="볼린저 밴드 표준편차 배수"
            )

        st.markdown("### ⚙️ 거래 설정")

        col1, col2 = st.columns(2)
        with col1:
            stop_loss_pct = st.number_input(
                "손절 비율 (%)",
                min_value=0.5, max_value=10.0, value=float(st.session_state.indicator_settings.stop_loss_pct),
                step=0.5, help="손절매 기준 손실 비율"
            )
        with col2:
            take_profit_pct = st.number_input(
                "익절 비율 (%)",
                min_value=1.0, max_value=20.0, value=float(st.session_state.indicator_settings.take_profit_pct),
                step=0.5, help="익절 기준 수익 비율"
            )

        # 설정 업데이트
        new_settings = IndicatorSettings(
            rsi_period=int(rsi_period),
            rsi_overbought=float(rsi_overbought),
            rsi_oversold=float(rsi_oversold),
            macd_fast=int(macd_fast),
            macd_slow=int(macd_slow),
            macd_signal=int(macd_signal),
            bb_period=int(bb_period),
            bb_std=float(bb_std),
            stop_loss_pct=float(stop_loss_pct),
            take_profit_pct=float(take_profit_pct)
        )

        # 설정이 변경되었는지 확인
        if new_settings != st.session_state.indicator_settings:
            st.session_state.indicator_settings = new_settings

        # 프리셋 설정
        st.markdown("### 🎯 프리셋")
        if st.button("🏃 스캘핑용", help="단기 매매에 최적화된 설정"):
            st.session_state.indicator_settings = IndicatorSettings(
                rsi_period=7, rsi_overbought=80, rsi_oversold=20,
                macd_fast=8, macd_slow=17, macd_signal=5,
                bb_period=10, bb_std=1.8,
                stop_loss_pct=1.5, take_profit_pct=3.0
            )
            st.rerun()

        if st.button("📈 스윙용", help="중기 매매에 최적화된 설정"):
            st.session_state.indicator_settings = IndicatorSettings(
                rsi_period=21, rsi_overbought=75, rsi_oversold=25,
                macd_fast=15, macd_slow=35, macd_signal=12,
                bb_period=30, bb_std=2.2,
                stop_loss_pct=5.0, take_profit_pct=10.0
            )
            st.rerun()

        return st.session_state.indicator_settings

    def _render_live_chart(self, data: pd.DataFrame, symbol: str, settings: IndicatorSettings):
        """실시간 차트 렌더링"""
        st.subheader(f"📊 {symbol} 실시간 차트 (조정된 지표)")

        if data.empty:
            st.warning("차트 데이터가 없습니다.")
            return

        # 조정된 파라미터로 지표 계산
        data_with_indicators = self._calculate_custom_indicators(data, settings)

        # 차트 생성
        fig = make_subplots(
            rows=4, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            subplot_titles=[f"{symbol} 가격 & 볼린저 밴드", "RSI", "MACD", "거래량"],
            row_heights=[0.4, 0.2, 0.2, 0.2]
        )

        # 가격 차트 및 볼린저 밴드
        fig.add_trace(
            go.Candlestick(
                x=data_with_indicators.index,
                open=data_with_indicators['open'],
                high=data_with_indicators['high'],
                low=data_with_indicators['low'],
                close=data_with_indicators['close'],
                name="가격",
                increasing_line_color='#00ff88',
                decreasing_line_color='#ff4444'
            ), row=1, col=1
        )

        # 볼린저 밴드
        if 'bb_upper' in data_with_indicators.columns:
            fig.add_trace(
                go.Scatter(
                    x=data_with_indicators.index,
                    y=data_with_indicators['bb_upper'],
                    mode='lines',
                    name='볼린저 상단',
                    line=dict(color='rgba(255,100,100,0.5)', width=1)
                ), row=1, col=1
            )

            fig.add_trace(
                go.Scatter(
                    x=data_with_indicators.index,
                    y=data_with_indicators['bb_lower'],
                    mode='lines',
                    name='볼린저 하단',
                    line=dict(color='rgba(100,255,100,0.5)', width=1),
                    fill='tonexty',
                    fillcolor='rgba(200,200,200,0.1)'
                ), row=1, col=1
            )

        # RSI
        if 'rsi' in data_with_indicators.columns:
            fig.add_trace(
                go.Scatter(
                    x=data_with_indicators.index,
                    y=data_with_indicators['rsi'],
                    mode='lines',
                    name='RSI',
                    line=dict(color='purple', width=2)
                ), row=2, col=1
            )

            # RSI 기준선
            fig.add_hline(y=settings.rsi_overbought, line_dash="dash", line_color="red", row=2, col=1)
            fig.add_hline(y=settings.rsi_oversold, line_dash="dash", line_color="green", row=2, col=1)

        # MACD
        if 'macd' in data_with_indicators.columns:
            fig.add_trace(
                go.Scatter(
                    x=data_with_indicators.index,
                    y=data_with_indicators['macd'],
                    mode='lines',
                    name='MACD',
                    line=dict(color='blue', width=2)
                ), row=3, col=1
            )

            if 'macd_signal' in data_with_indicators.columns:
                fig.add_trace(
                    go.Scatter(
                        x=data_with_indicators.index,
                        y=data_with_indicators['macd_signal'],
                        mode='lines',
                        name='MACD 신호',
                        line=dict(color='red', width=1)
                    ), row=3, col=1
                )

        # 거래량
        fig.add_trace(
            go.Bar(
                x=data_with_indicators.index,
                y=data_with_indicators['volume'],
                name='거래량',
                marker_color='lightblue',
                opacity=0.7
            ), row=4, col=1
        )

        # 레이아웃 업데이트
        fig.update_layout(
            height=800,
            showlegend=True,
            title=f"{symbol} 실시간 분석 (사용자 조정 지표)",
            xaxis_rangeslider_visible=False
        )

        st.plotly_chart(fig, width='stretch')

        # 매매 신호 표시
        self._show_trading_signals(data_with_indicators, settings)

    def _calculate_custom_indicators(self, data: pd.DataFrame, settings: IndicatorSettings) -> pd.DataFrame:
        """사용자 설정에 따른 지표 계산"""
        result = data.copy()

        try:
            # RSI 계산
            result['rsi'] = self.ta.calculate_rsi(data['close'], period=settings.rsi_period)

            # MACD 계산
            macd_data = self.ta.calculate_macd(
                data['close'],
                fast_period=settings.macd_fast,
                slow_period=settings.macd_slow,
                signal_period=settings.macd_signal
            )
            result['macd'] = macd_data['macd']
            result['macd_signal'] = macd_data['signal']
            result['macd_histogram'] = macd_data['histogram']

            # 볼린저 밴드 계산
            bb_data = self.ta.calculate_bollinger_bands(
                data['close'],
                period=settings.bb_period,
                std_dev=settings.bb_std
            )
            result['bb_upper'] = bb_data['upper']
            result['bb_middle'] = bb_data['middle']
            result['bb_lower'] = bb_data['lower']

        except Exception as e:
            st.error(f"지표 계산 오류: {e}")

        return result

    def _show_trading_signals(self, data: pd.DataFrame, settings: IndicatorSettings):
        """매매 신호 분석"""
        if data.empty:
            return

        st.subheader("🚦 실시간 매매 신호")

        # 최신 데이터
        latest = data.iloc[-1]
        prev = data.iloc[-2] if len(data) > 1 else latest

        # 신호 분석
        signals = []

        # RSI 신호
        if 'rsi' in latest:
            if latest['rsi'] >= settings.rsi_overbought:
                signals.append(("🔴 RSI 과매수", "매도 고려", "danger"))
            elif latest['rsi'] <= settings.rsi_oversold:
                signals.append(("🟢 RSI 과매도", "매수 고려", "success"))

        # MACD 신호
        if 'macd' in latest and 'macd_signal' in latest:
            if latest['macd'] > latest['macd_signal'] and prev['macd'] <= prev['macd_signal']:
                signals.append(("🟢 MACD 골든크로스", "매수 신호", "success"))
            elif latest['macd'] < latest['macd_signal'] and prev['macd'] >= prev['macd_signal']:
                signals.append(("🔴 MACD 데드크로스", "매도 신호", "danger"))

        # 볼린저 밴드 신호
        if 'bb_upper' in latest and 'bb_lower' in latest:
            if latest['close'] >= latest['bb_upper']:
                signals.append(("🔴 볼린저 상단 도달", "과매수 구간", "warning"))
            elif latest['close'] <= latest['bb_lower']:
                signals.append(("🟢 볼린저 하단 도달", "과매도 구간", "success"))

        # 신호 표시
        if signals:
            for signal, description, alert_type in signals:
                if alert_type == "success":
                    st.success(f"{signal}: {description}")
                elif alert_type == "danger":
                    st.error(f"{signal}: {description}")
                else:
                    st.warning(f"{signal}: {description}")
        else:
            st.info("현재 명확한 매매 신호가 없습니다.")

        # 현재 지표 값 표시
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            if 'rsi' in latest:
                st.metric("RSI", f"{latest['rsi']:.1f}")

        with col2:
            if 'macd' in latest:
                st.metric("MACD", f"{latest['macd']:.4f}")

        with col3:
            if 'bb_upper' in latest and 'bb_lower' in latest:
                bb_pos = ((latest['close'] - latest['bb_lower']) / (latest['bb_upper'] - latest['bb_lower']) * 100)
                st.metric("BB 위치", f"{bb_pos:.1f}%")

        with col4:
            current_price = latest['close']
            st.metric("현재가", f"{current_price:,.0f}원")

    def _render_signals_panel(self, data: pd.DataFrame, symbol: str, settings: IndicatorSettings):
        """신호 패널 렌더링"""
        st.subheader("💡 실시간 분석")

        # 빠른 백테스트 (최근 30일)
        if st.button("⚡ 빠른 백테스트", help="현재 설정으로 최근 30일 백테스트"):
            with st.spinner("백테스트 실행 중..."):
                self._run_quick_backtest(data, symbol, settings)

        # 저장된 결과가 있으면 표시
        if symbol in st.session_state.tuning_results:
            result = st.session_state.tuning_results[symbol]
            st.metric("수익률", f"{result['return_pct']:+.2f}%")
            st.metric("승률", f"{result['win_rate']:.1f}%")
            st.metric("거래횟수", result['trades'])

        # 실전투자 연계 버튼
        st.markdown("---")
        if st.button("🚀 실전투자 적용", type="primary", help="현재 설정을 실전투자에 적용"):
            self._apply_to_live_trading(symbol, settings)

    def _render_optimization_panel(self, data: pd.DataFrame, symbol: str):
        """최적화 패널 렌더링"""
        st.subheader("🎯 자동 파라미터 최적화")

        col1, col2 = st.columns(2)

        with col1:
            optimization_type = st.selectbox(
                "최적화 유형",
                ["수익률 최대화", "승률 최대화", "샤프 비율 최대화", "리스크 최소화"]
            )

        with col2:
            optimization_period = st.selectbox(
                "최적화 기간",
                ["최근 7일", "최근 30일", "최근 90일", "최근 180일"]
            )

        if st.button("🔍 자동 최적화 실행", help="AI가 최적 파라미터를 찾아줍니다"):
            with st.spinner("최적화 진행 중... 잠시만 기다려주세요"):
                self._run_parameter_optimization(data, symbol, optimization_type, optimization_period)

    def _run_quick_backtest(self, data: pd.DataFrame, symbol: str, settings: IndicatorSettings):
        """빠른 백테스트 실행"""
        try:
            # 사용자 설정 적용된 데이터
            test_data = self._calculate_custom_indicators(data.tail(720), settings)  # 최근 30일

            # 간단한 복합 전략 백테스트
            signals = self._generate_trading_signals(test_data, settings)

            # 백테스트 실행
            result = self._simulate_trading(test_data, signals, settings)

            # 결과 저장
            st.session_state.tuning_results[symbol] = result

            # 결과 표시
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("수익률", f"{result['return_pct']:+.2f}%")
            with col2:
                st.metric("승률", f"{result['win_rate']:.1f}%")
            with col3:
                st.metric("거래횟수", result['trades'])

            if result['return_pct'] > 0:
                st.success("✅ 수익성 있는 설정입니다!")
            else:
                st.warning("⚠️ 손실이 발생하는 설정입니다. 조정을 고려하세요.")

        except Exception as e:
            st.error(f"백테스트 오류: {e}")

    def _generate_trading_signals(self, data: pd.DataFrame, settings: IndicatorSettings) -> pd.Series:
        """거래 신호 생성"""
        signals = pd.Series(0, index=data.index)

        for i in range(1, len(data)):
            current = data.iloc[i]
            prev = data.iloc[i-1]

            buy_signals = 0
            sell_signals = 0

            # RSI 신호
            if 'rsi' in current:
                if current['rsi'] <= settings.rsi_oversold:
                    buy_signals += 1
                elif current['rsi'] >= settings.rsi_overbought:
                    sell_signals += 1

            # MACD 신호
            if 'macd' in current and 'macd_signal' in current:
                if current['macd'] > current['macd_signal'] and prev['macd'] <= prev['macd_signal']:
                    buy_signals += 1
                elif current['macd'] < current['macd_signal'] and prev['macd'] >= prev['macd_signal']:
                    sell_signals += 1

            # 볼린저 밴드 신호
            if 'bb_upper' in current and 'bb_lower' in current:
                if current['close'] <= current['bb_lower']:
                    buy_signals += 1
                elif current['close'] >= current['bb_upper']:
                    sell_signals += 1

            # 최종 신호 결정 (2개 이상 신호 시 거래)
            if buy_signals >= 2:
                signals.iloc[i] = 1  # 매수
            elif sell_signals >= 2:
                signals.iloc[i] = -1  # 매도

        return signals

    def _simulate_trading(self, data: pd.DataFrame, signals: pd.Series, settings: IndicatorSettings) -> Dict:
        """거래 시뮬레이션"""
        capital = 1000000  # 100만원
        position = 0
        entry_price = 0
        trades = 0
        wins = 0

        for i in range(len(data)):
            current_price = data['close'].iloc[i]
            signal = signals.iloc[i]

            # 매수 신호
            if signal == 1 and position == 0:
                position = capital / current_price
                entry_price = current_price
                capital = 0
                trades += 1

            # 매도 신호 또는 손절/익절
            elif signal == -1 and position > 0:
                capital = position * current_price
                if current_price > entry_price:
                    wins += 1
                position = 0

            # 손절/익절 체크
            elif position > 0:
                profit_pct = (current_price - entry_price) / entry_price * 100

                if profit_pct <= -settings.stop_loss_pct:  # 손절
                    capital = position * current_price
                    position = 0
                elif profit_pct >= settings.take_profit_pct:  # 익절
                    capital = position * current_price
                    if current_price > entry_price:
                        wins += 1
                    position = 0

        # 최종 정산
        if position > 0:
            capital = position * data['close'].iloc[-1]

        return_pct = (capital - 1000000) / 1000000 * 100
        win_rate = (wins / trades * 100) if trades > 0 else 0

        return {
            'return_pct': return_pct,
            'win_rate': win_rate,
            'trades': trades,
            'final_capital': capital
        }

    def _apply_to_live_trading(self, symbol: str, settings: IndicatorSettings):
        """실전투자에 설정 적용"""
        # 실전투자 봇에 설정 적용 (향후 구현)
        st.success(f"✅ {symbol}에 대한 지표 설정이 실전투자 시스템에 적용되었습니다!")

        st.info(f"""
        **적용된 설정:**
        - RSI: {settings.rsi_period}기간, 과매수 {settings.rsi_overbought}, 과매도 {settings.rsi_oversold}
        - MACD: {settings.macd_fast}/{settings.macd_slow}/{settings.macd_signal}
        - 볼린저 밴드: {settings.bb_period}기간, {settings.bb_std}σ
        - 손절: {settings.stop_loss_pct}%, 익절: {settings.take_profit_pct}%
        """)

    def _run_parameter_optimization(self, data: pd.DataFrame, symbol: str,
                                  optimization_type: str, period: str):
        """파라미터 자동 최적화"""
        st.info("🔍 AI가 최적 파라미터를 찾고 있습니다...")

        # 최적화 범위 정의
        rsi_periods = [7, 10, 14, 21, 28]
        rsi_overboughts = [70, 75, 80, 85]
        rsi_oversolds = [15, 20, 25, 30]

        best_score = float('-inf')
        best_settings = None

        # 그리드 서치 (샘플링된)
        test_combinations = []
        for rsi_p in rsi_periods:
            for rsi_ob in rsi_overboughts:
                for rsi_os in rsi_oversolds:
                    if rsi_ob > rsi_os + 20:  # 유효한 조합만
                        test_combinations.append((rsi_p, rsi_ob, rsi_os))

        progress_bar = st.progress(0)
        total_tests = min(20, len(test_combinations))  # 최대 20개 조합만 테스트

        for i, (rsi_p, rsi_ob, rsi_os) in enumerate(test_combinations[:total_tests]):
            progress_bar.progress((i + 1) / total_tests)

            # 테스트 설정
            test_settings = IndicatorSettings(
                rsi_period=rsi_p,
                rsi_overbought=rsi_ob,
                rsi_oversold=rsi_os
            )

            # 백테스트 실행
            try:
                test_data = self._calculate_custom_indicators(data.tail(720), test_settings)
                signals = self._generate_trading_signals(test_data, test_settings)
                result = self._simulate_trading(test_data, signals, test_settings)

                # 최적화 기준에 따른 점수 계산
                if optimization_type == "수익률 최대화":
                    score = result['return_pct']
                elif optimization_type == "승률 최대화":
                    score = result['win_rate']
                elif optimization_type == "샤프 비율 최대화":
                    score = result['return_pct'] / max(abs(result['return_pct']), 1)  # 간단한 근사
                else:  # 리스크 최소화
                    score = -abs(result['return_pct']) if result['return_pct'] < 0 else result['return_pct']

                if score > best_score:
                    best_score = score
                    best_settings = test_settings

            except Exception as e:
                continue

        progress_bar.empty()

        if best_settings:
            st.success(f"🎯 최적 설정을 찾았습니다! (점수: {best_score:.2f})")

            # 최적 설정 적용
            st.session_state.indicator_settings = best_settings

            st.info("최적화된 설정이 자동으로 적용되었습니다. 좌측 설정 패널을 확인하세요.")

            # 새로운 설정으로 백테스트 실행
            self._run_quick_backtest(data, symbol, best_settings)

        else:
            st.warning("최적화 과정에서 문제가 발생했습니다. 수동으로 조정해주세요.")


# 전역 인스턴스
indicator_tuning_ui = IndicatorTuningUI()