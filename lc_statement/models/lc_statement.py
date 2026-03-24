import json
from odoo import models,fields, api, _ , Command
from odoo.exceptions import UserError, ValidationError
from datetime import timedelta, date
from odoo.tools import format_amount
from odoo.tools.safe_eval import safe_eval
from odoo.osv import expression

LC_STATE = [
        ('draft', 'Draft'),
        ('open', 'Form Submitted'),
        ('closed', 'Closed'),
        ('cancel', 'Cancelled'),
]
INSURANCE_STATE = [
        ('under_process', 'Insurance UnderProcess'),
        ('approved', 'Insurance Approved'),
    ]

class LcStatement(models.Model):
    _name = 'lc_statement'
    _inherit = 'mail.thread'
    _description = 'LC Statement'

    @api.model
    def _get_supplier_domain(self):
        supplier_ids = self.env['purchase.order'].search([]).mapped('partner_id.id')
        return [('id', 'in', supplier_ids)]

    # LC Basic Info Fields
    name = fields.Char(string="LC No.", tracking=True)
    supplier_id = fields.Many2one('res.partner', required=True, tracking=True, domain=lambda self: self._get_supplier_domain())
    lc_issued_date = fields.Date(string='Issued Date', tracking=True)
    lc_expiry_date = fields.Date(string='Expirey Date', tracking=True)
    lc_submitted_date = fields.Date(string='Submitted Date', required=True, tracking=True)
    lc_warning_date = fields.Date(string='Warning Date')
    lc_account_ids = fields.Many2many('lc_account', string="LC Account's")
    lc_term_id = fields.Many2one('lc_terms', string="LC Term's")
    state = fields.Selection(LC_STATE, default='draft', tracking=True)
    lc_responsible_id = fields.Many2one('res.users', default=lambda self: self.env.user, tracking=True)

    #LC Amount
    total_amount_cc = fields.Monetary(compute="compute_total_amount_json", store=True, currency_field='company_currency_id')
    paid_amount = fields.Monetary(compute="compute_total_amount_json", store=True, currency_field='company_currency_id')
    lc_amount_json = fields.Char(compute="compute_total_amount_json", string="Lc Amount Json", store=True)

    # LC Insurance
    insurance_required = fields.Selection([
        ('yes', 'Required'),
        ('no', 'Not Required'),
    ])
    insurance_no = fields.Char(string="Insurance NO")
    insurance_certificate_file = fields.Binary("Insurance Certificate")
    insurance_state = fields.Selection(INSURANCE_STATE, default=False, string='Insurance Status')

    # Purchase Info
    purchase_ids = fields.One2many('purchase.order', 'lc_statement_id', string="Purchase Order's")
    company_currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)
    purchase_count = fields.Integer(compute='compute_purchase_ids')
    bill_count = fields.Integer(compute='compute_purchase_ids')

    def write(self, vals):
        if 'supplier_id' in vals:
            for rec in self:
                if rec.supplier_id.id != vals['supplier_id']:
                    rec.purchase_ids = [Command.clear()]
                    rec.lc_account_ids = [Command.clear()]
        return super(LcStatement, self).write(vals)

    @api.model_create_multi
    def create(self, values):
        res = super(LcStatement, self).create(values)
        for lc in res:
            supplier_id = lc.supplier_id
            check_supplier = lc.purchase_ids.filtered(lambda po: po.partner_id != supplier_id)
            if check_supplier:
                raise ValidationError(_(f'Sorry, Some PO  is Not Related To This Supplier {supplier_id.name} '))
        return res

    @api.constrains('insurance_state')
    def check_insurance_state(self):
        message = False
        if self.insurance_state:
            if not self.insurance_no :
                message = f"Sorry, Before Updating Insurance Status Please Provide Insurance Certificate NO."
            if not self.insurance_certificate_file:
                message = f"Sorry, Before Updating Insurance Status Please Upload Insurance Certificate"
        if message:
            raise ValidationError(_(message))

    @api.constrains('insurance_no', 'insurance_certificate_file')
    def update_insurance_state(self):
        if self.insurance_certificate_file and self.insurance_no:
            self.insurance_state = 'under_process'

    def button_insurance_approved(self):
        if self.insurance_certificate_file and self.insurance_no:
            self.insurance_state = 'approved'
        else:
            raise ValidationError(_("Insurance No (or) Insurance Certificate Both Are Required To Approve The Insurance"))

    @api.constrains('lc_expiry_date')
    def onchange_dates(self):
        if self.lc_expiry_date:
            if not self.lc_issued_date:
                raise ValidationError(_("Before Selecting Expiry Date, Please Select Issued Date"))
            if self.lc_expiry_date < self.lc_issued_date:
                raise ValidationError(_("Expiry Date Should Not Be Lesser Than Issued Date"))

    @api.constrains('lc_issued_date')
    def onchange_issued_date(self):
        if self.lc_issued_date and self.lc_expiry_date:
            if self.lc_issued_date > self.lc_expiry_date:
                raise (ValidationError(_("Issued Date Should Not Be Greater Than Expiry Date"))

    @api.constrains('lc_submitted_date'))
    def onchange_lc_submitted_date(self):
        if self.lc_submitted_date:
            if self.lc_submitted_date >= self.lc_expiry_date:
                raise ValidationError(_("Submitted Date Should Not Be Greater Than Expiry Date"))

    def compute_purchase_ids(self):
        for rec in self:
            rec.purchase_count = len(rec.purchase_ids)
            bill_ids = rec.purchase_ids.mapped('invoice_ids')
            rec.bill_count =  len(bill_ids.ids)

    def action_purchase_order_list(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Order',
            'res_model': 'purchase.order',
            'domain': [('id', 'in', self.purchase_ids.ids)],
            'view_mode': 'list,form',
            'context': {
                'create' : False,
                'edit' : False,
            },
            'target': 'current'
        }

    @api.depends(
        'purchase_ids.currency_id',
        'purchase_ids.company_id',
        'purchase_ids.order_line.price_subtotal',
        'purchase_ids.invoice_ids',
        'purchase_ids.invoice_ids.amount_residual_signed',
        'purchase_ids.invoice_ids.amount_total_signed',
    )
    def compute_total_amount_json(self):
        company_currency = self.env.company.currency_id
        for rec in self:
            vals = {}
            vals = rec.prepare_total_lc_value(company_currency, vals)
            rec.total_amount_cc = vals['total_amount_cc']
            rec.paid_amount = vals['total_paid_amount']
            rec.lc_amount_json = json.dumps(vals)

    def prepare_foreign_currency_rates(self, total_foreign_currency_po, company_currency_id):
        currency_rates_dict = {}
        if total_foreign_currency_po:
            for po in total_foreign_currency_po:
                foreign_currency_id = po.currency_id
                rate = self.get_po_currency_rate(po, company_currency_id)
                cur_name = foreign_currency_id.name
                if cur_name not in currency_rates_dict:
                    currency_rates_dict[cur_name] = {
                        'rate': f"{rate:.4f}",
                        'foreign_amount': po.amount_total,
                        'name': cur_name,
                        'symbol': po.currency_id.symbol,
                    }
                else:
                    currency_rates_dict[cur_name]['foreign_amount'] += po.amount_total
        return list(currency_rates_dict.values())

    def prepare_total_lc_value(self, company_currency_id, vals):
        total_foreign_currency_po = self.purchase_ids.filtered(lambda po: company_currency_id != po.currency_id)
        total_amount = sum(self.purchase_ids.mapped('amount_total_cc'))
        currency_rates = list(self.prepare_foreign_currency_rates(total_foreign_currency_po, company_currency_id))
        paid_amount = self.prepare_paid_amount()

        vals['foreign_currency_rates'] = currency_rates if len(currency_rates) > 0 else False
        vals['total_amount'] = company_currency_id.format(total_amount)
        vals['paid_amount'] = company_currency_id.format(paid_amount)
        vals['currency_symbol'] = company_currency_id.symbol
        vals['total_amount_cc'] = total_amount
        vals['total_paid_amount'] = paid_amount
        return vals

    def get_po_currency_rate(self, po, company_currency_id):
        return self.env['res.currency']._get_conversion_rate(
            from_currency=po.currency_id,
            to_currency=company_currency_id,
            company=self.env.company,
            date=po.date_approve,
        )

    def prepare_paid_amount(self):
        bill_ids = self.purchase_ids.mapped('invoice_ids').filtered(lambda inv: inv.state == 'posted')
        paid_amount = sum(bill_ids.mapped(lambda bill: (bill.amount_total_signed - bill.amount_residual_signed) * -1))
        return paid_amount

    def button_open_vendor_bills(self):
        if self.purchase_ids:
            bill_ids = self.purchase_ids.mapped('invoice_ids').filtered(lambda inv: inv.state != 'cancel')
            return {
                'type': 'ir.actions.act_window',
                'name': 'Vendor Bills',
                'res_model': 'account.move',
                'domain': [('id', 'in', bill_ids.ids)],
                'view_mode': 'list,form',
                'context': {
                    'create': False,
                    'edit': False,
                },
                'target': 'current'
            }

    def button_closed(self):
        if self.insurance_state in ('under_process', False) and self.insurance_required in ('yes', False):
            raise ValidationError(
                _(f"Sorry, "
                  f"{'No Insurance Details' if not self.insurance_state else 'Insurance Still in UnderProcess'} "
                  f"You couldn't able to Close the LC"))
        self.state = 'closed'

    def button_cancel(self):
        self.purchase_ids =  [Command.clear()]
        self.state = 'cancel'
        self.insurance_state = False

    def reset_to_open(self):
        self.state = 'open'
        if (self.insurance_certificate_file or self.insurance_no) and self.insurance_state == 'approved':
           self.insurance_state = 'under_process'

    def reset_to_draft(self):
        self.state = 'draft'
        self.insurance_state = False
        self.insurance_certificate_file = False
        self.insurance_no = False

    def check_issue_expiry_dates(self):
        if not self.name:
            raise ValidationError(_("LC Number Should Not Be Empty"))
        if len(self.lc_account_ids) == 0:
            raise ValidationError(_("Account No. Should Not Be Empty"))
        if not self.lc_issued_date:
            raise ValidationError(_("Issue Date Should Not Be Empty"))
        if not self.lc_expiry_date:
            raise ValidationError(_("Expiry Date Should Not Be Empty"))

    def button_form_submitted(self):
        self.check_issue_expiry_dates()
        if self.purchase_ids:
            self.state = 'open'
            self.lc_submitted_date = fields.Date.today() if not self.lc_submitted_date else self.lc_submitted_date
        else:
            raise ValidationError(_("Before Submitting LC Statement You Have To Select The At least One PO !"))

    def dashboard_data_dict(self):
        return {
            'draft' : 0,
            'my_draft' : 0,
            'open' : 0,
            'my_open' : 0,
            'closed' : 0,
            'my_closed' : 0,
            'total_lc_amt' : 0,
            'total_foreign_amt' : str(0),
            'total_billed_amt' : 0,
            'total_paid_amt' : 0,
            'insurance_up' : 0,
            'my_insurance_up' : 0,
            'insurance_ap' : 0,
            'my_insurance_ap' : 0,
        }

    @api.model
    def retrieve_dashboard_status_data(self):
        self.browse().check_access('read')

        data = self.dashboard_data_dict()
        user = self.env.user
        Lc = self.env['lc_statement']

        draft = ('state', '=', 'draft')
        open = ('state', '=', 'open')
        closed = ('state', '=', 'closed')
        insurance_up = ('insurance_state', '=', 'under_process')
        insurance_ap = ('insurance_state', '=', 'approved')
        responsible =  ('lc_responsible_id', '=', user.id)
        lc_total_summary = self.lc_total_amount_summary(False)

        data['draft'] = Lc.search_count([draft])
        data['my_draft'] = Lc.search_count([draft, responsible])
        data['open'] =  Lc.search_count([open])
        data['my_open'] =  Lc.search_count([open, responsible])
        data['closed'] = Lc.search_count([closed])
        data['my_closed'] = Lc.search_count([closed, responsible])

        data['insurance_up'] = Lc.search_count([insurance_up])
        data['my_insurance_up'] = Lc.search_count([insurance_up, responsible])
        data['insurance_ap'] = Lc.search_count([insurance_ap])
        data['my_insurance_ap'] = Lc.search_count([insurance_ap, responsible])

        data['total_lc_amt'] = lc_total_summary['total_lc_amt']
        data['total_billed_amt'] = lc_total_summary['total_billed_amt']
        data['total_paid_amt'] = lc_total_summary['total_paid_amt']
        data['total_foreign_amt'] = lc_total_summary['total_foreign_amt']
        data['outstanding_amt'] = lc_total_summary['outstanding_amt']
        return data

    @api.model
    def lc_total_amount_summary(self, domain):
        query = f"""
            select 
                SUM(po.amount_total_cc) AS total_lc_amt,
                SUM(CASE WHEN po.currency_id != rc.currency_id THEN po.amount_total ELSE 0 END) AS total_foreign_amt,
                (SUM(am.amount_total_signed) * -1) AS total_billed_amt,
	            (SUM(am.amount_total_signed - am.amount_residual_signed) * -1) AS total_paid_amt ,
	            (SUM(am.amount_total_signed) * -1) - (SUM(am.amount_total_signed - am.amount_residual_signed) * -1) as outstanding_amt
            FROM purchase_order po
            LEFT JOIN lc_statement  lc ON lc.id = po.lc_statement_id
            LEFT JOIN res_company rc ON rc.id = po.company_id
            LEFT JOIN account_move am ON am.invoice_origin = po.name AND am.state = 'posted'
            WHERE po.lc_statement_id IS NOT NULL
        """
        if domain:
           domain = self._prepare_lc_domain(domain)
           lc_records = self.env['lc_statement'].search(domain)
           if len(lc_records.ids) != 0:
               domain_query = f"AND lc.id in {tuple(lc_records.ids)}" if len(lc_records.ids) > 1 else f"AND lc.id = {lc_records.id}"
               query += domain_query
        self.env.cr.execute(query)
        res = self.env.cr.dictfetchone()
        convert_amount_format = self.convert_amount_format(res)
        return convert_amount_format

    def convert_amount_format(self, data):
        user = self.env.user
        company_currency = user.company_id.currency_id
        return {
            'total_lc_amt' : company_currency.format(data['total_lc_amt'] or 0),
            'total_billed_amt' : company_currency.format(data['total_billed_amt'] or 0),
            'total_paid_amt' : company_currency.format(data['total_paid_amt'] or 0),
            'total_foreign_amt' : f"{data['total_foreign_amt'] or 0 :,}",
            'outstanding_amt':  company_currency.format(data['outstanding_amt'] or 0),
        }

    @api.model
    def _prepare_lc_domain(self, filters):
        final_domain = []
        for f in filters or []:
            if f['domain']:
                dom = safe_eval(f['domain'], {
                    'uid': self.env.uid,
                    'user': self.env.user,
                })
                final_domain = expression.AND([final_domain, dom])
        return final_domain


class PurchaseOrderInherit(models.Model):
    _inherit = 'purchase.order'

    lc_statement_id = fields.Many2one('lc_statement')



