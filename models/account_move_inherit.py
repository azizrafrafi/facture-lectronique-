from typing import Any, cast

from odoo import models, fields
from odoo.exceptions import UserError
import base64
import xml.etree.ElementTree as ET

class AccountMove(models.Model):
    _inherit = ['account.move']

    is_electronic_invoice = fields.Boolean(
        string="Electronic Invoice",
        default=False
    )

    electronic_state = fields.Selection(selection=[
        ('draft', 'Draft'),
        ('xml_generated', 'XML Generated'),
        ('signed', 'Signed'),
        ('sent', 'Sent to TTN'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('error', 'Error')
    ], string="Electronic Status", default='draft')

    ttn_reference = fields.Char(string="TTN Reference")

    xml_file = fields.Binary(string="Electronic XML File")

    xml_filename = fields.Char("XML File Name")

    signature_hash = fields.Char(string="Signature Hash")

    last_error = fields.Text("Last Error Message")

    

    def action_generate_electronic_invoice(self):

        for record in self:
            record = cast(Any, record)

            # vérifier si une facture électronique existe déjà
            existing_invoice = self.env['electronic.invoice'].search([
                ('move_id', '=', record.id)
            ], limit=1)

            if existing_invoice:
                continue

            # ======================
            # Création du XML
            # ======================

            root = ET.Element("Invoice")

            ET.SubElement(root, "InvoiceNumber").text = str(record.name)
            ET.SubElement(root, "InvoiceDate").text = str(record.invoice_date)

            # Client
            customer = ET.SubElement(root, "Customer")
            ET.SubElement(customer, "Name").text = record.partner_id.name or ""
            ET.SubElement(customer, "Address").text = record.partner_id.contact_address or ""

            # Lignes de facture
            lines = ET.SubElement(root, "Lines")

            for line in record.invoice_line_ids:

                line_xml = ET.SubElement(lines, "Line")

                ET.SubElement(line_xml, "Product").text = line.product_id.name or ""
                ET.SubElement(line_xml, "Quantity").text = str(line.quantity)
                ET.SubElement(line_xml, "Price").text = str(line.price_unit)
                ET.SubElement(line_xml, "Total").text = str(line.price_subtotal)

            # Total facture
            totals = ET.SubElement(root, "Totals")
            ET.SubElement(totals, "TotalAmount").text = str(record.amount_total)

            # transformer en string XML
            xml_string = ET.tostring(root, encoding="utf-8")

            # encoder base64 pour Odoo
            xml_base64 = base64.b64encode(xml_string)

            # sauvegarder dans la facture
            record.xml_file = xml_base64

            # changer le statut
            record.electronic_state = "xml_generated"

            # créer l'enregistrement electronic.invoice
            self.env["electronic.invoice"].create({
                "name": record.name,
                "move_id": record.id,
                "state": "xml_generated",
                "xml_file": xml_base64,
                "xml_filename": f"{record.name}.xml"
            })

    electronic_invoice_ids = fields.One2many(
        'electronic.invoice',
        'move_id',
        string="Electronic Invoices"
    )

    electronic_invoice_count = fields.Integer(
        string="Electronic Invoice Count",
        compute='_compute_electronic_invoice_count'
    )

    def _compute_electronic_invoice_count(self):
        for record in self:
            record.electronic_invoice_count = len(record.electronic_invoice_ids)

    def action_view_electronic_invoices(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Electronic Invoices',
            'res_model': 'electronic.invoice',
            'view_mode': 'list,form',
            'domain': [('move_id', '=', self.id)],
            'context': {'default_move_id': self.id},
        }

    sent_date = fields.Datetime(
    string="Date Sent to TTN"
    )

    ttn_status_message = fields.Text(
        string="TTN Response"
    )

    def action_sign_invoice(self):

        for record in self:

            record.signature_hash = "HASH-DEMO-123456"
            record.electronic_state = "signed"

    def action_send_to_ttn(self):

        for record in self:

            record.electronic_state = "sent"
            record.sent_date = fields.Datetime.now()
            record.ttn_reference = "TTN-DEMO-0001"

    
    def action_receive_ttn_status(self):

        for record in self:

            record.electronic_state = "accepted"
            record.ttn_status_message = "Invoice accepted by TTN"

    def action_create_withholding_certificate(self):
        self.ensure_one()
        invoice = cast(Any, self)
        if invoice.move_type != 'out_invoice':
            raise UserError("Le certificat RS ne peut être généré qu'à partir d'une facture client.")

        company = invoice.company_id or self.env.company
        partner = invoice.partner_id or invoice.commercial_partner_id

        amount_ht = invoice.amount_untaxed
        if amount_ht:
            tva_rate = round((self.amount_tax / amount_ht) * 100, 2)
        else:
            tva_rate = 19.0

        beneficiary_type = 'matricule' if partner.vat else 'cin'
        vals = {
            'invoice_id': invoice.id,
            'invoice_number': invoice.name,
            'payment_date': invoice.invoice_date,
            'invoice_year': str(invoice.invoice_date.year) if invoice.invoice_date else False,
            'declarant_name': company.partner_id.name or company.name,
            'declarant_address': getattr(company.partner_id, 'contact_address', None) or company.partner_id.street,
            'declarant_matricule': company.partner_id.vat or False,
            'declarant_category': 'PM',
            'beneficiary_name': partner.name,
            'beneficiary_address': getattr(partner, 'contact_address', None) or partner.street,
            'beneficiary_type': beneficiary_type,
            'beneficiary_matricule': partner.vat if beneficiary_type == 'matricule' else False,
            'beneficiary_cin': partner.identification_id if beneficiary_type == 'cin' else False,
            'beneficiary_category': 'PM' if partner.is_company else 'PP',
            'beneficiary_email': partner.email,
            'beneficiary_phone': partner.phone or partner.mobile,
            'amount_ht': amount_ht,
            'tva_rate': tva_rate,
        }
        certificate = self.env['withholding.certificate'].create(vals)
        return {
            'type': 'ir.actions.act_window',
            'name': 'Certificat de retenue à la source',
            'res_model': 'withholding.certificate',
            'view_mode': 'form',
            'res_id': certificate.id,
            'target': 'current',
        }

    def action_generate_xml(self):
        for record in self:
            record = cast(Any, record)

            xml_content = f"""
            <Invoice>
                <Number>{record.name}</Number>
                <Customer>{record.partner_id.name}</Customer>
                <Total>{record.amount_total}</Total>
            </Invoice>
            """

            record.xml_file = base64.b64encode(xml_content.encode())
            record.xml_filename = f"{record.name}.xml"

            record.electronic_state = 'xml_generated'