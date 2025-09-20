"""
API 설정 관리자

빗썸 API 키, 시크릿, 기타 설정들을 관리합니다.
"""

import os
from dotenv import load_dotenv
from typing import Optional

# .env 파일 로드
load_dotenv()

class APIConfig:
    """API 설정 관리 클래스"""

    def __init__(self):
        self.api_key = os.getenv('BITHUMB_API_KEY', '')
        self.secret_key = os.getenv('BITHUMB_API_SECRET', '')
        self.base_url = "https://api.bithumb.com"
        self.timeout = 30

    def validate_credentials(self) -> bool:
        """API 자격증명 유효성 검사"""
        return bool(self.api_key and self.secret_key)

    def get_headers(self) -> dict:
        """API 요청 헤더 생성"""
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

    def update_credentials(self, api_key: str, secret_key: str) -> None:
        """API 자격증명 업데이트"""
        self.api_key = api_key
        self.secret_key = secret_key

        # 환경변수도 업데이트
        os.environ['BITHUMB_API_KEY'] = api_key
        os.environ['BITHUMB_API_SECRET'] = secret_key

    def is_configured(self) -> bool:
        """API가 설정되어 있는지 확인"""
        return self.validate_credentials()

    def get_api_status(self) -> dict:
        """API 상태 정보 반환"""
        return {
            'configured': self.is_configured(),
            'api_key_length': len(self.api_key) if self.api_key else 0,
            'secret_key_length': len(self.secret_key) if self.secret_key else 0,
            'base_url': self.base_url
        }