"""
실전투자 엔진

백테스트에서 검증된 전략을 실제 거래에 적용하는 실전투자 시스템
- 실시간 시장 모니터링
- 자동 주문 실행
- 리스크 관리
- 포트폴리오 자동 리밸런싱
"""

import asyncio
import logging
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum

import pandas as pd
import numpy as np

from ..api.bithumb_client import BithumbClient, get_real_ticker_data, get_historical_data
from ..strategies.trading_strategies import TradingStrategies
from ..indicators.technical_analysis import add_all_indicators
from ..utils.logger import get_logger

class TradingMode(Enum):
    """거래 모드"""
    SIMULATION = "simulation"  # 시뮬레이션
    LIVE = "live"              # 실전거래

class OrderStatus(Enum):
    """주문 상태"""
    PENDING = "pending"        # 대기중
    FILLED = "filled"          # 체결완료
    CANCELLED = "cancelled"    # 취소됨
    FAILED = "failed"          # 실패

@dataclass
class Position:
    """포지션 정보"""
    symbol: str
    quantity: float
    avg_price: float
    entry_time: datetime
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    strategy: str = ""

@dataclass
class Order:
    """주문 정보"""
    symbol: str
    side: str  # buy, sell
    quantity: float
    price: Optional[float]
    order_type: str  # market, limit
    status: OrderStatus
    created_at: datetime
    filled_at: Optional[datetime] = None
    order_id: Optional[str] = None

class LiveTradingEngine:
    """실전투자 엔진"""

    def __init__(self,
                 initial_capital: float = 1000000,
                 mode: TradingMode = TradingMode.SIMULATION,
                 max_positions: int = 10,
                 position_size_pct: float = 10.0):
        """
        실전투자 엔진 초기화

        Args:
            initial_capital: 초기 자본금
            mode: 거래 모드 (시뮬레이션/실전)
            max_positions: 최대 보유 종목 수
            position_size_pct: 종목당 투자 비중 (%)
        """
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.mode = mode
        self.max_positions = max_positions
        self.position_size_pct = position_size_pct

        # 핵심 컴포넌트
        self.client = BithumbClient()
        self.strategies = TradingStrategies()
        self.logger = get_logger(__name__)

        # 거래 상태
        self.is_running = False
        self.positions: Dict[str, Position] = {}
        self.orders: List[Order] = []
        self.trades_history: List[Dict] = []

        # 설정
        self.update_interval = 30  # 30초 간격으로 업데이트
        self.supported_symbols = ['BTC', 'ETH', 'XRP', 'ADA', 'DOT', 'LINK', 'LTC', 'BCH', 'EOS', 'TRX']

        # 리스크 관리
        self.max_daily_loss_pct = 5.0  # 일일 최대 손실 제한 (%)
        self.max_position_loss_pct = 10.0  # 개별 포지션 최대 손실 제한 (%)
        self.min_trade_amount = 10000  # 최소 거래 금액 (원)

        # 통계
        self.daily_pnl = 0.0
        self.total_trades = 0
        self.winning_trades = 0
        self.start_time = datetime.now()

        # 콜백 함수들
        self.on_order_filled: Optional[Callable] = None
        self.on_position_opened: Optional[Callable] = None
        self.on_position_closed: Optional[Callable] = None
        self.on_error: Optional[Callable] = None

    def start(self):
        """거래 시작"""
        if self.is_running:
            self.logger.warning("거래가 이미 실행 중입니다")
            return

        self.is_running = True
        self.start_time = datetime.now()
        self.logger.info(f"실전투자 엔진 시작 - 모드: {self.mode.value}")

        # 백그라운드에서 거래 루프 실행
        self.trading_thread = threading.Thread(target=self._trading_loop, daemon=True)
        self.trading_thread.start()

    def stop(self):
        """거래 중지"""
        if not self.is_running:
            return

        self.is_running = False
        self.logger.info("실전투자 엔진 중지 요청")

        # 모든 포지션 청산 (선택사항)
        # self._close_all_positions()

    def _trading_loop(self):
        """메인 거래 루프"""
        while self.is_running:
            try:
                start_loop_time = time.time()

                # 1. 시장 데이터 업데이트
                self._update_market_data()

                # 2. 포지션 관리
                self._manage_positions()

                # 3. 새로운 거래 기회 탐색
                self._scan_opportunities()

                # 4. 리스크 체크
                self._risk_check()

                # 5. 통계 업데이트
                self._update_statistics()

                # 루프 실행 시간 계산 및 대기
                loop_time = time.time() - start_loop_time
                sleep_time = max(0, self.update_interval - loop_time)
                time.sleep(sleep_time)

            except Exception as e:
                self.logger.error(f"거래 루프 오류: {e}")
                if self.on_error:
                    self.on_error(e)
                time.sleep(10)  # 오류 시 10초 대기

    def _update_market_data(self):
        """시장 데이터 업데이트"""
        self.market_data = {}

        for symbol in self.supported_symbols:
            try:
                # 실시간 가격 정보
                ticker = get_real_ticker_data(symbol)
                if ticker:
                    # 최근 100개 캔들 데이터 (기술적 분석용)
                    historical = get_historical_data(symbol, "1h", 100)
                    if historical is not None and not historical.empty:
                        # 기술적 지표 추가
                        data_with_indicators = add_all_indicators(historical)

                        self.market_data[symbol] = {
                            'ticker': ticker,
                            'historical': data_with_indicators,
                            'current_price': ticker['closing_price'],
                            'last_update': datetime.now()
                        }

            except Exception as e:
                self.logger.error(f"{symbol} 시장 데이터 업데이트 오류: {e}")

    def _manage_positions(self):
        """포지션 관리"""
        positions_to_close = []

        for symbol, position in self.positions.items():
            try:
                if symbol not in self.market_data:
                    continue

                current_price = self.market_data[symbol]['current_price']

                # 손익 계산
                pnl_pct = ((current_price - position.avg_price) / position.avg_price) * 100

                # 손절 체크
                if position.stop_loss and current_price <= position.stop_loss:
                    self.logger.info(f"{symbol} 손절 실행 - 현재가: {current_price}, 손절가: {position.stop_loss}")
                    positions_to_close.append((symbol, "stop_loss"))

                # 익절 체크
                elif position.take_profit and current_price >= position.take_profit:
                    self.logger.info(f"{symbol} 익절 실행 - 현재가: {current_price}, 익절가: {position.take_profit}")
                    positions_to_close.append((symbol, "take_profit"))

                # 최대 손실 제한 체크
                elif pnl_pct <= -self.max_position_loss_pct:
                    self.logger.warning(f"{symbol} 최대 손실 제한 도달 - 손실률: {pnl_pct:.2f}%")
                    positions_to_close.append((symbol, "max_loss"))

                # 전략 기반 청산 신호 체크
                else:
                    exit_signal = self._check_exit_signal(symbol, position)
                    if exit_signal:
                        self.logger.info(f"{symbol} 전략 청산 신호: {exit_signal}")
                        positions_to_close.append((symbol, "strategy"))

            except Exception as e:
                self.logger.error(f"{symbol} 포지션 관리 오류: {e}")

        # 포지션 청산 실행
        for symbol, reason in positions_to_close:
            self._close_position(symbol, reason)

    def _scan_opportunities(self):
        """새로운 거래 기회 탐색"""
        if len(self.positions) >= self.max_positions:
            return

        for symbol in self.supported_symbols:
            try:
                if symbol in self.positions:  # 이미 보유 중인 종목은 스킵
                    continue

                if symbol not in self.market_data:
                    continue

                # 전략 신호 분석
                signal_info = self._analyze_entry_signal(symbol)

                if signal_info and signal_info['signal'] > 0:
                    confidence = signal_info.get('confidence', 0)

                    # 최소 신뢰도 체크
                    if confidence >= 60:  # 60% 이상 신뢰도
                        self._open_position(symbol, signal_info)

            except Exception as e:
                self.logger.error(f"{symbol} 기회 탐색 오류: {e}")

    def _analyze_entry_signal(self, symbol: str) -> Optional[Dict]:
        """진입 신호 분석"""
        try:
            if symbol not in self.market_data:
                return None

            historical_data = self.market_data[symbol]['historical']

            # 여러 전략의 신호를 종합
            all_signals = self.strategies.get_all_strategy_signals(historical_data)

            # 매수 신호 개수 계산
            buy_signals = sum(1 for signal in all_signals.values() if signal.get('signal', 0) > 0)
            total_signals = len([s for s in all_signals.values() if s.get('signal', 0) != 0])

            if total_signals > 0:
                confidence = (buy_signals / len(all_signals)) * 100

                if buy_signals >= 2:  # 최소 2개 이상의 매수 신호
                    return {
                        'signal': 1,
                        'confidence': confidence,
                        'strategies': all_signals,
                        'reason': f'{buy_signals}개 전략 매수 신호'
                    }

            return None

        except Exception as e:
            self.logger.error(f"{symbol} 진입 신호 분석 오류: {e}")
            return None

    def _check_exit_signal(self, symbol: str, position: Position) -> Optional[str]:
        """청산 신호 체크"""
        try:
            if symbol not in self.market_data:
                return None

            historical_data = self.market_data[symbol]['historical']

            # 보유 전략의 청산 신호만 체크
            if position.strategy:
                strategy_signal = self.strategies.get_strategy_signal(historical_data, position.strategy)
                if strategy_signal and strategy_signal.get('signal', 0) < 0:
                    return f"{position.strategy} 매도 신호"

            # 복합 전략 청산 신호
            all_signals = self.strategies.get_all_strategy_signals(historical_data)
            sell_signals = sum(1 for signal in all_signals.values() if signal.get('signal', 0) < 0)

            if sell_signals >= 3:  # 3개 이상 매도 신호
                return f"{sell_signals}개 전략 매도 신호"

            return None

        except Exception as e:
            self.logger.error(f"{symbol} 청산 신호 체크 오류: {e}")
            return None

    def _open_position(self, symbol: str, signal_info: Dict):
        """포지션 열기"""
        try:
            current_price = self.market_data[symbol]['current_price']

            # 투자 금액 계산
            position_value = self.current_capital * (self.position_size_pct / 100)
            position_value = max(position_value, self.min_trade_amount)

            if position_value > self.current_capital * 0.5:  # 자본의 50% 초과 방지
                position_value = self.current_capital * 0.5

            quantity = position_value / current_price

            # 주문 생성
            order = Order(
                symbol=symbol,
                side="buy",
                quantity=quantity,
                price=current_price if self.mode == TradingMode.SIMULATION else None,
                order_type="market",
                status=OrderStatus.PENDING,
                created_at=datetime.now()
            )

            # 주문 실행
            if self._execute_order(order):
                # 포지션 생성
                stop_loss_price = current_price * 0.95  # 5% 손절
                take_profit_price = current_price * 1.15  # 15% 익절

                position = Position(
                    symbol=symbol,
                    quantity=quantity,
                    avg_price=current_price,
                    entry_time=datetime.now(),
                    stop_loss=stop_loss_price,
                    take_profit=take_profit_price,
                    strategy=signal_info.get('reason', '')
                )

                self.positions[symbol] = position
                self.current_capital -= position_value

                self.logger.info(f"{symbol} 포지션 오픈 - 가격: {current_price}, 수량: {quantity:.6f}, 신뢰도: {signal_info['confidence']:.1f}%")

                if self.on_position_opened:
                    self.on_position_opened(position)

        except Exception as e:
            self.logger.error(f"{symbol} 포지션 오픈 오류: {e}")

    def _close_position(self, symbol: str, reason: str):
        """포지션 청산"""
        try:
            if symbol not in self.positions:
                return

            position = self.positions[symbol]
            current_price = self.market_data[symbol]['current_price']

            # 주문 생성
            order = Order(
                symbol=symbol,
                side="sell",
                quantity=position.quantity,
                price=current_price if self.mode == TradingMode.SIMULATION else None,
                order_type="market",
                status=OrderStatus.PENDING,
                created_at=datetime.now()
            )

            # 주문 실행
            if self._execute_order(order):
                # 손익 계산
                pnl = (current_price - position.avg_price) * position.quantity
                pnl_pct = ((current_price - position.avg_price) / position.avg_price) * 100

                # 거래 기록
                trade_record = {
                    'symbol': symbol,
                    'entry_time': position.entry_time,
                    'exit_time': datetime.now(),
                    'entry_price': position.avg_price,
                    'exit_price': current_price,
                    'quantity': position.quantity,
                    'pnl': pnl,
                    'pnl_pct': pnl_pct,
                    'reason': reason,
                    'strategy': position.strategy
                }

                self.trades_history.append(trade_record)
                self.current_capital += current_price * position.quantity

                # 통계 업데이트
                self.total_trades += 1
                if pnl > 0:
                    self.winning_trades += 1

                self.logger.info(f"{symbol} 포지션 청산 - 가격: {current_price}, 손익: {pnl:+.0f}원 ({pnl_pct:+.2f}%), 사유: {reason}")

                # 포지션 제거
                del self.positions[symbol]

                if self.on_position_closed:
                    self.on_position_closed(trade_record)

        except Exception as e:
            self.logger.error(f"{symbol} 포지션 청산 오류: {e}")

    def _execute_order(self, order: Order) -> bool:
        """주문 실행"""
        try:
            if self.mode == TradingMode.SIMULATION:
                # 시뮬레이션 모드: 즉시 체결
                order.status = OrderStatus.FILLED
                order.filled_at = datetime.now()
                order.order_id = f"SIM_{int(time.time())}"
                self.orders.append(order)

                if self.on_order_filled:
                    self.on_order_filled(order)

                return True

            else:
                # 실전 모드: 실제 API 호출
                try:
                    client = BithumbClient()  # settings.json에서 API 키 자동 로드

                    if order.side == "buy":
                        if order.order_type == "market":
                            # 시장가 매수 (KRW 금액 기준)
                            result = client.buy_market_order(order.symbol, order.quantity)
                        else:
                            # 지정가 매수
                            result = client.place_order(order.symbol, "KRW", order.quantity, int(order.price), "bid")
                    else:  # sell
                        if order.order_type == "market":
                            # 시장가 매도 (코인 수량 기준)
                            result = client.sell_market_order(order.symbol, order.quantity)
                        else:
                            # 지정가 매도
                            result = client.place_order(order.symbol, "KRW", order.quantity, int(order.price), "ask")

                    if result and result.get('status') == '0000':
                        # 주문 성공
                        order.status = OrderStatus.FILLED
                        order.filled_at = datetime.now()
                        order.order_id = result.get('order_id', f"LIVE_{int(time.time())}")
                        self.orders.append(order)

                        if self.on_order_filled:
                            self.on_order_filled(order)

                        self.logger.info(f"실전 주문 체결: {order.symbol} {order.side} {order.quantity}")
                        return True
                    else:
                        # 주문 실패
                        error_msg = result.get('message', '알 수 없는 오류') if result else 'API 호출 실패'
                        self.logger.error(f"실전 주문 실패: {error_msg}")
                        order.status = OrderStatus.FAILED
                        self.orders.append(order)
                        return False

                except Exception as api_error:
                    self.logger.error(f"실전 주문 API 오류: {api_error}")
                    order.status = OrderStatus.FAILED
                    self.orders.append(order)
                    return False

        except Exception as e:
            self.logger.error(f"주문 실행 오류: {e}")
            order.status = OrderStatus.FAILED
            self.orders.append(order)
            return False

    def _risk_check(self):
        """리스크 체크"""
        try:
            # 일일 손실 제한 체크
            daily_pnl_pct = (self.current_capital - self.initial_capital) / self.initial_capital * 100

            if daily_pnl_pct <= -self.max_daily_loss_pct:
                self.logger.warning(f"일일 최대 손실 제한 도달 - 손실률: {daily_pnl_pct:.2f}%")
                self.stop()

            # 포지션 수 체크
            if len(self.positions) > self.max_positions:
                self.logger.warning(f"최대 포지션 수 초과: {len(self.positions)}/{self.max_positions}")

        except Exception as e:
            self.logger.error(f"리스크 체크 오류: {e}")

    def _update_statistics(self):
        """통계 업데이트"""
        try:
            # 현재 포지션 평가 손익
            unrealized_pnl = 0
            for symbol, position in self.positions.items():
                if symbol in self.market_data:
                    current_price = self.market_data[symbol]['current_price']
                    position_pnl = (current_price - position.avg_price) * position.quantity
                    unrealized_pnl += position_pnl

            # 실현 손익
            realized_pnl = sum(trade['pnl'] for trade in self.trades_history)

            # 총 손익
            total_pnl = realized_pnl + unrealized_pnl
            self.daily_pnl = total_pnl

        except Exception as e:
            self.logger.error(f"통계 업데이트 오류: {e}")

    def get_status(self) -> Dict[str, Any]:
        """현재 상태 조회"""
        try:
            unrealized_pnl = 0
            for symbol, position in self.positions.items():
                if symbol in self.market_data:
                    current_price = self.market_data[symbol]['current_price']
                    position_pnl = (current_price - position.avg_price) * position.quantity
                    unrealized_pnl += position_pnl

            realized_pnl = sum(trade['pnl'] for trade in self.trades_history)
            total_pnl = realized_pnl + unrealized_pnl

            win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0

            return {
                'is_running': self.is_running,
                'mode': self.mode.value,
                'current_capital': self.current_capital,
                'initial_capital': self.initial_capital,
                'total_pnl': total_pnl,
                'total_pnl_pct': (total_pnl / self.initial_capital) * 100,
                'realized_pnl': realized_pnl,
                'unrealized_pnl': unrealized_pnl,
                'positions_count': len(self.positions),
                'total_trades': self.total_trades,
                'winning_trades': self.winning_trades,
                'win_rate': win_rate,
                'running_time': datetime.now() - self.start_time if self.is_running else timedelta(0),
                'last_update': datetime.now()
            }

        except Exception as e:
            self.logger.error(f"상태 조회 오류: {e}")
            return {'error': str(e)}

    def get_positions(self) -> List[Dict[str, Any]]:
        """현재 포지션 조회"""
        try:
            positions_data = []

            for symbol, position in self.positions.items():
                if symbol in self.market_data:
                    current_price = self.market_data[symbol]['current_price']
                    pnl = (current_price - position.avg_price) * position.quantity
                    pnl_pct = ((current_price - position.avg_price) / position.avg_price) * 100

                    positions_data.append({
                        'symbol': symbol,
                        'quantity': position.quantity,
                        'avg_price': position.avg_price,
                        'current_price': current_price,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct,
                        'entry_time': position.entry_time,
                        'stop_loss': position.stop_loss,
                        'take_profit': position.take_profit,
                        'strategy': position.strategy
                    })

            return positions_data

        except Exception as e:
            self.logger.error(f"포지션 조회 오류: {e}")
            return []

    def get_trade_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """거래 내역 조회"""
        return self.trades_history[-limit:] if self.trades_history else []

    def get_live_balance(self) -> Optional[Dict[str, Any]]:
        """실전거래 잔고 조회 (실제 빗썸 계좌)"""
        if self.mode != TradingMode.LIVE:
            return None

        try:
            client = BithumbClient()
            balance_result = client.get_balance("ALL")

            if balance_result and balance_result.get('status') == '0000':
                balance_data = balance_result.get('data', {})

                # KRW 잔고
                krw_available = float(balance_data.get('available_krw', 0))
                krw_in_use = float(balance_data.get('in_use_krw', 0))

                # 코인 잔고들
                coin_balances = {}
                for key, value in balance_data.items():
                    if key.startswith('available_') and not key.endswith('_krw'):
                        coin = key.replace('available_', '').upper()
                        available = float(value)
                        in_use = float(balance_data.get(f'in_use_{coin.lower()}', 0))

                        if available > 0 or in_use > 0:
                            coin_balances[coin] = {
                                'available': available,
                                'in_use': in_use,
                                'total': available + in_use
                            }

                return {
                    'krw': {
                        'available': krw_available,
                        'in_use': krw_in_use,
                        'total': krw_available + krw_in_use
                    },
                    'coins': coin_balances,
                    'last_updated': datetime.now()
                }
            else:
                error_msg = balance_result.get('message', '알 수 없는 오류') if balance_result else 'API 호출 실패'
                self.logger.error(f"실전 잔고 조회 실패: {error_msg}")
                return None

        except Exception as e:
            self.logger.error(f"실전 잔고 조회 오류: {e}")
            return None