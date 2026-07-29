from odoo import models, fields


class ElectronicInvoiceConfig(models.Model):
    _name = 'electronic.invoice.config'
    _description = 'Electronic Invoice Configuration'
    _rec_name = 'name'

    name = fields.Char(string="Configuration Name", default="Default Configuration", required=True)

    demo_mode = fields.Boolean(string="Demo Mode", default=True)

    signature_mode = fields.Selection([
        ('digigo', 'DigiGo'),
        ('cachet', 'Cachet Entreprise'),
        ('usb', 'USB Certificate'),
    ], string="Signature Mode", default='digigo')

    activation_status = fields.Selection([
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('waiting_external', 'Waiting External'),
        ('done', 'Done'),
        ('error', 'Error'),
    ], string="Activation Status", default='not_started')

    # TTN
    ttn_environment = fields.Selection([
        ('sandbox', 'Sandbox'),
        ('production', 'Production'),
    ], string="TTN Environment", default='sandbox')

    ttn_client_id = fields.Char(string="TTN Client ID")
    ttn_client_secret = fields.Char(string="TTN Client Secret")
    ttn_status = fields.Selection([
        ('empty', 'Empty'),
        ('saved', 'Saved'),
        ('tested_ok', 'Tested OK'),
        ('tested_failed', 'Tested Failed'),
    ], string="TTN Status", default='empty')

    # El Fatoora
    fatoora_environment = fields.Selection([
        ('sandbox', 'Sandbox'),
        ('production', 'Production'),
    ], string="El Fatoora Environment", default='sandbox')

    fatoora_api_key = fields.Char(string="El Fatoora API Key")
    fatoora_secret_key = fields.Char(string="El Fatoora Secret Key")
    fatoora_status = fields.Selection([
        ('empty', 'Empty'),
        ('saved', 'Saved'),
        ('tested_ok', 'Tested OK'),
        ('tested_failed', 'Tested Failed'),
    ], string="El Fatoora Status", default='empty')

    certificate_available = fields.Boolean(string="Certificate Available", default=False)
    last_test_date = fields.Datetime(string="Last Test Date")
    last_test_result = fields.Char(string="Last Test Result")