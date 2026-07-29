from odoo import models, fields


class ElectronicInvoiceTest(models.Model):
    _name = 'electronic.invoice.test'
    _description = 'Electronic Invoice Test'
    _order = 'create_date desc'

    name = fields.Char(string="Test Reference", required=True, default="TEST-INVOICE")
    environment = fields.Selection([
        ('sandbox', 'Sandbox'),
        ('production', 'Production'),
    ], string="Environment", default='sandbox')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('xml_generated', 'XML Generated'),
        ('signed', 'Signed'),
        ('sent', 'Sent'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ], string="State", default='draft')

    xml_generated = fields.Boolean(string="XML Generated", default=False)
    signature_hash = fields.Char(string="Signature Hash")
    ttn_reference = fields.Char(string="TTN Reference")
    response_message = fields.Text(string="Response Message")
    sent_date = fields.Datetime(string="Sent Date")