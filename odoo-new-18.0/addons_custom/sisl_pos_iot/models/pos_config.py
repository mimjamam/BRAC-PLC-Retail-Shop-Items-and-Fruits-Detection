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


class PosConfig(models.Model):
    _inherit = 'pos.config'

    pos_station_id = fields.Many2one(comodel_name="sisl.pos.station", string="PoS Station")
    pos_product_detection_api_key = fields.Char(string="Product Detection API Key")
    pos_product_detection_model = fields.Selection(
        [
            ('gemini-1.5-flash', 'Gemini 1.5 Flash'),
            ('gemini-2.5-flash', 'Gemini 2.5 Flash'),
        ],
        default="gemini-2.5-flash",
        string="Product Detection Model"
    )
    pos_product_detection_prompt = fields.Text(string="Product Detection Prompt")
    
