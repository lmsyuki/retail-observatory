# 零售观察：交互式数据可视化应用

使用 Streamlit、Pandas 和 Plotly 制作的中文零售数据分析应用，对应数据可视化课程的五类数据。启动即可使用内置的 5,840 行模拟数据，无需 API 密钥或外部数据服务。

## 功能

- 内置全年教学示例，可上传 UTF-8 或 GB18030 编码的 CSV。
- 日期、地区、品类筛选，所有指标和图表联动。
- 销售额、毛利、订单量和综合毛利率。
- 时间折线、7 日移动平均、月度星期热图。
- 环形图、百分比堆叠柱形、交互散点图。
- 中文评论关键词提及计数、评论检索、平行坐标多维比较。
- 筛选结果导出，CSV 数据校验，空数据与零分母处理。

## 本地运行

建议 Python 3.13。在本目录打开终端，执行：

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

浏览器打开终端显示的 Local URL。Windows 下也可双击 `启动应用.bat`，脚本在项目内创建虚拟环境并安装依赖。首次启动需要联网安装。

## GitHub 和 Streamlit Community Cloud 部署

1. 在自己的 GitHub 账号中新建仓库，例如 `retail-observatory`。
2. 将本目录的文件上传到仓库根目录，保留 `app.py`、`analytics.py`、`requirements.txt` 和 `.streamlit/config.toml`。不要上传本地虚拟环境。
3. 登录 [Streamlit Community Cloud](https://share.streamlit.io/)，选择创建应用并连接该 GitHub 仓库。
4. Branch 选择代码所在分支，Main file path 填写 `app.py`，在高级设置中选择 Python 3.13。
5. 部署完成后打开应用的 HTTPS 地址，确认图表能够加载，复制该地址提交作业。

官方说明：https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## CSV 格式

```csv
日期,地区,品类,销售额,成本,订单量,评论
2025-01-01,华东,数码家电,4800,3200,10,质量很好，物流很快
2025-01-01,华南,食品饮料,1640,1100,20,包装完整，价格实惠
```

除「评论」外均为必需列。金额单位为人民币元，金额非负，订单量为非负整数。日期、地区和品类的重复键保留并提示，不擅自删除。请不要同时导入订单明细行与汇总行。可从应用「数据与说明」页下载完整示例。上传上限 10 MB、100,000 行。

## 指标和分析限制

- 毛利是销售额减成本，不是净利润。综合毛利率按总额计算，不取各行毛利率的平均值。
- 时间热图使用已观测日期的日均金额，缺失日期不当作零。边缘月份可能不完整。
- 评论分析按预设词典进行字面匹配，每条记录对一个词最多贡献一次，不做情感模型推断。
- 散点图超过 5,000 点时固定随机抽样，并在图上方提示。其他统计使用全部筛选数据。
- 平行坐标每条线是一个地区品类组合，各轴量纲不同。
- 示例数据、评论和促销波动均由程序生成，不能用于真实业务结论。
- 上传数据不写入磁盘，不发送到第三方分析接口。部署到云端后，文件由托管服务器处理。

## 项目结构

```text
app.py                    页面、交互和可视化
analytics.py              模拟数据、校验、汇总、导出
requirements.txt          生产依赖
.streamlit/config.toml    主题与上传大小
tests/test_analytics.py   数据逻辑测试
tests/test_app.py         Streamlit 页面交互测试
```

## 验证

```bash
python -m pip install pytest
python -m pytest -q
```
