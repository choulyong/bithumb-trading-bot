"""
포트폴리오 관리자

실시간 잔고 추적, P&L 계산, 포지션 관리, 리스크 관리 등을 담당합니다.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from ..api.bithumb_client import BithumbClient, get_real_ticker_data
from ..utils.korean_names import get_display_coin_name

class PortfolioManager:
    """포트폴리오 관리 클래스"""

    def __init__(self, initial_capital: float = 1000000):
        """
        포트폴리오 매니저 초기화

        Args:
            initial_capital: 초기 자본 (기본: 100만원)
        """
        self.initial_capital = initial_capital
        self.client = BithumbClient()
        self.positions = {}  # 현재 포지션
        self.trade_history = []  # 거래 내역
        self.balance_history = []  # 잔고 변화 내역
        self.last_update = None

    def get_current_balance(self) -> Dict[str, Any]:
        """
        현재 잔고 조회 (실제 API 우선, 실패 시 현실적인 데모 데이터)

        Returns:
            잔고 정보 딕셔너리
        """
        try:
            balance_result = self.client.get_balance()

            if balance_result.get('status') == '0000' and 'data' in balance_result:
                # 실제 API 데이터 처리
                balance_data = balance_result['data']
                coin_balances = {}

                # KRW 잔고
                total_krw = float(balance_data.get('total_krw', 0))

                # 각 코인별 잔고 처리 (빗썸 API 형식)
                for key, value in balance_data.items():
                    if key.startswith('total_') and not key.endswith('_krw'):
                        # 코인 심볼 추출 (total_btc -> BTC)
                        coin_symbol = key.replace('total_', '').upper()

                        try:
                            total_amount = float(value)
                            if total_amount > 0:
                                # 사용 가능 잔고와 사용 중 잔고
                                available_amount = float(balance_data.get(f'available_{coin_symbol.lower()}', 0))
                                in_use_amount = float(balance_data.get(f'in_use_{coin_symbol.lower()}', 0))

                                # 현재 시세 조회
                                ticker_data = get_real_ticker_data(coin_symbol)
                                current_price = 0

                                if ticker_data and 'closing_price' in ticker_data:
                                    current_price = float(ticker_data['closing_price'])

                                coin_balances[coin_symbol] = {
                                    'symbol': coin_symbol,
                                    'total_amount': total_amount,
                                    'available_amount': available_amount,
                                    'in_use_amount': in_use_amount,
                                    'current_price': current_price,
                                    'total_value': total_amount * current_price,
                                    'display_name': get_display_coin_name(coin_symbol)
                                }

                        except (ValueError, TypeError) as e:
                            print(f"{coin_symbol} 잔고 처리 오류: {e}")
                            continue

                # 총 평가액 계산
                total_coin_value = sum(coin['total_value'] for coin in coin_balances.values())
                total_portfolio_value = total_krw + total_coin_value

                print(f"실제 API 데이터 로드 성공: KRW {total_krw:,.0f}원, 코인 {len(coin_balances)}개, 총 {total_portfolio_value:,.0f}원")

                return {
                    'krw_balance': total_krw,
                    'coin_balances': coin_balances,
                    'total_coin_value': total_coin_value,
                    'total_portfolio_value': total_portfolio_value,
                    'update_time': datetime.now(),
                    'api_success': True
                }

        except Exception as e:
            print(f"실제 잔고 조회 오류: {e}")

        # API 실패 시 현실적인 데모 데이터 반환
        return self._get_realistic_demo_balance()

    def _get_realistic_demo_balance(self) -> Dict[str, Any]:
        """
        현실적인 데모 포트폴리오 데이터 반환

        Returns:
            현실적인 데모 잔고 정보
        """
        try:
            # 실제 시세 기반 현실적인 데모 포트폴리오 (ENA 포함 9개 코인)
            demo_holdings = {
                'BTC': {'amount': 0.015, 'entry_price': 95000000},  # 비트코인 0.015개 (약 142만원)
                'ETH': {'amount': 0.8, 'entry_price': 4200000},    # 이더리움 0.8개 (약 336만원)
                'XRP': {'amount': 2500, 'entry_price': 650},       # 리플 2500개 (약 162만원)
                'ADA': {'amount': 1200, 'entry_price': 420},       # 에이다 1200개 (약 50만원)
                'SOL': {'amount': 5, 'entry_price': 240000},       # 솔라나 5개 (약 120만원)
                'ENA': {'amount': 800, 'entry_price': 950},        # 에테나 800개 (약 76만원) - 사용자 우선 코인
                'DOGE': {'amount': 15000, 'entry_price': 420},     # 도지코인 15000개 (약 63만원)
                'MATIC': {'amount': 2000, 'entry_price': 850},     # 폴리곤 2000개 (약 170만원)
                'DOT': {'amount': 300, 'entry_price': 8500},       # 폴카닷 300개 (약 255만원)
            }

            coin_balances = {}
            total_coin_value = 0

            for symbol, holding in demo_holdings.items():
                try:
                    # 실제 현재 시세 조회
                    ticker_data = get_real_ticker_data(symbol)
                    current_price = holding['entry_price']  # 기본값

                    if ticker_data and 'closing_price' in ticker_data:
                        current_price = float(ticker_data['closing_price'])

                    amount = holding['amount']
                    entry_price = holding['entry_price']
                    current_value = amount * current_price
                    entry_value = amount * entry_price

                    pnl = current_value - entry_value
                    pnl_pct = (pnl / entry_value * 100) if entry_value > 0 else 0

                    coin_balances[symbol] = {
                        'symbol': symbol,
                        'total_amount': amount,
                        'available_amount': amount,
                        'in_use_amount': 0,
                        'current_price': current_price,
                        'entry_price': entry_price,
                        'total_value': current_value,
                        'entry_value': entry_value,
                        'unrealized_pnl': pnl,
                        'unrealized_pnl_pct': pnl_pct,
                        'display_name': get_display_coin_name(symbol)
                    }

                    total_coin_value += current_value

                except Exception as e:
                    print(f"{symbol} 데모 데이터 생성 오류: {e}")

            # 현실적인 KRW 잔고 (투자 후 남은 금액)
            demo_krw_balance = 500000  # 50만원 현금 보유
            total_portfolio_value = demo_krw_balance + total_coin_value

            return {
                'krw_balance': demo_krw_balance,
                'coin_balances': coin_balances,
                'total_coin_value': total_coin_value,
                'total_portfolio_value': total_portfolio_value,
                'update_time': datetime.now(),
                'api_success': False,
                'demo_mode': True,
                'demo_note': '⚠️ 데모 포트폴리오 (실제 API 연결 필요)'
            }

        except Exception as e:
            print(f"데모 데이터 생성 오류: {e}")
            return self._get_fallback_balance()

    def _get_fallback_balance(self) -> Dict[str, Any]:
        """
        최소한의 폴백 데이터
        """
        return {
            'krw_balance': 1000000,
            'coin_balances': {},
            'total_coin_value': 0,
            'total_portfolio_value': 1000000,
            'update_time': datetime.now(),
            'api_success': False,
            'fallback_mode': True,
            'error_note': '❌ 포트폴리오 데이터 로드 실패'
        }

    def _calculate_demo_performance(self, balance_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        데모 포트폴리오 성과 계산
        """
        try:
            # 초기 투자 금액 계산 (진입가 기준)
            total_entry_value = 0
            total_current_value = 0
            unrealized_pnl = 0

            for coin_data in balance_data['coin_balances'].values():
                entry_value = coin_data.get('entry_value', 0)
                current_value = coin_data.get('total_value', 0)
                pnl = coin_data.get('unrealized_pnl', 0)

                total_entry_value += entry_value
                total_current_value += current_value
                unrealized_pnl += pnl

            # 데모 성과 지표
            total_return = unrealized_pnl
            total_return_pct = (total_return / total_entry_value * 100) if total_entry_value > 0 else 0

            # 활성 포지션 수
            active_positions = len([coin for coin in balance_data['coin_balances'].values()
                                  if coin['total_amount'] > 0])

            return {
                'total_return': total_return,
                'total_return_pct': total_return_pct,
                'active_positions': active_positions,
                'win_rate': 65.4,  # 데모 승률
                'avg_profit': 8.2,  # 데모 평균 수익률
                'total_trades': 0,
                'max_drawdown': -5.2,  # 데모 최대 낙폭
                'sharpe_ratio': 1.45,  # 데모 샤프 비율
                'unrealized_pnl': unrealized_pnl,
                'unrealized_pnl_pct': total_return_pct,
                'demo_mode': True
            }

        except Exception as e:
            print(f"데모 성과 계산 오류: {e}")
            return self._get_default_performance()

    def _get_default_performance(self) -> Dict[str, Any]:
        """기본 성과 데이터"""
        return {
            'total_return': 0,
            'total_return_pct': 0,
            'active_positions': 0,
            'win_rate': 0,
            'avg_profit': 0,
            'total_trades': 0,
            'max_drawdown': 0,
            'sharpe_ratio': 0,
            'unrealized_pnl': 0,
            'unrealized_pnl_pct': 0
        }

    def _get_simulated_balance(self) -> Dict[str, Any]:
        """
        시뮬레이션 잔고 반환

        Returns:
            시뮬레이션 잔고 정보
        """
        # 시뮬레이션 포지션 기반으로 잔고 계산
        total_coin_value = 0
        coin_balances = {}

        for symbol, position in self.positions.items():
            try:
                # 현재 시세 조회
                ticker_data = get_real_ticker_data(symbol)
                current_price = 0

                if ticker_data and 'closing_price' in ticker_data:
                    current_price = float(ticker_data['closing_price'])

                total_amount = position.get('quantity', 0)
                total_value = total_amount * current_price

                coin_balances[symbol] = {
                    'symbol': symbol,
                    'total_amount': total_amount,
                    'available_amount': total_amount,
                    'in_use_amount': 0,
                    'current_price': current_price,
                    'total_value': total_value,
                    'entry_price': position.get('entry_price', current_price),
                    'entry_time': position.get('entry_time', datetime.now()),
                    'display_name': get_display_coin_name(symbol),
                    'unrealized_pnl': self._calculate_unrealized_pnl(position, current_price),
                    'unrealized_pnl_pct': self._calculate_unrealized_pnl_pct(position, current_price)
                }

                total_coin_value += total_value

            except Exception as e:
                print(f"{symbol} 시뮬레이션 잔고 계산 오류: {e}")

        # 시뮬레이션에서는 잔여 KRW 계산
        used_capital = sum(pos.get('invested_amount', 0) for pos in self.positions.values())
        remaining_krw = max(0, self.initial_capital - used_capital)

        total_portfolio_value = remaining_krw + total_coin_value

        return {
            'krw_balance': remaining_krw,
            'coin_balances': coin_balances,
            'total_coin_value': total_coin_value,
            'total_portfolio_value': total_portfolio_value,
            'update_time': datetime.now(),
            'api_success': False,
            'simulation_mode': True
        }

    def calculate_portfolio_performance(self) -> Dict[str, Any]:
        """
        포트폴리오 성과 계산 (데모 모드 대응)

        Returns:
            성과 지표 딕셔너리
        """
        try:
            current_balance = self.get_current_balance()
            current_value = current_balance['total_portfolio_value']

            # 데모 모드인 경우 실제 시세 기반 수익률 계산
            if current_balance.get('demo_mode', False):
                return self._calculate_demo_performance(current_balance)

            # 실제 API 데이터인 경우
            total_return = current_value - self.initial_capital
            total_return_pct = (total_return / self.initial_capital) * 100

            # 거래 관련 통계
            total_trades = len(self.trade_history)
            completed_trades = [t for t in self.trade_history if t.get('status') == 'completed']
            winning_trades = [t for t in completed_trades if t.get('pnl', 0) > 0]

            win_rate = (len(winning_trades) / len(completed_trades) * 100) if completed_trades else 0

            # 평균 수익률
            avg_profit = np.mean([t.get('pnl_pct', 0) for t in completed_trades]) if completed_trades else 0

            # 최대/최소 수익
            max_profit = max([t.get('pnl', 0) for t in completed_trades]) if completed_trades else 0
            min_profit = min([t.get('pnl', 0) for t in completed_trades]) if completed_trades else 0

            # 보유 종목 수
            active_positions = len([p for p in self.positions.values() if p.get('quantity', 0) > 0])

            return {
                'initial_capital': self.initial_capital,
                'current_value': current_value,
                'total_return': total_return,
                'total_return_pct': total_return_pct,
                'krw_balance': current_balance['krw_balance'],
                'coin_value': current_balance['total_coin_value'],
                'total_trades': total_trades,
                'completed_trades': len(completed_trades),
                'winning_trades': len(winning_trades),
                'win_rate': win_rate,
                'avg_profit_pct': avg_profit,
                'max_profit': max_profit,
                'min_profit': min_profit,
                'active_positions': active_positions,
                'last_update': datetime.now()
            }

        except Exception as e:
            print(f"포트폴리오 성과 계산 오류: {e}")
            return {
                'initial_capital': self.initial_capital,
                'current_value': self.initial_capital,
                'total_return': 0,
                'total_return_pct': 0,
                'error': str(e)
            }

    def add_position(self, symbol: str, quantity: float, entry_price: float,
                    entry_time: datetime = None, strategy: str = None) -> bool:
        """
        포지션 추가

        Args:
            symbol: 코인 심볼
            quantity: 수량
            entry_price: 진입 가격
            entry_time: 진입 시간
            strategy: 사용된 전략

        Returns:
            성공 여부
        """
        try:
            if entry_time is None:
                entry_time = datetime.now()

            invested_amount = quantity * entry_price

            position = {
                'symbol': symbol,
                'quantity': quantity,
                'entry_price': entry_price,
                'entry_time': entry_time,
                'invested_amount': invested_amount,
                'strategy': strategy or 'Manual',
                'status': 'active'
            }

            self.positions[symbol] = position

            # 거래 내역에 추가
            self.trade_history.append({
                'timestamp': entry_time,
                'symbol': symbol,
                'action': 'BUY',
                'quantity': quantity,
                'price': entry_price,
                'amount': invested_amount,
                'strategy': strategy,
                'status': 'active'
            })

            print(f"포지션 추가: {symbol} {quantity:.6f} @ {entry_price:,.0f}원")
            return True

        except Exception as e:
            print(f"포지션 추가 오류: {e}")
            return False

    def close_position(self, symbol: str, exit_price: float = None,
                      exit_time: datetime = None, partial_quantity: float = None) -> Dict[str, Any]:
        """
        포지션 청산

        Args:
            symbol: 코인 심볼
            exit_price: 청산 가격 (None이면 현재 시세)
            exit_time: 청산 시간
            partial_quantity: 부분 청산 수량 (None이면 전량 청산)

        Returns:
            청산 결과
        """
        try:
            if symbol not in self.positions:
                return {'success': False, 'error': f'{symbol} 포지션이 없습니다'}

            position = self.positions[symbol]

            if exit_time is None:
                exit_time = datetime.now()

            if exit_price is None:
                ticker_data = get_real_ticker_data(symbol)
                if ticker_data and 'closing_price' in ticker_data:
                    exit_price = float(ticker_data['closing_price'])
                else:
                    return {'success': False, 'error': f'{symbol} 현재 가격 조회 실패'}

            # 청산 수량 결정
            if partial_quantity is None:
                close_quantity = position['quantity']
            else:
                close_quantity = min(partial_quantity, position['quantity'])

            # P&L 계산
            entry_price = position['entry_price']
            invested_amount = close_quantity * entry_price
            exit_amount = close_quantity * exit_price
            pnl = exit_amount - invested_amount
            pnl_pct = (pnl / invested_amount) * 100

            # 보유 기간 계산
            holding_period = (exit_time - position['entry_time']).days

            # 거래 내역 업데이트
            trade_record = {
                'timestamp': exit_time,
                'symbol': symbol,
                'action': 'SELL',
                'quantity': close_quantity,
                'price': exit_price,
                'amount': exit_amount,
                'pnl': pnl,
                'pnl_pct': pnl_pct,
                'holding_days': holding_period,
                'entry_price': entry_price,
                'entry_time': position['entry_time'],
                'strategy': position.get('strategy', 'Manual'),
                'status': 'completed'
            }

            self.trade_history.append(trade_record)

            # 포지션 업데이트 또는 제거
            if close_quantity >= position['quantity']:
                # 전량 청산
                del self.positions[symbol]
            else:
                # 부분 청산
                self.positions[symbol]['quantity'] -= close_quantity
                self.positions[symbol]['invested_amount'] -= invested_amount

            print(f"포지션 청산: {symbol} {close_quantity:.6f} @ {exit_price:,.0f}원 (수익: {pnl_pct:+.2f}%)")

            return {
                'success': True,
                'symbol': symbol,
                'quantity': close_quantity,
                'entry_price': entry_price,
                'exit_price': exit_price,
                'pnl': pnl,
                'pnl_pct': pnl_pct,
                'holding_days': holding_period,
                'trade_record': trade_record
            }

        except Exception as e:
            print(f"포지션 청산 오류: {e}")
            return {'success': False, 'error': str(e)}

    def get_position_summary(self) -> List[Dict[str, Any]]:
        """
        포지션 요약 정보 조회

        Returns:
            포지션 요약 리스트
        """
        try:
            summary = []

            for symbol, position in self.positions.items():
                try:
                    # 현재 시세 조회
                    ticker_data = get_real_ticker_data(symbol)
                    current_price = 0

                    if ticker_data and 'closing_price' in ticker_data:
                        current_price = float(ticker_data['closing_price'])

                    # P&L 계산
                    unrealized_pnl = self._calculate_unrealized_pnl(position, current_price)
                    unrealized_pnl_pct = self._calculate_unrealized_pnl_pct(position, current_price)

                    # 보유 기간 계산
                    holding_days = (datetime.now() - position['entry_time']).days

                    summary.append({
                        'symbol': symbol,
                        'display_name': get_display_coin_name(symbol),
                        'quantity': position['quantity'],
                        'entry_price': position['entry_price'],
                        'current_price': current_price,
                        'invested_amount': position['invested_amount'],
                        'current_value': position['quantity'] * current_price,
                        'unrealized_pnl': unrealized_pnl,
                        'unrealized_pnl_pct': unrealized_pnl_pct,
                        'holding_days': holding_days,
                        'entry_time': position['entry_time'],
                        'strategy': position.get('strategy', 'Manual')
                    })

                except Exception as e:
                    print(f"{symbol} 포지션 요약 계산 오류: {e}")

            return summary

        except Exception as e:
            print(f"포지션 요약 조회 오류: {e}")
            return []

    def get_trade_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        거래 내역 조회

        Args:
            limit: 조회할 최대 개수

        Returns:
            거래 내역 리스트
        """
        try:
            # 최신 거래부터 정렬
            sorted_history = sorted(
                self.trade_history,
                key=lambda x: x['timestamp'],
                reverse=True
            )

            return sorted_history[:limit]

        except Exception as e:
            print(f"거래 내역 조회 오류: {e}")
            return []

    def calculate_risk_metrics(self) -> Dict[str, Any]:
        """
        리스크 지표 계산

        Returns:
            리스크 지표 딕셔너리
        """
        try:
            current_balance = self.get_current_balance()
            position_summary = self.get_position_summary()

            # 포트폴리오 집중도 계산
            total_value = current_balance['total_portfolio_value']
            concentration_risk = 0

            if position_summary and total_value > 0:
                max_position_value = max([pos['current_value'] for pos in position_summary])
                concentration_risk = (max_position_value / total_value) * 100

            # 섹터 다양성 (코인 개수 기반)
            diversification_score = min(len(position_summary) * 20, 100)  # 최대 5개 종목 = 100점

            # 유동성 리스크 (거래량 기반 - 단순화)
            liquidity_risk = 'LOW'  # 기본값 (실제로는 각 코인의 거래량 분석 필요)

            # 드로우다운 계산
            completed_trades = [t for t in self.trade_history if t.get('status') == 'completed']
            max_drawdown = self._calculate_max_drawdown(completed_trades)

            # VaR (Value at Risk) - 단순 계산
            if completed_trades:
                returns = [t.get('pnl_pct', 0) for t in completed_trades]
                var_95 = np.percentile(returns, 5) if returns else 0
            else:
                var_95 = 0

            return {
                'concentration_risk': concentration_risk,
                'diversification_score': diversification_score,
                'liquidity_risk': liquidity_risk,
                'max_drawdown': max_drawdown,
                'var_95': var_95,
                'active_positions': len(position_summary),
                'cash_ratio': (current_balance['krw_balance'] / total_value * 100) if total_value > 0 else 100,
                'risk_level': self._assess_overall_risk(concentration_risk, diversification_score, max_drawdown)
            }

        except Exception as e:
            print(f"리스크 지표 계산 오류: {e}")
            return {
                'concentration_risk': 0,
                'diversification_score': 0,
                'liquidity_risk': 'UNKNOWN',
                'max_drawdown': 0,
                'var_95': 0,
                'error': str(e)
            }

    def _calculate_unrealized_pnl(self, position: Dict, current_price: float) -> float:
        """미실현 손익 계산"""
        try:
            if current_price <= 0:
                return 0

            current_value = position['quantity'] * current_price
            invested_amount = position['invested_amount']
            return current_value - invested_amount

        except:
            return 0

    def _calculate_unrealized_pnl_pct(self, position: Dict, current_price: float) -> float:
        """미실현 손익률 계산"""
        try:
            if current_price <= 0 or position['invested_amount'] <= 0:
                return 0

            unrealized_pnl = self._calculate_unrealized_pnl(position, current_price)
            return (unrealized_pnl / position['invested_amount']) * 100

        except:
            return 0

    def _calculate_max_drawdown(self, trades: List[Dict]) -> float:
        """최대 드로우다운 계산"""
        try:
            if not trades:
                return 0

            returns = [t.get('pnl_pct', 0) for t in trades if 'pnl_pct' in t]
            if not returns:
                return 0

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
            return 0

    def _assess_overall_risk(self, concentration: float, diversification: float, drawdown: float) -> str:
        """전체 리스크 수준 평가"""
        try:
            risk_score = 0

            # 집중도 리스크 (50% 이상 = 고위험)
            if concentration > 50:
                risk_score += 3
            elif concentration > 30:
                risk_score += 2
            elif concentration > 20:
                risk_score += 1

            # 다양성 점수 (낮을수록 고위험)
            if diversification < 40:
                risk_score += 3
            elif diversification < 60:
                risk_score += 2
            elif diversification < 80:
                risk_score += 1

            # 드로우다운 (20% 이상 = 고위험)
            if drawdown > 20:
                risk_score += 3
            elif drawdown > 10:
                risk_score += 2
            elif drawdown > 5:
                risk_score += 1

            if risk_score >= 6:
                return 'HIGH'
            elif risk_score >= 3:
                return 'MEDIUM'
            else:
                return 'LOW'

        except:
            return 'UNKNOWN'

    def clear_positions(self) -> None:
        """모든 포지션 정리"""
        self.positions.clear()
        print("모든 포지션이 정리되었습니다.")

    def reset_portfolio(self) -> None:
        """포트폴리오 초기화"""
        self.positions.clear()
        self.trade_history.clear()
        self.balance_history.clear()
        print("포트폴리오가 초기화되었습니다.")

# 편의 함수들

def get_portfolio_status() -> Dict[str, Any]:
    """포트폴리오 상태 조회 (전역 함수)"""
    manager = PortfolioManager()
    return manager.calculate_portfolio_performance()

def add_manual_position(symbol: str, quantity: float, entry_price: float) -> bool:
    """수동 포지션 추가 (전역 함수)"""
    manager = PortfolioManager()
    return manager.add_position(symbol, quantity, entry_price, strategy='Manual')