from odoo import models, api


class EInvoiceDetail(models.AbstractModel):
    _name = "electronic.invoice.detail"
    _description = "Electronic Invoice Detail"

    @api.model
    def get_invoice_detail(self, invoice_id):
        invoice = self.env["account.move"].browse(invoice_id)

        if not invoice.exists():
            return {}

        return {
            "id": invoice.id,
            "name": invoice.name or "",
            "customer": invoice.partner_id.name or "",
            "date": str(invoice.invoice_date or ""),
            "amount": round(invoice.amount_total or 0.0, 2),
            "state": invoice.electronic_state or "draft",
            "ttn_reference": invoice.ttn_reference or "",
            "signature_hash": getattr(invoice, "signature_hash", "") or "",
            "environment": getattr(invoice, "environment", "") or "sandbox",
            "response_message": getattr(invoice, "response_message", "") or "",
            "last_error": getattr(invoice, "last_error", "") or "",
            "xml_filename": invoice.xml_filename or "",
            "has_xml": bool(invoice.xml_file),
        }