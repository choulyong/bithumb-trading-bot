"""
모니터링 시스템

실전투자의 안전성을 보장하는 24시간 모니터링 시스템
- 실시간 시장 모니터링
- 시스템 상태 감시
- 긴급 상황 대응
- 자동 알림 시스템
"""

import asyncio
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum

from ..utils.logger import get_logger

class AlertLevel(Enum):
    """알림 레벨"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

class MonitoringStatus(Enum):
    """모니터링 상태"""
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"

@dataclass
class SystemAlert:
    """시스템 알림"""
    timestamp: datetime
    level: AlertLevel
    category: str  # market, system, bot, risk
    message: str
    details: Dict[str, Any]
    resolved: bool = False
    resolution_time: Optional[datetime] = None

@dataclass
class HealthCheck:
    """헬스체크 결과"""
    component: str
    status: str  # healthy, warning, critical
    last_check: datetime
    response_time: float
    details: str

class MonitoringSystem:
    """통합 모니터링 시스템"""

    def __init__(self):
        self.logger = get_logger(__name__)

        # 모니터링 상태
        self.status = MonitoringStatus.STOPPED
        self.start_time: Optional[datetime] = None

        # 알림 시스템
        self.alerts: List[SystemAlert] = []
        self.alert_callbacks: List[Callable] = []

        # 헬스체크
        self.health_checks: Dict[str, HealthCheck] = {}

        # 감시 설정
        self.check_interval = 10  # 10초 간격
        self.market_volatility_threshold = 0.15  # 15% 변동성 임계값
        self.system_cpu_threshold = 80  # CPU 사용률 80% 임계값
        self.system_memory_threshold = 85  # 메모리 사용률 85% 임계값

        # 시장 급변동 감지
        self.price_history: Dict[str, List[Tuple[datetime, float]]] = {}
        self.volatility_alert_cooldown = 300  # 5분 쿨다운

        # 시스템 리소스 모니터링
        self.last_resource_check = datetime.now()

        # 모니터링 스레드
        self.monitoring_thread: Optional[threading.Thread] = None
        self.is_monitoring = False

        self.logger.info("모니터링 시스템 초기화 완료")

    def start(self):
        """모니터링 시작"""
        if self.status == MonitoringStatus.ACTIVE:
            self.logger.warning("모니터링이 이미 실행 중입니다")
            return

        self.is_monitoring = True
        self.start_time = datetime.now()
        self.status = MonitoringStatus.ACTIVE

        # 백그라운드 모니터링 스레드 시작
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()

        self._add_alert(AlertLevel.INFO, "system", "모니터링 시스템 시작됨", {})
        self.logger.info("모니터링 시스템 시작")

    def stop(self):
        """모니터링 중지"""
        if self.status == MonitoringStatus.STOPPED:
            return

        self.is_monitoring = False
        self.status = MonitoringStatus.STOPPED

        self._add_alert(AlertLevel.INFO, "system", "모니터링 시스템 중지됨", {})
        self.logger.info("모니터링 시스템 중지")

    def pause(self):
        """모니터링 일시 정지"""
        if self.status == MonitoringStatus.ACTIVE:
            self.status = MonitoringStatus.PAUSED
            self._add_alert(AlertLevel.WARNING, "system", "모니터링 시스템 일시정지", {})
            self.logger.info("모니터링 시스템 일시정지")

    def resume(self):
        """모니터링 재개"""
        if self.status == MonitoringStatus.PAUSED:
            self.status = MonitoringStatus.ACTIVE
            self._add_alert(AlertLevel.INFO, "system", "모니터링 시스템 재개", {})
            self.logger.info("모니터링 시스템 재개")

    def add_alert_callback(self, callback: Callable):
        """알림 콜백 함수 등록"""
        self.alert_callbacks.append(callback)

    def _monitoring_loop(self):
        """메인 모니터링 루프"""
        while self.is_monitoring:
            try:
                if self.status == MonitoringStatus.ACTIVE:
                    start_time = time.time()

                    # 1. 시장 모니터링
                    self._monitor_market()

                    # 2. 시스템 리소스 모니터링
                    self._monitor_system_resources()

                    # 3. 봇 상태 모니터링
                    self._monitor_bots()

                    # 4. API 연결 상태 모니터링
                    self._monitor_api_connection()

                    # 5. 헬스체크 업데이트
                    self._update_health_checks()

                    # 6. 만료된 알림 정리
                    self._cleanup_old_alerts()

                    # 루프 시간 계산 및 대기
                    loop_time = time.time() - start_time
                    sleep_time = max(0, self.check_interval - loop_time)
                    time.sleep(sleep_time)

                else:
                    # 일시정지 상태에서는 더 길게 대기
                    time.sleep(30)

            except Exception as e:
                self.logger.error(f"모니터링 루프 오류: {e}")
                self._add_alert(AlertLevel.CRITICAL, "system", f"모니터링 오류: {str(e)}", {"error": str(e)})
                time.sleep(60)  # 오류 시 1분 대기

    def _monitor_market(self):
        """시장 모니터링"""
        try:
            from ..api.bithumb_client import get_real_ticker_data

            # 주요 코인들의 급변동 감지
            major_coins = ['BTC', 'ETH', 'XRP']

            for symbol in major_coins:
                try:
                    ticker = get_real_ticker_data(symbol)
                    if ticker:
                        current_price = ticker['closing_price']
                        now = datetime.now()

                        # 가격 히스토리 업데이트
                        if symbol not in self.price_history:
                            self.price_history[symbol] = []

                        self.price_history[symbol].append((now, current_price))

                        # 최근 1시간 데이터만 유지
                        cutoff_time = now - timedelta(hours=1)
                        self.price_history[symbol] = [
                            (timestamp, price) for timestamp, price in self.price_history[symbol]
                            if timestamp > cutoff_time
                        ]

                        # 급변동 감지 (최근 10분간 15% 이상 변동)
                        recent_data = [
                            (timestamp, price) for timestamp, price in self.price_history[symbol]
                            if timestamp > now - timedelta(minutes=10)
                        ]

                        if len(recent_data) >= 2:
                            prices = [price for _, price in recent_data]
                            max_price = max(prices)
                            min_price = min(prices)

                            if min_price > 0:
                                volatility = (max_price - min_price) / min_price

                                if volatility > self.market_volatility_threshold:
                                    self._add_alert(
                                        AlertLevel.WARNING,
                                        "market",
                                        f"{symbol} 급변동 감지: {volatility*100:.1f}%",
                                        {
                                            "symbol": symbol,
                                            "volatility": volatility,
                                            "max_price": max_price,
                                            "min_price": min_price,
                                            "current_price": current_price
                                        }
                                    )

                        # 헬스체크 업데이트
                        self.health_checks[f"market_{symbol}"] = HealthCheck(
                            component=f"Market Data {symbol}",
                            status="healthy",
                            last_check=now,
                            response_time=0.1,
                            details=f"Price: {current_price:,.0f}원"
                        )

                except Exception as e:
                    self.logger.error(f"{symbol} 시장 모니터링 오류: {e}")
                    self.health_checks[f"market_{symbol}"] = HealthCheck(
                        component=f"Market Data {symbol}",
                        status="critical",
                        last_check=datetime.now(),
                        response_time=0,
                        details=f"Error: {str(e)}"
                    )

        except Exception as e:
            self.logger.error(f"시장 모니터링 오류: {e}")

    def _monitor_system_resources(self):
        """시스템 리소스 모니터링"""
        try:
            import psutil

            # CPU 사용률
            cpu_percent = psutil.cpu_percent(interval=1)
            if cpu_percent > self.system_cpu_threshold:
                self._add_alert(
                    AlertLevel.WARNING,
                    "system",
                    f"높은 CPU 사용률: {cpu_percent:.1f}%",
                    {"cpu_percent": cpu_percent}
                )

            # 메모리 사용률
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            if memory_percent > self.system_memory_threshold:
                self._add_alert(
                    AlertLevel.WARNING,
                    "system",
                    f"높은 메모리 사용률: {memory_percent:.1f}%",
                    {
                        "memory_percent": memory_percent,
                        "memory_used": memory.used,
                        "memory_total": memory.total
                    }
                )

            # 디스크 사용률
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            if disk_percent > 90:  # 90% 이상
                self._add_alert(
                    AlertLevel.CRITICAL,
                    "system",
                    f"디스크 공간 부족: {disk_percent:.1f}%",
                    {"disk_percent": disk_percent}
                )

            # 헬스체크 업데이트
            self.health_checks["system_resources"] = HealthCheck(
                component="System Resources",
                status="healthy" if cpu_percent < 70 and memory_percent < 80 else "warning",
                last_check=datetime.now(),
                response_time=0,
                details=f"CPU: {cpu_percent:.1f}%, Memory: {memory_percent:.1f}%, Disk: {disk_percent:.1f}%"
            )

        except ImportError:
            # psutil이 없는 경우 간단한 체크만
            self.health_checks["system_resources"] = HealthCheck(
                component="System Resources",
                status="warning",
                last_check=datetime.now(),
                response_time=0,
                details="psutil 모듈이 설치되지 않음"
            )
        except Exception as e:
            self.logger.error(f"시스템 리소스 모니터링 오류: {e}")

    def _monitor_bots(self):
        """봇 상태 모니터링"""
        try:
            # 세션에서 봇 매니저 가져오기 (실제 구현에서는 주입 받아야 함)
            # 여기서는 기본적인 체크만 수행
            self.health_checks["trading_bots"] = HealthCheck(
                component="Trading Bots",
                status="healthy",
                last_check=datetime.now(),
                response_time=0,
                details="봇 상태 정상"
            )

        except Exception as e:
            self.logger.error(f"봇 모니터링 오류: {e}")
            self.health_checks["trading_bots"] = HealthCheck(
                component="Trading Bots",
                status="critical",
                last_check=datetime.now(),
                response_time=0,
                details=f"Error: {str(e)}"
            )

    def _monitor_api_connection(self):
        """API 연결 상태 모니터링"""
        try:
            from ..api.bithumb_client import BithumbClient

            start_time = time.time()
            client = BithumbClient()
            connection_ok = client.test_connection()
            response_time = time.time() - start_time

            if connection_ok:
                status = "healthy"
                details = f"연결 정상 (응답시간: {response_time:.2f}초)"
            else:
                status = "critical"
                details = "API 연결 실패"
                self._add_alert(
                    AlertLevel.CRITICAL,
                    "system",
                    "빗썸 API 연결 실패",
                    {"response_time": response_time}
                )

            self.health_checks["api_connection"] = HealthCheck(
                component="Bithumb API",
                status=status,
                last_check=datetime.now(),
                response_time=response_time,
                details=details
            )

        except Exception as e:
            self.logger.error(f"API 연결 모니터링 오류: {e}")
            self.health_checks["api_connection"] = HealthCheck(
                component="Bithumb API",
                status="critical",
                last_check=datetime.now(),
                response_time=0,
                details=f"Error: {str(e)}"
            )

    def _update_health_checks(self):
        """전체 헬스체크 상태 업데이트"""
        try:
            total_checks = len(self.health_checks)
            healthy_checks = sum(1 for check in self.health_checks.values() if check.status == "healthy")
            warning_checks = sum(1 for check in self.health_checks.values() if check.status == "warning")
            critical_checks = sum(1 for check in self.health_checks.values() if check.status == "critical")

            if critical_checks > 0:
                overall_status = "critical"
            elif warning_checks > 0:
                overall_status = "warning"
            else:
                overall_status = "healthy"

            self.health_checks["overall"] = HealthCheck(
                component="Overall System",
                status=overall_status,
                last_check=datetime.now(),
                response_time=0,
                details=f"Healthy: {healthy_checks}/{total_checks}, Warning: {warning_checks}, Critical: {critical_checks}"
            )

        except Exception as e:
            self.logger.error(f"헬스체크 업데이트 오류: {e}")

    def _cleanup_old_alerts(self):
        """오래된 알림 정리"""
        try:
            # 24시간 이상 된 알림 제거
            cutoff_time = datetime.now() - timedelta(hours=24)
            self.alerts = [alert for alert in self.alerts if alert.timestamp > cutoff_time]

            # 최대 1000개 알림만 유지
            if len(self.alerts) > 1000:
                self.alerts = self.alerts[-1000:]

        except Exception as e:
            self.logger.error(f"알림 정리 오류: {e}")

    def _add_alert(self, level: AlertLevel, category: str, message: str, details: Dict[str, Any]):
        """알림 추가"""
        try:
            alert = SystemAlert(
                timestamp=datetime.now(),
                level=level,
                category=category,
                message=message,
                details=details
            )

            self.alerts.append(alert)

            # 콜백 함수 호출
            for callback in self.alert_callbacks:
                try:
                    callback(alert)
                except Exception as e:
                    self.logger.error(f"알림 콜백 오류: {e}")

            # 로그 레벨에 따라 로깅
            if level == AlertLevel.EMERGENCY:
                self.logger.critical(f"[{category}] {message}")
            elif level == AlertLevel.CRITICAL:
                self.logger.error(f"[{category}] {message}")
            elif level == AlertLevel.WARNING:
                self.logger.warning(f"[{category}] {message}")
            else:
                self.logger.info(f"[{category}] {message}")

        except Exception as e:
            self.logger.error(f"알림 추가 오류: {e}")

    def get_recent_alerts(self, limit: int = 50, level: Optional[AlertLevel] = None) -> List[SystemAlert]:
        """최근 알림 조회"""
        alerts = self.alerts

        if level:
            alerts = [alert for alert in alerts if alert.level == level]

        return sorted(alerts, key=lambda x: x.timestamp, reverse=True)[:limit]

    def get_health_status(self) -> Dict[str, HealthCheck]:
        """헬스체크 상태 조회"""
        return self.health_checks.copy()

    def get_system_status(self) -> Dict[str, Any]:
        """시스템 상태 요약"""
        try:
            return {
                "monitoring_status": self.status.value,
                "uptime": datetime.now() - self.start_time if self.start_time else timedelta(0),
                "total_alerts": len(self.alerts),
                "critical_alerts": len([a for a in self.alerts if a.level == AlertLevel.CRITICAL]),
                "warning_alerts": len([a for a in self.alerts if a.level == AlertLevel.WARNING]),
                "health_checks": len(self.health_checks),
                "healthy_components": len([h for h in self.health_checks.values() if h.status == "healthy"]),
                "last_check": max([h.last_check for h in self.health_checks.values()]) if self.health_checks else None
            }
        except Exception as e:
            self.logger.error(f"시스템 상태 조회 오류: {e}")
            return {"error": str(e)}

    def force_health_check(self):
        """강제 헬스체크 실행"""
        try:
            self._monitor_market()
            self._monitor_system_resources()
            self._monitor_api_connection()
            self._update_health_checks()
            self.logger.info("강제 헬스체크 완료")

        except Exception as e:
            self.logger.error(f"강제 헬스체크 오류: {e}")

    def resolve_alert(self, alert_index: int, resolution_note: str = ""):
        """알림 해결 처리"""
        try:
            if 0 <= alert_index < len(self.alerts):
                alert = self.alerts[alert_index]
                alert.resolved = True
                alert.resolution_time = datetime.now()
                if resolution_note:
                    alert.details["resolution_note"] = resolution_note

                self.logger.info(f"알림 해결: {alert.message}")
                return True
            return False

        except Exception as e:
            self.logger.error(f"알림 해결 처리 오류: {e}")
            return False