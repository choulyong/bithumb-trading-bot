"""
자동매매 봇

사용자 친화적인 자동매매 봇 인터페이스
- 간단한 설정으로 자동매매 시작
- 다양한 전략 조합 지원
- 실시간 모니터링 및 알림
"""

import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from pathlib import Path

from .live_trading_engine import LiveTradingEngine, TradingMode, Position
from ..utils.logger import get_logger

@dataclass
class BotConfig:
    """봇 설정"""
    name: str = "기본봇"
    initial_capital: float = 1000000
    mode: TradingMode = TradingMode.SIMULATION

    # 포트폴리오 설정
    max_positions: int = 5
    position_size_pct: float = 20.0  # 종목당 투자 비중
    single_coin_mode: bool = False  # 단일 코인 전용 모드

    # 리스크 관리
    max_daily_loss_pct: float = 5.0
    max_position_loss_pct: float = 10.0
    stop_loss_pct: float = 5.0
    take_profit_pct: float = 15.0

    # 전략 설정
    strategies: List[str] = None
    min_signal_confidence: float = 60.0
    min_signals_required: int = 2

    # 운영 설정
    update_interval: int = 30  # 초
    trading_hours_only: bool = False
    target_coins: List[str] = None

    def __post_init__(self):
        if self.strategies is None:
            self.strategies = ['RSI 전략', 'MACD 전략', '볼린저 밴드 전략']
        if self.target_coins is None:
            self.target_coins = ['BTC', 'ETH', 'XRP', 'ADA', 'DOT']

@dataclass
class BotStatus:
    """봇 상태"""
    name: str
    is_running: bool
    start_time: Optional[datetime]
    uptime: timedelta

    # 성과 지표
    initial_capital: float
    current_capital: float
    total_pnl: float
    total_pnl_pct: float
    realized_pnl: float
    unrealized_pnl: float

    # 거래 통계
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float

    # 포지션 정보
    positions_count: int
    active_symbols: List[str]

    # 최근 거래
    last_trade_time: Optional[datetime]
    last_trade_symbol: Optional[str]
    last_trade_pnl: Optional[float]

class AutoTradingBot:
    """자동매매 봇"""

    def __init__(self, config: BotConfig):
        self.config = config
        self.logger = get_logger(f"TradingBot_{config.name}")

        # 거래 엔진 초기화
        self.engine = LiveTradingEngine(
            initial_capital=config.initial_capital,
            mode=config.mode,
            max_positions=config.max_positions,
            position_size_pct=config.position_size_pct
        )

        # 엔진 설정 적용
        self.engine.max_daily_loss_pct = config.max_daily_loss_pct
        self.engine.max_position_loss_pct = config.max_position_loss_pct
        self.engine.update_interval = config.update_interval
        self.engine.supported_symbols = config.target_coins.copy()

        # 콜백 함수 등록
        self.engine.on_position_opened = self._on_position_opened
        self.engine.on_position_closed = self._on_position_closed
        self.engine.on_order_filled = self._on_order_filled
        self.engine.on_error = self._on_error

        # 봇 상태
        self.start_time: Optional[datetime] = None
        self.notifications: List[Dict] = []
        self.performance_history: List[Dict] = []

        # 설정 저장
        self._save_config()

        self.logger.info(f"자동매매 봇 '{config.name}' 초기화 완료")

    def start(self) -> bool:
        """봇 시작"""
        try:
            if self.is_running():
                self.logger.warning("봇이 이미 실행 중입니다")
                return False

            self.start_time = datetime.now()
            self.engine.start()

            self._add_notification("info", f"봇 '{self.config.name}' 시작됨")
            self.logger.info(f"자동매매 봇 '{self.config.name}' 시작")

            return True

        except Exception as e:
            self.logger.error(f"봇 시작 오류: {e}")
            self._add_notification("error", f"봇 시작 실패: {str(e)}")
            return False

    def stop(self) -> bool:
        """봇 중지 (빠른 처리)"""
        try:
            if not self.is_running():
                self.logger.warning("봇이 실행 중이 아닙니다")
                return False

            # 빠른 엔진 중지
            try:
                self.engine.stop()
            except Exception as e:
                self.logger.warning(f"엔진 중지 중 오류 (무시): {e}")

            # 성과 기록 저장 (백그라운드 처리)
            try:
                final_status = self.get_status()
                self.performance_history.append({
                    'session_start': self.start_time,
                    'session_end': datetime.now(),
                    'initial_capital': final_status.initial_capital,
                    'final_capital': final_status.current_capital,
                    'total_pnl': final_status.total_pnl,
                    'total_pnl_pct': final_status.total_pnl_pct,
                    'total_trades': final_status.total_trades,
                    'win_rate': final_status.win_rate
                })
            except Exception as e:
                self.logger.warning(f"성과 기록 저장 실패 (무시): {e}")

            self._add_notification("info", f"봇 '{self.config.name}' 중지됨")
            self.logger.info(f"자동매매 봇 '{self.config.name}' 중지")

            return True

        except Exception as e:
            self.logger.error(f"봇 중지 오류: {e}")
            self._add_notification("error", f"봇 중지 실패: {str(e)}")
            return True  # 오류가 있어도 중지된 것으로 처리

    def is_running(self) -> bool:
        """실행 상태 확인"""
        return self.engine.is_running

    def get_status(self) -> BotStatus:
        """봇 상태 조회"""
        try:
            engine_status = self.engine.get_status()
            positions = self.engine.get_positions()
            trades = self.engine.get_trade_history(1)

            # 최근 거래 정보
            last_trade = trades[-1] if trades else None

            return BotStatus(
                name=self.config.name,
                is_running=self.is_running(),
                start_time=self.start_time,
                uptime=datetime.now() - self.start_time if self.start_time else timedelta(0),

                initial_capital=engine_status['initial_capital'],
                current_capital=engine_status['current_capital'],
                total_pnl=engine_status['total_pnl'],
                total_pnl_pct=engine_status['total_pnl_pct'],
                realized_pnl=engine_status['realized_pnl'],
                unrealized_pnl=engine_status['unrealized_pnl'],

                total_trades=engine_status['total_trades'],
                winning_trades=engine_status['winning_trades'],
                losing_trades=engine_status['total_trades'] - engine_status['winning_trades'],
                win_rate=engine_status['win_rate'],

                positions_count=len(positions),
                active_symbols=[p['symbol'] for p in positions],

                last_trade_time=last_trade['exit_time'] if last_trade else None,
                last_trade_symbol=last_trade['symbol'] if last_trade else None,
                last_trade_pnl=last_trade['pnl'] if last_trade else None
            )

        except Exception as e:
            self.logger.error(f"상태 조회 오류: {e}")
            # 기본 상태 반환
            return BotStatus(
                name=self.config.name,
                is_running=False,
                start_time=None,
                uptime=timedelta(0),
                initial_capital=self.config.initial_capital,
                current_capital=self.config.initial_capital,
                total_pnl=0,
                total_pnl_pct=0,
                realized_pnl=0,
                unrealized_pnl=0,
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                win_rate=0,
                positions_count=0,
                active_symbols=[],
                last_trade_time=None,
                last_trade_symbol=None,
                last_trade_pnl=None
            )

    def get_positions(self) -> List[Dict[str, Any]]:
        """현재 포지션 조회"""
        return self.engine.get_positions()

    def get_trade_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """거래 내역 조회"""
        return self.engine.get_trade_history(limit)

    def get_notifications(self, limit: int = 100) -> List[Dict[str, Any]]:
        """알림 내역 조회"""
        return self.notifications[-limit:] if self.notifications else []

    def clear_notifications(self):
        """알림 내역 삭제"""
        self.notifications.clear()
        self.logger.info("알림 내역 삭제됨")

    def update_config(self, new_config: BotConfig) -> bool:
        """설정 업데이트"""
        try:
            if self.is_running():
                self.logger.warning("실행 중인 봇의 설정은 변경할 수 없습니다")
                return False

            old_name = self.config.name
            self.config = new_config

            # 엔진 설정 업데이트
            self.engine.max_positions = new_config.max_positions
            self.engine.position_size_pct = new_config.position_size_pct
            self.engine.max_daily_loss_pct = new_config.max_daily_loss_pct
            self.engine.max_position_loss_pct = new_config.max_position_loss_pct
            self.engine.update_interval = new_config.update_interval
            self.engine.supported_symbols = new_config.target_coins.copy()

            self._save_config()

            self.logger.info(f"봇 설정 업데이트: '{old_name}' -> '{new_config.name}'")
            self._add_notification("info", f"봇 설정이 업데이트됨")

            return True

        except Exception as e:
            self.logger.error(f"설정 업데이트 오류: {e}")
            self._add_notification("error", f"설정 업데이트 실패: {str(e)}")
            return False

    def force_close_position(self, symbol: str) -> bool:
        """포지션 강제 청산"""
        try:
            if symbol in self.engine.positions:
                self.engine._close_position(symbol, "manual_close")
                self._add_notification("info", f"{symbol} 포지션 수동 청산")
                return True
            else:
                self.logger.warning(f"{symbol} 포지션이 존재하지 않습니다")
                return False

        except Exception as e:
            self.logger.error(f"포지션 강제 청산 오류: {e}")
            self._add_notification("error", f"{symbol} 포지션 청산 실패: {str(e)}")
            return False

    def get_performance_summary(self) -> Dict[str, Any]:
        """성과 요약"""
        try:
            current_status = self.get_status()
            trades = self.get_trade_history()

            # 일별 수익률 계산
            daily_returns = {}
            for trade in trades:
                date_key = trade['exit_time'].strftime('%Y-%m-%d')
                if date_key not in daily_returns:
                    daily_returns[date_key] = 0
                daily_returns[date_key] += trade['pnl']

            # 최대 연속 손실
            max_consecutive_losses = 0
            current_losses = 0
            for trade in trades:
                if trade['pnl'] < 0:
                    current_losses += 1
                    max_consecutive_losses = max(max_consecutive_losses, current_losses)
                else:
                    current_losses = 0

            # 최대 낙폭 계산
            max_drawdown = 0
            peak_capital = current_status.initial_capital
            for trade in trades:
                # 가상의 자본 추적 (간단한 계산)
                current_capital = peak_capital + trade['pnl']
                peak_capital = max(peak_capital, current_capital)
                drawdown = (peak_capital - current_capital) / peak_capital * 100
                max_drawdown = max(max_drawdown, drawdown)

            return {
                'total_return': current_status.total_pnl,
                'total_return_pct': current_status.total_pnl_pct,
                'win_rate': current_status.win_rate,
                'total_trades': current_status.total_trades,
                'avg_win': sum(t['pnl'] for t in trades if t['pnl'] > 0) / max(current_status.winning_trades, 1),
                'avg_loss': sum(t['pnl'] for t in trades if t['pnl'] < 0) / max(current_status.losing_trades, 1),
                'max_consecutive_losses': max_consecutive_losses,
                'max_drawdown': max_drawdown,
                'daily_returns': daily_returns,
                'positions_count': current_status.positions_count,
                'uptime': current_status.uptime
            }

        except Exception as e:
            self.logger.error(f"성과 요약 계산 오류: {e}")
            return {}

    def _on_position_opened(self, position: Position):
        """포지션 오픈 콜백"""
        message = f"{position.symbol} 포지션 오픈 - 가격: {position.avg_price:,.0f}원"
        self._add_notification("trade", message)
        self.logger.info(message)

    def _on_position_closed(self, trade_record: Dict):
        """포지션 청산 콜백"""
        symbol = trade_record['symbol']
        pnl = trade_record['pnl']
        pnl_pct = trade_record['pnl_pct']

        message = f"{symbol} 포지션 청산 - 손익: {pnl:+,.0f}원 ({pnl_pct:+.2f}%)"
        notification_type = "profit" if pnl > 0 else "loss"
        self._add_notification(notification_type, message)
        self.logger.info(message)

    def _on_order_filled(self, order):
        """주문 체결 콜백"""
        message = f"{order.symbol} {order.side} 주문 체결 - 수량: {order.quantity:.6f}"
        self._add_notification("order", message)
        self.logger.info(message)

    def _on_error(self, error: Exception):
        """오류 콜백"""
        message = f"거래 오류: {str(error)}"
        self._add_notification("error", message)
        self.logger.error(message)

    def _add_notification(self, type: str, message: str):
        """알림 추가"""
        notification = {
            'timestamp': datetime.now(),
            'type': type,  # info, warning, error, trade, profit, loss, order
            'message': message
        }
        self.notifications.append(notification)

        # 알림 개수 제한 (최대 1000개)
        if len(self.notifications) > 1000:
            self.notifications = self.notifications[-800:]  # 최근 800개만 유지

    def _save_config(self):
        """설정 저장"""
        try:
            config_dir = Path("configs")
            config_dir.mkdir(exist_ok=True)

            config_file = config_dir / f"bot_{self.config.name}.json"
            with open(config_file, 'w', encoding='utf-8') as f:
                # dataclass를 dict로 변환할 때 enum 처리
                config_dict = asdict(self.config)
                config_dict['mode'] = self.config.mode.value
                json.dump(config_dict, f, ensure_ascii=False, indent=2, default=str)

        except Exception as e:
            self.logger.error(f"설정 저장 오류: {e}")

    @classmethod
    def load_config(cls, bot_name: str) -> Optional[BotConfig]:
        """설정 로드"""
        try:
            config_file = Path("configs") / f"bot_{bot_name}.json"
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config_dict = json.load(f)

                # enum 복원
                if 'mode' in config_dict:
                    config_dict['mode'] = TradingMode(config_dict['mode'])

                return BotConfig(**config_dict)

        except Exception as e:
            print(f"설정 로드 오류: {e}")

        return None

    @classmethod
    def list_saved_configs(cls) -> List[str]:
        """저장된 설정 목록"""
        try:
            config_dir = Path("configs")
            if config_dir.exists():
                config_files = config_dir.glob("bot_*.json")
                return [f.stem.replace("bot_", "") for f in config_files]
        except Exception:
            pass

        return []

class BotManager:
    """봇 관리자 - 여러 봇을 동시에 관리"""

    def __init__(self):
        self.bots: Dict[str, AutoTradingBot] = {}
        self.logger = get_logger("BotManager")

        # 시작 시 저장된 봇들 자동 복원
        self._restore_saved_bots()

    def create_bot(self, config: BotConfig) -> bool:
        """봇 생성"""
        try:
            if config.name in self.bots:
                self.logger.warning(f"봇 '{config.name}'이 이미 존재합니다")
                return False

            bot = AutoTradingBot(config)
            self.bots[config.name] = bot

            self.logger.info(f"봇 '{config.name}' 생성됨")
            return True

        except Exception as e:
            self.logger.error(f"봇 생성 오류: {e}")
            return False

    def remove_bot(self, bot_name: str) -> bool:
        """봇 제거 (빠른 처리)"""
        try:
            if bot_name not in self.bots:
                self.logger.warning(f"봇 '{bot_name}'이 존재하지 않습니다")
                return False

            bot = self.bots[bot_name]

            # 강제로 봇 중지 (에러 무시)
            try:
                if bot.is_running():
                    bot.stop()
            except Exception as e:
                self.logger.warning(f"봇 중지 중 오류 (무시하고 삭제 진행): {e}")

            # 즉시 메모리에서 제거
            del self.bots[bot_name]

            self.logger.info(f"봇 '{bot_name}' 제거 완료")
            return True

        except Exception as e:
            self.logger.error(f"봇 제거 오류: {e}")
            # 오류가 있어도 봇 목록에서 제거 시도
            try:
                if bot_name in self.bots:
                    del self.bots[bot_name]
                    return True
            except:
                pass
            return False

    def get_bot(self, bot_name: str) -> Optional[AutoTradingBot]:
        """봇 조회"""
        return self.bots.get(bot_name)

    def list_bots(self) -> List[str]:
        """봇 목록"""
        return list(self.bots.keys())

    def get_all_statuses(self) -> Dict[str, BotStatus]:
        """모든 봇 상태"""
        return {name: bot.get_status() for name, bot in self.bots.items()}

    def stop_all_bots(self):
        """모든 봇 중지"""
        for bot in self.bots.values():
            if bot.is_running():
                bot.stop()

        self.logger.info("모든 봇 중지됨")

    def _restore_saved_bots(self):
        """저장된 봇들 복원"""
        try:
            saved_bot_names = AutoTradingBot.list_saved_configs()
            self.logger.info(f"저장된 봇 {len(saved_bot_names)}개 발견: {saved_bot_names}")

            for bot_name in saved_bot_names:
                try:
                    config = AutoTradingBot.load_config(bot_name)
                    if config:
                        bot = AutoTradingBot(config)
                        self.bots[bot_name] = bot
                        self.logger.info(f"봇 '{bot_name}' 복원됨")
                except Exception as e:
                    self.logger.error(f"봇 '{bot_name}' 복원 실패: {e}")

            if saved_bot_names:
                self.logger.info(f"총 {len(self.bots)}개 봇 복원 완료")

        except Exception as e:
            self.logger.error(f"봇 복원 과정 오류: {e}")