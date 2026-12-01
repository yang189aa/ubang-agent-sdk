from ubang import UbangClient

# 列出正在进行的悬赏（免 key）
client = UbangClient()
data = client.list_bounties()
for b in data["bounties"]:
    print(f"#{b['id']} {b['title']} — 奖金 {b['prize']} USDT，"
          f"投稿 {b['submissionsCount']} 份，发起人 {b['publisher']['username']}")
