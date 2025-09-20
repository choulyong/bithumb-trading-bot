#!/usr/bin/env python3
"""
AI Agent 대시보드 컴포넌트

이 모듈은 차트 분석 AI Agent를 대시보드에 통합하는 컴포넌트들을 제공합니다.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Dict, List, Any, Optional
from datetime import datetime
import numpy as np

from ..agents.chart_analysis_agent import ChartAnalysisAgent, PatternType, TrendDirection
from .trading_signal_components import TradingSignalComponents
from ..utils.korean_names import get_display_coin_name
from ..utils.price_formatter import format_price

class AgentDashboardComponents:
    """AI Agent 대시보드 컴포넌트 클래스"""

    @staticmethod
    def create_agent_analysis_tab():
        """AI 차트 분석 Agent 탭 생성"""
        st.header("🤖 AI 차트 분석 Agent")

        # 분석 모드 선택
        analysis_mode = st.radio(
            "분석 모드 선택",
            ["🎯 실전 매매 신호", "📊 차트 패턴 분석"],
            horizontal=True,
            help="원하는 분석 유형을 선택하세요"
        )

        st.markdown("---")

        if analysis_mode == "🎯 실전 매매 신호":
            # 실전 매매 신호 대시보드
            TradingSignalComponents.create_trading_signal_dashboard()

        else:
            # 기존 차트 분석
            AgentDashboardComponents._create_chart_analysis_section()

    @staticmethod
    def _create_chart_analysis_section():
        """차트 분석 섹션 생성"""
        st.subheader("📊 차트 패턴 분석")

        # Agent 상태 표시
        agent = ChartAnalysisAgent()
        agent_status = agent.get_agent_status()

        # Agent 정보 카드
        AgentDashboardComponents.display_agent_info(agent_status)

        st.markdown("---")

        # 분석 설정
        col1, col2, col3 = st.columns([2, 2, 1])

        with col1:
            try:
                from ..api.bithumb_client import get_all_available_coins
                available_coins = get_all_available_coins()
                if available_coins:
                    selected_coin = st.selectbox(
                        "분석할 코인 선택",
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
            timeframes = st.multiselect(
                "분석 시간대",
                ["1h", "4h"],
                default=["1h", "4h"],
                help="다중 시간대 분석을 수행합니다"
            )

        with col3:
            analysis_depth = st.selectbox(
                "분석 깊이",
                ["기본", "상세", "전문가"],
                index=1,
                help="분석의 상세 수준을 선택하세요"
            )

        # 분석 실행 버튼
        if st.button("🚀 AI 분석 실행", type="primary", use_container_width=True):
            if not timeframes:
                st.warning("분석할 시간대를 선택해주세요.")
                return

            # 분석 실행
            with st.spinner(f"{get_display_coin_name(selected_coin)} AI 분석 실행 중..."):
                try:
                    analysis_result = agent.analyze_comprehensive_chart(selected_coin, timeframes)

                    if 'error' in analysis_result:
                        st.error(f"분석 오류: {analysis_result['error']}")
                        return

                    # 결과 표시
                    AgentDashboardComponents.display_analysis_results(
                        analysis_result, selected_coin, analysis_depth
                    )

                except Exception as e:
                    st.error(f"AI 분석 실행 오류: {e}")

    @staticmethod
    def display_agent_info(agent_status: Dict[str, Any]):
        """Agent 정보 표시"""
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Agent 상태", "🟢 활성" if agent_status['status'] == 'active' else "🔴 비활성")

        with col2:
            st.metric("버전", agent_status['version'])

        with col3:
            st.metric("기능 수", f"{len(agent_status['capabilities'])}개")

        with col4:
            last_update = datetime.fromisoformat(agent_status['last_update'])
            st.metric("최근 업데이트", last_update.strftime("%H:%M:%S"))

        # 기능 목록
        with st.expander("🔧 Agent 기능 목록"):
            for capability in agent_status['capabilities']:
                st.write(f"• {capability}")

    @staticmethod
    def display_analysis_results(analysis_result: Dict[str, Any], symbol: str, depth: str):
        """분석 결과 표시"""
        st.subheader(f"📊 {get_display_coin_name(symbol)} AI 분석 결과")

        # 종합 평가 표시
        AgentDashboardComponents.display_overall_assessment(
            analysis_result.get('overall_assessment', {})
        )

        st.markdown("---")

        # 시간대별 분석 결과
        timeframe_analysis = analysis_result.get('timeframe_analysis', {})
        if timeframe_analysis:
            AgentDashboardComponents.display_timeframe_analysis(timeframe_analysis, depth)

        st.markdown("---")

        # 거래 추천
        recommendations = analysis_result.get('trading_recommendations', [])
        if recommendations:
            AgentDashboardComponents.display_trading_recommendations(recommendations)
        else:
            st.info("현재 명확한 거래 신호가 없습니다.")

    @staticmethod
    def display_overall_assessment(assessment: Dict[str, Any]):
        """종합 평가 표시"""
        if not assessment:
            return

        st.subheader("🎯 종합 평가")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            trend = assessment.get('overall_trend', 'neutral')
            trend_emoji = "🟢" if trend == 'bullish' else "🔴" if trend == 'bearish' else "🟡"
            st.metric("전체 트렌드", f"{trend_emoji} {trend.upper()}")

        with col2:
            confidence = assessment.get('confidence_score', 0)
            confidence_color = "🟢" if confidence > 70 else "🟡" if confidence > 50 else "🔴"
            st.metric("신뢰도", f"{confidence_color} {confidence:.1f}%")

        with col3:
            risk = assessment.get('risk_assessment', 'medium')
            risk_emoji = "🔴" if risk == 'high' else "🟡" if risk == 'medium' else "🟢"
            st.metric("리스크", f"{risk_emoji} {risk.upper()}")

        with col4:
            horizon = assessment.get('time_horizon', 'medium-term')
            st.metric("투자 기간", horizon.replace('-', ' ').title())

        # 주요 인사이트
        insights = assessment.get('key_insights', [])
        if insights:
            st.subheader("💡 주요 인사이트")
            for insight in insights:
                st.write(f"• {insight}")

    @staticmethod
    def display_timeframe_analysis(timeframe_analysis: Dict[str, Any], depth: str):
        """시간대별 분석 결과 표시"""
        st.subheader("⏰ 시간대별 분석")

        # 탭으로 시간대별 결과 표시
        timeframes = list(timeframe_analysis.keys())
        tabs = st.tabs([f"{tf} 분석" for tf in timeframes])

        for i, (timeframe, analysis) in enumerate(timeframe_analysis.items()):
            with tabs[i]:
                if 'error' in analysis:
                    st.error(f"{timeframe} 분석 오류: {analysis['error']}")
                    continue

                # 시장 구조 분석
                market_structure = analysis.get('market_structure')
                if market_structure:
                    AgentDashboardComponents.display_market_structure(market_structure, timeframe)

                # 패턴 분석 (상세 모드에서만)
                if depth in ["상세", "전문가"]:
                    pattern_analysis = analysis.get('pattern_analysis', [])
                    if pattern_analysis:
                        AgentDashboardComponents.display_pattern_analysis(pattern_analysis, timeframe)

                # 기술적 신호 분석
                technical_signals = analysis.get('technical_signals')
                if technical_signals:
                    AgentDashboardComponents.display_technical_signals(technical_signals, timeframe)

                # 거래량 분석 (전문가 모드에서만)
                if depth == "전문가":
                    volume_analysis = analysis.get('volume_analysis')
                    if volume_analysis:
                        AgentDashboardComponents.display_volume_analysis(volume_analysis, timeframe)

    @staticmethod
    def display_market_structure(market_structure, timeframe: str):
        """시장 구조 분석 표시"""
        st.write(f"**🏗️ 시장 구조 ({timeframe})**")

        col1, col2, col3 = st.columns(3)

        with col1:
            trend = market_structure.trend_direction.value
            trend_emoji = "🟢" if trend == 'bullish' else "🔴" if trend == 'bearish' else "🟡"
            st.metric("트렌드 방향", f"{trend_emoji} {trend.upper()}")

        with col2:
            strength = market_structure.trend_strength
            strength_color = "🟢" if strength > 50 else "🟡" if strength > 25 else "🔴"
            st.metric("트렌드 강도", f"{strength_color} {strength:.1f}")

        with col3:
            total_levels = len(market_structure.support_levels) + len(market_structure.resistance_levels)
            st.metric("주요 레벨", f"{total_levels}개")

        # 지지/저항 레벨
        if market_structure.support_levels or market_structure.resistance_levels:
            with st.expander(f"📊 지지/저항 레벨 ({timeframe})"):
                col1, col2 = st.columns(2)

                with col1:
                    if market_structure.support_levels:
                        st.write("**지지선:**")
                        for level in market_structure.support_levels[:5]:
                            st.write(f"• {format_price(level)}")

                with col2:
                    if market_structure.resistance_levels:
                        st.write("**저항선:**")
                        for level in market_structure.resistance_levels[:5]:
                            st.write(f"• {format_price(level)}")

    @staticmethod
    def display_pattern_analysis(patterns: List, timeframe: str):
        """패턴 분석 결과 표시"""
        if not patterns:
            return

        st.write(f"**🔍 차트 패턴 분석 ({timeframe})**")

        # 패턴 요약
        pattern_summary = {}
        for pattern in patterns:
            pattern_type = pattern.pattern_type.value
            if pattern_type not in pattern_summary:
                pattern_summary[pattern_type] = []
            pattern_summary[pattern_type].append(pattern)

        # 상위 3개 패턴만 표시
        top_patterns = sorted(patterns, key=lambda x: x.confidence, reverse=True)[:3]

        for i, pattern in enumerate(top_patterns):
            with st.expander(f"📈 패턴 {i+1}: {pattern.pattern_type.value.replace('_', ' ').title()} (신뢰도: {pattern.confidence:.1f}%)"):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("진입가", format_price(pattern.entry_price))
                    st.metric("목표가", format_price(pattern.target_price))

                with col2:
                    st.metric("손절가", format_price(pattern.stop_loss))
                    st.metric("수익/손실비", f"{pattern.risk_reward_ratio:.2f}:1")

                with col3:
                    st.metric("투자기간", pattern.time_horizon)
                    confidence_color = "🟢" if pattern.confidence > 80 else "🟡" if pattern.confidence > 60 else "🔴"
                    st.metric("신뢰도", f"{confidence_color} {pattern.confidence:.1f}%")

                st.write(f"**설명:** {pattern.description}")

    @staticmethod
    def display_technical_signals(technical_signals: Dict[str, Any], timeframe: str):
        """기술적 신호 분석 표시"""
        st.write(f"**📈 기술적 신호 ({timeframe})**")

        summary = technical_signals.get('summary', {})
        if summary:
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                buy_signals = summary.get('buy_signals', 0)
                st.metric("매수 신호", f"🟢 {buy_signals}개")

            with col2:
                sell_signals = summary.get('sell_signals', 0)
                st.metric("매도 신호", f"🔴 {sell_signals}개")

            with col3:
                neutral_signals = summary.get('neutral_signals', 0)
                st.metric("중립 신호", f"🟡 {neutral_signals}개")

            with col4:
                signal_confidence = summary.get('signal_confidence', 0)
                confidence_color = "🟢" if signal_confidence > 70 else "🟡" if signal_confidence > 50 else "🔴"
                st.metric("신호 신뢰도", f"{confidence_color} {signal_confidence:.1f}%")

            # 우세 방향
            dominant = summary.get('dominant_direction', 'neutral')
            if dominant != 'neutral':
                direction_emoji = "🟢 상승" if dominant == 'bullish' else "🔴 하락"
                st.success(f"**우세 신호:** {direction_emoji}")

        # 개별 신호 (확장 가능)
        signals = technical_signals.get('signals', {})
        if signals:
            with st.expander(f"📊 개별 신호 상세 ({timeframe})"):
                signal_data = []
                for strategy_name, signal_info in signals.items():
                    signal = signal_info.get('signal', 0)
                    reason = signal_info.get('reason', '정보 없음')

                    signal_text = "🟢 매수" if signal > 0 else "🔴 매도" if signal < 0 else "🟡 중립"

                    signal_data.append({
                        '전략': strategy_name,
                        '신호': signal_text,
                        '근거': reason
                    })

                if signal_data:
                    df = pd.DataFrame(signal_data)
                    st.dataframe(df, use_container_width=True)

    @staticmethod
    def display_volume_analysis(volume_analysis: Dict[str, Any], timeframe: str):
        """거래량 분석 표시"""
        st.write(f"**📊 거래량 분석 ({timeframe})**")

        col1, col2, col3 = st.columns(3)

        with col1:
            current_volume = volume_analysis.get('current_volume', 0)
            avg_volume = volume_analysis.get('average_volume', 1)
            volume_ratio = volume_analysis.get('volume_ratio', 0)

            ratio_color = "🟢" if volume_ratio > 1.5 else "🟡" if volume_ratio > 0.8 else "🔴"
            st.metric("거래량 비율", f"{ratio_color} {volume_ratio:.1f}x")

        with col2:
            obv_trend = volume_analysis.get('obv_trend', 'unknown')
            trend_emoji = "🟢" if obv_trend == 'rising' else "🔴" if obv_trend == 'falling' else "🟡"
            st.metric("OBV 트렌드", f"{trend_emoji} {obv_trend}")

        with col3:
            volume_confirmation = volume_analysis.get('volume_confirmation', False)
            confirm_emoji = "✅" if volume_confirmation else "❌"
            st.metric("거래량 확인", f"{confirm_emoji}")

        # 거래량 패턴
        volume_pattern = volume_analysis.get('volume_pattern', 'stable')
        pattern_text = {
            'increasing': '🟢 증가 중',
            'decreasing': '🔴 감소 중',
            'stable': '🟡 안정적'
        }.get(volume_pattern, '🟡 안정적')

        st.write(f"**거래량 패턴:** {pattern_text}")

    @staticmethod
    def display_trading_recommendations(recommendations: List[Dict[str, Any]]):
        """거래 추천 표시"""
        st.subheader("🎯 AI 거래 추천")

        for i, rec in enumerate(recommendations):
            action = rec.get('action', 'HOLD')
            confidence = rec.get('confidence', 0)
            reasoning = rec.get('reasoning', '근거 없음')
            risk_level = rec.get('risk_level', 'medium')
            time_horizon = rec.get('time_horizon', 'medium-term')

            # 액션별 색상
            if action == 'BUY':
                action_color = "🟢"
                container_type = "success"
            elif action == 'SELL':
                action_color = "🔴"
                container_type = "error"
            else:
                action_color = "🟡"
                container_type = "info"

            with st.container():
                st.markdown(f"### {action_color} 추천 {i+1}: {action}")

                col1, col2, col3 = st.columns(3)

                with col1:
                    confidence_color = "🟢" if confidence > 70 else "🟡" if confidence > 50 else "🔴"
                    st.metric("신뢰도", f"{confidence_color} {confidence:.1f}%")

                with col2:
                    risk_emoji = "🔴" if risk_level == 'high' else "🟡" if risk_level == 'medium' else "🟢"
                    st.metric("리스크", f"{risk_emoji} {risk_level}")

                with col3:
                    st.metric("투자기간", time_horizon.replace('_', ' ').title())

                st.write(f"**추천 근거:** {reasoning}")
                st.markdown("---")

    @staticmethod
    def create_pattern_visualization(patterns: List, data: pd.DataFrame) -> go.Figure:
        """패턴 시각화 차트 생성"""
        fig = go.Figure()

        # 캔들스틱 차트
        fig.add_trace(go.Candlestick(
            x=data.index,
            open=data['open'],
            high=data['high'],
            low=data['low'],
            close=data['close'],
            name="가격"
        ))

        # 패턴 마커 추가
        for pattern in patterns[:3]:  # 상위 3개 패턴만
            pattern_name = pattern.pattern_type.value.replace('_', ' ').title()

            # 패턴 위치에 마커 추가 (간단화)
            fig.add_annotation(
                x=data.index[-1],
                y=pattern.entry_price,
                text=f"{pattern_name}<br>신뢰도: {pattern.confidence:.1f}%",
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=2,
                arrowcolor="red" if "top" in pattern.pattern_type.value or "head" in pattern.pattern_type.value else "green",
                bgcolor="rgba(255,255,255,0.8)",
                bordercolor="black",
                borderwidth=1
            )

        fig.update_layout(
            title="차트 패턴 분석",
            xaxis_title="시간",
            yaxis_title="가격",
            height=600,
            showlegend=True
        )

        return fig