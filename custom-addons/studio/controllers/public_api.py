from odoo import http
from odoo.http import request
import json
import base64


class MyPublicAPI(http.Controller):

    @http.route("/api/audio/<string:model_name>/<int:rec_id>", auth="public")
    def get_audio(self, model_name, rec_id):
        record = request.env[model_name].sudo().browse(rec_id)
        if not record.audio:
            return request.not_found()

        # decode base64
        audio_bytes = base64.b64decode(record.audio)

        return request.make_response(
            audio_bytes,
            headers=[
                ("Content-Type", "audio/wav"),
                ("Access-Control-Allow-Origin", "*"),
            ],
        )

    @http.route(
        "/api/resource/<string:model_name>",
        type="http",
        auth="public",
        methods=["GET"],
        csrf=False,
    )
    def run_read_method(self, model_name, **payload):
        headers = {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        }

        try:
            # Lấy và parse filters/fields nếu có
            filters_raw = payload.get("filters", "[]")
            fields_raw = payload.get("fields", '["name"]')

            try:
                filters = json.loads(filters_raw)
            except Exception:
                filters = []
            try:
                fields_list = json.loads(fields_raw) or ["name"]
            except Exception:
                fields_list = ["name"]

            # Bảo vệ input: chỉ giữ tuple có 3 phần tử
            domain = [
                tuple(s)
                for s in filters
                if isinstance(s, (list, tuple)) and len(s) == 3
            ]

            model = request.env[model_name].sudo()
            records = model.search(domain)
            data = records.read(fields_list)

            for rec in data:
                for field, val in rec.items():
                    if isinstance(val, bytes):
                        rec[field] = base64.b64encode(val).decode("utf-8")

            return request.make_response(json.dumps(data), headers=headers)

        except Exception as e:
            error_resp = {
                "error": str(e.__class__.__name__),
                "message": str(e),
            }
            return request.make_response(
                json.dumps(error_resp),
                headers=headers,
                status=400,
            )

    @http.route(
        "/api/method/<string:model_name>/<string:method>",
        type="json",
        auth="public",
        methods=["POST"],
        csrf=False,
        cors="*",
    )
    def run_post_method(self, model_name, method, **payload):
        try:
            model = request.env[model_name].sudo()
            # Kiểm tra method có tồn tại không
            if not hasattr(model, method):
                return {"status": "error", "message": f"Method {method} không tồn tại"}

            method = getattr(model, method)
            return method(**payload)
        except Exception as e:
            return e
