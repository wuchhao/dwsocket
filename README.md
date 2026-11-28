# dwsocket

`dwsocket` 为 Django WSGI 应用提供 WebSocket 支持，是
[`duanhongyi/dwebsocket`](https://github.com/duanhongyi/dwebsocket) 0.5.12 的维护分支。

首个公开版本重点修复新式 Django middleware 兼容和断线检测问题，同时保留原有 API。

> **分发名与导入名不同**：安装命令是 `pip install dwsocket`，Python 代码仍使用
> `import dwebsocket`，middleware 路径也保持 `dwebsocket.middleware.WebSocketMiddleware`。

## 支持范围

- Python 3.9+
- Django 3.2.x
- Django WSGI 应用
- 默认后端，以及上游提供的 uWSGI 后端
- 默认后端已在 Gunicorn + gevent 单 worker 环境验证

本项目不是 Django Channels 的替代品，目前不提供 ASGI 支持。

## 安装

```bash
pip install dwsocket
```

从原 `dwebsocket` 包迁移时，请先卸载原包，避免两个发行包覆盖同一导入目录：

```bash
pip uninstall dwebsocket
pip install dwsocket
```

不要同时安装 `dwebsocket` 和 `dwsocket`。现有视图、import 和配置路径无需修改。

## 快速开始

`accept_websocket` 允许同一个视图处理普通 HTTP 和 WebSocket 请求；
`require_websocket` 只接受 WebSocket 请求。

```python
from dwebsocket import require_websocket


@require_websocket
def echo(request):
    for message in request.websocket:
        if message is not None:
            request.websocket.send(message)
```

装饰器路径不需要额外启用全局 middleware。

## 可选 middleware

如果希望请求对象在所有 URL 上都具备 WebSocket 属性，可以加入：

```python
MIDDLEWARE = [
    "dwebsocket.middleware.WebSocketMiddleware",
    # 其他 middleware……
]
```

默认情况下，普通视图仍不会接受 WebSocket 连接；视图需要使用上述装饰器。
如确需允许所有视图接受 WebSocket，可设置：

```python
WEBSOCKET_ACCEPT_ALL = True
```

## 请求与 WebSocket API

视图中的请求对象提供：

- `request.is_websocket()`：判断当前请求是否为有效 WebSocket 请求。
- `request.websocket`：WebSocket 对象；普通 HTTP 请求下为 `None`。

常用方法：

- `wait(timeout=None)`：等待一条消息；超时或连接关闭时返回 `None`。
- `read(fallback=None)`：非阻塞读取；没有新消息时返回 `fallback`，不能据此判断断线。
- `has_messages()`：是否存在待读取消息。
- `count_messages()`：待读取消息数量。
- `send(message)`：发送一条消息；连接已关闭或发送过程中断开时抛出 `ConnectionError`。
- `is_closed()`：判断连接是否已关闭。
- `close(code=None, reason=None)`：关闭连接。

持续推送的视图应主动检查连接状态，并处理发送时的断线：

```python
from dwebsocket import require_websocket


@require_websocket
def push(request):
    while not request.websocket.is_closed():
        try:
            request.websocket.send("message")
        except ConnectionError:
            break
```

实际应用中通常还应在循环内加入等待或事件驱动逻辑，避免忙循环。

## 后端配置

默认后端适用于 Django 开发服务器及基于 WSGI 的 Gunicorn/gevent 部署。

使用 uWSGI 后端时：

```python
WEBSOCKET_FACTORY_CLASS = "dwebsocket.backends.uwsgi.factory.uWsgiWebSocketFactory"
```

uWSGI 需要启用其 WebSocket 和异步相关能力，具体参数请参考 uWSGI 文档。

## 0.6.0 的主要变化

- 将 middleware 改为新式实例协议，兼容 Django 3.2 的 `MIDDLEWARE` 和
  `decorator_from_middleware` 路径。
- middleware 检测同时支持 `MIDDLEWARE` 与旧式 `MIDDLEWARE_CLASSES`。
- 发送前后检查连接状态，断线时向调用方抛出 `ConnectionError`，避免推送循环空转。
- 保留 `dwebsocket` 导入名和现有视图 API，降低迁移成本。

## 项目与许可

- 项目仓库：<https://github.com/wuchhao/dwsocket>
- 上游项目：<https://github.com/duanhongyi/dwebsocket>
- 问题反馈：<https://github.com/wuchhao/dwsocket/issues>

`dwsocket` 的新修改采用 BSD 3-Clause；上游 `dwebsocket` 采用 BSD 2-Clause。
上游还说明其开发基于 [`django-websocket`](https://github.com/gregmuellegger/django-websocket)。
完整版权与许可文本见 [LICENSE](LICENSE)。
