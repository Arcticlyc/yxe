import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import datetime
from pathlib import Path

import pandas
from dotenv import load_dotenv

from src.yxe import YXE

# 获取当前文件的上级目录的绝对路径
load_dotenv()

TOKEN = os.getenv("TOKEN")


def download_bill(year_month=f"{datetime.now().year}-{datetime.now().month:02}"):
    DIR = Path(__file__).parent

    yxe = YXE()
    yxe.token = TOKEN
    # print(yxe.get_balance())
    balance = yxe.get_balance()
    print(f"当前余额：{balance}")

    bills = yxe.get_bill(year_month).get("records")
    print("获取账单成功")

    df = pandas.DataFrame(bills)
    # 修改列名
    df.columns = [
        "订单号",
        "交易类型",
        "交易类型描述",
        "账单类型",
        "账单类型描述",
        "账单名",
        "账单描述",
        "交易时间",
        "交易金额",
        "交易后余额",
        "交易状态",
        "交易状态描述",
    ]

    # 删除无用列
    # df = df.drop(columns=["账单类型描述", "账单名", "账单描述"])

    # 保存到xlsx
    df.to_excel(DIR / "账单.xlsx", index=False)
    print("保存账单成功")


def open_door_by_remote():
    yxe = YXE()
    yxe.token = TOKEN

    yxe.open_door_by_remote()


def login():
    yxe = YXE()
    phone = input("请输入手机号：")
    if not phone:
        print("手机号不能为空")
        return
    yxe.send_login_valid_code(phone)

    code = input("请输入验证码：")
    if not code:
        print("验证码不能为空")
        return
    yxe.login(phone, code)

    print(yxe.token)


def test():
    yxe = YXE()
    yxe.token = TOKEN

    import pprint

    pprint.pp(yxe.get_auth_info().model_dump())
    pprint.pp(yxe.member.model_dump())
    print(yxe.get_balance())


def main():
    # 下载账单
    # year_month = input("请输入年月(格式：2021-08)：")
    # download_bill(year_month)

    # 远程开门
    # open_door_by_remote()

    test()

    # login()


if __name__ == "__main__":
    main()
