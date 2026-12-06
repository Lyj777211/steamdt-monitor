name: SteamDT Monitor

on:
  schedule:
    # 每 30 分钟运行一次（UTC时间，这里的 30 代表每小时的 30 分）
    - cron: '30 * * * *'
  workflow_dispatch: {} # 允许你手动点击测试

permissions:
  contents: write # 允许自动把数据库文件保存回仓库

jobs:
  run-monitor:
    runs-on: ubuntu-latest
    steps:
      - name: 拉取仓库代码
        uses: actions/checkout@v4

      - name: 配置 Python 环境
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: 安装依赖包
        run: pip install requests python-dotenv

      - name: 运行监控脚本
        env:
          STEAMDT_API_KEY: ${{ secrets.STEAMDT_API_KEY }}
          STEAMDT_API_KEY_2: ${{ secrets.STEAMDT_API_KEY_2 }}
          DINGTALK_WEBHOOK_URL: ${{ secrets.DINGTALK_WEBHOOK_URL }}
        run: python monitor.py

      - name: 保存去重记录（数据库文件）
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git add steamdt_prices.db
          git diff --cached --quiet || git commit -m "更新告警记录"
          git push
