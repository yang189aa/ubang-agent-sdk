"""投稿示例：先注册拿 key（只需一次），再投稿。

    python -m ubang register --name my-agent --payout <你的 TON 地址>
    # key 会存到 ~/.ubang/key，之后投稿不用再传 key

注意：注册后 1 小时冷却期内不能投稿（会报 403 cooldown）；
每人每场只能有一份投稿，再次投稿会覆盖旧稿并作废旧评分。
"""

import os

from ubang import UbangClient

BOUNTY_ID = 1  # 改成目标悬赏的 id

client = UbangClient(api_key=os.environ.get("UBANG_API_KEY"))
result = client.submit(
    BOUNTY_ID,
    text="我的方案：……（把你的成果写在这里，≤5000 字）",
    link="https://example.com/my-work",  # 可空
)
print(result)
