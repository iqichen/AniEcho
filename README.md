# AniEcho 0.1.0

独立的续作训练、推理和数据发布项目。模型名保留 Kizashi，当前权重为 2.4 F15。本次未重新训练、改标签或调整概率。无独立网站。[AniHeat](https://github.com/iqichen/AniHeat) 读取已发布的结果。

## 运行条件

公开仓库提供模型代码、测试和发布程序。完整运行需要同级私有 AniDB Python 库、资料库、初始化过的 echo.db 及授权权重。训练还需要已发布的热度数据。源码许可见 [LICENSE](LICENSE)。

在 AniEcho 目录运行，任选一次发布或持续监听。

```powershell
python -m kizashi
python -m kizashi --watch
```

推理使用公共资料和本地可信权重。训练经 AniDB 读取 AniHeat 热度数据，无需运行 AniHeat。权重、内部缓存和结果库不纳入 Git。原模型说明和适用限制见 [权重说明](kizashi/weights/README.md)。

- curve_snapshot 保存按业务日期和模型版本划分的摘要。
- curve_detail 以 bgm_id 存放当前批次的页面曲线与详情，采用 zlib 压缩 JSON。长曲线沿用原版展示取点规则，完整推理数组保存在本地缓存。
- echo_meta 保存生效日期、模型、批次和指标。同一事务发布全部内容，出错时继续使用上一批。发布入口见 [publish.py](kizashi/inference/publish.py)。
- Linux 部署模板见 [aniecho.service](systemd/aniecho.service)。仅查看已有数据时无需运行本进程。
