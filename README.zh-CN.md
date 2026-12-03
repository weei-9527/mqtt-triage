# MQTT Triage：有证据的 MQTT 故障分诊

Home Assistant 连不上 MQTT 时，先别靠重启碰运气。输入三项观察：Broker 进程状态、从 HA 到 Broker 端口的 TCP 连通情况、MQTT CONNECT 的返回结果。工具会给出初步分类、引用的证据和下一项验证建议。信息不足时允许回答「证据不足」。

```sh
python3 mqtt_triage.py examples/auth_rejected.json
python3 eval_cases.py
python3 -m unittest -v
```

需要 Python 3.10 或更高版本，不需要装第三方包。默认是**离线规则基线**，不会联网。供模型测试时，按英文 README 配置兼容接口，再加 `--live`。模型只收到固定枚举值，不接收日志原文或密码。工具不会在 HA、NAS 或 MQTT Broker 上执行命令。

**自己动手的一步：**复制一个样例，把 TCP 设为 `unreachable`，同时保留 `auth_rejected`。解释为什么它们在同一次连接上相互矛盾，然后跑一遍看看工具会不会拒绝强行归因。把这条额外的矛盾样例加进评测，比再接一个模型更有价值。
