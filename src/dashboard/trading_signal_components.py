#!/usr/bin/env python3
"""
실전 매매 신호 대시보드 컴포넌트

이 모듈은 구체적인 매매 신호와 인사이트를 사용자에게 제공합니다.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Dict, List, Any, Optional
from datetime import datetime
import numpy as np

from ..agents.trading_signal_generator import TradingSignalGenerator, SignalType, TradingSignal, MarketInsight
from ..utils.korean_names import get_display_coin_name
from ..utils.price_formatter import format_price

class TradingSignalComponents:
    """실전 매매 신호 컴포넌트 클래스"""

    @staticmethod
    def create_trading_signal_dashboard():
        """실전 매매 신호 대시보드 생성"""
        st.header("🎯 AI 실전 매매 신호")
        st.markdown("**AI가 분석한 구체적인 매수/매도 신호와 목표가를 확인하세요**")

        # 신호 생성기 초기화
        signal_generator = TradingSignalGenerator()

        # 코인 선택
        col1, col2, col3 = st.columns([3, 2, 1])

        with col1:
            try:
                from ..api.bithumb_client import get_all_available_coins
                available_coins = get_all_available_coins()
                if available_coins:
                    selected_coin = st.selectbox(
                        "🪙 분석할 코인 선택",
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
            analysis_mode = st.selectbox(
                "📊 분석 모드",
                ["실전 신호", "시장 인사이트", "종합 분석"],
                help="원하는 분석 유형을 선택하세요"
            )

        with col3:
            if st.button("🚀 신호 생성", type="primary", use_container_width=True):
                # 신호 생성 실행
                TradingSignalComponents._execute_signal_analysis(
                    signal_generator, selected_coin, analysis_mode
                )

        st.markdown("---")

        # 생성된 신호를 전체 너비로 표시
        if 'signal_display_mode' in st.session_state:
            display_mode = st.session_state.signal_display_mode

            if display_mode == "signal" and 'latest_trading_signal' in st.session_state:
                st.markdown("## 🎯 AI 실전 매매 신호 결과")
                TradingSignalComponents.display_trading_signal(st.session_state.latest_trading_signal)

            elif display_mode == "insight" and 'latest_market_insight' in st.session_state:
                st.markdown("## 🧠 시장 인사이트 결과")
                TradingSignalComponents.display_market_insight(st.session_state.latest_market_insight)

            elif display_mode == "comprehensive" and 'latest_trading_signal' in st.session_state and 'latest_market_insight' in st.session_state:
                st.markdown("## 🎯 종합 분석 결과")
                TradingSignalComponents.display_comprehensive_analysis(
                    st.session_state.latest_trading_signal,
                    st.session_state.latest_market_insight
                )

        # 기존 최근 신호 표시 (축소된 형태)
        elif 'latest_trading_signal' in st.session_state:
            TradingSignalComponents.display_latest_signal()

    @staticmethod
    def _execute_signal_analysis(generator: TradingSignalGenerator, symbol: str, mode: str):
        """신호 분석 실행 - 세션에 저장만 하고 표시는 나중에"""
        try:
            with st.spinner(f"{get_display_coin_name(symbol)} AI 분석 중..."):
                if mode == "실전 신호":
                    # 트레이딩 신호 생성
                    signal = generator.generate_trading_signal(symbol)
                    st.session_state.latest_trading_signal = signal
                    st.session_state.signal_display_mode = "signal"
                    st.success("✅ AI 매매 신호가 생성되었습니다!")

                elif mode == "시장 인사이트":
                    # 시장 인사이트 생성
                    insight = generator.generate_market_insight(symbol)
                    st.session_state.latest_market_insight = insight
                    st.session_state.signal_display_mode = "insight"
                    st.success("✅ 시장 인사이트가 생성되었습니다!")

                else:  # 종합 분석
                    # 둘 다 생성
                    signal = generator.generate_trading_signal(symbol)
                    insight = generator.generate_market_insight(symbol)

                    st.session_state.latest_trading_signal = signal
                    st.session_state.latest_market_insight = insight
                    st.session_state.signal_display_mode = "comprehensive"
                    st.success("✅ 종합 분석이 완료되었습니다!")

        except Exception as e:
            st.error(f"신호 분석 오류: {e}")

    @staticmethod
    def display_trading_signal(signal: TradingSignal):
        """트레이딩 신호 표시 - 탭 환경에 최적화"""

        # 신호 타입별 색상
        signal_colors = {
            SignalType.STRONG_BUY: ("🚀", "#00ff00", "success"),
            SignalType.BUY: ("📈", "#32cd32", "success"),
            SignalType.HOLD: ("⏸️", "#ffd700", "info"),
            SignalType.SELL: ("📉", "#ff6347", "error"),
            SignalType.STRONG_SELL: ("🔻", "#ff0000", "error")
        }

        emoji, color, container_type = signal_colors.get(signal.signal_type, ("⏸️", "#ffd700", "info"))

        # 전체 너비에서는 큰 헤더, 탭에서는 컴팩트
        if 'signal_display_mode' in st.session_state:
            # 전체 너비 표시 - 큰 임팩트
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {color}35, {color}20);
                border: 4px solid {color};
                border-radius: 20px;
                padding: 30px;
                margin: 20px 0;
                text-align: center;
                box-shadow: 0 8px 32px rgba(0,0,0,0.15);
            ">
                <h1 style="color: {color}; margin: 0; font-size: 3.2em;">
                    {emoji} {signal.signal_type.value}
                </h1>
                <h2 style="margin: 15px 0; color: #333; font-size: 2.0em;">
                    {get_display_coin_name(signal.symbol)} - 확률: {signal.probability:.1f}%
                </h2>
                <h3 style="margin: 10px 0; color: #666; font-size: 1.4em;">
                    신뢰도: {signal.confidence:.1f}% | 현재가: {signal.current_price:,.0f}원
                </h3>
            </div>
            """, unsafe_allow_html=True)
        else:
            # 컴팩트한 헤더 - 탭 환경에 최적화
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {color}30, {color}15);
                border: 3px solid {color};
                border-radius: 15px;
                padding: 20px;
                margin: 10px 0;
                text-align: center;
                box-shadow: 0 4px 16px rgba(0,0,0,0.1);
            ">
                <h1 style="color: {color}; margin: 0; font-size: 2.2em;">
                    {emoji} {signal.signal_type.value}
                </h1>
                <h2 style="margin: 10px 0; color: #333; font-size: 1.4em;">
                    {get_display_coin_name(signal.symbol)} - 확률: {signal.probability:.1f}%
                </h2>
                <h3 style="margin: 5px 0; color: #666; font-size: 1.1em;">
                    신뢰도: {signal.confidence:.1f}% | 현재가: {signal.current_price:,.0f}원
                </h3>
            </div>
            """, unsafe_allow_html=True)

        # 핵심 정보 카드 크기 조정
        if 'signal_display_mode' in st.session_state:
            st.markdown("## 💰 핵심 거래 정보")
            card_padding = "25px"
            title_size = "1.8em"
            price_size = "2.2em"
            info_size = "1.2em"
            border_radius = "15px"
        else:
            st.markdown("### 💰 핵심 거래 정보")
            card_padding = "15px"
            title_size = "1.3em"
            price_size = "1.8em"
            info_size = "1.0em"
            border_radius = "12px"

        col1, col2 = st.columns(2)

        with col1:
            # 진입 정보
            entry_change = ((signal.entry_price - signal.current_price) / signal.current_price * 100)
            entry_color = "#00ff00" if entry_change <= 0 else "#ff6347"

            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {entry_color}20, {entry_color}10);
                border: 2px solid {entry_color};
                border-radius: {border_radius};
                padding: {card_padding};
                margin: 8px 0;
                text-align: center;
            ">
                <h3 style="color: {entry_color}; margin: 0; font-size: {title_size};">
                    💰 진입가
                </h3>
                <h2 style="margin: 8px 0; color: #333; font-size: {price_size};">
                    {signal.entry_price:,.0f}원
                </h2>
                <h4 style="margin: 3px 0; color: {entry_color}; font-size: {info_size};">
                    현재가 대비 {entry_change:+.1f}%
                </h4>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            # 목표가 정보
            target_change = ((signal.target_price_1 - signal.current_price) / signal.current_price * 100)
            target_color = "#00ff00"

            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {target_color}20, {target_color}10);
                border: 2px solid {target_color};
                border-radius: {border_radius};
                padding: {card_padding};
                margin: 8px 0;
                text-align: center;
            ">
                <h3 style="color: {target_color}; margin: 0; font-size: {title_size};">
                    🎯 1차 목표가
                </h3>
                <h2 style="margin: 8px 0; color: #333; font-size: {price_size};">
                    {signal.target_price_1:,.0f}원
                </h2>
                <h4 style="margin: 3px 0; color: {target_color}; font-size: {info_size};">
                    예상 수익 +{target_change:.1f}%
                </h4>
            </div>
            """, unsafe_allow_html=True)

        # 손절가와 예상 수익률
        col3, col4 = st.columns(2)

        with col3:
            # 손절가
            stop_change = ((signal.stop_loss - signal.current_price) / signal.current_price * 100)
            stop_color = "#ff6347"

            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {stop_color}20, {stop_color}10);
                border: 2px solid {stop_color};
                border-radius: {border_radius};
                padding: {card_padding};
                margin: 8px 0;
                text-align: center;
            ">
                <h3 style="color: {stop_color}; margin: 0; font-size: {title_size};">
                    🛑 손절가
                </h3>
                <h2 style="margin: 8px 0; color: #333; font-size: {price_size};">
                    {signal.stop_loss:,.0f}원
                </h2>
                <h4 style="margin: 3px 0; color: {stop_color}; font-size: {info_size};">
                    최대 손실 {stop_change:.1f}%
                </h4>
            </div>
            """, unsafe_allow_html=True)

        with col4:
            # 예상 수익률과 기간
            return_color = "#00ff00" if signal.expected_return > 0 else "#ff6347"

            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {return_color}20, {return_color}10);
                border: 2px solid {return_color};
                border-radius: {border_radius};
                padding: {card_padding};
                margin: 8px 0;
                text-align: center;
            ">
                <h3 style="color: {return_color}; margin: 0; font-size: {title_size};">
                    📈 예상 수익률
                </h3>
                <h2 style="margin: 8px 0; color: #333; font-size: {price_size};">
                    {signal.expected_return:+.1f}%
                </h2>
                <h4 style="margin: 3px 0; color: {return_color}; font-size: {info_size};">
                    기간: {signal.expected_timeframe}
                </h4>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # 상세 정보
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📊 투자 정보")

            # 투자 메트릭
            invest_data = [
                ["예상 수익률", f"{signal.expected_return:+.1f}%"],
                ["예상 기간", signal.expected_timeframe],
                ["리스크 레벨", signal.risk_level],
                ["제안 포지션", f"{signal.suggested_position_size:.1f}%"],
                ["최대 리스크", f"{signal.max_risk_per_trade:.1f}%"]
            ]

            for label, value in invest_data:
                col_a, col_b = st.columns([1, 1])
                with col_a:
                    st.write(f"**{label}:**")
                with col_b:
                    st.write(value)

            # 목표가 상세
            st.subheader("🎯 목표가 설정")
            target_data = [
                ["1차 목표", f"{signal.target_price_1:,.0f}원", f"{((signal.target_price_1 - signal.entry_price) / signal.entry_price * 100):+.1f}%"],
                ["2차 목표", f"{signal.target_price_2:,.0f}원", f"{((signal.target_price_2 - signal.entry_price) / signal.entry_price * 100):+.1f}%"],
                ["3차 목표", f"{signal.target_price_3:,.0f}원", f"{((signal.target_price_3 - signal.entry_price) / signal.entry_price * 100):+.1f}%"]
            ]

            target_df = pd.DataFrame(target_data, columns=["구분", "가격", "수익률"])
            st.dataframe(target_df, use_container_width=True)

        with col2:
            st.subheader("💡 분석 근거")

            # 주요 근거
            if signal.main_reasons:
                st.write("**🔍 주요 근거:**")
                for reason in signal.main_reasons:
                    st.write(f"• {reason}")

            # 지지 요인
            if signal.supporting_factors:
                st.write("**✅ 지지 요인:**")
                for factor in signal.supporting_factors:
                    st.write(f"• {factor}")

            # 리스크 요인
            if signal.risk_factors:
                st.write("**⚠️ 리스크 요인:**")
                for risk in signal.risk_factors:
                    st.write(f"• {risk}")

        st.markdown("---")

        # 시나리오 분석
        st.subheader("🔮 시나리오 분석")

        scenario_tabs = st.tabs(["📈 상승 시나리오", "📊 기본 시나리오", "📉 하락 시나리오"])

        with scenario_tabs[0]:
            TradingSignalComponents._display_scenario(signal.bull_scenario, "bull")

        with scenario_tabs[1]:
            TradingSignalComponents._display_scenario(signal.base_scenario, "base")

        with scenario_tabs[2]:
            TradingSignalComponents._display_scenario(signal.bear_scenario, "bear")

        # 액션 박스
        TradingSignalComponents._display_action_box(signal)

    @staticmethod
    def _display_scenario(scenario: Dict[str, Any], scenario_type: str):
        """시나리오 표시"""
        scenario_colors = {
            "bull": "#00ff00",
            "base": "#ffd700",
            "bear": "#ff6347"
        }

        color = scenario_colors.get(scenario_type, "#ffd700")

        col1, col2 = st.columns([1, 2])

        with col1:
            st.metric("발생 확률", f"{scenario['probability']}%")
            st.metric("예상 기간", scenario['timeframe'])

        with col2:
            st.write(f"**가격 범위:** {scenario['price_range']}")
            st.write(f"**시나리오:** {scenario['description']}")

            if scenario['key_events']:
                st.write("**주요 이벤트:**")
                for event in scenario['key_events']:
                    st.write(f"• {event}")

    @staticmethod
    def _display_action_box(signal: TradingSignal):
        """액션 박스 표시"""
        # 신호에 따른 액션 메시지와 색상
        action_info = {
            SignalType.STRONG_BUY: ("🚀 강력 매수 신호!", "적극적인 포지션 진입을 고려하세요", "#00ff00"),
            SignalType.BUY: ("📈 매수 신호", "신중한 포지션 진입을 고려하세요", "#32cd32"),
            SignalType.HOLD: ("⏸️ 관망 신호", "추가 신호를 기다리세요", "#ffd700"),
            SignalType.SELL: ("📉 매도 신호", "보유 포지션 정리를 고려하세요", "#ff6347"),
            SignalType.STRONG_SELL: ("🔻 강력 매도 신호!", "즉시 포지션 정리를 권장합니다", "#ff0000")
        }

        title, message, color = action_info.get(signal.signal_type, ("신호 확인", "신호를 확인하세요", "#ffd700"))

        # 액션 박스 크기 조정
        if 'signal_display_mode' in st.session_state:
            # 전체 너비에서는 큰 액션 박스
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {color}30, {color}18);
                border: 4px solid {color};
                border-radius: 20px;
                padding: 30px;
                margin: 20px 0;
                text-align: center;
                box-shadow: 0 8px 32px rgba(0,0,0,0.25);
            ">
                <h2 style="color: {color}; margin: 0; font-size: 2.5em;">
                    {title}
                </h2>
                <h3 style="margin: 15px 0; color: #333; font-size: 1.5em;">
                    {message}
                </h3>
            </div>
            """, unsafe_allow_html=True)
        else:
            # 컴팩트한 액션 박스
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {color}25, {color}15);
                border: 3px solid {color};
                border-radius: 15px;
                padding: 20px;
                margin: 15px 0;
                text-align: center;
                box-shadow: 0 6px 24px rgba(0,0,0,0.2);
            ">
                <h2 style="color: {color}; margin: 0; font-size: 1.8em;">
                    {title}
                </h2>
                <h3 style="margin: 10px 0; color: #333; font-size: 1.2em;">
                    {message}
                </h3>
            </div>
            """, unsafe_allow_html=True)

        # 구체적인 거래 가이드
        st.markdown("### 💼 구체적 거래 가이드")

        if signal.signal_type in [SignalType.STRONG_BUY, SignalType.BUY]:
            guide_steps = [
                f"**1단계**: {signal.entry_price:,.0f}원 근처에서 분할 매수 시작",
                f"**2단계**: {signal.target_price_1:,.0f}원에서 30% 물량 정리 (+{((signal.target_price_1 - signal.entry_price) / signal.entry_price * 100):+.1f}%)",
                f"**3단계**: {signal.target_price_2:,.0f}원에서 40% 물량 정리 (+{((signal.target_price_2 - signal.entry_price) / signal.entry_price * 100):+.1f}%)",
                f"**4단계**: {signal.target_price_3:,.0f}원에서 나머지 정리 (+{((signal.target_price_3 - signal.entry_price) / signal.entry_price * 100):+.1f}%)",
                f"**위험관리**: {signal.stop_loss:,.0f}원 돌파 시 즉시 손절 ({((signal.stop_loss - signal.entry_price) / signal.entry_price * 100):+.1f}%)"
            ]

        elif signal.signal_type in [SignalType.STRONG_SELL, SignalType.SELL]:
            guide_steps = [
                f"**1단계**: {signal.current_price:,.0f}원에서 즉시 매도 검토",
                f"**2단계**: {signal.target_price_1:,.0f}원까지 하락 예상",
                f"**3단계**: {signal.stop_loss:,.0f}원 상승 시 추가 하락 리스크"
            ]
        else:
            guide_steps = [
                "추가 신호를 기다리며 관망하세요",
                "시장 상황이 명확해질 때까지 대기"
            ]

        for step in guide_steps:
            st.markdown(f"• {step}")

        # 포지션 크기 경고 - 컴팩트
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, #ff634720, #ff634710);
            border: 2px solid #ff6347;
            border-radius: 8px;
            padding: 12px;
            margin: 10px 0;
            text-align: center;
        ">
            <h4 style="color: #ff6347; margin: 0; font-size: 1.0em;">
                ⚠️ 리스크 관리: 총 자산의 {signal.suggested_position_size:.1f}% 이하로 제한
            </h4>
        </div>
        """, unsafe_allow_html=True)

    @staticmethod
    def display_market_insight(insight: MarketInsight):
        """시장 인사이트 표시"""
        st.subheader(f"🧠 {get_display_coin_name(insight.symbol)} 시장 인사이트")

        # 핵심 지표
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            sentiment_emoji = "😊" if "bullish" in insight.market_sentiment.lower() else "😟" if "bearish" in insight.market_sentiment.lower() else "😐"
            st.metric(
                "시장 심리",
                f"{sentiment_emoji}",
                insight.market_sentiment,
                help="현재 시장의 전반적 심리 상태"
            )

        with col2:
            st.metric(
                "트렌드 분석",
                "📈" if "강함" in insight.trend_analysis else "📊",
                insight.trend_analysis.split(' - ')[0] if ' - ' in insight.trend_analysis else insight.trend_analysis,
                help="현재 트렌드의 강도와 방향"
            )

        with col3:
            st.metric(
                "거래량 분석",
                "🔊" if "증가" in insight.volume_analysis else "🔉",
                insight.volume_analysis.split(' / ')[0] if ' / ' in insight.volume_analysis else insight.volume_analysis,
                help="거래량 패턴 분석"
            )

        with col4:
            st.metric(
                "모멘텀",
                "⚡" if "상승" in insight.momentum_status else "🔋",
                insight.momentum_status.split(' / ')[0] if ' / ' in insight.momentum_status else insight.momentum_status,
                help="현재 모멘텀 상태"
            )

        st.markdown("---")

        # 상세 분석
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📊 상세 분석")

            analysis_data = [
                ["트렌드 강도", insight.trend_analysis],
                ["거래량 패턴", insight.volume_analysis],
                ["모멘텀 상태", insight.momentum_status]
            ]

            for label, value in analysis_data:
                with st.expander(f"🔍 {label}"):
                    st.write(value)

            # 주요 레벨
            if insight.key_levels:
                st.subheader("🎯 주요 가격 레벨")

                levels_data = []
                for level_name, price in insight.key_levels.items():
                    levels_data.append([level_name, f"{price:,.0f}원"])

                if levels_data:
                    levels_df = pd.DataFrame(levels_data, columns=["레벨", "가격"])
                    st.dataframe(levels_df, use_container_width=True)

        with col2:
            st.subheader("🔮 예측 및 추천")

            # 예측 요약
            st.write("**📈 예측 요약:**")
            st.info(insight.forecast_summary)

            # 행동 추천
            st.write("**💡 행동 추천:**")

            if "매수" in insight.action_recommendation:
                st.success(insight.action_recommendation)
            elif "매도" in insight.action_recommendation or "정리" in insight.action_recommendation:
                st.error(insight.action_recommendation)
            else:
                st.info(insight.action_recommendation)

    @staticmethod
    def display_comprehensive_analysis(signal: TradingSignal, insight: MarketInsight):
        """종합 분석 표시"""
        st.subheader(f"🎯 {get_display_coin_name(signal.symbol)} 종합 분석")

        # 종합 점수 계산
        overall_score = (signal.probability + signal.confidence) / 2

        score_color = "#00ff00" if overall_score >= 75 else "#ffd700" if overall_score >= 50 else "#ff6347"

        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, {score_color}20, {score_color}10);
            border: 2px solid {score_color};
            border-radius: 12px;
            padding: 15px;
            margin: 8px 0;
            text-align: center;
        ">
            <h2 style="color: {score_color}; margin: 0; font-size: 1.5em;">
                종합 점수: {overall_score:.1f}/100
            </h2>
            <h3 style="margin: 8px 0; font-size: 1.1em;">
                {signal.signal_type.value} | {insight.market_sentiment}
            </h3>
        </div>
        """, unsafe_allow_html=True)

        # 탭으로 구분
        tab1, tab2 = st.tabs(["🎯 매매 신호", "🧠 시장 인사이트"])

        with tab1:
            TradingSignalComponents.display_trading_signal(signal)

        with tab2:
            TradingSignalComponents.display_market_insight(insight)

    @staticmethod
    def display_latest_signal():
        """최근 신호 표시"""
        if 'latest_trading_signal' in st.session_state:
            signal = st.session_state.latest_trading_signal

            with st.expander(f"📊 최근 분석: {get_display_coin_name(signal.symbol)} ({signal.timestamp.strftime('%H:%M:%S')})", expanded=False):

                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("신호", signal.signal_type.value)

                with col2:
                    st.metric("확률", f"{signal.probability:.1f}%")

                with col3:
                    st.metric("목표가", f"{signal.target_price_1:,.0f}원")

                with col4:
                    st.metric("손절가", f"{signal.stop_loss:,.0f}원")

    @staticmethod
    def create_signal_history_table():
        """신호 히스토리 테이블 생성"""
        st.subheader("📊 신호 히스토리")

        # 세션 상태에서 히스토리 가져오기
        if 'signal_history' not in st.session_state:
            st.session_state.signal_history = []

        if st.session_state.signal_history:
            history_data = []

            for signal in st.session_state.signal_history[-10:]:  # 최근 10개
                history_data.append({
                    '시간': signal.timestamp.strftime('%H:%M'),
                    '코인': get_display_coin_name(signal.symbol),
                    '신호': signal.signal_type.value,
                    '확률': f"{signal.probability:.1f}%",
                    '목표가': f"{signal.target_price_1:,.0f}원",
                    '예상수익': f"{signal.expected_return:+.1f}%"
                })

            df = pd.DataFrame(history_data)
            st.dataframe(df, use_container_width=True)
        else:
            st.info("아직 생성된 신호가 없습니다.")

    @staticmethod
    def add_signal_to_history(signal: TradingSignal):
        """신호를 히스토리에 추가"""
        if 'signal_history' not in st.session_state:
            st.session_state.signal_history = []

        st.session_state.signal_history.append(signal)

        # 최대 50개까지만 보관
        if len(st.session_state.signal_history) > 50:
            st.session_state.signal_history = st.session_state.signal_history[-50:]