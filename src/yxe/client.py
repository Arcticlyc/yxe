from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import requests
from loguru import logger


@dataclass
class Person:
    id: int
    tenantId: int
    selFlag: int
    nickName: str  # 昵称
    name: str  # 姓名
    code: str
    phone: str  # 电话
    sex: str  # 性别
    identity: str  # 身份证
    authQOpenId: str  # 授权openid
    addTime: str  # 注册时间
    updateTime: str  # 更新时间


@dataclass
class Member:
    member: Person
    houseId: int  # 房屋id
    houseNo: str  # 房号
    floorName: str  # 楼层
    bedId: int  # 床位号
    canFingerprint: int  # 是否支持指纹: 0-不支持 1-支持
    freezeMoney: float  # 押金


class YXE:
    API_URLS = {
        "get_balance": "https://api.yx2flat.com/flats-fee/account/balance/v1/getAccountBalance",
        "get_bill": "https://api.yx2flat.com/flats-fee/member/account/v1/pagelist",
        "get_paid_bill": "https://api.yx2flat.com/flats-fee/member/account/v2/getPaidBillListByMemberId",
        "open_door_by_remote": "https://dorm.yx2flat.com/api/flats-device/device/lock/v2/openDoorByRemote",
        "get_member": "https://dorm.yx2flat.com/api/flats-applet/member/v1/getMember",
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

    def _fetch_member(self) -> Member:
        """实际发起请求获取用户信息，供 member 属性内部调用。"""
        response = self.session.get(
            self.get_api_url(command="get_member"), headers=self.headers
        )
        resp = response.json()
        if resp.get("code") != 200:
            logger.error(f"获取用户信息失败：{resp.get('msg')}")
            raise ValueError(f"获取用户信息失败：{resp.get('msg')}")

        house_data = resp.get("data")
        member_data = house_data.get("member")

        person = Person(
            id=member_data.get("id"),
            tenantId=member_data.get("tenantId"),
            selFlag=member_data.get("selFlag"),
            nickName=member_data.get("nickName"),
            name=member_data.get("name"),
            code=member_data.get("code"),
            phone=member_data.get("phone"),
            sex=member_data.get("sex").get("desc"),
            identity=member_data.get("identity"),
            authQOpenId=member_data.get("authQOpenId"),
            addTime=member_data.get("addTime"),
            updateTime=member_data.get("updateTime"),
        )

        return Member(
            member=person,
            houseId=house_data.get("houseId"),
            houseNo=house_data.get("houseNo"),
            floorName=house_data.get("floorName"),
            bedId=house_data.get("bedId"),
            canFingerprint=house_data.get("canFingerprint"),
            freezeMoney=house_data.get("freezeMoney"),
        )

    def get_member(self) -> Member:
        """强制刷新并返回用户信息（会清除缓存重新请求）。"""
        self._member = self._fetch_member()
        return self._member
