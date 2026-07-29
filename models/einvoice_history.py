from odoo import models, api


class EInvoiceHistory(models.AbstractModel):
    _name = "electronic.invoice.history"
    _description = "Electronic Invoice History"

    @api.model
    def get_history_data(self):
        invoices = self.env["account.move"].search([
            ("move_type", "=", "out_invoice"),
            ("is_electronic_invoice", "=", True),
        ], order="invoice_date desc, id desc")

        result = []
        for inv in invoices:
            result.append({
                "id": inv.id,
                "name": inv.name or "",
                "customer": inv.partner_id.name or "",
                "date": str(inv.invoice_date or ""),
                "amount": round(inv.amount_total or 0.0, 2),
                "state": inv.electronic_state or "draft",
                "ttn_reference": inv.ttn_reference or "",
            })
        return result