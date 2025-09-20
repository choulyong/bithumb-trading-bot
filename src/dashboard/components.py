"""
대시보드 컴포넌트

Streamlit 대시보드의 재사용 가능한 컴포넌트들을 정의합니다.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

class DashboardComponents:
    """대시보드 컴포넌트 클래스"""

    @staticmethod
    def create_metric_cards(metrics: List[Dict[str, Any]], cols: int = 4) -> None:
        """
        고급 메트릭 카드들을 생성 - 전문적인 트레이딩 대시보드 스타일

        Args:
            metrics: [{'label': str, 'value': str, 'delta': str, 'trend': str, 'color': str}] 형태의 메트릭 리스트
            cols: 컬럼 수
        """
        try:
            columns = st.columns(cols)

            for i, metric in enumerate(metrics):
                with columns[i % cols]:
                    # 색상 정의
                    trend = metric.get('trend', 'neutral')
                    if trend == 'up':
                        trend_color = '#10B981'  # green
                        trend_icon = '⬆️'
                    elif trend == 'down':
                        trend_color = '#EF4444'  # red
                        trend_icon = '⬇️'
                    else:
                        trend_color = '#6B7280'  # gray
                        trend_icon = '➡️'

                    # 커스텀 메트릭 카드 HTML
                    metric_html = f"""
                    <div style="
                        background: var(--card-bg);
                        border: 1px solid var(--border-color);
                        border-radius: 12px;
                        padding: 1.25rem;
                        margin: 0.5rem 0;
                        box-shadow: var(--shadow-sm);
                        transition: all 0.3s ease;
                        position: relative;
                        overflow: hidden;
                    " class="metric-card-custom">
                        <div style="
                            position: absolute;
                            top: 0;
                            left: 0;
                            right: 0;
                            height: 3px;
                            background: linear-gradient(90deg, var(--accent-blue), var(--accent-purple));
                        "></div>

                        <div style="
                            font-size: 0.875rem;
                            color: var(--text-secondary);
                            font-weight: 500;
                            text-transform: uppercase;
                            letter-spacing: 0.05em;
                            margin-bottom: 0.5rem;
                            display: flex;
                            align-items: center;
                            gap: 0.25rem;
                        ">
                            {metric.get('icon', '')}
                            {metric.get('label', '')}
                        </div>

                        <div style="
                            font-size: 1.75rem;
                            font-weight: 700;
                            color: var(--text-primary);
                            font-family: 'JetBrains Mono', monospace;
                            line-height: 1.2;
                            margin-bottom: 0.25rem;
                        ">
                            {metric.get('value', '')}
                        </div>

                        <div style="
                            font-size: 0.875rem;
                            font-weight: 600;
                            color: {trend_color};
                            display: flex;
                            align-items: center;
                            gap: 0.25rem;
                        ">
                            <span>{trend_icon}</span>
                            {metric.get('delta', '')}
                        </div>
                    </div>
                    """

                    st.markdown(metric_html, unsafe_allow_html=True)

                    # 호버 효과를 위한 CSS 추가
                    st.markdown("""
                    <style>
                    .metric-card-custom:hover {
                        transform: translateY(-2px);
                        box-shadow: var(--shadow-lg);
                        border-color: var(--accent-blue);
                    }
                    </style>
                    """, unsafe_allow_html=True)

        except Exception as e:
            st.error(f"메트릭 카드 생성 오류: {e}")

    @staticmethod
    def create_candlestick_chart(data: pd.DataFrame, title: str = "캔들스틱 차트",
                               indicators: Dict[str, bool] = None) -> go.Figure:
        """
        고급 캔들스틱 차트 생성 - 전문적인 트레이딩 차트

        Args:
            data: OHLCV 데이터
            title: 차트 제목
            indicators: 표시할 지표들 {'rsi': True, 'macd': True, ...}

        Returns:
            Plotly 차트 객체
        """
        try:
            if indicators is None:
                indicators = {}

            # 서브플롯 개수 계산
            subplot_count = 1  # 메인 차트
            indicator_count = 0

            if indicators.get('volume', False):
                indicator_count += 1
            if indicators.get('rsi', False):
                indicator_count += 1
            if indicators.get('macd', False):
                indicator_count += 1
            if indicators.get('stochastic', False):
                indicator_count += 1

            subplot_count = 1 + indicator_count

            # 서브플롯 제목 생성
            subplot_titles = [title]
            if indicators.get('volume', False):
                subplot_titles.append('Volume')
            if indicators.get('rsi', False):
                subplot_titles.append('RSI (14)')
            if indicators.get('macd', False):
                subplot_titles.append('MACD (12,26,9)')
            if indicators.get('stochastic', False):
                subplot_titles.append('Stochastic %K,%D')

            # 동적 높이 계산
            main_height = 0.6 if indicator_count > 0 else 1.0
            indicator_heights = [0.4 / indicator_count] * indicator_count if indicator_count > 0 else []
            row_heights = [main_height] + indicator_heights

            fig = make_subplots(
                rows=subplot_count,
                cols=1,
                shared_xaxes=True,
                vertical_spacing=0.02,
                subplot_titles=subplot_titles,
                row_heights=row_heights,
                specs=[[{"secondary_y": False}]] * subplot_count
            )

            # 캔들스틱 차트 (개선된 스타일)
            # 상승/하락 색상 정의
            increasing_color = '#26a69a'  # 초록색 (상승)
            decreasing_color = '#ef5350'  # 빨간색 (하락)

            fig.add_trace(
                go.Candlestick(
                    x=data.index,
                    open=data['open'],
                    high=data['high'],
                    low=data['low'],
                    close=data['close'],
                    name='Price',
                    increasing=dict(
                        line=dict(color=increasing_color, width=1),
                        fillcolor=increasing_color
                    ),
                    decreasing=dict(
                        line=dict(color=decreasing_color, width=1),
                        fillcolor=decreasing_color
                    ),
                    whiskerwidth=0.8,
                    showlegend=False
                ),
                row=1, col=1
            )

            # 볼린저 밴드 (개선된 스타일)
            if 'bb_upper' in data.columns and indicators.get('bollinger', False):
                # 중간선
                if 'bb_middle' in data.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=data.index,
                            y=data['bb_middle'],
                            line=dict(color='rgba(255,193,7,0.8)', width=1.5, dash='dot'),
                            name='BB Middle',
                            showlegend=True,
                            legendgroup='bollinger'
                        ),
                        row=1, col=1
                    )

                # 상단 밴드
                fig.add_trace(
                    go.Scatter(
                        x=data.index,
                        y=data['bb_upper'],
                        line=dict(color='rgba(156,39,176,0.6)', width=1),
                        name='BB Upper',
                        showlegend=True,
                        legendgroup='bollinger'
                    ),
                    row=1, col=1
                )

                # 하단 밴드 (채우기 포함)
                fig.add_trace(
                    go.Scatter(
                        x=data.index,
                        y=data['bb_lower'],
                        line=dict(color='rgba(156,39,176,0.6)', width=1),
                        fill='tonexty',
                        fillcolor='rgba(156,39,176,0.05)',
                        name='BB Lower',
                        showlegend=True,
                        legendgroup='bollinger'
                    ),
                    row=1, col=1
                )

            # 이동평균선들 (개선된 스타일)
            ma_styles = [
                {'col': 'sma_5', 'name': 'MA5', 'color': '#2196f3', 'width': 1.5, 'dash': None},
                {'col': 'sma_20', 'name': 'MA20', 'color': '#ff9800', 'width': 2, 'dash': None},
                {'col': 'sma_60', 'name': 'MA60', 'color': '#4caf50', 'width': 2.5, 'dash': 'dash'},
                {'col': 'ema_12', 'name': 'EMA12', 'color': '#e91e63', 'width': 1.5, 'dash': 'dot'},
                {'col': 'ema_26', 'name': 'EMA26', 'color': '#9c27b0', 'width': 1.5, 'dash': 'dot'}
            ]

            for ma in ma_styles:
                if ma['col'] in data.columns and indicators.get('moving_averages', False):
                    fig.add_trace(
                        go.Scatter(
                            x=data.index,
                            y=data[ma['col']],
                            line=dict(
                                color=ma['color'],
                                width=ma['width'],
                                dash=ma['dash']
                            ),
                            name=ma['name'],
                            opacity=0.8,
                            showlegend=True,
                            legendgroup='ma'
                        ),
                        row=1, col=1
                    )

            # VWAP 추가 (개선된 스타일)
            if 'vwap' in data.columns and indicators.get('vwap', False):
                fig.add_trace(
                    go.Scatter(
                        x=data.index,
                        y=data['vwap'],
                        line=dict(color='#795548', width=2.5, dash='dashdot'),
                        name='VWAP',
                        opacity=0.9,
                        showlegend=True
                    ),
                    row=1, col=1
                )

            current_row = 2

            # 거래량 (첫 번째 지표로 이동)
            if 'volume' in data.columns and indicators.get('volume', False):
                # 거래량 바 차트 (상승/하락 색상 구분)
                volume_colors = [
                    increasing_color if close >= open_price else decreasing_color
                    for close, open_price in zip(data['close'], data['open'])
                ]

                fig.add_trace(
                    go.Bar(
                        x=data.index,
                        y=data['volume'],
                        name='Volume',
                        marker=dict(
                            color=volume_colors,
                            opacity=0.6,
                            line=dict(width=0)
                        ),
                        showlegend=False
                    ),
                    row=current_row, col=1
                )

                # 거래량 이동평균선 추가
                if len(data) >= 20:
                    volume_ma = data['volume'].rolling(20).mean()
                    fig.add_trace(
                        go.Scatter(
                            x=data.index,
                            y=volume_ma,
                            line=dict(color='#ff9800', width=1.5),
                            name='Vol MA(20)',
                            showlegend=False
                        ),
                        row=current_row, col=1
                    )

                current_row += 1

            # RSI 지표 (개선된 스타일)
            if 'rsi' in data.columns and indicators.get('rsi', False):
                # RSI 라인
                fig.add_trace(
                    go.Scatter(
                        x=data.index,
                        y=data['rsi'],
                        line=dict(color='#9c27b0', width=2),
                        name='RSI(14)',
                        showlegend=False
                    ),
                    row=current_row, col=1
                )

                # RSI 배경 영역
                fig.add_hrect(
                    y0=70, y1=100,
                    fillcolor='rgba(244,67,54,0.1)',
                    layer='below',
                    line_width=0,
                    row=current_row, col=1
                )

                fig.add_hrect(
                    y0=0, y1=30,
                    fillcolor='rgba(76,175,80,0.1)',
                    layer='below',
                    line_width=0,
                    row=current_row, col=1
                )

                # RSI 기준선
                fig.add_hline(
                    y=70,
                    line=dict(color='#f44336', width=1, dash='dash'),
                    row=current_row, col=1
                )
                fig.add_hline(
                    y=50,
                    line=dict(color='#9e9e9e', width=0.5, dash='dot'),
                    row=current_row, col=1
                )
                fig.add_hline(
                    y=30,
                    line=dict(color='#4caf50', width=1, dash='dash'),
                    row=current_row, col=1
                )

                current_row += 1

            # MACD 지표 (개선된 스타일)
            if 'macd' in data.columns and indicators.get('macd', False):
                # MACD 히스토그램 (먼저 그려서 배경에 표시)
                if 'macd_histogram' in data.columns:
                    histogram_colors = [
                        '#26a69a' if val >= 0 else '#ef5350'
                        for val in data['macd_histogram']
                    ]

                    fig.add_trace(
                        go.Bar(
                            x=data.index,
                            y=data['macd_histogram'],
                            name='MACD Histogram',
                            marker=dict(
                                color=histogram_colors,
                                opacity=0.4,
                                line=dict(width=0)
                            ),
                            showlegend=False
                        ),
                        row=current_row, col=1
                    )

                # MACD 라인
                fig.add_trace(
                    go.Scatter(
                        x=data.index,
                        y=data['macd'],
                        line=dict(color='#2196f3', width=2),
                        name='MACD',
                        showlegend=False
                    ),
                    row=current_row, col=1
                )

                # Signal 라인
                if 'macd_signal' in data.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=data.index,
                            y=data['macd_signal'],
                            line=dict(color='#ff9800', width=2),
                            name='Signal',
                            showlegend=False
                        ),
                        row=current_row, col=1
                    )

                # 제로 라인
                fig.add_hline(
                    y=0,
                    line=dict(color='#9e9e9e', width=0.5, dash='dot'),
                    row=current_row, col=1
                )

                current_row += 1


            # 스토캐스틱 지표 (개선된 스타일)
            if 'stoch_k' in data.columns and indicators.get('stochastic', False):
                # 스토캐스틱 배경 영역
                fig.add_hrect(
                    y0=80, y1=100,
                    fillcolor='rgba(244,67,54,0.1)',
                    layer='below',
                    line_width=0,
                    row=current_row, col=1
                )

                fig.add_hrect(
                    y0=0, y1=20,
                    fillcolor='rgba(76,175,80,0.1)',
                    layer='below',
                    line_width=0,
                    row=current_row, col=1
                )

                # %K 라인
                fig.add_trace(
                    go.Scatter(
                        x=data.index,
                        y=data['stoch_k'],
                        line=dict(color='#9c27b0', width=2),
                        name='%K',
                        showlegend=False
                    ),
                    row=current_row, col=1
                )

                # %D 라인
                if 'stoch_d' in data.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=data.index,
                            y=data['stoch_d'],
                            line=dict(color='#ff9800', width=2, dash='dash'),
                            name='%D',
                            showlegend=False
                        ),
                        row=current_row, col=1
                    )

                # 스토캐스틱 기준선
                fig.add_hline(
                    y=80,
                    line=dict(color='#f44336', width=1, dash='dash'),
                    row=current_row, col=1
                )
                fig.add_hline(
                    y=50,
                    line=dict(color='#9e9e9e', width=0.5, dash='dot'),
                    row=current_row, col=1
                )
                fig.add_hline(
                    y=20,
                    line=dict(color='#4caf50', width=1, dash='dash'),
                    row=current_row, col=1
                )

            # 고급 레이아웃 설정
            import streamlit as st

            # 다크모드 확인
            dark_mode = st.session_state.get('dark_mode', False)

            # 색상 설정
            if dark_mode:
                bg_color = 'rgba(10,14,39,0.95)'
                grid_color = 'rgba(55,65,81,0.3)'
                text_color = '#FAFAFA'
                border_color = 'rgba(55,65,81,0.5)'
            else:
                bg_color = 'rgba(255,255,255,0.95)'
                grid_color = 'rgba(226,232,240,0.5)'
                text_color = '#1E293B'
                border_color = 'rgba(226,232,240,0.8)'

            # 메인 레이아웃 업데이트
            fig.update_layout(
                height=800 if indicator_count <= 2 else 900 + (indicator_count - 2) * 100,
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.01,
                    xanchor="left",
                    x=0,
                    bgcolor='rgba(0,0,0,0)',
                    bordercolor=border_color,
                    borderwidth=1,
                    font=dict(size=11, color=text_color)
                ),
                xaxis_rangeslider_visible=False,
                template='plotly_dark' if dark_mode else 'plotly_white',
                paper_bgcolor=bg_color,
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color=text_color, family='Inter, sans-serif'),
                title=dict(
                    text=title,
                    font=dict(size=16, color=text_color, family='Inter, sans-serif'),
                    x=0.5,
                    xanchor='center'
                ),
                margin=dict(l=60, r=40, t=80, b=40),
                hovermode='x unified'
            )

            # 모든 x축 업데이트
            for i in range(1, subplot_count + 1):
                fig.update_xaxes(
                    showgrid=True,
                    gridwidth=1,
                    gridcolor=grid_color,
                    showline=True,
                    linewidth=1,
                    linecolor=border_color,
                    mirror=True,
                    row=i, col=1
                )

                # y축 업데이트
                fig.update_yaxes(
                    showgrid=True,
                    gridwidth=1,
                    gridcolor=grid_color,
                    showline=True,
                    linewidth=1,
                    linecolor=border_color,
                    mirror=True,
                    row=i, col=1
                )

            # 마지막 x축에만 날짜 표시
            fig.update_xaxes(
                showticklabels=True,
                tickformat='%m/%d\n%H:%M',
                row=subplot_count, col=1
            )

            # 다른 x축들은 레이블 숨김
            for i in range(1, subplot_count):
                fig.update_xaxes(
                    showticklabels=False,
                    row=i, col=1
                )

            # y축 제목 설정
            fig.update_yaxes(title_text="Price", row=1, col=1)

            current_y_row = 2
            if indicators.get('volume', False):
                fig.update_yaxes(title_text="Volume", row=current_y_row, col=1)
                current_y_row += 1
            if indicators.get('rsi', False):
                fig.update_yaxes(title_text="RSI", row=current_y_row, col=1)
                current_y_row += 1
            if indicators.get('macd', False):
                fig.update_yaxes(title_text="MACD", row=current_y_row, col=1)
                current_y_row += 1
            if indicators.get('stochastic', False):
                fig.update_yaxes(title_text="Stoch", row=current_y_row, col=1)

            return fig

        except Exception as e:
            st.error(f"캔들스틱 차트 생성 오류: {e}")
            return go.Figure()

    @staticmethod
    def create_portfolio_pie_chart(portfolio_data: Dict[str, Any]) -> go.Figure:
        """
        포트폴리오 구성 파이 차트 생성

        Args:
            portfolio_data: 포트폴리오 데이터

        Returns:
            Plotly 파이 차트
        """
        try:
            coin_balances = portfolio_data.get('coin_balances', {})
            krw_balance = portfolio_data.get('krw_balance', 0)

            labels = []
            values = []
            colors = []

            # KRW 잔고
            if krw_balance > 0:
                labels.append('KRW')
                values.append(krw_balance)
                colors.append('#1f77b4')

            # 코인별 잔고
            for coin, balance_info in coin_balances.items():
                if balance_info['total_value'] > 0:
                    labels.append(balance_info['display_name'])
                    values.append(balance_info['total_value'])
                    colors.append(f'#{hash(coin) % 16777215:06x}')

            if not values:
                return go.Figure()

            fig = go.Figure(
                data=[
                    go.Pie(
                        labels=labels,
                        values=values,
                        marker_colors=colors,
                        textinfo='label+percent',
                        hovertemplate='<b>%{label}</b><br>금액: %{value:,.0f}원<br>비중: %{percent}<extra></extra>'
                    )
                ]
            )

            # 다크모드 확인
            dark_mode = st.session_state.get('dark_mode', False)
            template = 'plotly_dark' if dark_mode else 'plotly_white'

            fig.update_layout(
                title="포트폴리오 구성",
                height=400,
                template=template,
                paper_bgcolor='rgba(0,0,0,0)' if dark_mode else 'white',
                plot_bgcolor='rgba(0,0,0,0)' if dark_mode else 'white',
                font_color='#FAFAFA' if dark_mode else '#000000'
            )

            return fig

        except Exception as e:
            st.error(f"포트폴리오 파이 차트 생성 오류: {e}")
            return go.Figure()

    @staticmethod
    def create_performance_chart(trade_history: List[Dict]) -> go.Figure:
        """
        성과 차트 생성

        Args:
            trade_history: 거래 내역

        Returns:
            Plotly 라인 차트
        """
        try:
            if not trade_history:
                return go.Figure()

            # 완료된 거래만 필터링
            completed_trades = [t for t in trade_history if t.get('status') == 'completed']

            if not completed_trades:
                return go.Figure()

            # 날짜별 수익률 계산
            df = pd.DataFrame(completed_trades)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')

            # 누적 수익률 계산
            df['cumulative_return'] = (1 + df['pnl_pct'] / 100).cumprod() - 1
            df['cumulative_return_pct'] = df['cumulative_return'] * 100

            fig = go.Figure()

            fig.add_trace(
                go.Scatter(
                    x=df['timestamp'],
                    y=df['cumulative_return_pct'],
                    mode='lines+markers',
                    name='누적 수익률',
                    line=dict(color='blue', width=2),
                    hovertemplate='날짜: %{x}<br>누적 수익률: %{y:.2f}%<extra></extra>'
                )
            )

            # 0% 기준선
            fig.add_hline(y=0, line_dash="dash", line_color="gray")

            # 다크모드 확인
            dark_mode = st.session_state.get('dark_mode', False)
            template = 'plotly_dark' if dark_mode else 'plotly_white'

            fig.update_layout(
                title="포트폴리오 성과 추이",
                xaxis_title="날짜",
                yaxis_title="누적 수익률 (%)",
                height=400,
                template=template,
                paper_bgcolor='rgba(0,0,0,0)' if dark_mode else 'white',
                plot_bgcolor='rgba(0,0,0,0)' if dark_mode else 'white',
                font_color='#FAFAFA' if dark_mode else '#000000'
            )

            return fig

        except Exception as e:
            st.error(f"성과 차트 생성 오류: {e}")
            return go.Figure()

    @staticmethod
    def create_monthly_heatmap(monthly_returns: Dict[str, float]) -> go.Figure:
        """
        월별 수익률 히트맵 생성

        Args:
            monthly_returns: 월별 수익률 데이터

        Returns:
            Plotly 히트맵
        """
        try:
            if not monthly_returns:
                return go.Figure()

            # 월별 데이터 정리
            months = list(monthly_returns.keys())
            returns = list(monthly_returns.values())

            # 연도별로 그룹화
            year_month_data = {}
            for month, ret in monthly_returns.items():
                year, month_num = month.split('-')
                if year not in year_month_data:
                    year_month_data[year] = {}
                year_month_data[year][int(month_num)] = ret

            if not year_month_data:
                return go.Figure()

            # 히트맵 데이터 준비
            years = sorted(year_month_data.keys())
            month_names = ['1월', '2월', '3월', '4월', '5월', '6월',
                          '7월', '8월', '9월', '10월', '11월', '12월']

            z_data = []
            y_labels = []

            for year in years:
                row_data = []
                for month_num in range(1, 13):
                    value = year_month_data[year].get(month_num, np.nan)
                    row_data.append(value)
                z_data.append(row_data)
                y_labels.append(year)

            fig = go.Figure(
                data=go.Heatmap(
                    z=z_data,
                    x=month_names,
                    y=y_labels,
                    colorscale='RdYlGn',
                    zmid=0,
                    text=[[f'{val:.1f}%' if not np.isnan(val) else '' for val in row] for row in z_data],
                    texttemplate='%{text}',
                    textfont={'size': 10},
                    hovertemplate='연도: %{y}<br>월: %{x}<br>수익률: %{z:.2f}%<extra></extra>'
                )
            )

            # 다크모드 확인
            dark_mode = st.session_state.get('dark_mode', False)
            template = 'plotly_dark' if dark_mode else 'plotly_white'

            fig.update_layout(
                title="월별 수익률 히트맵",
                height=300,
                template=template,
                paper_bgcolor='rgba(0,0,0,0)' if dark_mode else 'white',
                plot_bgcolor='rgba(0,0,0,0)' if dark_mode else 'white',
                font_color='#FAFAFA' if dark_mode else '#000000'
            )

            return fig

        except Exception as e:
            st.error(f"월별 히트맵 생성 오류: {e}")
            return go.Figure()

    @staticmethod
    def display_trade_table(trades: List[Dict], limit: int = 20) -> None:
        """
        거래 내역 테이블 표시

        Args:
            trades: 거래 내역
            limit: 표시할 최대 개수
        """
        try:
            if not trades:
                st.info("거래 내역이 없습니다.")
                return

            # 최근 거래 내역으로 제한
            recent_trades = trades[:limit]

            # 데이터프레임 생성
            display_data = []
            for trade in recent_trades:
                display_data.append({
                    '날짜': trade['timestamp'].strftime('%Y-%m-%d %H:%M') if isinstance(trade['timestamp'], datetime) else str(trade['timestamp']),
                    '코인': trade.get('symbol', ''),
                    '거래': trade.get('action', ''),
                    '수량': f"{trade.get('quantity', 0):.6f}",
                    '가격': f"{trade.get('price', 0):,.0f}원",
                    '금액': f"{trade.get('amount', 0):,.0f}원",
                    '수익률': f"{trade.get('pnl_pct', 0):+.2f}%" if trade.get('pnl_pct') is not None else '-',
                    '전략': trade.get('strategy', ''),
                    '상태': trade.get('status', '')
                })

            df = pd.DataFrame(display_data)

            # 수익률에 따른 색상 적용
            def color_pnl(val):
                if val == '-':
                    return ''
                pnl_value = float(val.replace('%', '').replace('+', ''))
                if pnl_value > 0:
                    return 'color: green'
                elif pnl_value < 0:
                    return 'color: red'
                return ''

            if not df.empty:
                styled_df = df.style.map(color_pnl, subset=['수익률'])
                st.dataframe(styled_df, width='stretch')
            else:
                st.info("표시할 거래 내역이 없습니다.")

        except Exception as e:
            st.error(f"거래 테이블 표시 오류: {e}")

    @staticmethod
    def display_position_table(positions: List[Dict]) -> None:
        """
        포지션 테이블 표시

        Args:
            positions: 포지션 리스트
        """
        try:
            if not positions:
                st.info("현재 보유 포지션이 없습니다.")
                return

            # 데이터프레임 생성
            display_data = []
            for pos in positions:
                display_data.append({
                    '코인': pos.get('display_name', pos.get('symbol', '')),
                    '수량': f"{pos.get('quantity', 0):.6f}",
                    '진입가': f"{pos.get('entry_price', 0):,.0f}원",
                    '현재가': f"{pos.get('current_price', 0):,.0f}원",
                    '투자금': f"{pos.get('invested_amount', 0):,.0f}원",
                    '평가액': f"{pos.get('current_value', 0):,.0f}원",
                    '수익률': f"{pos.get('unrealized_pnl_pct', 0):+.2f}%",
                    '보유일': f"{pos.get('holding_days', 0)}일",
                    '전략': pos.get('strategy', '')
                })

            df = pd.DataFrame(display_data)

            # 수익률에 따른 색상 적용
            def color_pnl(val):
                pnl_value = float(val.replace('%', '').replace('+', ''))
                if pnl_value > 0:
                    return 'color: green'
                elif pnl_value < 0:
                    return 'color: red'
                return ''

            styled_df = df.style.applymap(color_pnl, subset=['수익률'])
            st.dataframe(styled_df, use_container_width=True)

        except Exception as e:
            st.error(f"포지션 테이블 표시 오류: {e}")

    @staticmethod
    def create_strategy_comparison_chart(results: Dict[str, Any]) -> go.Figure:
        """
        전략 비교 차트 생성

        Args:
            results: 전략별 백테스팅 결과

        Returns:
            Plotly 바 차트
        """
        try:
            if not results:
                return go.Figure()

            strategies = []
            returns = []
            colors = []

            for strategy, result in results.items():
                if result.get('return_pct') is not None:
                    strategies.append(strategy)
                    return_pct = result['return_pct']
                    returns.append(return_pct)

                    # 수익률에 따른 색상
                    if return_pct > 0:
                        colors.append('green')
                    elif return_pct < 0:
                        colors.append('red')
                    else:
                        colors.append('gray')

            if not strategies:
                return go.Figure()

            fig = go.Figure(
                data=[
                    go.Bar(
                        x=strategies,
                        y=returns,
                        marker_color=colors,
                        text=[f'{ret:+.2f}%' for ret in returns],
                        textposition='auto',
                    )
                ]
            )

            # 다크모드 확인
            dark_mode = st.session_state.get('dark_mode', False)
            template = 'plotly_dark' if dark_mode else 'plotly_white'

            fig.update_layout(
                title="전략별 수익률 비교",
                xaxis_title="전략",
                yaxis_title="수익률 (%)",
                height=400,
                template=template,
                paper_bgcolor='rgba(0,0,0,0)' if dark_mode else 'white',
                plot_bgcolor='rgba(0,0,0,0)' if dark_mode else 'white',
                font_color='#FAFAFA' if dark_mode else '#000000'
            )

            # 0% 기준선
            fig.add_hline(y=0, line_dash="dash", line_color="gray")

            return fig

        except Exception as e:
            st.error(f"전략 비교 차트 생성 오류: {e}")
            return go.Figure()

    @staticmethod
    def display_loading_message(message: str = "데이터를 불러오는 중...") -> None:
        """
        로딩 메시지 표시

        Args:
            message: 표시할 메시지
        """
        with st.spinner(message):
            st.empty()

    @staticmethod
    def display_error_message(error: str, details: str = None) -> None:
        """
        오류 메시지 표시

        Args:
            error: 오류 메시지
            details: 상세 내용
        """
        st.error(f"❌ {error}")
        if details:
            with st.expander("오류 상세 내용"):
                st.text(details)

    @staticmethod
    def display_success_message(message: str) -> None:
        """
        성공 메시지 표시

        Args:
            message: 성공 메시지
        """
        st.success(f"✅ {message}")

    @staticmethod
    def display_info_message(message: str) -> None:
        """
        정보 메시지 표시

        Args:
            message: 정보 메시지
        """
        st.info(f"ℹ️ {message}")

    @staticmethod
    def display_warning_message(message: str) -> None:
        """
        경고 메시지 표시

        Args:
            message: 경고 메시지
        """
        st.warning(f"⚠️ {message}")