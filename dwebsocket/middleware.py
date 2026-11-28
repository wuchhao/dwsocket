import logging
import importlib
from django.conf import settings
from django.http import HttpResponseBadRequest
from .factory import WebSocketFactory


WEBSOCKET_ACCEPT_ALL = getattr(settings, 'WEBSOCKET_ACCEPT_ALL', False)
WEBSOCKET_FACTORY_CLASS = getattr(
    settings,
    'WEBSOCKET_FACTORY_CLASS',
    'dwebsocket.backends.default.factory.WebSocketFactory',
)

logger = logging.getLogger(__name__)


class WebSocketMiddleware(object):
    """WebSocket 中间件。

    同时支持 Django 新式 MIDDLEWARE 链和 decorator_from_middleware 视图装饰器。
    """

    def __init__(self, get_response=None):
        self.get_response = get_response

    def __call__(self, request):
        # 仅当放入 settings.MIDDLEWARE 时被 Django 中间件链调用
        self.process_request(request)
        response = self.get_response(request) if self.get_response is not None else None
        return self.process_response(request, response)

    def process_request(self, request):
        try:
            offset = WEBSOCKET_FACTORY_CLASS.rindex(".")
            factory_cls = getattr(
                importlib.import_module(WEBSOCKET_FACTORY_CLASS[:offset]),
                WEBSOCKET_FACTORY_CLASS[offset+1:]
            )
            request.websocket = factory_cls(request).create_websocket()
        except ValueError as e:
            logger.debug(e)
            request.websocket = None
            request.is_websocket = lambda: False
            return HttpResponseBadRequest()
        if request.websocket is None:
            request.is_websocket = lambda: False
        else:
            request.is_websocket = lambda: True

    def process_view(self, request, view_func, view_args, view_kwargs):
        # open websocket if its an accepted request
        if request.is_websocket():
            # deny websocket request if view can't handle websocket
            if not WEBSOCKET_ACCEPT_ALL and \
                not getattr(view_func, 'accept_websocket', False):
                return HttpResponseBadRequest()
            # everything is fine .. so prepare connection by sending handshake
            request.websocket.accept_connection()
        elif getattr(view_func, 'require_websocket', False):
            # websocket was required but not provided
            return HttpResponseBadRequest()

    def process_response(self, request, response):
        if getattr(request, 'is_websocket', None) and request.is_websocket():
            request.websocket.close()
        return response

    def process_exception(self, request, exception):
        if getattr(request, 'is_websocket', None) and request.is_websocket():
            request.websocket.close()
