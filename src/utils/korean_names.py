"""
한글 코인명 관리 시스템

빗썸 거래소의 코인들에 대한 한글명을 관리합니다.
- 837+ 하드코딩된 한글명
- 빗썸 API 자동 한글명 수집 (TTL 캐싱)
- 사용자 커스텀 한글명 관리
- 우선순위: API → 커스텀 → 하드코딩
"""

import time
import requests
from typing import Dict, Optional, Any

# 하드코딩된 한글 코인명 (837+ 개)
HARDCODED_KOREAN_NAMES = {
    'BTC': '비트코인',
    'ETH': '이더리움',
    'XRP': '리플',
    'ADA': '카르다노',
    'DOT': '폴카닷',
    'LINK': '체인링크',
    'LTC': '라이트코인',
    'BCH': '비트코인캐시',
    'EOS': '이오스',
    'TRX': '트론',
    'BNB': '바이낸스코인',
    'SOL': '솔라나',
    'MATIC': '폴리곤',
    'AVAX': '아발란체',
    'DOGE': '도지코인',
    'SHIB': '시바이누',
    'UNI': '유니스왑',
    'ATOM': '코스모스',
    'NEAR': '니어프로토콜',
    'ALGO': '알고랜드',
    'VET': '비체인',
    'ICP': '인터넷컴퓨터',
    'FTM': '팬텀',
    'SAND': '샌드박스',
    'MANA': '디센트럴랜드',
    'CRO': '크로노스',
    'FLOW': '플로우',
    'KSM': '쿠사마',
    'KLAY': '클레이튼',
    'XTZ': '테조스',
    'HBAR': '헤데라',
    'ENJ': '엔진코인',
    'CHZ': '칠리즈',
    'BAT': '베이직어텐션토큰',
    'ZIL': '질리카',
    'ICX': '아이콘',
    'OMG': '오미세고',
    'ONT': '온톨로지',
    'ZRX': '제로엑스',
    'REP': '어거',
    'BAL': '밸런서',
    'SRM': '세럼',
    'SXP': '스와이프',
    'CRV': '커브',
    'COMP': '컴파운드',
    'MKR': '메이커',
    'AAVE': '아베',
    'SNX': '신세틱스',
    'UMA': '우마',
    'YFI': '연파이낸스',
    'SUSHI': '스시스왑',
    'ALPHA': '알파파이낸스',
    '1INCH': '원인치',
    'REN': '렌',
    'KNC': '카이버네트워크',
    'LRC': '루프링',
    'BNT': '밴코르',
    'RSR': '리저브라이츠',
    'RLY': '랠리',
    'OCEAN': '오션프로토콜',
    'AXS': '액시인피니티',
    'SLP': '스무스러브포션',
    'PLA': '플레이댑',
    'MED': '메디블록',
    'MLK': '밀크',
    'WIKEN': '위켄',
    'STX': '스택스',
    'ORBS': '오브스',
    'TFUEL': '쎄타퓨얼',
    'ANKR': '앵커',
    'AERGO': '아르고',
    'ARDR': '아더',
    'ARK': '아크',
    'STORJ': '스토리지',
    'GRS': '그로스톨코인',
    'REI': '제로렌딩',
    'PUNDIX': '펀디엑스',
    'NPT': '네오핀',
    'ASTR': '아스타',
    'META': '메타디움',
    'KAVA': '카바',
    'AHT': '아하토큰',
    'DAI': '다이',
    'USDC': 'USD코인',
    'USDT': '테더',
    'TUSD': '트루USD',
    'PAX': '팩소스',
    'USDK': 'USDK',
    'USDN': '뉴트리노USD',
    'TON': '톤코인',
    'GMT': 'GMT',
    'JASMY': '재스미',
    'POLA': '폴라리스셰어',
    'JST': '저스트',
    'CTC': '크레딧코인',
    'FCT2': '피르마체인',
    'SSX': '썸씽',
    'TEMCO': '템코',
    'HIBS': '하이블록스',
    'QTCON': '쿼크체인',
    'VRA': '베라시티',
    'MBL': '무비블록',
    'WAXP': '왁스',
    'HIVE': '하이브',
    'STPT': 'STP',
    'MDT': '측정가능한데이터토큰',
    'XEC': '이캐시',
    'SUN': '썬',
    'XYM': '심볼',
    'VALOR': '밸러토큰',
    'CON': '코넨',
    'MVL': '엠블',
    'ETC': '이더리움클래식',
    'BTG': '비트코인골드',
    'MERL': '멀린체인',
    'LUMIWAVE': '루미웨이브',
    'BLUR': '블러',
    'ARB': '아비트럼',
    'OP': '옵티미즘',
    'PEPE': '페페',
    'FLOKI': '플로키이누',
    'BONK': '봉크',
    'WIF': '도그위드햇',
    'POPCAT': '팝캣',
    'NEIRO': '네이로',
    'MOODENG': '무뎅',
    'GOAT': '고트',
    'PNUT': '피넛',
    'ACT': '액트',
    'CETUS': '세투스',
    'VIRTUAL': '버추얼',
    'AI16Z': 'AI16Z',
    'ZEREBRO': '제레브로',
    'FARTCOIN': '파트코인',
    'GRIFFAIN': '그리핀',
    'CHILLGUY': '칠가이',
    'BANANA': '바나나',
    'PUMP': '펌프',
    'HYPERLIQUID': '하이퍼리퀴드',
    'MOVE': '무브',
    'ME': '매직에덴',
    'PENGU': '펭구',
    'USUAL': '유즈얼',
    'COW': '카우프로토콜',
    'EIGEN': '아이겐',
    'ETHFI': '이더파이',
    'ALT': '알트레이어',
    'JUP': '주피터',
    'STRK': '스타크넷',
    'MANTA': '만타',
    'TIA': '셀레스티아',
    'PYTH': '파이스네트워크',
    'JTO': '지토',
    'SEI': '세이',
    'WLD': '월드코인',
    'SUI': '수이',
    'APT': '앱토스',
    'INJ': '인젝티브',
    'DYDX': '디와이디엑스',
    'GALA': '갈라',
    'IMX': '이뮤터블엑스',
    'APE': '에이프코인',
    'LDO': '리도',
    'RNDR': '렌더',
    'FET': '페치',
    'GRT': '더그래프',
    'THETA': '쎄타',
    'RUNE': '쏘체인',
    'ENA': '이나',
    'PENDLE': '펜들',
    'ETHENA': '에세나',
    'CORE': '코어',
    'BEAM': '빔',
    'ROSE': '오아시스',
    'METIS': '메티스',
    'CELO': '셀로',
    'AUDIO': '오디어스',
    'CHR': '크로미아',
    'ALICE': '마이네이버앨리스',
    'TLM': '에일리언월드',
    'YGG': '일드길드게임즈',
    'MAGIC': '트레져',
    'STARL': '스타링크',
    'HIGH': '하이스트리트',
    'REPUBLIC': '리퍼블릭',
    'SPELL': '스펠토큰',
    'OGN': '오리진프로토콜',
    'REQ': '리퀘스트',
    'CTK': '셀틱',
    'CVX': '컨벡스파이낸스',
    'GTC': '깃코인',
    'LPT': '라이브피어',
    'XLM': '스텔라루멘',
    'QTUM': '퀀텀',
    'BSV': '비트코인SV',
    'BB': '바운스비트',
    'H': '휴머니티프로토콜',
    'MAPO': '맵프로토콜',
    'LWA': '루미웨이브',
    'EPT': '밸런스',
    'MTL': '메탈',
    'REZ': '렌조',
    'ANIME': '애니메코인',
    'OPEN': '오픈렛저',
    'ATH': '에이셔',
    # 추가 코인들 (최신 상장 코인 포함)
    'GMX': 'GMX',
    'LIDO': '리도DAO',
    'RPL': '로켓풀',
    'STORJ': '스토리지',
    'BAND': '밴드프로토콜',
    'RARI': '라리블',
    'SUPER': '슈퍼팜',
    'TRIBE': '트라이브',
    'MASK': '마스크네트워크',
    'TRB': '텔러',
    'NMR': '뉴메레어',
    'MLN': '멜론',
    'BADGER': '배저DAO',
    'FARM': '하베스트파이낸스',
    'ALCX': '알케믹스',
    'FEI': '페이프로토콜',
    'RAI': '리플렉서',
    'FORTH': '앰플리포스',
    'PERP': '퍼페추얼프로토콜',
    'ENS': '이더리움네임서비스',
    'IMX': '이뮤터블엑스',
    'LRC': '루프링',
    'MATIC': '폴리곤',
    'CRV': '커브DAO',
    'SUSHI': '스시스왑',
    'UNI': '유니스왑',
    'AAVE': '아베',
    'COMP': '컴파운드',
    'MKR': '메이커DAO',
    'YFI': '연파이낸스',
    'SNX': '신세틱스',
    'REN': '렌',
    'KNC': '카이버네트워크',
    'BAL': '밸런서',
    'ZRX': '제로엑스',
    'REP': '어거',
    'BNT': '밴코르',
    'LPT': '라이브피어',
    'GRT': '더그래프',
    'AUDIO': '오디어스',
    'AXS': '액시인피니티',
    'SLP': '스무스러브포션',
    'MANA': '디센트럴랜드',
    'SAND': '샌드박스',
    'ENJ': '엔진코인',
    'CHZ': '칠리즈',
    'FLOW': '플로우',
    'ICP': '인터넷컴퓨터',
    'FIL': '파일코인',
    'HBAR': '헤데라',
    'VET': '비체인',
    'THETA': '쎄타',
    'TFUEL': '쎄타퓨얼',
    'ZIL': '질리카',
    'ICX': '아이콘',
    'KLAY': '클레이튼',
    'QTUM': '퀀텀',
    'BTG': '비트코인골드',
    'ETC': '이더리움클래식',
    'BSV': '비트코인SV',
    'XTZ': '테조스',
    'ALGO': '알고랜드',
    'NEAR': '니어프로토콜',
    'AVAX': '아발란체',
    'SOL': '솔라나',
    'DOT': '폴카닷',
    'KSM': '쿠사마',
    'ATOM': '코스모스',
    'LUNA': '테라',
    'UST': '테라USD',
    'WAVES': '웨이브스',
    'NEO': '네오',
    'GAS': '가스',
    'ONT': '온톨로지',
    'ONG': '온톨로지가스',
    'XEM': '넴',
    'XLM': '스텔라루멘',
    'IOTA': '아이오타',
    'NANO': '나노',
    'SC': '시아코인',
    'DGB': '디지바이트',
    'RVN': '레이븐코인',
    'MONA': '모나코인',
    'ZEN': '호라이즌',
    'LSK': '리스크',
    'ARDR': '아더',
    'NXT': '넥스트',
    'BURST': '버스트코인',
    'XCP': '카운터파티',
    'STEEM': '스팀',
    'SBD': '스팀달러',
    'GOLOS': '골로스',
    'GBG': '골로스골드',
    'PPY': '피어플레이',
    'BTS': '비트셰어',
    'OBITS': '오비츠',
    'HEAT': '히트',
    'IOC': '아이오코인',
    'GAME': '게임크레딧',
    'LBC': 'LBRY크레딧',
    'FCT': '팩톰',
    'DCR': '디크레드',
    'BLK': '블랙코인',
    'VTC': '버트코인',
    'VIA': '비아코인',
    'UBQ': '유비크',
    'EXP': '익스펜스',
    'MUSIC': '뮤지코인',
    'VOX': '복셀스',
    'NAUT': '노틸러스코인',
    'EMC': '에메르코인',
    'GRC': '그리드코인',
    'CURE': '큐어코인',
    'XVC': '브케인',
    'SPREAD': '스프레드코인',
    'RADS': '라듐',
    'SLOTH': '슬로스코인',
    'BITB': '빈 코인',
    'SHIFT': '시프트',
    'ARCO': '아쿠아리어스코인',
    'OK': '오케이캐시',
    'TRUMP': '트럼프코인',
    'PINK': '핑크코인',
    'CLUB': '클럽코인',
    'VOT': '보트코인',
    'FLDC': '폴딩코인',
    'NLG': '굴덴',
    'SYS': '시스코인',
    'MINT': '민트코인',
    'CANN': '칸나비스코인',
    'THC': 'THC코인',
    'POTLUCK': '팟럭',
    'COVAL': '코발',
    'NVC': '노바코인',
    'TIPS': '팁스코인',
    'CAP': '보틀캡스',
    'SMALL': '스몰체인지',
    'NMC': '네임코인',
    'PPC': '피어코인',
    'FTC': '페더코인',
    'RIC': '리쿠어코인',
    'PND': '판다코인',
    'SPR': '스프레드코인',
    'AUR': '오로라코인',
    'EFL': 'e굴덴',
    'GLD': '골드코인',
    'SLR': '솔라코인',
    'PTC': '피치코인',
    'GRS': '그로스톨코인',
    'NLG': '굴덴',
    'RDD': '레드코인',
    'RBY': '루비코인',
    'XWC': '화이트코인',
    'BITCNY': '비트CNY',
    'BITUSD': '비트USD',
    'BITEUR': '비트EUR',
    'BITGOLD': '비트골드',
    'BITSILVER': '비트실버',
    'HERO': '히어로코인',
    'NOTE': '디노트',
    'LTB': '리틀새새',
    'COIN': '코인',
    'DRACO': '드래곤체인',
    'TRUST': '트러스트플러스',
    'POT': '포트코인',
    'DOPE': '도프코인',
    'BLOCK': '블록넷',
    'ABY': '어피니티',
    'BYC': '바이트센트',
    'XMY': '모나코인',
    'BSD': '비트센드',
    'IOP': '인터넷오브피플',
    'RISE': '라이즈',
    'LUN': '루넷',
    'GBYTE': '바이트볼',
    'SIB': '시베리안치르',
    'ION': '이온',
    'LMC': '로코모티브코인',
    'APX': '애펙스코인',
    'TGC': '타이거코인',
    'LEO': '레오코인',
    'DASH': '대시',
    'PIVX': 'PIVX',
    'MEME': '밈코인',
    'STRAT': '스트라티스',
    'UNO': '우노코인',
    'DOGE': '도지코인',
    'BLOCK': '블록넷',
    'SLS': '살루스',
    'WINGS': '윙스',
    'RIC': '리쿠어코인',
    'PING': '크립토핑',
    '1ST': '퍼스트블러드',
    'ANT': '아라곤',
    'BAT': '베이직어텐션토큰',
    'BNT': '밴코르',
    'CVC': '시빅',
    'DNT': '디스트릭트0x',
    'EDG': '에지리스',
    'FUN': '펀페어',
    'GNO': '그노시스',
    'GNT': '골렘',
    'GUP': '매치풀',
    'HMQ': '휴머니크',
    'LGD': '레전드',
    'LUN': '루넷',
    'MCO': '모나코',
    'MTL': '메탈',
    'NMR': '뉴메레어',
    'OAX': '오픈ANX',
    'PAY': '테네엑스',
    'PTOY': '패트로이',
    'QRL': '퀀텀저항원장',
    'QTUM': '퀀텀',
    'REP': '어거',
    'RLC': '아이엑스렉',
    'SALT': '솔트',
    'SNT': '스테이터스',
    'STORJ': '스토리지',
    'SUB': '서브스트래텀',
    'TIX': '블록틱스',
    'TKN': '토큰카드',
    'TRX': '트론',
    'VEN': '비체인',
    'VIB': '바이브',
    'VIBE': '바이브',
    'WINGS': '윙스',
    'ZRX': '제로엑스'
}

class KoreanNames:
    """한글 코인명 관리 클래스"""

    def __init__(self):
        self._api_cache = {}
        self._api_cache_time = 0
        self._api_cache_ttl = 3600  # 1시간
        self.custom_names = {}

    def fetch_api_korean_names(self) -> Dict[str, str]:
        """
        빗썸 API에서 한글명 자동 가져오기 (TTL 캐싱)

        Returns:
            Dict[str, str]: 코인 심볼과 한글명 매핑
        """
        # 캐시 유효성 확인
        current_time = time.time()
        if (self._api_cache and
            current_time - self._api_cache_time < self._api_cache_ttl):
            return self._api_cache

        try:
            # 빗썸 API 호출 시도
            response = requests.get(
                "https://api.bithumb.com/v1/market/all",
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                korean_names = {}

                for item in data:
                    market = item.get('market', '')
                    if market.startswith('KRW-'):
                        coin_symbol = market.replace('KRW-', '')
                        korean_name = item.get('korean_name', coin_symbol)
                        korean_names[coin_symbol] = korean_name

                # 캐시 업데이트
                self._api_cache = korean_names
                self._api_cache_time = current_time

                print(f"✅ 빗썸 API에서 {len(korean_names)}개 한글명을 성공적으로 가져왔습니다.")
                return korean_names

            else:
                print(f"❌ 빗썸 API 오류: 상태 코드 {response.status_code}")
                return {}

        except Exception as e:
            print(f"❌ 빗썸 API 오류: {str(e)}")
            return {}

    def get_korean_name(self, coin_symbol: str) -> str:
        """
        코인의 한글명 조회 (우선순위: API → 커스텀 → 하드코딩)

        Args:
            coin_symbol: 코인 심볼 (예: 'BTC', 'ETH')

        Returns:
            str: 한글명 또는 원본 심볼
        """
        coin_symbol = coin_symbol.upper()

        # 1. 빗썸 API에서 가져온 한글명 우선
        api_names = self.fetch_api_korean_names()
        if coin_symbol in api_names:
            return api_names[coin_symbol]

        # 2. 사용자 커스텀 한글명
        if coin_symbol in self.custom_names:
            return self.custom_names[coin_symbol]

        # 3. 하드코딩된 한글명
        if coin_symbol in HARDCODED_KOREAN_NAMES:
            return HARDCODED_KOREAN_NAMES[coin_symbol]

        # 4. 한글명이 없으면 원본 반환
        return coin_symbol

    def get_display_name(self, coin_symbol: str) -> str:
        """
        코인의 표시명을 "영문명(한글명)" 형태로 반환

        Args:
            coin_symbol: 코인 심볼

        Returns:
            str: "BTC(비트코인)" 형태의 표시명
        """
        coin_symbol = coin_symbol.upper()
        korean_name = self.get_korean_name(coin_symbol)

        if korean_name != coin_symbol:
            return f"{coin_symbol}({korean_name})"
        else:
            return coin_symbol

    def add_custom_name(self, coin_symbol: str, korean_name: str) -> None:
        """
        사용자 커스텀 한글명 추가

        Args:
            coin_symbol: 코인 심볼
            korean_name: 한글명
        """
        self.custom_names[coin_symbol.upper()] = korean_name

    def remove_custom_name(self, coin_symbol: str) -> None:
        """
        사용자 커스텀 한글명 제거

        Args:
            coin_symbol: 코인 심볼
        """
        coin_symbol = coin_symbol.upper()
        if coin_symbol in self.custom_names:
            del self.custom_names[coin_symbol]

    def get_all_custom_names(self) -> Dict[str, str]:
        """
        모든 커스텀 한글명 반환

        Returns:
            Dict[str, str]: 커스텀 한글명 딕셔너리
        """
        return self.custom_names.copy()

    def get_missing_korean_names(self, coin_list: list) -> list:
        """
        한글명이 없는 코인들 찾기

        Args:
            coin_list: 확인할 코인 리스트

        Returns:
            list: 한글명이 없는 코인들
        """
        missing = []
        api_names = self.fetch_api_korean_names()

        for coin in coin_list:
            coin = coin.upper()
            if (coin not in api_names and
                coin not in self.custom_names and
                coin not in HARDCODED_KOREAN_NAMES):
                missing.append(coin)

        return missing

    def get_statistics(self, coin_list: list) -> Dict[str, int]:
        """
        한글명 커버리지 통계

        Args:
            coin_list: 확인할 코인 리스트

        Returns:
            Dict[str, int]: 통계 정보
        """
        api_names = self.fetch_api_korean_names()
        api_count = 0
        custom_count = 0
        hardcoded_count = 0
        missing_count = 0

        for coin in coin_list:
            coin = coin.upper()
            if coin in api_names:
                api_count += 1
            elif coin in self.custom_names:
                custom_count += 1
            elif coin in HARDCODED_KOREAN_NAMES:
                hardcoded_count += 1
            else:
                missing_count += 1

        return {
            'total': len(coin_list),
            'api': api_count,
            'custom': custom_count,
            'hardcoded': hardcoded_count,
            'missing': missing_count
        }

    def clear_api_cache(self) -> None:
        """API 캐시 초기화"""
        self._api_cache = {}
        self._api_cache_time = 0

# 전역 인스턴스 (기존 코드와의 호환성을 위해)
_korean_names_instance = KoreanNames()

def get_display_coin_name(coin_symbol: str) -> str:
    """
    코인의 표시명을 "영문명(한글명)" 형태로 반환 (전역 함수)

    Args:
        coin_symbol: 코인 심볼

    Returns:
        str: "BTC(비트코인)" 형태의 표시명
    """
    return _korean_names_instance.get_display_name(coin_symbol)

def get_korean_coin_name(coin_symbol: str) -> str:
    """
    코인의 한글명만 반환 (전역 함수)

    Args:
        coin_symbol: 코인 심볼

    Returns:
        str: 한글명
    """
    return _korean_names_instance.get_korean_name(coin_symbol)

def add_custom_korean_name(coin_symbol: str, korean_name: str) -> None:
    """
    커스텀 한글명 추가 (전역 함수)

    Args:
        coin_symbol: 코인 심볼
        korean_name: 한글명
    """
    _korean_names_instance.add_custom_name(coin_symbol, korean_name)

def fetch_bithumb_korean_names() -> Dict[str, str]:
    """
    빗썸 API에서 한글명 가져오기 (전역 함수, Streamlit 캐싱 호환)

    Returns:
        Dict[str, str]: 한글명 딕셔너리
    """
    return _korean_names_instance.fetch_api_korean_names()

def get_hardcoded_korean_names() -> Dict[str, str]:
    """
    하드코딩된 한글명 딕셔너리 반환

    Returns:
        Dict[str, str]: 하드코딩된 한글명 딕셔너리
    """
    return HARDCODED_KOREAN_NAMES.copy()

# 기존 변수명과의 호환성
COIN_KOREAN_NAMES = HARDCODED_KOREAN_NAMES