from odoo import models, fields


class ElectronicInvoiceLog(models.Model):
    _name = 'electronic.invoice.log'
    _description = 'Electronic Invoice Log'
    _order = 'create_date desc'

    action = fields.Char(string="Action", required=True)
    action_type = fields.Selection([
        ('info', 'Info'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('error', 'Error'),
    ], string="Type", default='info')

    status = fields.Selection([
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('error', 'Error'),
    ], string="Status", default='done')

    message = fields.Text(string="Message")
    reference = fields.Char(string="Reference")
    related_model = fields.Char(string="Related Model")
    related_record_id = fields.Integer(string="Related Record ID")