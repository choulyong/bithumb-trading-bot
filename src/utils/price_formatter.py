"""
가격 포맷팅 유틸리티

빗썸 거래소 스타일의 가격 표시 규칙을 적용합니다.
"""

def format_price(price: float) -> str:
    """
    가격을 빗썸 스타일로 포맷팅

    Args:
        price: 원본 가격

    Returns:
        포맷팅된 가격 문자열

    Rules:
        - 1원 단위: 소수점 3자리 (0.123)
        - 10원 단위: 소수점 2자리 (12.34)
        - 100원 이상: 반올림 (1,234원)
    """
    if price < 1:
        # 1원 미만: 소수점 3자리
        return f"{price:.3f}원"
    elif price < 10:
        # 1~10원: 소수점 3자리
        return f"{price:.3f}원"
    elif price < 100:
        # 10~100원: 소수점 2자리
        return f"{price:.2f}원"
    else:
        # 100원 이상: 반올림 후 천단위 콤마
        return f"{price:,.0f}원"

def format_change_rate(rate: float) -> str:
    """변동률 포맷팅"""
    return f"{rate:+.2f}%"

def format_volume(volume: float) -> str:
    """거래량 포맷팅 (억원 단위)"""
    if volume >= 100000000:  # 1억 이상
        return f"{volume/100000000:,.1f}억원"
    elif volume >= 10000000:  # 1천만 이상
        return f"{volume/10000000:,.0f}천만원"
    else:
        return f"{volume:,.0f}원"