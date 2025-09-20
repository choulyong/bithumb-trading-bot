# 빗썸 자동매매 봇 🚀

빗썸 거래소에서 사용할 수 있는 완전한 자동매매 시스템입니다. Streamlit 기반의 통합 대시보드와 다양한 기술적 분석 전략을 제공합니다.

## ✨ 주요 기능

### 📊 통합 대시보드 (11개 탭)
**Trading Dashboard (8개 탭)**
- **시장 현황**: 실시간 코인 가격, 변동률, 거래량 모니터링
- **포트폴리오**: 보유 자산 현황, 손익 분석, 포지션 관리
- **차트 분석**: 캔들스틱 차트 + 기술적 지표 시각화
- **전략 신호**: 실시간 매매 신호 모니터링 및 강도 표시
- **거래 내역**: 매매 기록 및 성과 추적
- **백테스팅**: 과거 데이터 기반 전략 검증
- **리스크 관리**: VaR, 드로우다운, 포지션 사이징
- **설정**: 전략 파라미터 및 시스템 설정

**Admin Dashboard (3개 탭)**
- **시스템 상태**: 봇 운영 상태, 로그 모니터링
- **데이터 관리**: 데이터 수집 현황, 캐시 관리
- **성과 분석**: 종합 성과 리포트, 전략별 기여도

### 🎯 매매 전략 (5가지)
- **RSI 전략**: 과매수/과매도 구간 반전 매매
- **MACD 전략**: 골든크로스/데드크로스 추세 전환
- **Bollinger Bands 전략**: 볼린저 밴드 터치 기반 매매
- **복합 전략**: 다중 지표 가중평균 신호 생성
- **변동성 돌파 전략**: Larry Williams VIX 기반 돌파

### 📈 기술적 지표
- **이동평균선**: SMA, EMA, WMA 지원
- **RSI**: 상대강도지수 (기본값: 14일)
- **MACD**: 이동평균수렴확산지수
- **볼린저 밴드**: 2표준편차 기반 변동성 지표
- **거래량 지표**: OBV, CMF 등

### ⚖️ 리스크 관리
- **포지션 사이징**: 자본 대비 최대 10% 제한
- **손절매/익절**: 동적 ATR 기반 또는 고정 비율
- **드로우다운 제한**: 최대 15% 손실 시 거래 중단
- **VaR 관리**: 포트폴리오 전체 리스크 모니터링
- **상관관계 분석**: 코인 간 상관도 0.7 이하 유지

## 🛠 기술 스택

### Backend
- **Python 3.9+**: 메인 개발 언어
- **Streamlit 1.28+**: 웹 대시보드 프레임워크
- **pandas/numpy**: 데이터 분석 및 수치 계산
- **requests**: 빗썸 REST API 연동
- **asyncio**: 비동기 처리로 성능 최적화

### 시각화
- **Plotly 5.15+**: 인터랙티브 차트 및 그래프
- **matplotlib**: 정적 차트 생성
- **seaborn**: 통계 시각화

### 데이터 관리
- **JSON**: 설정 파일 관리 (settings.json, trading_config.json)
- **CSV**: 거래 내역 및 백테스트 결과 저장
- **캐싱**: 효율적인 실시간 데이터 관리

## 📁 프로젝트 구조

```
빗썸 자동매매 봇/
├── app.py                      # 메인 Streamlit 애플리케이션
├── src/
│   ├── api/
│   │   ├── bithumb_client.py   # 빗썸 API 클라이언트
│   │   └── api_config.py       # API 설정 관리
│   ├── indicators/
│   │   └── technical_analysis.py  # 기술적 지표 구현
│   ├── strategies/
│   │   └── trading_strategies.py  # 매매 전략 모음
│   ├── backtesting/
│   │   └── backtest_engine.py  # 백테스팅 엔진
│   ├── trading/
│   │   └── portfolio_manager.py   # 포트폴리오 관리
│   ├── dashboard/
│   │   └── components.py       # 대시보드 컴포넌트
│   └── utils/
│       ├── config.py           # 설정 관리
│       ├── data_fetcher.py     # 데이터 수집
│       ├── korean_names.py     # 한국어 코인명 매핑
│       └── price_formatter.py  # 가격 포맷팅
├── config/
│   ├── settings.json           # 메인 설정 파일
│   └── trading_config.json     # 거래 설정 파일
├── data/                       # 데이터 저장 폴더
├── reports/                    # 백테스팅 리포트
├── backup_critical_files/      # 백업 파일들
├── tests/                      # 테스트 파일들
├── *.bat                       # 실행 스크립트들
├── requirements.txt            # 전체 의존성
├── requirements_simple.txt     # 최소 의존성
└── README.md                   # 이 파일
```

## 🚀 설치 및 실행

### 1. 환경 설정

```bash
# Python 3.9 이상 버전 필요
python --version

# 가상환경 생성 (권장)
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 의존성 설치 (간단 버전)
pip install -r requirements_simple.txt

# 또는 전체 기능 버전
pip install -r requirements.txt
```

### 2. API 키 설정

빗썸에서 API 키를 발급받은 후 `config/settings.json` 파일을 수정하세요:

```json
{
  "api": {
    "bithumb_api_key": "your_api_key_here",
    "bithumb_secret_key": "your_secret_key_here"
  }
}
```

⚠️ **보안 주의사항**: API 키는 절대 공개하지 마세요!

### 3. 실행 방법

#### 📊 통합 대시보드 실행

```bash
# 방법 1: Python 직접 실행
python app.py

# 방법 2: Streamlit 명령어
python -m streamlit run app.py

# 방법 3: 배치 파일 (Windows)
start_trading.bat
```

대시보드는 브라우저에서 `http://localhost:8503`으로 접속 가능합니다.

#### 🚀 다른 실행 옵션

```bash
# 통합 실행기
run_all.bat

# 봇 실행기 (메뉴 선택)
run_bot.bat

# 안전한 대시보드 (asyncio 문제 해결)
run_dashboard_safe.bat
```

## ⚙️ 설정 가이드

### config/settings.json 주요 설정

```json
{
  "trading": {
    "default_strategy": "복합 전략",    // 기본 전략
    "default_capital": 1000000,        // 초기 자본 (100만원)
    "max_positions": 10,               // 최대 보유 포지션
    "position_size_percent": 10,       // 포지션 크기 (10%)
    "stop_loss_percent": 5,            // 손절매 (5%)
    "take_profit_percent": 20,         // 익절 (20%)
    "trading_mode": "시뮬레이션"       // 거래 모드
  },
  "default_coins": [
    "BTC", "ETH", "XRP", "ADA", "DOT"  // 기본 거래 코인
  ]
}
```

### config/trading_config.json 세부 설정

```json
{
  "strategies": {
    "ma_crossover": {
      "enabled": true,
      "short_ma": 5,      // 단기 이평선
      "long_ma": 20,      // 장기 이평선
      "weight": 0.3       // 전략 가중치
    },
    "rsi_bounce": {
      "enabled": true,
      "oversold": 30,     // 과매도 기준
      "overbought": 70,   // 과매수 기준
      "weight": 0.25
    }
  }
}
```

## 📊 대시보드 기능 상세

### Trading Dashboard

1. **시장 현황**
   - 실시간 코인 가격 및 24시간 변동률
   - 거래량 순위 및 시가총액 정보
   - 상승/하락 코인 개수 요약

2. **포트폴리오**
   - 총 자산 및 손익 현황
   - 개별 코인별 보유량 및 평가액
   - 포트폴리오 구성 비율 차트

3. **차트 분석**
   - 캔들스틱 차트 + 기술적 지표 오버레이
   - RSI, MACD 서브차트
   - 볼린저 밴드, 이동평균선 표시

4. **전략 신호**
   - 실시간 매매 신호 테이블
   - 신호 강도 (약함/보통/강함) 표시
   - 전략별 신호 기여도 분석

5. **거래 내역**
   - 과거 거래 기록 조회
   - 매매 성과 통계
   - 월별/일별 손익 분석

6. **백테스팅**
   - 웹 인터페이스에서 전략 파라미터 조정
   - 실시간 백테스트 결과 시각화
   - 성과 지표 및 리포트 다운로드

7. **리스크 관리**
   - VaR (Value at Risk) 계산
   - 최대 드로우다운 모니터링
   - 포지션 사이징 추천

8. **설정**
   - 전략 파라미터 실시간 조정
   - 알림 설정 및 시스템 옵션
   - API 키 및 보안 설정

### Admin Dashboard

1. **시스템 상태**
   - 봇 운영 상태 및 업타임
   - 실시간 로그 모니터링
   - 오류 및 경고 알림

2. **데이터 관리**
   - 데이터 수집 현황 및 품질
   - 캐시 상태 및 관리
   - 외부 API 연결 상태

3. **성과 분석**
   - 종합 성과 리포트
   - 전략별 기여도 분석
   - 월간/분기별 성과 트렌드

## 🔧 고급 기능

### 자동 한국어 코인명 매핑
- 빗썸 API에서 자동으로 한국어 코인명 수집
- 411개 코인의 한글명 지원
- 실시간 업데이트 및 캐싱

### 실시간 데이터 캐싱
- 티커 데이터: 60초 캐시
- 캔들스틱 데이터: 5분 캐시
- 오더북 데이터: 30초 캐시

### 에러 처리 및 로깅
- 체계적인 로그 관리 (INFO, WARNING, ERROR)
- API 연결 실패 시 자동 재시도
- 인코딩 문제 (cp949) 자동 해결

## 🚨 주의사항 및 면책조항

⚠️ **중요한 안내사항**

- 이 프로그램은 **교육 및 연구 목적**으로 개발되었습니다
- 암호화폐 투자는 **고위험 투자**로 원금 손실 가능성이 있습니다
- 과거 백테스팅 결과가 미래 수익을 보장하지 않습니다
- 실제 거래 전 충분한 테스트와 검증을 권장합니다
- **모든 투자 결정과 그 결과에 대한 책임은 사용자에게 있습니다**

### 보안 권장사항
- API 키는 읽기 전용 또는 필요한 최소 권한만 부여
- 정기적인 API 키 교체
- 초기에는 소액으로 테스트 운영
- VPN 사용 및 안전한 네트워크 환경에서 실행

## 🔄 업데이트 및 유지보수

### 정기 업데이트 항목
- 빗썸 API 변경사항 반영
- 새로운 기술적 지표 추가
- 성능 최적화 및 버그 수정
- 보안 패치 적용

### 백업 권장사항
- `config/` 폴더 정기 백업
- `data/` 폴더 거래 내역 백업
- 중요 설정 파일 버전 관리

## 📞 지원 및 문의

- **버그 신고**: GitHub Issues
- **기능 제안**: GitHub Discussions
- **사용법 문의**: 프로젝트 Wiki 참조

## 📄 라이선스

이 프로젝트는 교육 목적으로 제공되며, 사용에 따른 모든 책임은 사용자에게 있습니다.

---

⭐ **이 프로젝트가 도움이 되셨다면 GitHub 스타를 눌러주세요!**

💡 **더 나은 자동매매 시스템을 위한 여러분의 피드백을 환영합니다.**

📈 **안전하고 수익성 있는 투자 되시기 바랍니다!**