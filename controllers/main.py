from odoo import http
from odoo.http import request


class ElectronicInvoiceLandingController(http.Controller):
    @http.route("/", type="http", auth="public", website=False, sitemap=False)
    def electronic_invoice_root(self, **kwargs):
        try:
            if not request.session.db:
                return request.redirect("/web")

            action = request.env.ref(
                "electronic_invoice_tn.action_landing_home",
                raise_if_not_found=False,
            )
            menu = request.env.ref(
                "electronic_invoice_tn.menu_landing_home",
                raise_if_not_found=False,
            )
            if action:
                url = f"/web#action={action.id}"
                if menu:
                    url += f"&menu_id={menu.id}"
                return request.redirect(url)
        except Exception:
            # Keep standard Odoo behavior if anything is not ready yet.
            return request.redirect("/web")

        return request.redirect("/web")

