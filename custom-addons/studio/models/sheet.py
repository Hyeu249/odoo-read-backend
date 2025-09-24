# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ..models import const
from odoo.exceptions import ValidationError
from PyPDF2 import PdfReader
from io import BytesIO
import base64
from PyPDF2.generic import IndirectObject
import json
from types import SimpleNamespace

model_name = "studio.sheet"


class Sheet(models.Model):
    _name = model_name
    _description = "Sheet records"
    _inherit = ["mail.thread"]
    _rec_name = "display_name"

    # core ram
    name = fields.Char("Name", tracking=True)
    author = fields.Char("Author", tracking=True)
    file = fields.Binary("file", attachment=True)
    image = fields.Binary("Image", attachment=True)
    outline = fields.Json("Outline")
    metadata = fields.Text("Metadata")
    description = fields.Char("Description", tracking=True)
    image_id = fields.Integer("image_id", compute="_get_image_id")
    audio = fields.Binary("Audio")

    # relations
    page_ids = fields.One2many(
        "studio.page",  # model con
        "book_id",  # field Many2one bên dưới
        string="Pages",
    )

    # company

    # sequential
    ref = fields.Char(string="Code", default=lambda self: _("New"))

    def public_image(self):
        attachment = self.get_attachment("image")
        if not attachment.public:
            attachment.public = True

    def get_attachment(self, field_name):
        attachment = (
            self.env["ir.attachment"]
            .sudo()
            .search(
                [
                    ("res_model", "=", model_name),
                    ("res_field", "=", field_name),
                    ("res_id", "=", self.id),
                ]
            )
        )
        return attachment

    @api.depends("image")
    def _get_image_id(self):
        for record in self:
            attachment = record.get_attachment("image")

            record.image_id = attachment.id if attachment else False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["ref"] = self.env["ir.sequence"].next_by_code(model_name)
        result = super(Sheet, self).create(vals_list)
        for record in result:
            record.public_image()

        return result

    def write(self, vals):
        result = super(Sheet, self).write(vals)
        for record in self:
            record.public_image()

        return result

    @api.depends("ref")
    def _compute_display_name(self):
        for record in self:
            name = record.ref
            record.display_name = name

    def file_to_text(self):
        text = self.upload_pdf(self.file)

        raise ValidationError(f"{text}---{PdfReader}")

    def get_indirect(self, line):
        if hasattr(line, "raw_get"):
            indirect = line.raw_get("/Page")
        else:
            indirect = line.get("/Page")
        
        if isinstance(indirect, IndirectObject):
            return indirect
        else:
            data = {"idnum": 0}
            return SimpleNamespace(**data)

    def get_outline(self, outline):
        result = []
        for line in outline:
            if isinstance(line, dict):
                indirect = self.get_indirect(line)

                value = {
                    "title": line.get("/Title"),
                    "idnum": indirect.idnum,
                }
                result.append(value)
            if isinstance(line, list):
                parts = []

                for child_line in line:
                    part_indirect = self.get_indirect(child_line)
                    part_value = {
                        "title": child_line.get("/Title"),
                        "idnum": part_indirect.idnum,
                    }
                    parts.append(part_value)
                result.append(parts)

        return result

    def upload_pdf(self, pdf_base64):
        try:
            pdf_bytes = base64.b64decode(pdf_base64)
            reader = PdfReader(BytesIO(pdf_bytes))

            metadata = reader.metadata
            outline = self.get_outline(reader.outline)

            book_id = self.env[model_name].create(
                {
                    "name": metadata.get("/Title"),
                    "author": metadata.get("/Author"),
                    "file": pdf_base64,
                    "metadata": metadata,
                    "outline": outline,
                }
            )

            index = 1
            for page in reader.pages:
                self.env["studio.page"].create(
                    {
                        "book_id": book_id.id,
                        "text": page.extract_text(),
                        "page": index,
                        "idnum": page.indirect_ref.idnum,
                    }
                )
                index = index + 1

            return "whats up"
        except Exception as e:
            return e

    def test_whatsup(self):
        pdf_bytes = base64.b64decode(self.file)
        reader = PdfReader(BytesIO(pdf_bytes))

        result = self.get_outline(reader.outline)

        raise ValidationError(f"{result}")

    def get_pdf_meta(self):
        # decode base64 -> bytes
        pdf_bytes = base64.b64decode(self.file)
        reader = PdfReader(BytesIO(pdf_bytes))

        # Lấy toàn bộ metadata
        meta = reader.metadata  # Trả về 1 dict-like object
        # Hoặc với PyPDF2 cũ: reader.documentInfo

        # Một số key phổ biến
        title = meta.get("/Title")
        author = meta.get("/Author")
        subject = meta.get("/Subject")
        creator = meta.get("/Creator")
        producer = meta.get("/Producer")
        creation_dt = meta.get("/CreationDate")

        result = {"meta": meta, "reader.outline": reader.outline}

        raise ValidationError(f"{result}")
