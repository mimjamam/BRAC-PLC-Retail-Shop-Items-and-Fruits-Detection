# -*- coding: utf-8 -*-
from odoo import fields, models, api, http, tools, _
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT, date_utils, html_escape, html_sanitize, groupby as groupbyelem
from odoo.osv.expression import AND, OR
from odoo.modules import get_module_resource
from odoo.http import request
from odoo.exceptions import ValidationError, AccessError, MissingError, UserError
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
from markupsafe import Markup
from datetime import datetime
from random import randint
from ast import literal_eval
from collections import OrderedDict
from dateutil.relativedelta import relativedelta
from operator import itemgetter
import calendar, math, re, io, base64, os, json, werkzeug, gc

import logging
_logger = logging.getLogger(__name__)


class SislPosStation(models.Model):
    _name = 'sisl.pos.station'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'portal.mixin']
    _description = 'PoS Station'

    name = fields.Char(string="Name", required=True, tracking=True)
    code = fields.Char(string="Code", readonly=True, copy=False, index=True, default=lambda self: 'New', tracking=True)
    image_1920 = fields.Image(string="Image", tracking=True)
    company_id = fields.Many2one(comodel_name="res.company", string="Company", default=lambda self: self.env.user.company_id.id, tracking=True)
    currency_id = fields.Many2one(comodel_name="res.currency", string="Currency", related="company_id.currency_id", store=True, tracking=True)
    active = fields.Boolean(string="Active", default=True, tracking=True)
    mac_address = fields.Char(string="MAC Address", tracking=True)
    port = fields.Integer(string="Port", default=1, tracking=True)
    note = fields.Text(string="Note", tracking=True)
    description = fields.Html(string="Description", tracking=True)
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('done', 'Validated'),
            ('cancel', 'Canceled'),
        ],
        default="draft",
        string="Status",
        readonly=True,
        copy=False,
        tracking=True
    )

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Code already exists!'),
    ]

    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['code'] = self.env['ir.sequence'].next_by_code('sisl.pos.station')
        res = super(SislPosStation, self).create(vals_list)
        return res


    def unlink(self):
        for record in self:
            if record.state != 'draft':
                raise UserError("You cannot delete an entry which has been validated.")
        res = super(SislPosStation, self).unlink()
        return res
    

    def action_validate(self):
        for record in self:
            record.state = 'done'
    

    def action_cancel(self):
        for record in self:
            record.state = 'cancel'
    

    def action_reset_to_draft(self):
        for record in self:
            record.state = 'draft'
