# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ..models import const
from odoo.exceptions import ValidationError


model_name = "studio.page"


class Page(models.Model):
    _name = model_name
    _description = "Page records"
    _inherit = ["mail.thread"]
    _rec_name = "display_name"

    # core ram
    name = fields.Char("Name", tracking=True)
    description = fields.Char("Description", tracking=True)
    text = fields.Text("Text", tracking=True)
    page = fields.Integer("Page", tracking=True)
    idnum = fields.Integer("idnum", tracking=True)

    # relations
    book_id = fields.Many2one(
        "studio.sheet",
        string="Sheet",
    )

    # company

    # sequential
    ref = fields.Char(string="Code", default=lambda self: _("New"))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["ref"] = self.env["ir.sequence"].next_by_code(model_name)
        result = super(Page, self).create(vals_list)

        return result

    @api.depends("ref")
    def _compute_display_name(self):
        for record in self:
            name = record.ref
            record.display_name = name
