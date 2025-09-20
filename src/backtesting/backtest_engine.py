"""
백테스팅 엔진

트레이딩 전략의 과거 성과를 평가하고 분석합니다.
- 모든 전략 지원 (RSI, MACD, BB, Combined, Volatility Breakout)
- 성과 지표 계산 (수익률, 승률, 위험조정수익률)
- 월별 수익률 히트맵
- 거래 내역 상세 분석
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from ..strategies.trading_strategies import TradingStrategies
from ..indicators.technical_analysis import TechnicalAnalysis
from ..agents.chart_analysis_agent import ChartAnalysisAgent
from ..utils.cache_manager import (
    get_cached_backtest_result, cache_backtest_result,
    get_cached_indicators, cache_indicators,
    get_cache_stats, cleanup_expired_cache
)

class BacktestEngine:
    """백테스팅 엔진 클래스"""

    def __init__(self, initial_capital: float = 1000000, commission: float = 0.0025):
        """
        백테스팅 엔진 초기화

        Args:
            initial_capital: 초기 자본 (기본: 100만원)
            commission: 수수료율 (기본: 0.25%)
        """
        self.initial_capital = initial_capital
        self.commission = commission
        self.strategies = TradingStrategies()
        self.ta = TechnicalAnalysis()
        self.chart_agent = ChartAnalysisAgent()

    def _safe_date_format(self, date_obj):
        """안전한 날짜 포맷팅 함수"""
        try:
            if date_obj is None:
                return '날짜 없음'
            if hasattr(date_obj, 'strftime'):
                return date_obj.strftime('%Y-%m-%d')
            else:
                return str(date_obj)[:10]  # 첫 10자리만 사용
        except:
            return '날짜 오류'

    def run_strategy_backtest(self, data: pd.DataFrame, strategy_name: str,
                            days: int = 30, params: Dict = None, symbol: str = None) -> Dict[str, Any]:
        """
        특정 전략의 백테스팅 실행 (캐싱 최적화 버전)

        Args:
            data: OHLCV 데이터
            strategy_name: 전략명
            days: 백테스팅 기간 (일)
            params: 전략별 파라미터
            symbol: 코인 심볼 (캐싱용)

        Returns:
            백테스팅 결과
        """
        try:
            # 캐시 키 생성을 위한 파라미터 정규화
            cache_params = params or {}

            # 캐시에서 결과 조회 (symbol이 있는 경우만)
            if symbol:
                cached_result = get_cached_backtest_result(
                    symbol=symbol,
                    strategy=strategy_name,
                    days=days,
                    params=cache_params
                )
                if cached_result:
                    print(f"[CACHE_LOAD] 캐시에서 백테스트 결과 로드: {strategy_name}")
                    return cached_result

            # 성능 최적화: 데이터 크기 제한
            max_data_points = min(days * 24 + 200, 2000)  # 최대 2000개 데이터 포인트로 제한
            if len(data) > max_data_points:
                data = data.tail(max_data_points)

            strategy_map = {
                'Buy & Hold': self._run_buy_hold,
                'RSI 전략': self._run_rsi_strategy,
                'MACD 전략': self._run_macd_strategy,
                'Bollinger Bands 전략': self._run_bollinger_strategy,
                '복합 전략': self._run_combined_strategy,
                '변동성 돌파 전략': self._run_volatility_breakout_strategy
            }

            if strategy_name not in strategy_map:
                return self._get_error_result(f"알 수 없는 전략: {strategy_name}")

            strategy_func = strategy_map[strategy_name]
            result = strategy_func(data, days, params)

            # 결과를 캐시에 저장 (symbol이 있고 오류가 없는 경우)
            if symbol and result.get('return_pct') is not None:
                cache_backtest_result(
                    symbol=symbol,
                    strategy=strategy_name,
                    days=days,
                    params=cache_params,
                    result=result
                )
                print(f"[CACHE_SAVE] 백테스트 결과 캐시 저장: {strategy_name}")

            return result

        except Exception as e:
            print(f"백테스팅 실행 오류: {e}")
            return self._get_error_result(str(e))

    def run_ai_enhanced_backtest(self, data: pd.DataFrame, strategy_name: str,
                               days: int = 30, params: Dict = None, symbol: str = None) -> Dict[str, Any]:
        """
        AI 차트 Agent를 활용한 고도화된 백테스팅 (성능 최적화 버전)

        Args:
            data: OHLCV 데이터
            strategy_name: 전략명
            days: 백테스팅 기간 (일)
            params: 전략별 파라미터

        Returns:
            AI 분석이 포함된 백테스팅 결과
        """
        try:
            # 기본 백테스팅 실행 (캐싱 지원)
            base_result = self.run_strategy_backtest(data, strategy_name, days, params, symbol)

            if 'error' in base_result:
                return base_result

            # 성능 최적화: AI 분석 데이터 제한
            analysis_data = data.tail(min(days * 24, 500))  # AI 분석용 데이터 제한

            # 최적화된 AI 분석 (단일 시간프레임만 사용)
            timeframes = ['1h']  # 성능을 위해 1h만 분석
            ai_analysis = {}

            for timeframe in timeframes:
                try:
                    # 차트 분석 실행
                    analysis_result = self.chart_agent.analyze_chart_pattern(test_data, timeframe)

                    if analysis_result:
                        ai_analysis[timeframe] = {
                            'pattern_analysis': analysis_result.get('pattern_analysis', []),
                            'market_structure': analysis_result.get('market_structure', {}),
                            'technical_signals': analysis_result.get('technical_signals', {}),
                            'volume_analysis': analysis_result.get('volume_analysis', {}),
                            'momentum_analysis': analysis_result.get('momentum_analysis', {})
                        }

                except Exception as e:
                    print(f"{timeframe} 차트 분석 오류: {e}")
                    ai_analysis[timeframe] = {'error': str(e)}

            # AI 분석 결과를 백테스팅 결과에 통합
            enhanced_result = base_result.copy()
            enhanced_result['ai_analysis'] = ai_analysis
            enhanced_result['ai_insights'] = self._generate_ai_insights(ai_analysis, base_result)
            enhanced_result['risk_assessment'] = self._assess_ai_risk(ai_analysis, base_result)

            return enhanced_result

        except Exception as e:
            print(f"AI 강화 백테스팅 오류: {e}")
            return self._get_error_result(str(e))

    def _generate_ai_insights(self, ai_analysis: Dict, backtest_result: Dict) -> List[str]:
        """AI 분석 결과를 바탕으로 인사이트 생성"""
        insights = []

        try:
            # 패턴 분석 인사이트
            for timeframe, analysis in ai_analysis.items():
                if 'pattern_analysis' in analysis and analysis['pattern_analysis']:
                    patterns = analysis['pattern_analysis']
                    for pattern in patterns[:3]:  # 상위 3개 패턴만
                        insights.append(f"{timeframe}: {pattern.get('pattern_type', 'Unknown')} 패턴 감지 (신뢰도: {pattern.get('confidence', 0):.1f}%)")

            # 수익률 기반 인사이트
            return_pct = backtest_result.get('return_pct', 0)
            if return_pct > 10:
                insights.append(f"우수한 수익률 달성 (+{return_pct:.2f}%) - 강한 상승 트렌드")
            elif return_pct > 0:
                insights.append(f"양의 수익률 (+{return_pct:.2f}%) - 안정적 상승세")
            else:
                insights.append(f"손실 발생 ({return_pct:.2f}%) - 리스크 관리 필요")

            # 기술적 신호 인사이트
            for timeframe, analysis in ai_analysis.items():
                if 'technical_signals' in analysis:
                    signals = analysis['technical_signals']
                    if isinstance(signals, dict) and 'summary' in signals:
                        summary = signals['summary']
                        confidence = summary.get('signal_confidence', 0)
                        direction = summary.get('dominant_direction', 'neutral')
                        insights.append(f"{timeframe}: {direction} 신호 우세 (신뢰도: {confidence}%)")

        except Exception as e:
            insights.append(f"인사이트 생성 오류: {e}")

        return insights[:5]  # 최대 5개 인사이트

    def _assess_ai_risk(self, ai_analysis: Dict, backtest_result: Dict) -> Dict[str, Any]:
        """AI 분석을 바탕으로 리스크 평가"""
        try:
            risk_score = 0
            risk_factors = []

            # 수익률 기반 리스크
            return_pct = backtest_result.get('return_pct', 0)
            if return_pct < -10:
                risk_score += 30
                risk_factors.append("높은 손실률")
            elif return_pct < 0:
                risk_score += 15
                risk_factors.append("음의 수익률")

            # 최대 손실 기반 리스크
            max_drawdown = backtest_result.get('max_drawdown', 0)
            if abs(max_drawdown) > 20:
                risk_score += 25
                risk_factors.append("높은 최대 손실률")
            elif abs(max_drawdown) > 10:
                risk_score += 10
                risk_factors.append("중간 수준 손실률")

            # 기술적 신호 기반 리스크
            bearish_signals = 0
            total_signals = 0

            for timeframe, analysis in ai_analysis.items():
                if 'technical_signals' in analysis and 'summary' in analysis['technical_signals']:
                    summary = analysis['technical_signals']['summary']
                    sell_signals = summary.get('sell_signals', 0)
                    buy_signals = summary.get('buy_signals', 0)

                    bearish_signals += sell_signals
                    total_signals += (sell_signals + buy_signals)

            if total_signals > 0:
                bearish_ratio = bearish_signals / total_signals
                if bearish_ratio > 0.6:
                    risk_score += 20
                    risk_factors.append("약세 신호 우세")
                elif bearish_ratio > 0.4:
                    risk_score += 10
                    risk_factors.append("혼재된 신호")

            # 리스크 레벨 결정
            if risk_score >= 50:
                risk_level = "매우 높음"
            elif risk_score >= 30:
                risk_level = "높음"
            elif risk_score >= 15:
                risk_level = "보통"
            else:
                risk_level = "낮음"

            return {
                'risk_score': min(risk_score, 100),
                'risk_level': risk_level,
                'risk_factors': risk_factors,
                'recommendation': self._get_risk_recommendation(risk_level)
            }

        except Exception as e:
            return {
                'risk_score': 50,
                'risk_level': '평가 불가',
                'risk_factors': [f'리스크 평가 오류: {e}'],
                'recommendation': '신중한 접근 권장'
            }

    def _get_risk_recommendation(self, risk_level: str) -> str:
        """리스크 레벨에 따른 추천사항"""
        recommendations = {
            "낮음": "안정적인 전략입니다. 포지션 크기를 늘려볼 수 있습니다.",
            "보통": "적당한 리스크 수준입니다. 기본 포지션 크기를 유지하세요.",
            "높음": "높은 리스크입니다. 포지션 크기를 줄이고 손절가를 설정하세요.",
            "매우 높음": "매우 위험한 전략입니다. 투자를 재고하거나 극소량만 투자하세요.",
            "평가 불가": "리스크 평가가 어렵습니다. 신중하게 접근하세요."
        }
        return recommendations.get(risk_level, "신중한 접근을 권장합니다.")

    def get_cache_info(self) -> Dict[str, Any]:
        """캐시 정보 조회"""
        try:
            return get_cache_stats()
        except Exception as e:
            return {
                'error': str(e),
                'memory_usage_mb': 0,
                'hit_rate': 0,
                'cache_count': 0
            }

    def cleanup_cache(self, cache_type: str = None):
        """캐시 정리"""
        try:
            if cache_type == 'expired':
                # 만료된 캐시만 정리
                cleaned_count = cleanup_expired_cache()
                print(f"[CACHE_CLEAN] 만료된 캐시 {cleaned_count}개 정리 완료")
                return cleaned_count
            elif cache_type == 'backtest':
                # 백테스트 결과 캐시만 정리
                from ..utils.cache_manager import invalidate_cache
                invalidate_cache('backtest_results')
                print("[CACHE_CLEAN] 백테스트 결과 캐시 정리 완료")
                return True
            elif cache_type == 'all':
                # 전체 캐시 정리
                from ..utils.cache_manager import invalidate_cache
                invalidate_cache()
                print("[CACHE_CLEAN] 전체 캐시 정리 완료")
                return True
            else:
                return False
        except Exception as e:
            print(f"캐시 정리 오류: {e}")
            return False

    def _run_buy_hold(self, data: pd.DataFrame, days: int, params: Dict = None) -> Dict[str, Any]:
        """Buy & Hold 전략 백테스팅"""
        try:
            test_data = data.tail(days)

            if test_data.empty:
                raise ValueError("테스트 데이터가 비어있습니다")

            start_price = test_data['close'].iloc[0]
            end_price = test_data['close'].iloc[-1]

            return_pct = ((end_price - start_price) / start_price) * 100
            final_capital = self.initial_capital * (1 + return_pct / 100)

            trade_details = [
                {
                    'date': self._safe_date_format(test_data.index[0]),
                    'action': '매수',
                    'price': start_price,
                    'quantity': self.initial_capital / start_price,
                    'reason': '전략 시작'
                },
                {
                    'date': self._safe_date_format(test_data.index[-1]),
                    'action': '매도',
                    'price': end_price,
                    'quantity': self.initial_capital / start_price,
                    'reason': '전략 종료'
                }
            ]

            return {
                'strategy': 'Buy & Hold',
                'return_pct': return_pct,
                'final_capital': final_capital,
                'trades': 1,
                'trade_details': trade_details,
                'win_rate': 100.0 if return_pct > 0 else 0.0,
                'test_data': test_data,
                'max_drawdown': self._calculate_max_drawdown(test_data['close']),
                'sharpe_ratio': self._calculate_sharpe_ratio([return_pct]),
                'monthly_returns': self._calculate_monthly_returns(test_data, [return_pct])
            }

        except Exception as e:
            return self._get_error_result(f"Buy & Hold 백테스팅 오류: {str(e)}")

    def _run_rsi_strategy(self, data: pd.DataFrame, days: int, params: Dict = None) -> Dict[str, Any]:
        """RSI 전략 백테스팅"""
        try:
            # 충분한 데이터 확보 (RSI 계산을 위해 최소 50개 데이터 필요)
            if len(data) < 50:
                return self._get_error_result("RSI 계산을 위한 데이터 부족 (최소 50개 필요)")

            # RSI 계산을 위해 충분한 데이터 확보
            rsi = self.ta.calculate_rsi(data['close'], period=14)
            test_data = data.tail(days)
            test_rsi = rsi.tail(days)

            capital = self.initial_capital
            position = 0
            trades = []
            trade_details = []

            # 기본 파라미터
            default_params = {'oversold': 30, 'overbought': 70}
            if params:
                default_params.update(params)

            # 디버깅 정보 출력
            print(f"[DEBUG] RSI 전략 디버깅:")
            print(f"  전체 데이터: {len(data)}개, 테스트 데이터: {len(test_data)}개")
            print(f"  가격 범위: {test_data['close'].min():.0f} ~ {test_data['close'].max():.0f}")
            print(f"  RSI 계산 결과: {len(rsi)}개 (NaN 개수: {rsi.isna().sum()})")

            if not test_rsi.empty:
                print(f"  테스트 RSI 범위: {test_rsi.min():.1f} ~ {test_rsi.max():.1f}")
                print(f"  매수 기준 (<{default_params['oversold']}), 매도 기준 (>{default_params['overbought']})")
            else:
                print(f"  ERROR: RSI 데이터 없음!")
                return self._get_error_result("RSI 데이터가 계산되지 않았습니다")

            signal_count = 0
            buy_signals = 0
            sell_signals = 0

            for i in range(len(test_data)):
                current_date = test_data.index[i]
                current_price = test_data['close'].iloc[i]
                current_rsi = test_rsi.iloc[i]

                if np.isnan(current_rsi):
                    if i < 5:  # 첫 5개만 출력
                        print(f"  WARN [{i}] RSI NaN - 건너뛰기")
                    continue

                # 신호 체크 및 로깅
                is_oversold = current_rsi <= default_params['oversold']
                is_overbought = current_rsi >= default_params['overbought']

                if is_oversold:
                    buy_signals += 1
                    if buy_signals <= 3:  # 첫 3개 신호만 출력
                        print(f"  BUY [{i}] 매수신호: RSI={current_rsi:.1f} (과매도), 가격={current_price:.0f}, 포지션={position}, 자본={capital:.0f}")

                if is_overbought:
                    sell_signals += 1
                    if sell_signals <= 3:  # 첫 3개 신호만 출력
                        print(f"  SELL [{i}] 매도신호: RSI={current_rsi:.1f} (과매수), 가격={current_price:.0f}, 포지션={position}")

                # 매수 조건: RSI < 30 (과매도)
                if current_rsi <= default_params['oversold'] and position == 0 and capital > 0:
                    quantity = capital / current_price * (1 - self.commission)
                    position = quantity
                    buy_capital = capital
                    capital = 0

                    print(f"  EXECUTE 매수 실행: RSI={current_rsi:.1f}, 가격={current_price:.0f}, 수량={quantity:.6f}")

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매수',
                        'price': current_price,
                        'quantity': quantity,
                        'reason': f'RSI 과매도 ({current_rsi:.1f})'
                    })

                    trades.append({
                        'entry_date': current_date,
                        'entry_price': current_price,
                        'buy_capital': buy_capital
                    })

                # 매도 조건: RSI > 70 (과매수)
                elif current_rsi >= default_params['overbought'] and position > 0:
                    sell_capital = position * current_price * (1 - self.commission)
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100

                    print(f"  EXECUTE 매도 실행: RSI={current_rsi:.1f}, 가격={current_price:.0f}, 수익률={profit_pct:.2f}%")

                    trades[-1]['exit_date'] = current_date
                    trades[-1]['exit_price'] = current_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                    capital = sell_capital
                    position = 0

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매도',
                        'price': current_price,
                        'quantity': position,
                        'reason': f'RSI 과매수 ({current_rsi:.1f})',
                        'profit_pct': profit_pct
                    })

            # 포지션이 남아있으면 마지막에 정리
            if position > 0:
                final_price = test_data['close'].iloc[-1]
                sell_capital = position * final_price * (1 - self.commission)
                capital = sell_capital

                if trades:
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100
                    trades[-1]['exit_date'] = test_data.index[-1]
                    trades[-1]['exit_price'] = final_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                trade_details.append({
                    'date': self._safe_date_format(test_data.index[-1]),
                    'action': '매도',
                    'price': final_price,
                    'quantity': position,
                    'reason': '전략 종료'
                })

            return_pct = ((capital - self.initial_capital) / self.initial_capital) * 100

            # 디버깅 요약 정보
            print(f"\n[RESULT] RSI 전략 결과 요약:")
            print(f"  최종 수익률: {return_pct:.2f}%")
            print(f"  총 거래 횟수: {len(trade_details)}")
            print(f"  매수 신호 발생: {buy_signals}회")
            print(f"  매도 신호 발생: {sell_signals}회")
            print(f"  최종 포지션: {position:.6f}")
            print(f"  최종 자본: {capital:.0f}원")

            # 성과 지표 계산
            completed_trades = [t for t in trades if 'profit' in t]
            winning_trades = [t for t in completed_trades if t['profit'] > 0]
            win_rate = (len(winning_trades) / len(completed_trades) * 100) if completed_trades else 0

            return {
                'strategy': 'RSI 전략',
                'return_pct': return_pct,
                'final_capital': capital,
                'trades': len(trade_details),
                'trade_details': trade_details,
                'win_rate': win_rate,
                'completed_trades': completed_trades,
                'test_data': test_data,
                'max_drawdown': self._calculate_max_drawdown_from_trades(completed_trades),
                'sharpe_ratio': self._calculate_sharpe_ratio([t.get('profit_pct', 0) for t in completed_trades]),
                'monthly_returns': self._calculate_monthly_returns_from_trades(test_data, completed_trades)
            }

        except Exception as e:
            return self._get_error_result(f"RSI 전략 백테스팅 오류: {str(e)}")

    def _run_macd_strategy(self, data: pd.DataFrame, days: int, params: Dict = None) -> Dict[str, Any]:
        """MACD 전략 백테스팅"""
        try:
            # 충분한 데이터 확보 (MACD 계산을 위해 최소 60개 데이터 필요)
            if len(data) < 60:
                return self._get_error_result("MACD 계산을 위한 데이터 부족 (최소 60개 필요)")

            # MACD 계산
            macd_data = self.ta.calculate_macd(data['close'])
            test_data = data.tail(days)

            capital = self.initial_capital
            position = 0
            trades = []
            trade_details = []

            # 테스트 데이터에 맞춰 MACD 데이터 조정
            macd_line = macd_data['macd'].tail(days)
            signal_line = macd_data['signal'].tail(days)

            for i in range(1, len(test_data)):
                current_date = test_data.index[i]
                current_price = test_data['close'].iloc[i]

                current_macd = macd_line.iloc[i]
                current_signal = signal_line.iloc[i]
                prev_macd = macd_line.iloc[i-1]
                prev_signal = signal_line.iloc[i-1]

                if (np.isnan(current_macd) or np.isnan(current_signal) or
                    np.isnan(prev_macd) or np.isnan(prev_signal)):
                    continue

                # 골든크로스: 매수
                if (current_macd > current_signal and prev_macd <= prev_signal and
                    position == 0 and capital > 0):

                    quantity = capital / current_price * (1 - self.commission)
                    position = quantity
                    buy_capital = capital
                    capital = 0

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매수',
                        'price': current_price,
                        'quantity': quantity,
                        'reason': 'MACD 골든크로스'
                    })

                    trades.append({
                        'entry_date': current_date,
                        'entry_price': current_price,
                        'buy_capital': buy_capital
                    })

                # 데드크로스: 매도
                elif (current_macd < current_signal and prev_macd >= prev_signal and position > 0):

                    sell_capital = position * current_price * (1 - self.commission)
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100

                    trades[-1]['exit_date'] = current_date
                    trades[-1]['exit_price'] = current_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                    capital = sell_capital
                    position = 0

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매도',
                        'price': current_price,
                        'quantity': position,
                        'reason': 'MACD 데드크로스',
                        'profit_pct': profit_pct
                    })

            # 포지션 정리
            if position > 0:
                final_price = test_data['close'].iloc[-1]
                sell_capital = position * final_price * (1 - self.commission)
                capital = sell_capital

                if trades:
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100
                    trades[-1]['exit_date'] = test_data.index[-1]
                    trades[-1]['exit_price'] = final_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                trade_details.append({
                    'date': self._safe_date_format(test_data.index[-1]),
                    'action': '매도',
                    'price': final_price,
                    'quantity': position,
                    'reason': '전략 종료'
                })

            return_pct = ((capital - self.initial_capital) / self.initial_capital) * 100

            completed_trades = [t for t in trades if 'profit' in t]
            winning_trades = [t for t in completed_trades if t['profit'] > 0]
            win_rate = (len(winning_trades) / len(completed_trades) * 100) if completed_trades else 0

            return {
                'strategy': 'MACD 전략',
                'return_pct': return_pct,
                'final_capital': capital,
                'trades': len(trade_details),
                'trade_details': trade_details,
                'win_rate': win_rate,
                'completed_trades': completed_trades,
                'test_data': test_data,
                'max_drawdown': self._calculate_max_drawdown_from_trades(completed_trades),
                'sharpe_ratio': self._calculate_sharpe_ratio([t.get('profit_pct', 0) for t in completed_trades]),
                'monthly_returns': self._calculate_monthly_returns_from_trades(test_data, completed_trades)
            }

        except Exception as e:
            return self._get_error_result(f"MACD 전략 백테스팅 오류: {str(e)}")

    def _run_bollinger_strategy(self, data: pd.DataFrame, days: int, params: Dict = None) -> Dict[str, Any]:
        """볼린저 밴드 전략 백테스팅"""
        try:
            # 충분한 데이터 확보 (볼린저 밴드 계산을 위해 최소 40개 데이터 필요)
            if len(data) < 40:
                return self._get_error_result("볼린저 밴드 계산을 위한 데이터 부족 (최소 40개 필요)")

            # 볼린저 밴드 계산
            bb_data = self.ta.calculate_bollinger_bands(data['close'])
            test_data = data.tail(days)

            capital = self.initial_capital
            position = 0
            trades = []
            trade_details = []

            # 테스트 데이터에 맞춰 볼린저 밴드 데이터 조정
            upper_band = bb_data['upper'].tail(days)
            lower_band = bb_data['lower'].tail(days)

            for i in range(len(test_data)):
                current_date = test_data.index[i]
                current_price = test_data['close'].iloc[i]
                current_upper = upper_band.iloc[i]
                current_lower = lower_band.iloc[i]

                if np.isnan(current_upper) or np.isnan(current_lower):
                    continue

                # 하단 밴드 터치: 매수
                if current_price <= current_lower and position == 0 and capital > 0:
                    quantity = capital / current_price * (1 - self.commission)
                    position = quantity
                    buy_capital = capital
                    capital = 0

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매수',
                        'price': current_price,
                        'quantity': quantity,
                        'reason': '볼린저 밴드 하단 터치'
                    })

                    trades.append({
                        'entry_date': current_date,
                        'entry_price': current_price,
                        'buy_capital': buy_capital
                    })

                # 상단 밴드 터치: 매도
                elif current_price >= current_upper and position > 0:
                    sell_capital = position * current_price * (1 - self.commission)
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100

                    trades[-1]['exit_date'] = current_date
                    trades[-1]['exit_price'] = current_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                    capital = sell_capital
                    position = 0

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매도',
                        'price': current_price,
                        'quantity': position,
                        'reason': '볼린저 밴드 상단 터치',
                        'profit_pct': profit_pct
                    })

            # 포지션 정리
            if position > 0:
                final_price = test_data['close'].iloc[-1]
                sell_capital = position * final_price * (1 - self.commission)
                capital = sell_capital

                if trades:
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100
                    trades[-1]['exit_date'] = test_data.index[-1]
                    trades[-1]['exit_price'] = final_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                trade_details.append({
                    'date': self._safe_date_format(test_data.index[-1]),
                    'action': '매도',
                    'price': final_price,
                    'quantity': position,
                    'reason': '전략 종료'
                })

            return_pct = ((capital - self.initial_capital) / self.initial_capital) * 100

            completed_trades = [t for t in trades if 'profit' in t]
            winning_trades = [t for t in completed_trades if t['profit'] > 0]
            win_rate = (len(winning_trades) / len(completed_trades) * 100) if completed_trades else 0

            return {
                'strategy': '볼린저 밴드 전략',
                'return_pct': return_pct,
                'final_capital': capital,
                'trades': len(trade_details),
                'trade_details': trade_details,
                'win_rate': win_rate,
                'completed_trades': completed_trades,
                'test_data': test_data,
                'max_drawdown': self._calculate_max_drawdown_from_trades(completed_trades),
                'sharpe_ratio': self._calculate_sharpe_ratio([t.get('profit_pct', 0) for t in completed_trades]),
                'monthly_returns': self._calculate_monthly_returns_from_trades(test_data, completed_trades)
            }

        except Exception as e:
            return self._get_error_result(f"볼린저 밴드 전략 백테스팅 오류: {str(e)}")

    def _run_combined_strategy(self, data: pd.DataFrame, days: int, params: Dict = None) -> Dict[str, Any]:
        """복합 전략 백테스팅"""
        try:
            # 충분한 데이터 확보 (복합 전략을 위해 최소 100개 데이터 필요)
            if len(data) < 100:
                return self._get_error_result("복합 전략 계산을 위한 데이터 부족 (최소 100개 필요)")

            test_data = data.tail(days)

            capital = self.initial_capital
            position = 0
            trades = []
            trade_details = []

            # 기본 파라미터
            default_params = {'min_signals': 2}
            if params:
                default_params.update(params)

            for i in range(max(26, len(test_data) - days), len(data)):
                if i < days:
                    continue

                current_data = data.iloc[:i+1]
                current_date = current_data.index[-1]
                current_price = current_data['close'].iloc[-1]

                # 복합 신호 계산
                signal_info = self.strategies.analyze_combined_signal(current_data, default_params)
                signal = signal_info.get('signal', 0)

                # 매수 신호
                if signal > 0 and position == 0 and capital > 0:
                    quantity = capital / current_price * (1 - self.commission)
                    position = quantity
                    buy_capital = capital
                    capital = 0

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매수',
                        'price': current_price,
                        'quantity': quantity,
                        'reason': signal_info.get('reason', '복합 매수 신호')
                    })

                    trades.append({
                        'entry_date': current_date,
                        'entry_price': current_price,
                        'buy_capital': buy_capital
                    })

                # 매도 신호
                elif signal < 0 and position > 0:
                    sell_capital = position * current_price * (1 - self.commission)
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100

                    trades[-1]['exit_date'] = current_date
                    trades[-1]['exit_price'] = current_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                    capital = sell_capital
                    position = 0

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매도',
                        'price': current_price,
                        'quantity': position,
                        'reason': signal_info.get('reason', '복합 매도 신호'),
                        'profit_pct': profit_pct
                    })

            # 포지션 정리
            if position > 0:
                final_price = test_data['close'].iloc[-1]
                sell_capital = position * final_price * (1 - self.commission)
                capital = sell_capital

                if trades:
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100
                    trades[-1]['exit_date'] = test_data.index[-1]
                    trades[-1]['exit_price'] = final_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                trade_details.append({
                    'date': self._safe_date_format(test_data.index[-1]),
                    'action': '매도',
                    'price': final_price,
                    'quantity': position,
                    'reason': '전략 종료'
                })

            return_pct = ((capital - self.initial_capital) / self.initial_capital) * 100

            completed_trades = [t for t in trades if 'profit' in t]
            winning_trades = [t for t in completed_trades if t['profit'] > 0]
            win_rate = (len(winning_trades) / len(completed_trades) * 100) if completed_trades else 0

            return {
                'strategy': '복합 전략',
                'return_pct': return_pct,
                'final_capital': capital,
                'trades': len(trade_details),
                'trade_details': trade_details,
                'win_rate': win_rate,
                'completed_trades': completed_trades,
                'test_data': test_data,
                'max_drawdown': self._calculate_max_drawdown_from_trades(completed_trades),
                'sharpe_ratio': self._calculate_sharpe_ratio([t.get('profit_pct', 0) for t in completed_trades]),
                'monthly_returns': self._calculate_monthly_returns_from_trades(test_data, completed_trades)
            }

        except Exception as e:
            return self._get_error_result(f"복합 전략 백테스팅 오류: {str(e)}")

    def _run_volatility_breakout_strategy(self, data: pd.DataFrame, days: int, params: Dict = None) -> Dict[str, Any]:
        """변동성 돌파 전략 백테스팅 (Larry Williams)"""
        try:
            test_data = data.tail(days)

            capital = self.initial_capital
            position = 0
            trades = []
            trade_details = []

            # 기본 파라미터
            default_params = {'k': 0.5}
            if params:
                default_params.update(params)

            k_value = default_params['k']

            for i in range(1, len(test_data)):
                current_date = test_data.index[i]
                current_price = test_data['close'].iloc[i]
                current_open = test_data['open'].iloc[i]

                # 전일 데이터
                prev_high = test_data['high'].iloc[i-1]
                prev_low = test_data['low'].iloc[i-1]

                # 변동폭 계산
                prev_range = prev_high - prev_low

                # 매수 목표가 계산
                buy_target = current_open + (prev_range * k_value)

                # 매수 조건: 변동성 돌파
                if current_price >= buy_target and position == 0 and capital > 0:
                    quantity = capital / current_price * (1 - self.commission)
                    position = quantity
                    buy_capital = capital
                    capital = 0

                    trade_details.append({
                        'date': self._safe_date_format(current_date),
                        'action': '매수',
                        'price': current_price,
                        'quantity': quantity,
                        'reason': f'변동성 돌파 (목표가: {buy_target:.0f}, k={k_value})'
                    })

                    trades.append({
                        'entry_date': current_date,
                        'entry_price': current_price,
                        'buy_capital': buy_capital
                    })

                # 매도 조건: 개선된 변동성 돌파 전략
                elif position > 0:
                    # 현재 거래가 진입한지 24시간(24봉) 이상 경과 시에만 매도 고려
                    entry_index = None
                    for j, trade in enumerate(trades):
                        if 'profit' not in trade:  # 미완료 거래 찾기
                            entry_index = test_data.index.get_loc(trade['entry_date'])
                            break

                    if entry_index is not None and (i - entry_index) >= 24:  # 24시간 이상 보유
                        # 손실 방지: 진입가 대비 -5% 이하 시 매도
                        entry_price = trades[-1]['entry_price']
                        if current_price <= entry_price * 0.95:  # 5% 손실
                            sell_price = current_price
                            sell_reason = '손절매 (-5%)'
                        # 수익 실현: 진입가 대비 +10% 이상 시 매도
                        elif current_price >= entry_price * 1.10:  # 10% 수익
                            sell_price = current_price
                            sell_reason = '수익실현 (+10%)'
                        # 장기 보유: 72시간(3일) 경과 시 매도
                        elif (i - entry_index) >= 72:  # 72시간 보유
                            sell_price = current_price
                            sell_reason = '장기보유 청산 (3일)'
                        else:
                            continue  # 계속 보유

                        sell_capital = position * sell_price * (1 - self.commission)
                        profit = sell_capital - trades[-1]['buy_capital']
                        profit_pct = (profit / trades[-1]['buy_capital']) * 100

                        trades[-1]['exit_date'] = current_date
                        trades[-1]['exit_price'] = sell_price
                        trades[-1]['profit'] = profit
                        trades[-1]['profit_pct'] = profit_pct

                        capital = sell_capital
                        position = 0

                        trade_details.append({
                            'date': self._safe_date_format(current_date),
                            'action': '매도',
                            'price': sell_price,
                            'quantity': position,
                            'reason': sell_reason,
                            'profit_pct': profit_pct
                        })

            # 포지션 정리
            if position > 0:
                final_price = test_data['close'].iloc[-1]
                sell_capital = position * final_price * (1 - self.commission)
                capital = sell_capital

                if trades:
                    profit = sell_capital - trades[-1]['buy_capital']
                    profit_pct = (profit / trades[-1]['buy_capital']) * 100
                    trades[-1]['exit_date'] = test_data.index[-1]
                    trades[-1]['exit_price'] = final_price
                    trades[-1]['profit'] = profit
                    trades[-1]['profit_pct'] = profit_pct

                trade_details.append({
                    'date': self._safe_date_format(test_data.index[-1]),
                    'action': '매도',
                    'price': final_price,
                    'quantity': position,
                    'reason': '전략 종료'
                })

            return_pct = ((capital - self.initial_capital) / self.initial_capital) * 100

            completed_trades = [t for t in trades if 'profit' in t]
            winning_trades = [t for t in completed_trades if t['profit'] > 0]
            win_rate = (len(winning_trades) / len(completed_trades) * 100) if completed_trades else 0

            return {
                'strategy': f'변동성 돌파 (k={k_value})',
                'return_pct': return_pct,
                'final_capital': capital,
                'trades': len(trade_details),
                'trade_details': trade_details,
                'win_rate': win_rate,
                'completed_trades': completed_trades,
                'test_data': test_data,
                'max_drawdown': self._calculate_max_drawdown_from_trades(completed_trades),
                'sharpe_ratio': self._calculate_sharpe_ratio([t.get('profit_pct', 0) for t in completed_trades]),
                'monthly_returns': self._calculate_monthly_returns_from_trades(test_data, completed_trades)
            }

        except Exception as e:
            return self._get_error_result(f"변동성 돌파 전략 백테스팅 오류: {str(e)}")

    def run_all_strategies_backtest(self, data: pd.DataFrame, days: int = 30, symbol: str = None) -> Dict[str, Any]:
        """모든 전략의 백테스팅을 실행하고 비교 (캐싱 최적화 버전)"""
        strategies = [
            'Buy & Hold',
            'RSI 전략',
            'MACD 전략',
            'Bollinger Bands 전략',
            '복합 전략',
            '변동성 돌파 전략'
        ]

        results = {}
        cache_hits = 0
        total_strategies = len(strategies)

        print(f"[START] {total_strategies}개 전략 백테스팅 시작...")

        for strategy in strategies:
            try:
                result = self.run_strategy_backtest(data, strategy, days, symbol=symbol)
                results[strategy] = result

                if result.get('return_pct') is not None:
                    print(f"[SUCCESS] {strategy}: {result['return_pct']:.2f}%")
                else:
                    print(f"[ERROR] {strategy}: 실행 오류")

            except Exception as e:
                print(f"[ERROR] {strategy}: 오류 - {str(e)}")
                results[strategy] = self._get_error_result(str(e))

        # 캐시 통계 출력
        cache_stats = get_cache_stats()
        print(f"[CACHE] 캐시 통계 - 히트율: {cache_stats['hit_rate']:.1f}%, 메모리 사용: {cache_stats['memory_usage_mb']:.1f}MB")

        return results

    def compare_strategies(self, results: Dict[str, Any]) -> pd.DataFrame:
        """전략별 성과 비교"""
        comparison_data = []

        for strategy_name, result in results.items():
            if result.get('return_pct') is None:
                continue

            comparison_data.append({
                '전략': strategy_name,
                '총 수익률': f"{result['return_pct']:+.2f}%",
                '거래 횟수': result.get('trades', 0),
                '승률': f"{result.get('win_rate', 0):.1f}%",
                '최대 낙폭': f"{result.get('max_drawdown', 0):.2f}%",
                '샤프 비율': f"{result.get('sharpe_ratio', 0):.2f}",
                '최종 자본': f"{result.get('final_capital', 0):,.0f}원"
            })

        return pd.DataFrame(comparison_data)

    def _calculate_max_drawdown(self, prices: pd.Series) -> float:
        """최대 낙폭 계산"""
        try:
            cumulative = (1 + prices.pct_change()).cumprod()
            rolling_max = cumulative.expanding().max()
            drawdown = (cumulative - rolling_max) / rolling_max * 100
            return abs(drawdown.min())
        except:
            return 0.0

    def _calculate_max_drawdown_from_trades(self, trades: List[Dict]) -> float:
        """거래 내역으로부터 최대 낙폭 계산"""
        try:
            if not trades:
                return 0.0

            returns = [t.get('profit_pct', 0) for t in trades if 'profit_pct' in t]
            if not returns:
                return 0.0

            cumulative = 1.0
            max_cumulative = 1.0
            max_drawdown = 0.0

            for ret in returns:
                cumulative *= (1 + ret / 100)
                max_cumulative = max(max_cumulative, cumulative)
                drawdown = (max_cumulative - cumulative) / max_cumulative * 100
                max_drawdown = max(max_drawdown, drawdown)

            return max_drawdown
        except:
            return 0.0

    def _calculate_sharpe_ratio(self, returns: List[float]) -> float:
        """샤프 비율 계산"""
        try:
            if not returns:
                return 0.0

            mean_return = np.mean(returns)
            std_return = np.std(returns)

            if std_return == 0:
                return 0.0

            # 무위험 수익률 2% 가정
            risk_free_rate = 2.0
            return (mean_return - risk_free_rate) / std_return
        except:
            return 0.0

    def _calculate_monthly_returns(self, data: pd.DataFrame, returns: List[float]) -> Dict[str, float]:
        """월별 수익률 계산"""
        try:
            monthly_returns = {}
            if not data.empty:
                start_month = self._safe_date_format(data.index[0])
                end_month = self._safe_date_format(data.index[-1])

                if len(returns) > 0:
                    monthly_returns[start_month] = returns[0] if start_month == end_month else returns[0] / 2
                    if start_month != end_month and len(returns) > 1:
                        monthly_returns[end_month] = returns[-1] / 2

            return monthly_returns
        except:
            return {}

    def _calculate_monthly_returns_from_trades(self, data: pd.DataFrame, trades: List[Dict]) -> Dict[str, float]:
        """거래 내역으로부터 월별 수익률 계산"""
        try:
            monthly_returns = {}

            for trade in trades:
                if 'exit_date' in trade and 'profit_pct' in trade:
                    month_key = self._safe_date_format(trade['exit_date'])
                    if month_key not in monthly_returns:
                        monthly_returns[month_key] = 0.0
                    monthly_returns[month_key] += trade['profit_pct']

            return monthly_returns
        except:
            return {}

    def _get_error_result(self, error_message: str) -> Dict[str, Any]:
        """오류 결과 반환"""
        print(f"백테스팅 오류: {error_message}")  # 디버깅용 출력
        return {
            'strategy': '오류',
            'return_pct': None,  # None으로 변경하여 오류 구분
            'final_capital': self.initial_capital,
            'trades': 0,
            'trade_details': [],
            'win_rate': 0.0,
            'error': error_message,
            'max_drawdown': 0.0,
            'sharpe_ratio': 0.0,
            'monthly_returns': {}
        }

# 기존 코드와의 호환성을 위한 클래스 별칭
class ProperBacktester(BacktestEngine):
    """기존 ProperBacktester 클래스와의 호환성"""

    def run_buy_hold_strategy(self, data: pd.DataFrame, days: int) -> Dict[str, Any]:
        """Buy & Hold 전략 실행 (호환성 메서드)"""
        return self._run_buy_hold(data, days)

    def run_rsi_strategy(self, data: pd.DataFrame, days: int) -> Dict[str, Any]:
        """RSI 전략 실행 (호환성 메서드)"""
        return self._run_rsi_strategy(data, days)

    def run_macd_strategy(self, data: pd.DataFrame, days: int) -> Dict[str, Any]:
        """MACD 전략 실행 (호환성 메서드)"""
        return self._run_macd_strategy(data, days)

    def run_bollinger_strategy(self, data: pd.DataFrame, days: int) -> Dict[str, Any]:
        """볼린저 밴드 전략 실행 (호환성 메서드)"""
        return self._run_bollinger_strategy(data, days)

    def run_volatility_breakout_strategy(self, data: pd.DataFrame, days: int, k: float = 0.5) -> Dict[str, Any]:
        """변동성 돌파 전략 실행 (호환성 메서드)"""
        return self._run_volatility_breakout_strategy(data, days, {'k': k})