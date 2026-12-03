# MQTT Triage：Home Assistant 连不上 MQTT，先查哪一步？

[English README](README.md) · [MIT 许可](LICENSE)

**Broker 没启动、端口不通，还是认证被拒绝？** 把同一次连接的三个观察值填进去，工具会给出有证据的判断和下一项检查。证据不足时，它会明确说不知道，不让你靠重启碰运气。

## 跑个例子

需要 Python 3.10+，不用装第三方包。克隆后可离线运行，不需要 API Key。

~~~sh
git clone https://github.com/weei-9527/mqtt-triage.git
cd mqtt-triage
python3 mqtt_triage.py examples/auth_rejected.json
~~~

这个样例里，TCP 能通，MQTT 明确拒绝认证。下一步是核对 HA 的 MQTT 凭据与 Broker 的监听器认证设置，先不用重启。

| 样例 | 能看出什么 |
| --- | --- |
| [Broker 停止](examples/broker_stopped.json) | 优先看服务状态和启动日志。 |
| [网络不通](examples/network_path.json) | Broker 在运行，但客户端访问不到 TCP 端口。 |
| [TCP 通但 MQTT 超时](examples/tcp_ok_mqtt_times_out.json) | 单凭超时，无法判断是网络还是认证出错。 |
| [观察互相矛盾](examples/contradiction.json) | 输出证据不足，不强行归因。 |

## 离线和模型模式

默认是规则基线，不联网。想比较模型表现，可以按[英文说明](README.md#optional-model-mode)配置兼容接口，加 `--live`。模型只收固定枚举值，不收日志原文或密码。工具不连你的 Broker，不执行修复命令，也不检查订阅和消息投递。

~~~sh
python3 -m unittest -v
python3 eval_cases.py
~~~

遇到工具还分不清的故障？欢迎[提一个案例](https://github.com/weei-9527/mqtt-triage/issues)：三个观察值、预期结论，以及你怎么确认原因的。不要贴真实 IP、主机名、账号密码或日志原文。
