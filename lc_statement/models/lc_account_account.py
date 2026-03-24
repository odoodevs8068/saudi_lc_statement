from odoo import models,fields, api, _
import json

class LcAccount(models.Model):
    _name = 'lc_account'

    name = fields.Char("Bank Name", required=True)
    acc_no = fields.Char("Account No.", required=True)


class LcTerms(models.Model):
    _name = 'lc_terms'

    name = fields.Char("LC Terms", required=True)

