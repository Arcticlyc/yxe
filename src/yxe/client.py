from datetime import datetime
from typing import Any, Optional

import requests
from loguru import logger
from pydantic import BaseModel, Json, field_validator


# ========================
# ⭐ 通用 value-desc 结构
# ========================
class ValueDesc(BaseModel):
    value: int
    desc: str


class LockType(ValueDesc):
    detail: Optional[str] = None


class CanFingerprint(ValueDesc):
    pass


# ========================
# Person
# ========================
class Person(BaseModel):
    id: int
    tenantId: int
    selFlag: int
    nickName: str
    name: str
    code: str
    phone: str
    sex: str
    identity: str
    authQOpenId: str
    addTime: str
    updateTime: str

    @field_validator("sex", mode="before")
    @classmethod
    def parse_desc(cls, v):
        if isinstance(v, dict):
            return v.get("desc")
        return v


# ========================
# Member
# ========================
class Member(BaseModel):
    member: Person
    houseId: int
    houseNo: str
    floorName: str
    bedId: int
    canFingerprint: CanFingerprint
    freezeMoney: float


# ========================
# HxjAuthData
# ========================
class HxjAuthData(BaseModel):
    id: int
    lockId: int
    lockMac: str
    initFlag: str
    lockTag: str
    slaveType: int
    hardwareVersion: str
    firmwareVersion: str
    bleProtocolVersion: str
    appCmdSets: str
    aesKey: str
    adminAuthCode: str
    generalAuthCode: str
    tempAuthCode: str
    rfModuleType: int
    lockFunctionType: str
    maxUser: int
    rfModuleMac: str
    moduleFunction: str
    bleActiveTimes: int
    dataVersion: int
    createDate: int


# ========================
# ⭐ LockInfo（核心）
# ========================
class LockInfo(BaseModel):
    lockId: int
    macAddr: str
    lockType: LockType
    keyUserId: int

    keyId: Optional[int] = None
    adminAuthCode: Optional[str] = None
    tempAuthCode: Optional[str] = None
    generalAuthCode: Optional[str] = None
    tokenId: Optional[int] = None
    code: Optional[int] = None
    imei: Optional[int] = None
    deviceId: Optional[int] = None
    aesKey: Optional[str] = None
    tenantId: Optional[int] = None
    houseId: Optional[int] = None

    currentNum: Optional[int] = None
    maxNum: Optional[int] = None
    battery: Optional[Any] = None

    # 自动解析 JSON 字符串或 dict
    hxjAuthData: Optional[Json[HxjAuthData]] = None


class YXE:
    API_URLS = {
        "get_balance": "https://api.yx2flat.com/flats-fee/account/balance/v1/getAccountBalance",  # 获取余额
        "get_bill": "https://api.yx2flat.com/flats-fee/member/account/v1/pagelist",  # 获取账单
        "get_paid_bill": "https://api.yx2flat.com/flats-fee/member/account/v2/getPaidBillListByMemberId",  # 获取已缴账单
        "open_door_by_remote": "https://dorm.yx2flat.com/api/flats-device/device/lock/v2/openDoorByRemote",  # 远程开门
        "get_member": "https://dorm.yx2flat.com/api/flats-applet/member/v1/getMember",  # 获取用户信息
        "get_auth_info": "https://dorm.yx2flat.com/api/flats-device/device/lock/v1/getAuthInfo",  # 获取蓝牙开门信息
        "send_login_valid_code": "https://dorm.yx2flat.com/api/authq/sms/sendLoginValidCode",
        "login": "https://dorm.yx2flat.com/api/authq/wx/v1/emp/phone/login",
    }

    def __init__(self, token=""):
        self.token = token
        self.session = requests.Session()
        self._member: Optional[Member] = None

    @property
    def token(self):
        return self._token

    @token.setter
    def token(self, value):
        self._token = value
        # token 变更时清除缓存，下次访问 member 时重新获取
        self._member = None

    @property
    def member(self) -> Member:
        if self._member is None:
            self._member = self._fetch_member()
        return self._member

    @property
    def headers(self):
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090b19)XWEB/11159",
            "qianl": "qianl",
            "Authorization": f"Bearer {self.token}",
            "Referer": "https://h5.yx2flat.com/",
        }

    def get_api_url(self, command: str) -> str:
        if command not in self.API_URLS:
            raise ValueError(f"Invalid command: {command}")
        return self.API_URLS[command]

    def send_login_valid_code(self, phone: str):
        data = {"phone": phone}
        response = self.session.post(
            self.get_api_url(command="send_login_valid_code"),
            json=data,
            headers=self.headers.update(
                {"Authorization": "Bearer "}
            ),  # 清空Authorization中的token
        )
        resp = response.json()
        if resp.get("code") == 200:
            logger.info({resp.get("msg")})
            return True
        logger.error(f"发送登录验证码失败：{resp.get('msg')}")

    def login(self, phone: str, validCode: str):
        data = {
            "proId": "3",
            "phone": phone,
            "validCode": validCode,
            "ver": "6.0.24",
            "browser": "mozilla/5.0 (windows nt 10.0; win64; x64) applewebkit/537.36 (khtml, like gecko) chrome/145.0.0.0 safari/537.36",
        }
        response = self.session.post(
            self.get_api_url(command="login"),
            json=data,
            headers=self.headers.update(
                {"Authorization": "Bearer "}
            ),  # 清空Authorization中的token
        )
        resp = response.json()
        if resp.get("code") == 200:
            logger.info(resp.get("msg"))
            token = resp.get("data").get("token")
            self.token = token
            return True
        logger.error(f"登录失败：{resp.get('msg')}")

    def _fetch_member(self) -> Member:
        """实际发起请求获取用户信息，供 member 属性内部调用。"""
        response = self.session.get(
            self.get_api_url(command="get_member"), headers=self.headers
        )
        resp = response.json()
        if resp.get("code") != 200:
            logger.error(f"获取用户信息失败：{resp.get('msg')}")
            raise ValueError(f"获取用户信息失败：{resp.get('msg')}")

        return Member.model_validate(resp.get("data"))

    def get_member(self) -> Member:
        """强制刷新并返回用户信息（会清除缓存重新请求）。"""
        self._member = self._fetch_member()
        return self._member

    def get_balance(self):
        payload = {
            "memberId": self.member.member.id,
            "tenantId": self.member.member.tenantId,
        }

        response = self.session.post(
            self.get_api_url(command="get_balance"), json=payload, headers=self.headers
        )
        resp = response.json()
        if resp.get("code") != 200:
            logger.error(f"获取余额失败：{resp.get('msg')}")
            return resp
        balance = resp.get("data").get("accountBalance")
        if balance in (None, "", "0"):
            balance = resp.get("data").get("walletBalance")
        return balance

    def get_bill(self, month_date=f"{datetime.now().year}-{datetime.now().month:02}"):
        payload = {
            "num": 1,
            "size": 500,
            "query": {
                "monthDate": month_date,
                "dayDate": "",
                "tradType": "",
                "memberId": self.member.member.id,
            },
        }

        response = self.session.post(
            self.get_api_url(command="get_bill"), json=payload, headers=self.headers
        )
        resp = response.json()
        if resp.get("code") == 200:
            return resp.get("data")
        logger.error(f"获取账单失败：{resp.get('msg')}")
        return resp

    def get_paid_bill(self):
        payload = {"memberId": self.member.member.id, "payState": 1}

        response = requests.post(
            self.get_api_url(command="get_paid_bill"),
            json=payload,
            headers=self.headers,
        )
        resp = response.json()
        if resp.get("code") == 200:
            return resp.get("data")
        logger.error(f"获取已缴账单失败：{resp.get('msg')}")
        return resp

    def open_door_by_remote(self):
        data = {"houseId": self.member.houseId, "houseType": 2}
        response = self.session.post(
            self.get_api_url(command="open_door_by_remote"),
            json=data,
            headers=self.headers,
        )
        resp = response.json()
        if resp.get("code") == 200:
            return True
        logger.error(f"远程开门失败：{resp.get('msg')}")

    def get_auth_info(self) -> Optional[LockInfo]:
        data = {
            "houseId": self.member.houseId,
            "optId": self.member.member.tenantId,
            "type": 1,
            "houseType": 2,
        }
        response = self.session.post(
            self.get_api_url(command="get_auth_info"), json=data, headers=self.headers
        )
        resp = response.json()
        if resp.get("code") == 200:
            return LockInfo.model_validate(resp.get("data"))
        logger.error(f"获取蓝牙开门信息失败：{resp.get('msg')}")
