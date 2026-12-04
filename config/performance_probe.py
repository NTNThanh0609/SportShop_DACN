import os
from time import perf_counter

from django.db import connection
from django.utils.deprecation import MiddlewareMixin


class PerformanceProbeMiddleware(MiddlewareMixin):

    def process_request(self, request):
        # Chi do cac trang can kiem tra
        if request.method != "GET" or request.path not in {
            "/", "/products/", "/wishlist/"
        }:
            return

        perf = {
            "start": perf_counter(),
            "connect_ms": 0,
            "ping_ms": 0,
            "error": "none",
        }
        request._sportshop_perf = perf

        try:
            # Do thoi gian mo ket noi PostgreSQL
            start = perf_counter()
            connection.ensure_connection()
            perf["connect_ms"] = (
                perf_counter() - start
            ) * 1000

            # Do thoi gian truy van SELECT 1
            start = perf_counter()

            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()

            perf["ping_ms"] = (
                perf_counter() - start
            ) * 1000

        except Exception as exc:
            perf["error"] = type(exc).__name__

    def process_response(self, request, response):
        perf = getattr(request, "_sportshop_perf", None)

        if perf is not None:
            total_ms = (
                perf_counter() - perf["start"]
            ) * 1000

            print(
                "SPORTSHOP_PERF "
                f"region={os.getenv('VERCEL_REGION', 'unknown')} "
                f"path={request.path} "
                f"status={response.status_code} "
                f"connect_ms={perf['connect_ms']:.1f} "
                f"ping_ms={perf['ping_ms']:.1f} "
                f"total_ms={total_ms:.1f} "
                f"error={perf['error']}",
                flush=True,
            )

        return response
