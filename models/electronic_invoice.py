from odoo import models, fields


class ElectronicInvoice(models.Model):

    _name = 'electronic.invoice'
    _description = 'Electronic Invoice'
    _order = "create_date desc"


    # =========================
    # Informations générales
    # =========================

    name = fields.Char(
        string="Reference",
        required=True,
        copy = False,
        default= 'New'
    )

    move_id = fields.Many2one(
        'account.move',
        string="Invoice",
        ondelete='cascade'
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,  
        default=lambda self: self.env.company,
    )
    invoice_date = fields.Date(string='Invoice Date')
    amount_total = fields.Float(string='Total Amount')

    partner_id = fields.Many2one(
        'res.partner',
        related="move_id.partner_id",
        store=True
    )


    # =========================
    # Etat du processus
    # =========================

    state = fields.Selection([
        ('draft', 'Draft'),
        ('xml_generated', 'XML Generated'),
        ('signed', 'Signed'),
        ('sent', 'Sent to TTN'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('error', 'Error')
    ], default='draft', string="Electronic Status")


    # =========================
    # XML facture
    # =========================

    xml_file = fields.Binary(
        string="XML File"
    )

    xml_filename = fields.Char(
        string="XML Filename"
    )


    # =========================
    # Signature électronique
    # =========================

    signature_hash = fields.Char(
        string="Signature Hash"
    )

    signature_type = fields.Selection([
        ('digigo', 'DigiGo'),
        ('cachet', 'Cachet électronique'),
        ('usb', 'USB Certificate')
    ], string="Signature Type")

    signature_date = fields.Datetime(
        string="Signature Date"
    )


    # =========================
    # Transmission TTN
    # =========================

    ttn_reference = fields.Char(
        string="TTN Reference"
    )

    ttn_status_message = fields.Text(
        string="TTN Response"
    )

    sent_date = fields.Datetime(
        string="Sent Date"
    )
    error_message = fields.Text(string='Error Message')


    # =========================
    # Audit
    # =========================

    create_date = fields.Datetime(
        string="Created On",
        readonly=True
    )